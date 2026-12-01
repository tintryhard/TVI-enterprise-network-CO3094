from pathlib import Path
import csv, ipaddress as ip
from itertools import combinations
from collections import defaultdict
R=Path(__file__).resolve().parents[1]
def read(name):
    with (R/name).open() as f:return list(csv.DictReader(f))
wan=read('Design/wan-links.csv'); tun=read('Design/tunnels.csv'); bgp=read('Design/bgp-neighbors.csv'); p=read('Design/prefix-sets.csv'); src={x['ID']:x for x in read('Reference/lab-links.csv')}; inventory={x['Hostname']:x['ASN'] for x in read('Reference/lab-inventory.csv')}; sets=defaultdict(set)
for x in p:
    if x['Exact prefix']:sets[x['Set']].add(x['Exact prefix'])
sets['NONE']=set()
assert len(wan)==8 and len(tun)==4
for x in wan:
    old=src[x['ID']]; assert x['IPv4 A']==old['IPv4 A'] and x['IPv4 B']==old['IPv4 B']
    assert x['A']==old['Node A'] and x['B']==old['Node B']
    assert ip.ip_interface(x['IPv4 A']).network==ip.ip_interface(x['IPv4 B']).network==ip.ip_network(x['Subnet'])
for a,b in combinations(wan,2):assert not ip.ip_network(a['Subnet']).overlaps(ip.ip_network(b['Subnet']))
print('PASS: eight WAN links match Phase1, non-overlapping')
for x in tun:
    old=src[x['ID']]
    for af in (4,6):
        for e in ('A','B'):assert x[f'Inner v{af} {e}']==old[f'IPv{af} {e}']
        assert ip.ip_interface(x[f'Inner v{af} A']).network==ip.ip_interface(x[f'Inner v{af} B']).network
    for e in ('A','B'):
        matches=[w for w in wan if w['A']==x[e] and w['B']==x['ISP']]
        assert len(matches)==1 and str(ip.ip_interface(matches[0]['IPv4 A']).ip)==x[f'Outer {e}'] and str(ip.ip_interface(matches[0]['IPv4 B']).ip)==x[f'Next-hop {e}']
for a,b in combinations(tun,2):
    for af in (4,6):assert not ip.ip_interface(a[f'Inner v{af} A']).network.overlaps(ip.ip_interface(b[f'Inner v{af} A']).network)
print('PASS: four tunnels retain addresses and matching provider pin routes')
assert len(bgp)==30
for x in bgp:
    assert x['Local ASN']==inventory[x['Local']] and x['Peer ASN']==inventory[x['Peer']]
    y=[z for z in bgp if z['Local']==x['Peer'] and z['Peer']==x['Local'] and z['Neighbor address']==x['Local address'] and z['Local address']==x['Neighbor address'] and z['AF']==x['AF']]
    assert len(y)==1 and x['Inbound prefix set']==y[0]['Outbound prefix set'] and x['Outbound prefix set']==y[0]['Inbound prefix set']
    for k in ('Inbound prefix set','Outbound prefix set'):assert x[k] in sets
    if x['Role']!='Encrypted overlay':
        for k in ('Inbound prefix set','Outbound prefix set'):assert all(ip.ip_network(v).version==4 and not ip.ip_network(v).overlaps(ip.ip_network('10.0.0.0/8')) for v in sets[x[k]])
    else:
        for k in ('Inbound prefix set','Outbound prefix set'):assert sets[x[k]]<=sets['ALL'+x['AF']]
print('PASS: 15 bidirectional BGP sessions; reciprocal policy and ASN checks; no private prefixes in provider lists')
for af in (4,6):
    for s in ('HQ','HN','DN'):
        assert sets[s+str(af)].isdisjoint(sets['OSPF-IN-'+s+str(af)])
        assert len(sets[s+str(af)]) in (5,7)
    assert len(sets['ALL'+str(af)])==17
print('PASS: 17 exact site VLAN prefixes per AF; redistribution excludes own prefixes')
for s in ('HN','DN'):
    assert len([t for t in tun if t['B']==s+'-EDGE1'])==2
    assert {t['ISP'] for t in tun if t['B']==s+'-EDGE1'}=={'ISP1','ISP2'}
print('PASS: both branch VPN paths represented (logical graph only)')
tests=read('Testing/test-matrix.csv');assert all(t['Status']=='PENDING' and not t['Actual result'] for t in tests)
print(f'PASS: {len(tests)} planned tests, none marked runtime pass')
print('STATIC DATA ONLY — no CLI parsing, crypto, NAT, ACL or EVE-NG runtime verification.')
