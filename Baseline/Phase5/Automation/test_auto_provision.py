"""Offline tests with fake connections. No EVE-NG/network I/O."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import auto_provision as a

HOST='HQ-GW1'
DEV={'hostname':HOST,'ip':'10.10.46.2','device_type':'cisco_ios','port':22,'role':'campus_switch','site':'HQ','enabled':True}
DESIRED=[{'id':10,'name':'EXEC_FINANCE'},{'id':99,'name':'MANAGEMENT'}]
CREDS=('admin','fixture-secret','')
BASELINE=f'hostname {HOST}\nusername admin privilege 15 secret 9 TEST\naaa new-model\naaa authentication login default local\nntp server {a.SERVER}\nlogging host {a.SERVER}\nbanner motd ^C\n{a.BANNER}\n^C\n'

class Fake:
    def __init__(self,cfg=BASELINE,vlans=None,fail=False,ignore=False):
        self.cfg=cfg; self.vlans={1:'default',99:'MANAGEMENT'} if vlans is None else vlans.copy()
        self.fail=fail; self.ignore=ignore; self.commands=[]; self.saved=0; self.closed=False
    def check_enable_mode(self): return True
    def send_command(self,cmd,**kw):
        if cmd in ('show running-config','show startup-config'): return self.cfg
        if cmd=='show ip interface brief': return 'Interface IP-Address OK? Method Status Protocol\nVlan99 10.10.46.2 YES manual up up'
        if cmd=='show vlan brief': return 'VLAN Name Status Ports\n---- ---- ------ -----\n'+'\n'.join(f'{v} {n} active' for v,n in self.vlans.items())
        if cmd in ('show ip ospf neighbor','show ipv6 ospf neighbor'): return 'Neighbor ID Pri State Dead Time Address Interface\n10.10.250.3 0 FULL/ - 00:00:30 10.10.240.1 Gi0/3\n10.10.250.6 0 FULL/ - 00:00:30 10.10.240.5 Gi1/0'
        raise RuntimeError('Unsupported fixture')
    def send_config_set(self,cmds,**kw):
        self.commands.extend(cmds)
        if self.fail: return '% Invalid input detected'
        if not self.ignore:
            v=None
            for c in cmds:
                if c.startswith('vlan '): v=int(c.split()[1])
                elif c.startswith('name '): self.vlans[v]=c.split()[1]
                elif c!='exit': self.cfg+=c+'\n'
        return 'configuration accepted'
    def save_config(self): self.saved+=1; return '[OK]'
    def disconnect(self): self.closed=True

class Tests(unittest.TestCase):
    def run_device(self,fake,**kw):
        opts=dict(mode='apply',allow_rename=False,allow_aaa=False,vlan_only=False,save=True)
        opts.update(kw)
        with tempfile.TemporaryDirectory() as p:
            path=Path(p)
            with self.assertLogs('tvi',level='INFO') as logs:
                r=a.process_device(DEV,DESIRED,argparse.Namespace(**opts),CREDS,path,lambda *_:fake)
            files=[x.name for x in path.iterdir()]
            self.assertNotIn(CREDS[1],' '.join(logs.output))
        return r,files
    def test_load_inventory(self):
        d,s=a.load_inputs(a.BASE/'inventory.yaml',a.BASE/'vlan-payload.yaml')
        self.assertEqual(len(d),18); self.assertEqual(sum(map(len,s.values())),16)
    def test_duplicate_address_rejected(self):
        with tempfile.TemporaryDirectory() as p:
            i=Path(p)/'i.json'; i.write_text(json.dumps({'devices':[DEV,dict(DEV,hostname='OTHER')]}))
            with self.assertRaises(ValueError):a.load_inputs(i,a.BASE/'vlan-payload.yaml')
    def test_offline_plan_no_ssh(self):
        with patch.object(a,'connect',side_effect=AssertionError('SSH forbidden')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(a.main(['plan','--target',HOST]),0)
    def test_disabled_apply_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()):self.assertEqual(a.main(['apply','--target',HOST,'--yes']),2)
    def test_apply_and_idempotent(self):
        f=Fake(); r,files=self.run_device(f)
        self.assertEqual(r['status'],'PASS'); self.assertTrue(r['saved']); self.assertTrue(f.closed)
        self.assertIn(HOST+'_before_backup.cfg',files); self.assertIn(HOST+'_after_interfaces.txt',files)
        r,_=self.run_device(f); self.assertEqual(r['status'],'PASS'); self.assertFalse(r['changed']); self.assertEqual(f.saved,1)
    def test_wrong_host(self):
        f=Fake(cfg=BASELINE.replace(HOST,'OTHER')); r,_=self.run_device(f)
        self.assertEqual(r['status'],'ERROR'); self.assertFalse(f.commands); self.assertEqual(f.saved,0); self.assertTrue(f.closed)
    def test_cli_error(self):
        f=Fake(fail=True); r,files=self.run_device(f)
        self.assertEqual(r['status'],'ERROR'); self.assertEqual(f.saved,0); self.assertTrue(r['changed']); self.assertIn(HOST+'_failure_backup.cfg',files)
    def test_post_verify_failure(self):
        f=Fake(ignore=True); r,_=self.run_device(f)
        self.assertEqual(r['status'],'ERROR'); self.assertEqual(f.saved,0)
    def test_rename_requires_approval(self):
        f=Fake(vlans={10:'WRONG',99:'MANAGEMENT'}); r,_=self.run_device(f)
        self.assertEqual(r['status'],'ERROR'); self.assertFalse(f.commands)
        r,_=self.run_device(f,allow_rename=True); self.assertEqual(r['status'],'PASS')
    def test_backup_read_only(self):
        f=Fake(); r,_=self.run_device(f,mode='backup');self.assertEqual(r['status'],'PASS');self.assertFalse(f.commands);self.assertEqual(f.saved,0)
    def test_aaa_blocked(self):
        f=Fake(cfg=BASELINE.replace('aaa new-model\n','').replace('aaa authentication login default local\n',''))
        r,_=self.run_device(f); self.assertEqual(r['status'],'ERROR');self.assertFalse(f.commands)
        r,_=self.run_device(f,allow_aaa=True);self.assertEqual(r['status'],'PASS');self.assertEqual(f.saved,1)
    def test_auth_failure_redacted(self):
        class NetmikoAuthenticationException(Exception):pass
        def fail(*_):raise NetmikoAuthenticationException(CREDS[1])
        with tempfile.TemporaryDirectory() as p,self.assertLogs('tvi',level='ERROR') as logs:
            r=a.process_device(DEV,DESIRED,argparse.Namespace(mode='backup'),CREDS,Path(p),fail)
        self.assertEqual(r['error'],'NetmikoAuthenticationException');self.assertNotIn(CREDS[1],str(r)+str(logs.output))
    def test_timeout(self):
        class NetmikoTimeoutException(Exception):pass
        def fail(*_):raise NetmikoTimeoutException()
        with tempfile.TemporaryDirectory() as p,self.assertLogs('tvi',level='ERROR'):
            r=a.process_device(DEV,DESIRED,argparse.Namespace(mode='backup'),CREDS,Path(p),fail)
        self.assertEqual(r['status'],'ERROR')
    def test_drift_validate(self):
        f=Fake(); r,_=self.run_device(f,mode='validate');self.assertEqual(r['status'],'FAIL');self.assertEqual(len(r['vlan_drift']),1);self.assertFalse(f.commands)
    def test_ospf_state(self):
        self.assertEqual(a.parse_ospf('Neighbor ID Pri State Dead Time\n10.0.0.1 0 FULL/ - 00:00:30\n10.0.0.2 0 INIT/ - 00:00:30'),{'10.0.0.1'})
        with self.assertRaises(a.UnsafeState):a.parse_ospf('garbled')
    def test_bgp_summary(self):
        hdr='Neighbor V AS MsgRcvd MsgSent TblVer InQ OutQ Up/Down State/PfxRcd\n'
        self.assertEqual(a.parse_bgp(hdr+'192.0.2.2 4 65100 3 3 1 0 0 00:01:00 2\n192.0.2.6 4 65100 0 0 1 0 0 never Idle'),{'192.0.2.2'})
        self.assertEqual(a.parse_bgp(hdr+'2001:db8:250:1::1\n 4 65020 3 3 1 0 0 00:01:00 2'),{'2001:db8:250:1::1'})
        with self.assertRaises(a.UnsafeState):a.parse_bgp('garbled')
    def test_vlan_parser(self):
        with self.assertRaises(a.UnsafeState):a.parse_vlans('% Invalid input detected')
        with self.assertRaises(a.UnsafeState):a.parse_vlans('unrecognized output')

if __name__=='__main__':unittest.main()
