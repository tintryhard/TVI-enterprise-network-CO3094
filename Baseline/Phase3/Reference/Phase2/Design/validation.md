# Phase 2 validation and exit gates

## Static review
Generator checked 17 baseline representative VLANs (16 campus + VLAN80 DC), 9 switch configs, 3 gateway pairs with exactly two LACP member links each, unique alias/interface candidates per device, subnet membership and distinct IPv4 VIP/gateway IPs, IPv6 gateway membership, 13 nonoverlapping DHCP ranges and explicit router options, helper count on user VLANs, and no permanent campus SVI80. Source CSV snapshots are unchanged. `static-check-output.txt` records generator output. Static checks are not IOS parsing, dnsmasq runtime validation or EVE-NG testing.

## Changes relative to Phase 1
- Added VLAN998 native and VLAN999 parking; not routed or production capacity subnets.
- Kept all Phase 1 VLAN IDs, site subnets, physical link aliases, and loopbacks. Added test-only ASW P04/P05; actual ports must be verified. Management ASW .4 reserved; DHCP uses .100-.199 (lab only, not the production pool capacity). Static client .20/.21 distinct from DHCP. No management/servers DHCP.
- IPv6 FHRP link-local FE80::1 chosen to avoid assuming global-address feature support; planned global ::1 reserved. Verify actual SLAAC/RA and failover. No IPv6 DHCP server or IPv6 WAN claim.
- Temporary VLAN80 on HQ campus and optional temporary branch static routing are staging deviations only; matching cleanup required. Do not advertise staging private routes to any real ISP. No final campus SVI80. Permanent service addressing is unchanged.
- HSRP link tracking deferred until permanent upstream routing; Phase2 validates campus path/device failure, not WAN failover. No security enforcement claim for Guest/IoT; Phase4 applies policy and retests.

## Acceptance gates (all runtime pending)
1. Teammate confirms working nested virtualization/KVM, exact Cisco IOSv-L2 image features and actual port map, resource fit.
2. All three campus modules pass actual L2, HSRP, IPv4/IPv6 reachability tests; verify unused ports and spanning tree. If IPv6 FHRP blocked, document and resolve or seek instructor approval.
3. HQ DHCP/DNS succeeds across VLANs; both branches prove centralized relay via temporary isolated path or permanent WAN. Branch test deferred is not a pass. Test service continuity and explicitly document single-server limitation.
4. Collect actual test results/screenshots/pcaps and export verified startup configs. Record CLI errors/changes. Remove temporary static routes before Phase3; remove temporary service VLAN before EVPN/DC route activation. Retest service after migration.
5. Instructor approval and team review remain pending; Phase2 cannot be declared implemented/accepted without runtime evidence. Assignment requires AI use only for syntax/debugging, so team independently configures and explains results.
