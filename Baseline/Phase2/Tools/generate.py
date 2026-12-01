from pathlib import Path
import csv, ipaddress as ip, json
ROOT=Path(__file__).resolve().parents[1]
C=ROOT/'Configurations/Phase2'
def read(name):
    with (ROOT/'Reference'/name).open(newline='') as f: return list(csv.DictReader(f))
def write(p,s): p.write_text(s.rstrip()+'\n',encoding='utf-8')
def table(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
vlans=read('lab-vlans.csv');links=read('lab-links.csv');inventory=read('lab-inventory.csv')
sites={'HQ':'HCMC','HN':'Hanoi','DN':'Da Nang'}
role_names={'Executive':'EXEC_FINANCE','Corporate':'CORPORATE','IoT':'IOT','Voice':'VOICE','Guest':'GUEST','Management':'MANAGEMENT','Engineering':'RND_ENGINEERING','Logistics':'LOGISTICS_OPS','DC servers':'DC_SERVERS'}
def rows(site): return [r for r in vlans if r['Site']==sites[site] and r['VLAN']!='80']
def ids(site): return [int(r['VLAN']) for r in rows(site)]
def name(r):return role_names[r['Role']]
def ip6(r,i):return str(ip.ip_network(r['IPv6 subnet']).network_address+i)
def gw(r,i):return r['Gateway A' if i==1 else 'Gateway B']
def mask(addr):return str(ip.ip_interface(addr).network.netmask)
def host(addr):return str(ip.ip_interface(addr).ip)
def liststr(v):return ','.join(map(str,sorted(v)))
mapfile=ROOT/'Design/port-map.csv'
if not mapfile.exists():
    ports=[]
    for dev in inventory:
        h=dev['Hostname']
        if not ('-GW' in h or '-ASW' in h or '-EDGE' in h or h=='ISP1'): continue
        for j in range(1,int(dev['Physical ports needed'])+1):
            k=j-1;ports.append({'Device':h,'Alias':f'P{j:02}','Interface':f'GigabitEthernet{k//4}/{k%4}','Purpose':'Phase 1 link','Verified':'NO'})
    for h in [s+'-ASW1' for s in sites]:
        for j,purpose in [(4,'Temporary HQ service (HQ only) / spare test port'),(5,'Optional second test PC')]:
            ports.append({'Device':h,'Alias':f'P{j:02}','Interface':f'GigabitEthernet{(j-1)//4}/{(j-1)%4}','Purpose':purpose,'Verified':'NO'})
    table(mapfile,ports)
with mapfile.open(newline='') as f: mapping=list(csv.DictReader(f))
mp={(r['Device'],r['Alias']):r['Interface'] for r in mapping}
assert len(mp)==len(mapping)
for d in {r['Device'] for r in mapping}:
    x=[r['Interface'] for r in mapping if r['Device']==d];assert len(x)==len(set(x))
def port(d,a):return mp[d,a]
def trunk(allowed):return [' switchport',' switchport trunk encapsulation dot1q',' switchport mode trunk',' switchport trunk native vlan 998',f' switchport trunk allowed vlan {liststr(allowed+[998])}',' switchport nonegotiate']
def svi(r,i):
    v=int(r['VLAN']);p=110 if i==1 else 100
    a=[f'interface Vlan{v}',f' description {name(r)} gateway',f' ip address {gw(r,i)} {mask(r["IPv4 subnet"])}',f' ipv6 address {ip6(r,i+1)}/64',' standby version 2',f' standby {v} ip {r["Gateway VIP"]}',f' standby {v} priority {p}',f' standby {v} preempt delay minimum 30']
    if v not in (99,80):a+=[' ip helper-address 10.10.47.10']
    return a+[' no shutdown',' exit']
def v6f(r,i):
    v=int(r['VLAN']);g=v+1000;p=110 if i==1 else 100
    return [f'interface Vlan{v}',f' standby {g} ipv6 FE80::1',f' standby {g} priority {p}',f' standby {g} preempt delay minimum 30',' exit']
def begin(h):return ['! Reference CLI for fresh isolated lab; verify interface map and feature support first.','enable','configure terminal',f'hostname {h}','no ip domain-lookup','vtp mode transparent','spanning-tree mode rapid-pvst']
def finish(a):return '\n'.join(a+['end','! Inspect command errors and verify before copy running-config startup-config.'])
def route_port(h,alias,link):
    side='A' if link['Node A']==h else 'B';return [f'interface {port(h,alias)}',f' description {link["ID"]} to {link["Node B" if side=="A" else "Node A"]}',' no switchport',f' ip address {host(link["IPv4 "+side])} {mask(link["IPv4 "+side])}',f' ipv6 address {link["IPv6 "+side]}',' shutdown',' exit']
for site in sites:
    rr=rows(site);vs=ids(site);allowed=vs
    for i in (1,2):
        h=f'{site}-GW{i}';a=begin(h)+['ip routing','ipv6 unicast-routing']
        for r in rr:a += [f'vlan {r["VLAN"]}',f' name {name(r)}',' exit']
        a+=['vlan 998',' name UNUSED_NATIVE',' exit','vlan 999',' name BLACKHOLE',' exit',f'spanning-tree vlan {liststr(vs+[998])} priority {24576 if i==1 else 28672}']
        # Set member trunk parameters before channel membership; all ports start shutdown.
        for j in (1,2):
            a += [f'interface {port(h,f"P{j:02}")}',f' description To {site}-GW{3-i} Po1 member {j}',' shutdown']+trunk(allowed)+[' channel-group 1 mode active',' exit']
        a+=['interface Port-channel1',f' description LACP to {site}-GW{3-i}']+trunk(allowed)+[' no shutdown',' exit']
        for j in (1,2):a += [f'interface {port(h,f"P{j:02}")}',' no shutdown',' exit']
        a += [f'interface {port(h,"P03")}',f' description Trunk to {site}-ASW1']+trunk(allowed)+[' no shutdown',' exit']
        for r in rr:a+=svi(r,i)
        for l in links:
            if l['Type']=='L3 OSPF' and h in (l['Node A'],l['Node B']):
                side='A' if l['Node A']==h else 'B';a+=route_port(h,l[f'Port {side} alias'],l)
        dev=next(d for d in inventory if d['Hostname']==h)
        a+=['interface Loopback0',f' ip address {host(dev["Loopback IPv4"])} 255.255.255.255',f' ipv6 address {dev["Loopback IPv6"]}',' exit']
        write(C/'Campus'/f'{h}.cfg',finish(a))
        write(C/'IPv6-FHRP'/f'{h}.cfg',finish(['! Apply after IPv6 HSRP feature probe; distinct IPv6 group per SVI.','enable','configure terminal']+[line for r in rr for line in v6f(r,i)]))
    h=site+'-ASW1';a=begin(h)+['no ip routing']
    for r in rr:a += [f'vlan {r["VLAN"]}',f' name {name(r)}',' exit']
    a+=['vlan 998',' name UNUSED_NATIVE',' exit','vlan 999',' name BLACKHOLE',' exit',f'spanning-tree vlan {liststr(vs+[998])} priority 32768']
    for i in (1,2):a += [f'interface {port(h,f"P{i:02}")}',f' description Independent trunk to {site}-GW{i}']+trunk(allowed)+[' no shutdown',' exit']
    a += [f'interface {port(h,"P03")}',f' description {site}-PC',' switchport',' switchport mode access',f' switchport access vlan {vs[0]}',' spanning-tree portfast',' spanning-tree bpduguard enable',' no shutdown',' exit']
    for j in (4,5):a += [f'interface {port(h,f"P{j:02}")}',' description RESERVED_TEST_PORT',' switchport',' switchport mode access',' switchport access vlan 999',' shutdown',' exit']
    m=next(r for r in rr if r['VLAN']=='99');mg=str(ip.ip_network(m['IPv4 subnet']).network_address+4)
    a+=['interface Vlan99',f' ip address {mg} {mask(m["IPv4 subnet"])}',' no shutdown',' exit',f'ip default-gateway {m["Gateway VIP"]}']
    write(C/'Campus'/f'{h}.cfg',finish(a))
# Temporary HQ service VLAN on campus, removed before DC activation.
r=next(r for r in vlans if r['VLAN']=='80')
for i in (1,2):
    h=f'HQ-GW{i}';a=['enable','configure terminal','vlan 80',' name TEMP_DC_SERVICES',' exit','spanning-tree vlan 80 priority '+str(24576 if i==1 else 28672),'interface Port-channel1',' switchport trunk allowed vlan add 80',' exit',f'interface {port(h,"P03")}',' switchport trunk allowed vlan add 80',' exit']+svi({**r,'Gateway A':'10.10.47.2','Gateway B':'10.10.47.3'},i)
    write(C/'Staging'/f'{h}-temp-service.cfg',finish(a))
    write(C/'Transition'/f'{h}-remove-temp-service.cfg',finish(['enable','configure terminal','interface Vlan80',' shutdown',' exit','no interface Vlan80','interface Port-channel1',' switchport trunk allowed vlan remove 80',' exit',f'interface {port(h,"P03")}',' switchport trunk allowed vlan remove 80',' exit','no vlan 80']))
h='HQ-ASW1';a=['enable','configure terminal','vlan 80',' name TEMP_DC_SERVICES',' exit','spanning-tree vlan 80 priority 32768']
for j in (1,2):a += [f'interface {port(h,f"P{j:02}")}',' switchport trunk allowed vlan add 80',' exit']
a += [f'interface {port(h,"P04")}',' description TEMP_HQ_SVC',' switchport mode access',' switchport access vlan 80',' spanning-tree portfast',' spanning-tree bpduguard enable',' no shutdown',' exit']
write(C/'Staging'/f'{h}-temp-service.cfg',finish(a))
a=['enable','configure terminal',f'interface {port(h,"P04")}',' shutdown',' switchport access vlan 999',' description RESERVED_TEST_PORT',' exit']
for j in (1,2):a += [f'interface {port(h,f"P{j:02}")}',' switchport trunk allowed vlan remove 80',' exit']
write(C/'Transition'/f'{h}-remove-temp-service.cfg',finish(a+['no vlan 80']))
# DHCP / DNS config (all non-management campus VLANs).
scopes=[];dns=['# Lab-only DNS and DHCP; use only on isolated HQ-SVC.','interface=LAB_NIC_REPLACE','bind-interfaces','listen-address=10.10.47.10','no-resolv','no-hosts','domain-needed','bogus-priv','local=/tvi.test/','host-record=svc.tvi.test,10.10.47.10','dhcp-authoritative','log-dhcp','dhcp-leasefile=/var/lib/misc/dnsmasq.leases']
for site in sites:
    for r in rows(site):
        v=int(r['VLAN']);n=ip.ip_network(r['IPv4 subnet']);tag=f'{site.lower()}_v{v}'
        if v==99:continue
        start=str(n.network_address+100);end=str(n.network_address+199)
        dns += [f'# {site} VLAN {v} {name(r)}',f'dhcp-range=set:{tag},{start},{end},{n.netmask},12h',f'dhcp-option=tag:{tag},option:router,{r["Gateway VIP"]}',f'dhcp-option=tag:{tag},option:dns-server,10.10.47.10',f'dhcp-option=tag:{tag},option:domain-name,tvi.test']
        scopes.append({'Site':site,'VLAN':v,'Subnet':str(n),'Start':start,'End':end,'Default gateway':r['Gateway VIP'],'DNS':'10.10.47.10','Lease':'12h'})
write(ROOT/'Services/dnsmasq-tvi.conf.example','\n'.join(dns));table(ROOT/'Services/dhcp-scopes.csv',scopes)
# explicit management and endpoint settings (static probes separate from DHCP ranges)
clients=[]
for site in sites:
    for r in rows(site):
        n=ip.ip_network(r['IPv4 subnet']);v=int(r['VLAN']);clients.append({'Site':site,'VLAN':v,'Role':r['Role'],'IPv4 VIP':r['Gateway VIP'],'GW1':gw(r,1),'GW2':gw(r,2),'ASW management':str(n.network_address+4) if v==99 else '', 'Static test PC A':str(n.network_address+20)+'/24','Static test PC B':str(n.network_address+21)+'/24','IPv6 GW1':ip6(r,2)+'/64','IPv6 GW2':ip6(r,3)+'/64','IPv6 virtual link-local':'fe80::1 (if supported)','IPv6 static PC A':ip6(r,20)+'/64'})
table(ROOT/'Design/campus-address-matrix.csv',clients)
# per-link port role matrix incl. stage addition
pm=[]
for l in links:
    for side in ('A','B'):
        d=l['Node '+side];a=l['Port '+side+' alias']
        if (d,a) in mp and ('-GW' in d or '-ASW' in d):
            pm.append({'Device':d,'Alias':a,'Interface candidate':port(d,a),'Link':l['ID'],'Peer':l['Node '+('B' if side=='A' else 'A')],'Role':l['Type'],'Phase2 state':'shutdown (Phase3)' if l['Type']=='L3 OSPF' else 'up'})
for site in sites:
    h=site+'-ASW1'
    for j in (4,5):pm.append({'Device':h,'Alias':f'P{j:02}','Interface candidate':port(h,f'P{j:02}'),'Link':'TEMP' if site=='HQ' and j==4 else 'SPARE','Peer':'HQ-SVC (temporary)' if site=='HQ' and j==4 else 'Optional PC','Role':'Access test only','Phase2 state':'shutdown until staging'})
table(ROOT/'Design/switchport-matrix.csv',pm)
# optional isolated cross-site service test via ISP1; no actual Internet or BGP. Routed interfaces only relevant selected site.
# use paired static routes via GW1; do not use this staging for failover tests.
for branch in ['HN','DN']:
    stage=C/'Staging'/f'branch-{branch}';stage.mkdir(exist_ok=True)
    cleanup=C/'Transition'/f'branch-{branch}';cleanup.mkdir(exist_ok=True)
    devices=[s+'-GW1' for s in ('HQ',branch)]+[s+'-EDGE1' for s in ('HQ',branch)]+['ISP1']
    selected=[l for l in links if {l['Node A'],l['Node B']} in [{s+'-GW1',s+'-EDGE1'} for s in ('HQ',branch)]+[{s+'-EDGE1','ISP1'} for s in ('HQ',branch)]]
    def next_hop(d,peer):
        l=next(l for l in selected if {l['Node A'],l['Node B']}=={d,peer});return host(l['IPv4 B' if l['Node A']==d else 'IPv4 A'])
    brnets=[r['IPv4 subnet'] for r in rows(branch) if r['VLAN']!='99'];hqnet='10.10.47.0/24';rroutes={d:[] for d in devices}
    for n in brnets:
        for d,peer in [('HQ-GW1','HQ-EDGE1'),('HQ-EDGE1','ISP1'),('ISP1',branch+'-EDGE1'),(branch+'-EDGE1',branch+'-GW1')]:rroutes[d].append((n,next_hop(d,peer)))
    for d,peer in [(branch+'-GW1',branch+'-EDGE1'),(branch+'-EDGE1','ISP1'),('ISP1','HQ-EDGE1'),('HQ-EDGE1','HQ-GW1')]:rroutes[d].append((hqnet,next_hop(d,peer)))
    # Both relays may send, but GW2 has no route during stage. GW1 relays; route back to its SVI is covered.
    for d in devices:
        a=['enable','configure terminal'];b=['enable','configure terminal']
        for l in selected:
            if d not in (l['Node A'],l['Node B']):continue
            side='A' if l['Node A']==d else 'B';p=port(d,l[f'Port {side} alias']);a += [f'interface {p}']
            if '-GW' not in d:a += [f' ip address {host(l["IPv4 "+side])} {mask(l["IPv4 "+side])}']
            a+=[' no shutdown',' exit'];b += [f'interface {p}',' shutdown']
            if '-GW' not in d:b+=[' no ip address']
            b+=[' exit']
        for n,hop in rroutes[d]:
            net=ip.ip_network(n);cmd=f'ip route {net.network_address} {net.netmask} {hop}';a.append(cmd);b.append('no '+cmd)
        write(stage/f'{d}.cfg',finish(a));write(cleanup/f'{d}.cfg',finish(b))
# validation of source and generated scopes
assert len(vlans)==17 and sum(len(rows(s)) for s in sites)==16
assert len(scopes)==13
for s in sites:
    assert len(ids(s))==len(set(ids(s)))
    assert len([l for l in links if l['Type']=='L2 LACP' and l['Node A']==s+'-GW1' and l['Node B']==s+'-GW2'])==2
    for r in rows(s):
        n=ip.ip_network(r['IPv4 subnet']);assert all(ip.ip_address(r[k]) in n for k in ['Gateway VIP','Gateway A','Gateway B']);assert len({r[k] for k in ['Gateway VIP','Gateway A','Gateway B']})==3
        assert ip.ip_address(ip6(r,2)) in ip.ip_network(r['IPv6 subnet'])
for i,a in enumerate(scopes):
    n=ip.ip_network(a['Subnet']);assert all(ip.ip_address(a[k]) in n for k in ['Start','End','Default gateway']);assert ip.ip_address(a['Start'])<=ip.ip_address(a['End']);assert not (ip.ip_address(a['Start'])<=ip.ip_address(a['Default gateway'])<=ip.ip_address(a['End']))
    for b in scopes[i+1:]:assert not n.overlaps(ip.ip_network(b['Subnet']))
for s in sites:
    for i in (1,2):
        h=f'{s}-GW{i}';txt=(C/'Campus'/f'{h}.cfg').read_text();assert txt.count(' channel-group 1 mode active')==2;assert txt.count(' ip helper-address')==len(rows(s))-1;assert 'interface Vlan80' not in txt
        for r in rows(s):assert f'standby {r["VLAN"]} ip {r["Gateway VIP"]}' in txt
assert len(list((C/'Campus').glob('*.cfg')))==9
print('STATIC PASS: 9 switches, 16 campus VLANs, 13 DHCP scopes, 3 LACP pairs; no DC SVI in permanent campus configs. Runtime not tested.')
if any(r['Verified']!='YES' for r in mapping): print('GATE: port mapping remains unverified. Do not bulk paste. Verify interfaces, update map, regenerate.')
