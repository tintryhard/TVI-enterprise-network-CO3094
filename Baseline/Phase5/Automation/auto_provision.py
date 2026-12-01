#!/usr/bin/env python3
"""TVI lab reference implementation. No device writes without explicit apply approval."""
import argparse
import csv
from datetime import datetime, timezone
from getpass import getpass
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import sys
from uuid import uuid4
import yaml

BASE = Path(__file__).resolve().parent
BANNER = 'Unauthorized access to TVI infrastructure is prohibited.'
SERVER = '10.10.47.10'
ERROR = r'(?im)^\s*(?:%\s*(?:Invalid|Incomplete|Ambiguous|Error|Authorization|Access denied|Unrecognized)|Error:|Invalid input|Authorization failed|Command rejected)'
NAME = re.compile(r'[A-Za-z0-9_-]{1,32}\Z')
LOG = logging.getLogger('tvi')

class UnsafeState(Exception):
    """A prerequisite, CLI operation, or verification failed."""


def load_inputs(inventory, payload):
    with open(inventory, encoding='utf-8') as f:
        devices = yaml.safe_load(f)['devices']
    with open(payload, encoding='utf-8') as f:
        sites = yaml.safe_load(f)['sites']
    if not isinstance(devices, list) or not devices or not isinstance(sites, dict):
        raise ValueError('Expected nonempty devices list and sites mapping')
    seen, addresses = set(), set()
    for dev in devices:
        host = dev['hostname']
        if not isinstance(host, str) or not NAME.fullmatch(host) or host in seen:
            raise ValueError('Invalid/duplicate hostname')
        seen.add(host)
        if dev['device_type'] not in ('cisco_ios', 'arista_eos'):
            raise ValueError('Unsupported driver')
        if type(dev['port']) is not int or not 1 <= dev['port'] <= 65535:
            raise ValueError('Invalid SSH port')
        if type(dev.get('enabled')) is not bool:
            raise ValueError('enabled must be boolean')
        if dev.get('ip') is not None:
            ip = ipaddress.ip_address(dev['ip'])
            if ip in addresses:
                raise ValueError('Duplicate management IP')
            addresses.add(ip)
        elif dev['enabled']:
            raise ValueError('Enabled device missing IP')
        if dev.get('role') == 'campus_switch' and (dev.get('site') not in sites or dev['device_type'] != 'cisco_ios'):
            raise ValueError('Invalid campus device mapping')
    for site, vlans in sites.items():
        ids = set()
        for row in vlans:
            v, n = row['id'], row['name']
            if type(v) is not int or not 2 <= v <= 4094 or 1002 <= v <= 1005 or v in (998,999) or v in ids:
                raise ValueError('Invalid/duplicate/reserved VLAN')
            if not isinstance(n, str) or not NAME.fullmatch(n):
                raise ValueError('Invalid VLAN name')
            ids.add(v)
    return devices, sites


def check_output(out):
    if not isinstance(out, str) or not out.strip() or re.search(ERROR, out):
        raise UnsafeState('Empty/invalid CLI output')
    return out


def parse_vlans(out):
    check_output(out)
    if not re.search(r'^\s*VLAN\s+Name\s+Status\b', out, re.M|re.I):
        raise UnsafeState('Unrecognized VLAN table')
    rows = {}
    for m in re.finditer(r'^\s*(\d+)\s+(\S+)\s+(active|act/unsup|suspended|shutdown|inactive)\b', out, re.M|re.I):
        rows[int(m[1])] = (m[2], m[3].lower())
    if not rows:
        raise UnsafeState('Empty VLAN table')
    return rows


def baseline_delta(cfg, username, allow_aaa=False, vlan_only=False):
    if vlan_only:
        return []
    lines = {s.strip() for s in cfg.splitlines()}
    cmds = []
    if f'ntp server {SERVER}' not in lines:
        cmds.append(f'ntp server {SERVER}')
    if not ({f'logging host {SERVER}', f'logging {SERVER}'} & lines):
        cmds.append(f'logging host {SERVER}')
    if BANNER not in cfg or not re.search(r'^banner motd\b', cfg, re.M):
        if re.search(r'^banner motd\b', cfg, re.M):
            raise UnsafeState('Existing MOTD differs; review manually')
        cmds.append(f'banner motd #{BANNER}#')
    aaa_ok = {'aaa new-model', 'aaa authentication login default local'} <= lines
    if not aaa_ok:
        if not allow_aaa:
            raise UnsafeState('AAA change requires --allow-aaa or explicit --vlan-only')
        methods = [s for s in lines if s.startswith('aaa authentication login default ')]
        if methods and methods != ['aaa authentication login default local']:
            raise UnsafeState('Existing AAA method differs; manual migration needed')
        if not re.search(r'^username\s+' + re.escape(username) + r'\s+[^\n]*(?:secret|password)\s+', cfg, re.M):
            raise UnsafeState('Current local recovery username not found')
        if 'aaa new-model' not in lines:
            cmds.append('aaa new-model')
        if 'aaa authentication login default local' not in lines:
            cmds.append('aaa authentication login default local')
    return cmds


