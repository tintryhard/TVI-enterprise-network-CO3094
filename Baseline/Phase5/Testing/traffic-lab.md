# Reproducible traffic experiment

VPCS cannot act as iperf3 sender/receiver. Use two lightweight Linux nodes temporarily replacing the representative endpoints at the two sites, or spare confirmed access ports with existing hardening. Do not increase the production topology. At each site use VLAN60, obtain DHCP, validate DAI binding, record actual lease and MAC; do not trust host access port. Install iperf3/tcpdump on isolated lab guests beforehand. Confirm ACL exceptions for UDP 5004, 5201 and optional 5006 plus TCP control and its return for exact endpoints, both gateways. Permit no Internet for these test Voice hosts. Revert temporary exceptions/port changes after experiments. Disable test client host firewall only via narrow approved ports, not globally.

At receiver, run in separate terminals:
```
iperf3 -s -p 5004
iperf3 -s -p 5201
```
At sender, use actual receiver address instead of placeholder (run concurrently in separate shells, start competing load first, overlap whole media test):
```
iperf3 -c <RECEIVER_IP> -p 5201 -u -b 3M -t 40 -J > data.json
iperf3 -c <RECEIVER_IP> -p 5004 -u -b 64K -l 160 -t 30 -J > voice.json
```
Use fresh evidence filenames per run. UDP 64 kbps and 160-byte payload approximates periodic voice media; it is not a real SIP call or RTP session. 3 Mbps competing payload exceeds 2 Mbps shaped output. iperf3 control uses TCP even with UDP test. Capture on LAN and ISP-facing link in EVE-NG: `udp.port == 5004` on cleartext side, `ip.dsfield.dscp == 46 && (esp || udp.port == 4500)` on protected side. Do not expect to see inner UDP on encrypted link. Record `show policy-map interface`, queue/drops, receiver jitter, packet loss, throughput, and separately measured RTT if desired; jitter is not one-way delay. Record actual output, no fabricated results.

Run A: no congestion (media only). Run B: same 2 Mbps parent shaper, no LLQ child, media + background. Run C: same shaper with LLQ/CBWFQ, same loads. Run each at least 3 times and compare receiver loss/jitter, delivered rates, policy counter deltas. Do not assert improvement if data does not show it. Run HQ-HN and HQ-DN both directions; repeat on backup path by administratively shutting the appropriate primary link in isolated lab only, confirm BGP/IPsec selection first. Restore and verify. HQ ISP1 and ISP2 each carry two tunnels; capture aggregate policy counters. Optional video experiment add receiver `iperf3 -s -p 5006` and 300K UDP flow, mark AF31. No claim of full VoIP service or production performance. Keep timing, rates and endpoint pairs identical across B/C. Preserve raw JSON, captures, CLI outputs and a concise summary.
