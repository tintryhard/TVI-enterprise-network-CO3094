# Evidence and acceptance guide

All tests start PENDING. Complete `test-matrix.csv` with actual results, evidence filenames, operator, and date. Record exact versions, test topology and preconditions. Capture show commands before/after failure. Do not use fabricated output. Use `show running-config` selectively, redact credentials/keys before committing.

## L2 and IPv4
- VLAN: `show vlan brief`; access VLAN expected 10/20/30 for HQ/HN/DN. No active user in VLAN998/999. For same-VLAN test, add second VPCS to verified spare ASW port, use static .20/.21 and /24 from campus matrix. Move second PC to different VLAN for inter-VLAN test, update its address and gateway .1; test both ways. This is isolated and pre-security.
- Trunk: `show interfaces trunk`; compare allowed VLAN list and native VLAN on both ends, check VLAN1/999 not allowed. `show interfaces switchport` to verify actual port.
- LACP: `show etherchannel summary`; Po1 should be in use with both members bundled. Continuous ping between PC and physical SVI on GW2 exercises alternate path depending on STP. To prove member failure, capture Po1/member state and verify forwarding with one member left; optionally use traffic/counters across Po1, do not infer exact throughput. Shutdown one member, record loss, restore and check re-bundle. Do not shutdown all members unless running separate STP test.
- STP: `show spanning-tree vlan <id>` on all three nodes. Identify root GW1, verify alternate/discarding path. Shutdown ASW P01 toward GW1, observe P02 forwarding; gateway may remain GW1 via Po1. Restore. Do not combine failures during single-fault tests.
- HSRP: `show standby brief` / `show standby vlan <id>` (syntax varies), active GW1 and standby GW2, VIP .1. Continuous ping from PC to second VLAN host or HQ service for data-plane evidence, not VIP alone. Shut GW1 device or all campus paths, measure interruption until reachability recovers; restore, wait for preemption, verify active GW1. Branch use second local endpoint on different VLAN. Record actual loss/time; project checklist target is convergence under 3 minutes. Use timestamps or packet capture. No SLA claim.
- IPv6: Linux client `ip -6 addr`, `ip -6 route`, `ping -6 <destination>`; verify RA/default router and HSRP IPv6 status. Test failover using actual other-VLAN IPv6 endpoint and restore. If image cannot support IPv6 HSRP, mark BLOCKED, document approved alternative; do not claim IPv6 HA based on IPv4 evidence.

## DHCP and DNS
- Follow Services/setup.md and capture VPCS `show ip` plus Linux client lease/DNS query; verify correct scope, router .1 and DNS .10. Capture server relay giaddr and transaction. Repeat on branch via isolated staging or after Phase 4.
- DHCP failure test: temporarily stop service; fresh client without lease cannot obtain one. Existing lease may persist; do not claim immediate disconnect. Restart service, request fresh lease and verify. Single service host remains SPOF in lab. Test only after saving work and notify teammate.
- Verify cleanup before final fabric: `show ip route static`, `show vlan brief`, `show interfaces trunk`, `show ip interface brief` as applicable. Temporary branch routes gone; temporary VLAN80 only removed once migration planned. Retest DHCP/DNS after permanent underlay and overlay.

## Evidence names
`P2-<test-id>-<device>-before.txt`, `...-after.txt`, `...-capture.pcapng`, or `.png`. Store under `Testing/evidence/Phase2/`. Include packet capture screenshots in report with test ID. Separate runtime evidence from static validation. Save verified startup configs under `Configurations/<site>/` or team-agreed structure; do not overwrite Phase 1 design references.