def vlan_delta(actual, desired, allow_rename=False):
    cmds, drift = [], []
    for row in desired:
        v, n = row['id'], row['name']
        current = actual.get(v)
        if current == (n, 'active'):
            continue
        drift.append({'vlan':v, 'expected':n, 'actual':current})
        if current and current[1] != 'active':
            raise UnsafeState(f'VLAN {v} is not active; review manually')
        if current and not allow_rename:
            raise UnsafeState(f'VLAN {v} name differs; review and use --allow-rename')
        cmds.extend([f'vlan {v}', f'name {n}', 'exit'])
    return cmds, drift


def drift_report(actual, desired):
    return [{'vlan':r['id'], 'expected':r['name'], 'actual':actual.get(r['id'])}
            for r in desired if actual.get(r['id']) != (r['name'], 'active')]


def parse_ospf(out):
    check_output(out)
    if not re.search(r'Neighbor\s+ID', out, re.I):
        raise UnsafeState('Unrecognized OSPF table')
    found = set()
    for line in out.splitlines():
        m = re.match(r'^\s*(\d+\.\d+\.\d+\.\d+)\s+.*?\bFULL(?:/\s*[^\s]+)?(?:\s|$)', line, re.I)
        if m:
            found.add(m[1])
    return found


def parse_bgp(out):
    """Cisco IOS IPv4/IPv6 summary; wrapped IPv6 address supported."""
    check_output(out)
    if not re.search(r'Neighbor.*(?:State/PfxRcd|State/Pfx)', out, re.I):
        raise UnsafeState('Unrecognized BGP summary')
    peers = set()
    pending = None
    for line in out.splitlines():
        fields = line.split()
        if not fields:
            continue
        try:
            addr = str(ipaddress.ip_address(fields[0]))
        except ValueError:
            if pending and len(fields) >= 8:
                if fields[-1].isdigit():
                    peers.add(pending)
            pending = None
            continue
        if len(fields) == 1:
            pending = addr
        elif len(fields) >= 10 and fields[-1].isdigit():
            peers.add(addr)
    return peers


