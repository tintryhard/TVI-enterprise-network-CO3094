# TVI Phase 3 — Underlay Routing & EVPN-VXLAN (reference baseline v1.0)

This package is a reference for syntax review and independent lab implementation, not tested device configuration or instructor-approved work. Keep Phase 1 Final and Phase 2 Final. Copy Phase 3 files into the repository only after review. No credentials, vendor images or fabricated evidence included.

**Scope:** Step 5 and DC portion of Step 6; OSPFv2/v3, IPv4/IPv6 reachability, EVPN L2 VNI 10080, distributed gateway, HSRP tracking and HQ DHCP/DNS migration. Inter-site BGP, IPsec, ISP and security remain Phase 4. This is not all of Step 6.

## Start here
1. Read `Design/implementation-guide.md`, `Design/architecture.md`, `Design/port-map.csv`. Confirm Phase 0 KVM and Phase 2 operational state with teammate; use an isolated lab. Back up every device before any change. Replace candidate interface names with actual names consistently across all snippets.
2. If Phase 2 branch staging was applied, clean it **before** any Phase 3 config; matching files in `Reference/Phase2/Transition/branch-*`. Keep temporary HQ service VLAN for now.
3. Test campus OSPF modules one at a time; use `Configurations/Phase3/Underlay/` for GW1/GW2/EDGE1, then `Tracking/` and conditional `Tracking-IPv6/`. Actual VPCS/Linux tests are in `Testing/`.
4. Verify multi-agent mode on 4 EOS devices; apply `Preflight/` only if needed and reload as directed. Bring up DC underlay and HQ campus border links; verify OSPF and MTU. Apply `EVPN/` and test L2 VNI first, without SVI80 or migrated service.
5. Schedule isolated service interruption. Disconnect staging service and remove temporary HQ campus VLAN80 using Phase 2 cleanup, verify no duplicate subnet, then apply `IRB/` to both leaves. Connect HQ-SVC to LF1 P04, retain service addressing. Re-test DHCP/DNS from HQ.
6. Execute `Testing/test-matrix.csv` and `Testing/loopback-matrix.csv`; store real outputs/pcaps; save verified startup-configs. Read `Design/phase4-handoff.md`.

## Files
- 13 underlay configs, 4 multi-agent preflight snippets, 4 EVPN configs, 2 IRB configs, 6 IPv4 + 6 conditional IPv6 tracking snippets (35 total).
- 12 routed-link rows, 13 neighbor expectation rows, 4 EVPN sessions, candidate port map, Phase4 prefix candidates.
- 42 main tests plus 54 directed loopback pairs (IPv4 and IPv6). All runtime results PENDING.
- `Reference/` exact baseline inputs and Phase2 cleanup snapshots. `Tools/check_design.py` performs static checks; no simulator required.

**Exit status:** static/reference design complete, runtime and interface compatibility pending. Full integration needs adequate RAM (4 EOS VMs alone may exceed 8 GB). Test modules separately, then integrated on teammate's host or approved lab server. Branch DHCP/DNS remains pending until WAN connectivity is implemented; do not count as passed. No claims of real 10/40 Gbps or 99.99% uptime. Follow assignment academic integrity restrictions; use examples for syntax/debugging, independently implement and explain all configs.
