from pathlib import Path
import csv, ipaddress
p=Path(__file__).resolve().parents[1]
def read(f):
 with (p/f).open() as h:return list(csv.DictReader(h))
l=read('Design/underlay-links.csv'); n=read('Design/expected-neighbors.csv'); pairs=read('Testing/loopback-matrix.csv')
assert len(l)==6 and len(n)==9 and len(pairs)==18
for row in l:
 for af in ('IPv4','IPv6'):
  assert ipaddress.ip_interface(row[af+' A']).network==ipaddress.ip_interface(row[af+' B']).network
 for s in 'AB':
  text=(p/'Configurations/Phase3/Underlay'/f"{row['Node '+s]}.cfg").read_text(); assert row['Interface '+s] in text and str(ipaddress.ip_interface(row['IPv4 '+s]).ip) in text and row['IPv6 '+s] in text
for row in n:
 name=row['Device'];assert int(row['OSPFv2/v3 expected FULL neighbors'])==sum(name in (a['Node A'],a['Node B']) for a in l)
for i in (1,2):
 text=(p/f'Configurations/Phase3/Underlay/HQ-GW{i}.cfg').read_text();assert 'interface Vlan80\n ip ospf 10 area 0\n ipv6 ospf 10 area 0' in text and 'passive-interface default' in text and 'GigabitEthernet1/0' not in text
assert len({(r['Source'],r['Destination']) for r in pairs})==18
print('PASS: 6 OSPF links, 9 routers/gateways, 18 directed loopback pairs per AF; service VLAN80 passive on both HQ GWs. Runtime not tested.')