def read_csv(name):
    with (BASE.parent/'Reference'/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def peer_expectations(host):
    rows = read_csv('bgp-neighbors.csv')
    result = {}
    for af in ('4','6'):
        result[af] = {str(ipaddress.ip_address(r['Neighbor address'])) for r in rows if r['Local']==host and r['AF']==af}
    nodes = {r['Device']:r['Router ID'] for r in read_csv('expected-neighbors.csv')}
    neighbors = set()
    for row in read_csv('underlay-links.csv'):
        if row['Node A']==host:
            neighbors.add(nodes[row['Node B']])
        elif row['Node B']==host:
            neighbors.add(nodes[row['Node A']])
    return result, neighbors if host in nodes else None


def private_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(data)


def capture(conn, folder, host, stage):
    config = check_output(conn.send_command('show running-config', read_timeout=45))
    if not re.search(r'^hostname\s+'+re.escape(host)+r'\s*$', config, re.M):
        raise UnsafeState('Device identity mismatch or unreadable config')
    private_write(folder/f'{host}_{stage}_backup.cfg', config)
    state = check_output(conn.send_command('show ip interface brief', read_timeout=30))
    if not re.search(r'Interface.*(?:IP-Address|IP Address)', state, re.I):
        raise UnsafeState('Unrecognized interface brief')
    private_write(folder/f'{host}_{stage}_interfaces.txt', state)
    return config


def connect(dev, creds):
    # Lazy import: offline plan and unit tests do not need Netmiko.
    from netmiko import ConnectHandler
    return ConnectHandler(device_type=dev['device_type'], host=dev['ip'], port=dev['port'],
                          username=creds[0], password=creds[1], secret=creds[2],
                          ssh_strict=True, system_host_keys=True, conn_timeout=12,
                          auth_timeout=15, banner_timeout=20)


def ensure_privileged(conn):
    if not conn.check_enable_mode():
        conn.enable()
    if not conn.check_enable_mode():
        raise UnsafeState('Privilege check failed')


def validate_operational(conn, dev, folder):
    host = dev['hostname']
    results = []
    bgp, count = peer_expectations(host)
    def run(label, cmd, parser, expected, comparator):
        try:
            raw = conn.send_command(cmd, read_timeout=35)
            private_write(folder/f'{host}_{label}.txt', raw)
            actual = parser(raw)
            results.append({'check':label,'status':'PASS' if comparator(actual, expected) else 'FAIL',
                            'expected':sorted(expected) if isinstance(expected,set) else expected,
                            'actual':sorted(actual) if isinstance(actual,set) else actual})
        except Exception as exc:
            results.append({'check':label,'status':'ERROR','error':type(exc).__name__})
    if count is not None:
        if dev['device_type']=='cisco_ios':
            for af, cmd in [('4','show ip ospf neighbor'),('6','show ipv6 ospf neighbor')]:
                run('ospf'+af,cmd,parse_ospf,count,lambda a,e: a==e)
        else:
            results.append({'check':'EOS OSPF/EVPN/VXLAN','status':'PENDING','note':'Version-specific parsing; manual verification required'})
    if dev['device_type']=='cisco_ios':
        for af,cmd in [('4','show ip bgp summary'),('6','show bgp ipv6 unicast summary')]:
            if bgp[af]:
                run('bgp'+af,cmd,parse_bgp,bgp[af],lambda a,e:a==e)
    return results


def process_device(dev, desired, args, creds, folder, connector=connect):
    host, conn, changed = dev['hostname'], None, False
    result = {'hostname':host,'status':'ERROR','changed':False,'saved':False}
    try:
        conn = connector(dev, creds)
        ensure_privileged(conn)
        before = capture(conn, folder, host, 'before')
        LOG.info('%s SSH and before snapshot OK', host)
        campus = dev.get('role') == 'campus_switch'
        if args.mode=='apply' and not campus:
            raise UnsafeState('Provisioning limited to campus switches')
        if args.mode in ('apply','validate') and campus:
            actual = parse_vlans(conn.send_command('show vlan brief'))
            result['vlan_drift'] = drift_report(actual,desired)
        if args.mode=='apply':
            vlan_cmds,_ = vlan_delta(actual,desired,args.allow_rename)
            base_cmds = baseline_delta(before,creds[0],args.allow_aaa,args.vlan_only)
            commands = vlan_cmds + base_cmds
            result['planned_commands'] = commands
            if commands:
                changed = True  # a failed CLI may already have partially applied
                out = conn.send_config_set(commands,error_pattern=ERROR,read_timeout=60)
                check_output(out)
            after = capture(conn,folder,host,'after')
            after_vlan = parse_vlans(conn.send_command('show vlan brief'))
            if drift_report(after_vlan,desired) or baseline_delta(after,creds[0],args.allow_aaa,args.vlan_only):
                raise UnsafeState('Post-change desired state mismatch')
            if any(s.startswith('aaa ') for s in base_cmds):
                # Independent SSH session before any persistent write.
                second = connector(dev,creds)
                try:
                    ensure_privileged(second)
                    cfg = check_output(second.send_command('show running-config'))
                    if not re.search(r'^hostname\s+'+re.escape(host)+r'\s*$',cfg,re.M):
                        raise UnsafeState('Second session identity mismatch')
                finally:
                    second.disconnect()
            if changed and args.save:
                check_output(conn.save_config())
                startup = check_output(conn.send_command('show startup-config',read_timeout=45))
                if baseline_delta(startup,creds[0],args.allow_aaa,args.vlan_only):
                    raise UnsafeState('Startup baseline verification failed')
                result['saved'] = True
            result['status'] = 'PASS'
            result['vlan_drift'] = []
            result['scope'] = 'VLAN only' if args.vlan_only else 'VLAN and baseline configuration (service health not tested)'
        elif args.mode=='validate':
            if campus:
                try:
                    base = baseline_delta(before,creds[0],False,False)
                    result['baseline_check'] = {'status':'FAIL' if base else 'PASS','missing':base}
                except UnsafeState as exc:
                    result['baseline_check']={'status':'FAIL','reason':str(exc)}
            result['checks'] = validate_operational(conn,dev,folder)
            capture(conn,folder,host,'after')
            statuses = [r['status'] for r in result['checks']]
            if campus:
                statuses += [result['baseline_check']['status'], 'FAIL' if result['vlan_drift'] else 'PASS']
            result['status'] = next((s for s in ('ERROR','FAIL','PENDING') if s in statuses), 'PASS' if statuses else 'PENDING')
        else:
            capture(conn,folder,host,'after')
            result['status'] = 'PASS'
        LOG.info('%s %s %s changed=%s saved=%s',host,args.mode,result['status'],changed,result['saved'])
    except Exception as exc:
        result['error'] = type(exc).__name__
        if isinstance(exc, UnsafeState):
            result['reason'] = str(exc)
        result['status'] = 'ERROR'
        LOG.error('%s %s failed (%s); partial_change_possible=%s',host,args.mode,type(exc).__name__,changed)
        if conn and changed:
            try:
                capture(conn,folder,host,'failure')
            except Exception:
                LOG.warning('%s failure snapshot unavailable',host)
    finally:
        result['changed'] = changed
        if conn:
            try:
                conn.disconnect()
            except Exception:
                LOG.warning('%s disconnect failed',host)
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['plan','backup','validate','apply'],nargs='?',default='plan')
    p.add_argument('--inventory',type=Path,default=BASE/'inventory.yaml')
    p.add_argument('--payload',type=Path,default=BASE/'vlan-payload.yaml')
    p.add_argument('--target',action='append',default=[])
    p.add_argument('--yes',action='store_true',help='Approve explicit apply targets')
    p.add_argument('--save',action='store_true',help='Persist whole running config after successful verification')
    p.add_argument('--allow-aaa',action='store_true',help='One campus target only; console recovery and second login required')
    p.add_argument('--allow-rename',action='store_true')
    p.add_argument('--vlan-only',action='store_true')
    a=p.parse_args(argv)
    try:
        devices,sites=load_inputs(a.inventory,a.payload)
        if set(a.target)-{d['hostname'] for d in devices}:
            raise ValueError('Unknown target')
        selected=[d for d in devices if not a.target or d['hostname'] in a.target]
        if a.mode=='plan':
            print(json.dumps([{'hostname':d['hostname'],'enabled':d['enabled'],'ip':d.get('ip'),'role':d.get('role'),'desired_vlans':sites.get(d.get('site'),[]) if d.get('role')=='campus_switch' else []} for d in selected],indent=2))
            return 0
        if a.mode=='apply' and (not a.target or not a.yes):
            raise ValueError('Apply requires explicit --target and --yes')
        if a.mode!='apply' and (a.save or a.allow_aaa or a.allow_rename or a.vlan_only):
            raise ValueError('Write flags require apply mode')
        if a.allow_aaa and (len(selected)!=1 or a.vlan_only):
            raise ValueError('AAA requires exactly one target and full baseline mode')
        if a.target and any(not d['enabled'] for d in selected):
            raise ValueError('Explicit target disabled; verify management and enable record first')
        selected=[d for d in selected if d['enabled']]
        if not selected:
            raise ValueError('No enabled devices')
        if a.mode=='apply' and any(d.get('role')!='campus_switch' for d in selected):
            raise ValueError('Apply supports campus switches only')
    except (ValueError,KeyError,TypeError,OSError,yaml.YAMLError) as exc:
        print(f'Input rejected: {exc}',file=sys.stderr)
        return 2
    if a.allow_aaa and input('Confirm tested local recovery account, console and reviewed AAA/VTY settings (type AAA): ')!='AAA':
        return 2
    creds=(os.getenv('TVI_SSH_USER') or input('SSH user: '),os.getenv('TVI_SSH_PASSWORD') or getpass('SSH password: '),os.getenv('TVI_ENABLE_SECRET') or getpass('Enable secret (blank if unnecessary): '))
    os.umask(0o077)
    run_id=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_'+uuid4().hex[:8]
    folder=BASE/'backups'/run_id
    (BASE/'logs').mkdir(exist_ok=True,mode=0o700)
    logging.basicConfig(filename=BASE/'logs'/'automation.log',level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    results=[process_device(d,sites.get(d.get('site'),[]),a,creds,folder) for d in selected]
    private_write(folder/'results.json',json.dumps(results,indent=2))
    for r in results:
        print(f"{r['hostname']}: {r['status']} changed={r['changed']} saved={r['saved']}")
    print(f'Private results: {folder}')
    return 0 if all(r['status']=='PASS' for r in results) else 1

if __name__=='__main__':
    sys.exit(main())
