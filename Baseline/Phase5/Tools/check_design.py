# Offline reference consistency check; no device connection.
from pathlib import Path
import csv, json, ipaddress
P = Path(__file__).resolve().parents[1]
def rows(name):
    with (P / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))
inv = json.loads((P/'Automation/inventory.yaml').read_text())['devices']
orig = {r['Hostname']: r for r in rows('Reference/lab-inventory.csv')}
assert len(inv) == 14 and len({r['hostname'] for r in inv}) == 14
assert all(d['hostname'] in orig and d['port']==22 and not d['enabled'] for d in inv)
ips = [str(ipaddress.ip_address(d['ip'])) for d in inv if d['ip']]
assert len(ips) == len(set(ips)) == 12
mgmt = {r['Site']: r for r in rows('Reference/campus-address-matrix.csv') if r['VLAN']=='99'}
for d in inv:
    if d.get('role') == 'campus_switch':
        key = {'GW1':'GW1','GW2':'GW2','ASW1':'ASW management'}[d['hostname'].split('-')[1]]
        assert d['ip'] == mgmt[d['site']][key]
    elif d['ip']:
        assert d['ip'] == str(ipaddress.ip_interface(orig[d['hostname']]['Loopback IPv4']).ip)
print('PASS: 12 candidate enterprise Cisco management targets + 2 disabled provider records; unique addresses, baseline match')
expected = {(r['Site'], int(r['VLAN'])) for r in rows('Reference/campus-address-matrix.csv')}
payload = json.loads((P/'Automation/vlan-payload.yaml').read_text())['sites']
assert {(s,v['id']) for s, vs in payload.items() for v in vs} == expected
assert all(len({v['id'] for v in vs})==len(vs) for vs in payload.values())
print('PASS: 17 site-specific VLAN entries, including HQ VLAN80')
t = rows('Reference/tunnels.csv'); q=rows('Design/qos-tunnel-map.csv')
assert len(t)==4 and len(q)==8
expected_ends = {(r['ID'],r[e],r['Tunnel '+e],r['Source interface '+e],r['ISP']) for r in t for e in 'AB'}
assert {(r['Tunnel'],r['Device'],r['Tunnel interface'],r['Physical egress candidate'],r['Provider']) for r in q} == expected_ends
wan = {(r['A'],r['Port A candidate'],r['B']) for r in rows('Reference/wan-links.csv') if r['A'].endswith('EDGE1')}
assert {(r['Device'],r['Physical egress candidate'],r['Provider']) for r in q}==wan
assert len(wan)==6
for r in q:
    assert (int(r['EF priority kbps'])+int(r['AF31 bandwidth kbps']))*1000 < int(r['Shape bps per physical link'])
print('PASS: 4 tunnels / 8 endpoints / 6 WAN egress interfaces; nominal queue budgets below parent rate')
voice = rows('Design/voice-endpoints.csv'); assert len(voice)==3
for r in voice:
    ref = next(x for x in rows('Reference/campus-address-matrix.csv') if x['Site']==r['Site'] and x['VLAN']=='60')
    assert r['Gateway']==ref['IPv4 VIP'] and ipaddress.ip_address(r['Gateway']) in ipaddress.ip_network(r['Subnet IPv4'])
print('PASS: 3 voice VLANs match Phase2 gateway allocation')
checks=rows('Testing/test-matrix.csv'); assert len({r['ID'] for r in checks})==len(checks) and all(r['Status']=='PENDING' and not r['Actual result'] for r in checks)
print(f'PASS: {len(checks)} unique planned tests, all runtime pending')
print('NOTE: static checks do not validate Cisco CLI, SSH, NTP, QoS performance, or actual connectivity.')
