from pathlib import Path
import csv, collections, ipaddress
root=Path(__file__).resolve().parents[1]
def read(p):
 with (root/p).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
nodes=read('Build/02-node-inventory.csv'); links=read('Build/01-wiring.csv'); tests=read('Acceptance/master-test-matrix.csv'); idx=read('Build/04-config-index.csv'); orig=read('Baseline/Phase1/Design/lab-links.csv'); wan=read('Baseline/Phase4/Design/wan-links.csv'); tunnels=read('Baseline/Phase4/Design/tunnels.csv')
assert len(nodes)==20 and len(links)==31 and len(tunnels)==4 and len(tests)==183
names={r['Hostname'] for r in nodes}; assert len(names)==20
ports=set()
for r in links:
 for s in 'AB':
  k=(r['Device '+s],r['Alias '+s]); assert k[0] in names and k not in ports; ports.add(k)
source={r['ID']:r for r in orig if r['Type']!='IPsec/BGP overlay'}
for r in links:
 a=source[r['Link']]
 for s in 'AB':
  assert r['Device '+s]==a['Node '+s] and r['Alias '+s]==a['Port '+s+' alias']
  for af in ('IPv4','IPv6'): assert r[af+' '+s]==a[af+' '+s]
assert len({r['Test ID'] for r in tests})==183 and all(r['Status']=='PENDING' and not r['Actual result'] and not r['Evidence path'] for r in tests)
assert all((root/r['Reference file']).is_file() for r in idx)
for r in tunnels:
 for s in 'AB':
  f=root/'CLI-Reference/04b-ipsec-SUBSTITUTE-PSK'/f"{r[s]}.cfg"
  text=f.read_text(); assert f"<{r['ID']}_PSK>" in text and r['Inner v6 '+s] in text and r['Outer '+('B' if s=='A' else 'A')] in text
assert (root/'Baseline/Phase5/Automation/auto_provision.py').is_file()
print('PASS: 20 planned nodes including HQ-AUTO, 31 physical links, four tunnel maps, unique port aliases; wiring agrees with Phase1.')
print('PASS: 183 unique pending tests; no fabricated runtime evidence; all indexed config files exist.')
print('PASS: tunnel reference placeholders and IPv6 endpoint mapping; Phase5 v1.1 script present.')
print('NOT TESTED: EVE-NG, actual CLI, SSH, IPsec, routing, QoS, lab export/reopen.')

from collections import Counter
assert Counter(n['Image family'] for n in nodes)=={'IOSv-L2':9,'IOSv':5,'Linux':2,'Linux endpoint':4}
for x in links:
 for side in 'AB':
  if x['Device '+side]=='ISP2': assert x['Candidate CLI '+side]=='GigabitEthernet0/'+str(int(x['Alias '+side][1:])-1)
assert not any(x.is_file() for d in ('EVPN','IRB','Preflight') for x in (root/'Baseline/Phase3/Configurations/Phase3'/d).rglob('*'))
print('PASS: 14 Cisco + 6 Linux nodes, no extra image family; ISP2 interface candidates corrected; old fabric CLI removed.')

assert len(source)==31 and {r['Link'] for r in links}==set(source)
assert {r['Hostname'] for r in read('Baseline/Phase1/Design/lab-inventory.csv')}==names
assert not (root/'Baseline/Phase3/Configurations/Phase3/Linux-FRR').exists()
for n in (1,2):
 t=(root/f'Baseline/Phase2/Configurations/Phase2/Campus/HQ-GW{n}.cfg').read_text(); assert 'vlan 80\n name HQ_SERVICES' in t and f'ip address 10.10.47.{n+1} 255.255.255.0' in t and 'standby 80 ip 10.10.47.1' in t and '10,40,50,60,70,80,99,998' in t
 t=(root/f'Baseline/Phase3/Configurations/Phase3/Underlay/HQ-GW{n}.cfg').read_text(); assert 'interface Vlan80\n ip ospf 10 area 0\n ipv6 ospf 10 area 0' in t
assert 'switchport access vlan 80' in (root/'Baseline/Phase2/Configurations/Phase2/Campus/HQ-ASW1.cfg').read_text()
assert len(read('Baseline/Phase2/Services/dhcp-scopes.csv'))==13
assert len(read('Acceptance/deferred-datacenter-tests.csv'))==12
print('PASS: VLAN80 HSRP/OSPF, 13 DHCP scopes, 12 DC tests explicitly deferred.')
