from pathlib import Path
import csv, collections, ipaddress
root=Path(__file__).resolve().parents[1]
def read(p):
 with (root/p).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
nodes=read('Build/02-node-inventory.csv'); links=read('Build/01-wiring.csv'); tests=read('Acceptance/master-test-matrix.csv'); idx=read('Build/04-config-index.csv'); orig=read('Baseline/Phase1/Design/lab-links.csv'); wan=read('Baseline/Phase4/Design/wan-links.csv'); tunnels=read('Baseline/Phase4/Design/tunnels.csv')
assert len(nodes)==26 and len(links)==38 and len(tunnels)==4 and len(tests)==200
names={r['Hostname'] for r in nodes}; assert len(names)==26
ports=set()
for r in links:
 for s in 'AB':
  k=(r['Device '+s],r['Alias '+s]); assert k[0] in names and k not in ports; ports.add(k)
source={r['ID']:r for r in orig if r['ID'].startswith('L')}
for r in links:
 a=source[r['Link']]
 for s in 'AB':
  assert r['Device '+s]==a['Node '+s] and r['Alias '+s]==a['Port '+s+' alias']
  for af in ('IPv4','IPv6'): assert r[af+' '+s]==a[af+' '+s]
assert len({r['Test ID'] for r in tests})==200 and all(r['Status']=='PENDING' and not r['Actual result'] and not r['Evidence path'] for r in tests)
assert all((root/r['Reference file']).is_file() for r in idx)
for r in tunnels:
 for s in 'AB':
  f=root/'CLI-Reference/04b-ipsec-SUBSTITUTE-PSK'/f"{r[s]}.cfg"
  text=f.read_text(); assert f"<{r['ID']}_PSK>" in text and r['Inner v6 '+s] in text and r['Outer '+('B' if s=='A' else 'A')] in text
assert (root/'Baseline/Phase5/Automation/auto_provision.py').is_file()
print('PASS: 26 planned nodes (25 baseline + HQ-AUTO), 38 physical baseline links, four tunnel maps, unique port aliases; wiring agrees with Phase1.')
print('PASS: 200 unique pending tests; no fabricated runtime evidence; all indexed config files exist.')
print('PASS: tunnel reference placeholders and IPv6 endpoint mapping; Phase5 v1.1 script present.')
print('NOT TESTED: EVE-NG, actual CLI, SSH, IPsec, routing, QoS, lab export/reopen.')
