# Evidence collection (actual lab only)

For each test ID, create a subfolder e.g. `Testing/evidence/P3-01/`; include dated CLI text/screenshots, commands, relevant topology/link state and measured outcome. Do not include passwords, keys, private config secrets or vendor images. Use the same device hostname and alias IDs as baseline. Record image versions and actual port names. For protocol tests gather before/after state, not only configuration text.

## Loopbacks
54 directed source/destination pairs in `loopback-matrix.csv`. For each source use IPv4 and IPv6 loopback as ping source when CLI allows, so return route is tested. Verify normal full HQ topology; use branch modules independently. Never use cross-site pings as Phase3 pass criterion. Save evidence for each row, can group per source device.

## Failure measurements
Start timestamped continuous ping on a Linux test endpoint (`ping -D -i 0.2 <target>`; use `-6` for IPv6) or supported VPCS continuous ping. Record fault injection timestamp, last successful reply before failure, first sustained successful replies after recovery, packet loss count and whether route/neighbors recovered. Use consistent timeout/interval, log stdout and CLI state. Measured interruption is an approximation dependent on probe interval, not precise protocol convergence. Take three independent trials if time permits, report each plus median/max (no made-up data). Restore original configuration and verify full healthy state after each trial. For HSRP shut active GW P04 rather than entire box; for EVPN stop one spine at a time; for service reachability fail L32 only while LF1/2 and spines remain up. Single service host/leaf outage is an expected residual SPOF; document honestly.

## Packet capture
Capture on L28–31 while traffic goes from DC-PC to DC-PC2, choose forwarding link based on ECMP or capture both candidate paths. Filter `udp.port == 4789` / `vxlan`; screenshot outer IPv4 leaf IPs, UDP port, VXLAN VNI, inner Ethernet/IP. Type 2/type 3 route output complements packet capture. DHCP use service NIC tcpdump and client segment Wireshark `bootp` or `dhcp`; identify Discover/Offer/Request/ACK, relay giaddr, selected pool and gateway option. For MTU prove inner 1500 bytes using Linux and packet capture if supported; if smaller MTU chosen report actual size.

## Pass criteria
OSPF FULL on expected interfaces only, every local loopback reachable; correct active user prefixes; no inter-site leakage; EVPN Established, correct remote MAC/VTEP/VNI with data plane proof; remaining path after single failure with actual interruption measurement; no duplicate campus SVI80 after migration; HQ DHCP/DNS operational. IPv6 test separately. No claim of measured SLA, full redundancy or Phase4 results. Fill Actual and Status fields only after running test; skipped or unsupported = PENDING/BLOCKED, not PASS.
