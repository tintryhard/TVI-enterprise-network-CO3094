from pathlib import Path
import csv, ipaddress as ip, collections, hashlib
ROOT = Path(__file__).resolve().parents[1]
def load(name):
    with (ROOT/name).open(newline='') as f:
        return list(csv.DictReader(f))
links = [r for r in load('Reference/Phase1/lab-links.csv') if r['Type'] == 'L3 OSPF']
inv = {r['Hostname']:r for r in load('Reference/Phase1/lab-inventory.csv')}
vlans = load('Reference/Phase1/lab-vlans.csv')
plan = {r['Link']:r for r in load('Design/underlay-links.csv')}
ports = {(r['Device'],r['Alias']):r['Interface'] for r in load('Design/port-map.csv')}
g = collections.defaultdict(set)
for r in links:
    a,b = r['Node A'],r['Node B']; g[a].add(b);g[b].add(a)
    assert inv[a]['Site'] == inv[b]['Site']
    x=plan[r['ID']];assert x['Node A']==a and x['Node B']==b
    for k in ['A','B']:
        d=r['Node '+k];assert x['Interface '+k]==ports[d,r['Port '+k+' alias']]
        for af in ['IPv4','IPv6']:
            assert x[af+' '+k]==r[af+' '+k]
            assert ip.ip_interface(r[af+' '+k]).network==ip.ip_network(r[af+' subnet'])
        cfg=(ROOT/'Configurations/Phase3/Underlay'/f'{d}.cfg').read_text()
        assert 'interface '+x['Interface '+k] in cfg
        assert str(ip.ip_interface(r['IPv4 '+k]).ip) in cfg and r['IPv6 '+k] in cfg
for af in ['IPv4','IPv6']:
    ns=[ip.ip_network(r[af+' subnet']) for r in links]
    assert all(not a.overlaps(b) for i,a in enumerate(ns) for b in ns[i+1:])
    assert all(not a.overlaps(ip.ip_network(v[af+' subnet'])) for a in ns for v in vlans)
    assert len({inv[d]['Loopback '+af] for d in g})==13
assert len(g)==13 and len(links)==len(plan)==12
for d in g:
    seen={d}; q=[d]
    while q:
        a=q.pop()
        for b in g[a]-seen:seen.add(b);q.append(b)
    assert seen=={e for e in g if inv[e]['Site']==inv[d]['Site']}
    cfg=(ROOT/'Configurations/Phase3/Underlay'/f'{d}.cfg').read_text()
    assert 'router ospf 10' in cfg and 'ipv6 router ospf 10' in cfg
    assert 'interface Vlan80' not in cfg and 'router bgp' not in cfg
    assert 'redistribute' not in cfg
assert len(load('Design/evpn-peers.csv'))==4
for d in ['HQ-LF1','HQ-LF2']:
    cfg=(ROOT/'Configurations/Phase3/EVPN'/f'{d}.cfg').read_text()
    assert 'vxlan vlan 80 vni 10080' in cfg and 'route-target both 65010:10080' in cfg
    assert 'redistribute learned' in cfg and 'vxlan flood vtep' not in cfg
    irb=(ROOT/'Configurations/Phase3/IRB'/f'{d}.cfg').read_text()
    assert 'ip virtual-router address 10.10.47.1' in irb and 'passive-interface Vlan80' in irb
assert len(load('Testing/loopback-matrix.csv'))==54
assert all(r['Status']=='PENDING' and not r['Actual'] for r in load('Testing/test-matrix.csv'))
assert len(list((ROOT/'Configurations').rglob('*.cfg')))==35
print('PASS: 12 links, 13 L3 nodes, 4 EVPN peer pairs, 35 reference configs, 54 directed loopback pairs. Static checks only; no runtime validation.')
