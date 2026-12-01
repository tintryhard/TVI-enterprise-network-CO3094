# TVI Phase 2 — configuration reference v1.0

**Status: design/configuration baseline frozen; implementation and runtime acceptance pending.** This package is based on `TVI_Phase1_Final` (snapshots in `Reference/`). It covers assignment Step 3 and Step 4. It is a syntax and troubleshooting reference, not a submission-ready claim of working simulation. Assignment VII restricts AI assistance to syntax reference/debugging; team members must independently configure, test, document and explain their own work.

## Handoff to the EVE-NG engineer
1. Resolve Phase 0 nested virtualization, boot IOSv-L2/IOSv/Linux nodes, record exact images and RAM. Verify feature support and actual interface names (see `Design/implementation-guide.md`).
2. Use Phase 1 integrated lab topology; for Phase 2 only build a site at a time: GW1, GW2, ASW1, VPCS. Use at least five available Ethernet ports for each access switch and HQ gateway; choose eight where image permits. Do not connect the lab to production networks.
3. Update `Design/port-map.csv` with verified interface names; mark YES only after checking EVE cabling and CLI. Run `python Tools/generate.py` (Python 3, stdlib only). Generated files are CLI references for clean lab nodes, not auto-deployment scripts. Do not paste blindly; inspect each command and unsupported features.
4. Apply campus configurations and test L2/HSRP per site. Configure unused actual ports separately with VLAN 999 + shutdown (never shut a live link). Configure IPv6 HSRP snippets only after support probe.
5. Test HQ DHCP/DNS through the temporary VLAN 80 service link. For a branch cross-site DHCP/DNS test before WAN work, optional isolated temporary static routing via ISP1 is provided. Run one branch staging module at a time; remove it before the next or Phase 3. If resources do not permit, defer branch runtime verification to Phase 4 and leave status PENDING.
6. Record real evidence using `Testing/test-matrix.csv` and `Testing/evidence-guide.md`; save verified startup configs. Remove temporary routes before Phase 3 and move the service to the DC only when the fabric is ready (exact cleanup in `Configurations/Phase2/Transition/`).

## Contents
- `Configurations/Phase2/Campus`: 9 Cisco switch CLI reference configurations (6 gateway, 3 access).
- `Configurations/Phase2/IPv6-FHRP`: 6 conditional HSRP IPv6 reference snippets.
- `Configurations/Phase2/Staging`: temporary HQ service and optional HN/DN routed DHCP test.
- `Configurations/Phase2/Transition`: matching removal snippets. Apply only to staging that was actually installed, before any permanent routing.
- `Design`: switchport/IP matrix, editable port mapping, implementation guide, validation and exit gates.
- `Services`: dnsmasq configuration reference, 13 DHCP scopes, Linux service instructions.
- `Testing`: test matrix and evidence guide; no fabricated evidence.
- `Tools`: deterministic generator/static assertions. `Reference`: unchanged Phase 1 inputs.

## Decisions / constraints
16 campus VLANs plus DC VLAN 80 (17 representative VLANs); no permanent campus SVI for VLAN 80. Native VLAN 998 and unused VLAN 999 are additional local L2-only infrastructure VLANs. IPv4 VIP .1, GW1 .2, GW2 .3; management ASW .4. DHCP dynamic pool .100-.199 (lab subset; production capacity unchanged). HSRP IPv6 uses virtual link-local FE80::1, groups VLAN+1000; global ::1 is reserved until global virtual-address support is verified. Management VLAN and DC servers use static IPv4. Do not claim Guest/IoT isolation before Phase 4.

No direct internet access is needed for tests. Branch temporary static routes deliberately use private prefixes inside an isolated simulated provider; **never** carry those temporary routes into the final WAN or advertise them to a real ISP. No runtime tests performed by the author. Network image features, RAM fit and instructor approval remain gates.
