# Phase 2 implementation guide

## 1. Scope and dependency mapping
Step 3: create VLANs, 802.1Q trunks, LACP, Rapid PVST+ and explicit root bridges. Step 4: HSRP and centralized DHCP/DNS across routed boundaries. Assignment checklist also requires unused ports in VLAN 999, preemption and verification. Use Phase 1 requirements R04/R05/R06/R07; R02 partially addressed by redundant links and gateway. Port Security/DHCP Snooping/DAI and ACLs belong to Phase 4 (assignment Step 7). OSPF and EVPN remain Phase 3; WAN BGP/IPsec Phase 4. Dynamic VLAN assignment, WLC and real wireless features remain pending.

## 2. Per-site campus topology
```
                      future WAN edge
                      /             \
                P04 (L3)          P04 (L3)       [shutdown until routing]
                  GW1 ============== GW2
                  /   P01 + P02 Po1   \
                P03                   P03
                   \                  /
                   P01              P02
                         ASW1
                          P03
                          PC
```
Po1 uses only the two links between the same GW1/GW2 pair. ASW1 uplinks are independent trunks, NOT one EtherChannel. STP blocks the redundant path in the triangle; root and preferred HSRP gateway align at GW1. Expected default topology: ASW1 P01 root forwarding, P02 alternate discarding (verify actual path costs). Losing one Po1 member must not take down Po1. Losing both Po1 members may cause STP/HSRP reconvergence over ASW1; test separately. Losing GW1 device or all its LAN paths should allow GW2 to forward. Single access switch, service host and WAN edge are still SPOFs in lab.

| Site | Campus VLANs | Default PC VLAN | Primary/secondary |
|---|---|---|---|
| HQ | 10,40,50,60,70,99 | 10 | HQ-GW1/HQ-GW2 |
| HN | 20,50,60,70,99 | 20 | HN-GW1/HN-GW2 |
| DN | 30,50,60,70,99 | 30 | DN-GW1/DN-GW2 |

VLAN IDs may repeat at different sites, but broadcast domains and IPv4/IPv6 subnets do not stretch across WAN. VLAN 80 belongs to HQ fabric. VLAN 998 native (no hosts/SVI), VLAN 999 blackhole (not allowed on trunks). Use only site VLANs + 998 on trunk allow-lists. Rapid PVST+ priorities: GW1 24576, GW2 28672, ASW1 32768 (actual bridge ID also includes VLAN system ID). HSRP v2 groups = VLAN ID, priorities 110/100, preempt delay 30 s. Default HSRP timers remain unchanged; do not promise exact convergence. No uplink tracking yet because routed interfaces are intentionally shut in Phase 2; add and test tracking when permanent routing and reachability are available (Phase 3), otherwise priority could be falsely reduced during campus tests.

## 3. Preflight and actual interface mapping
On each IOSv-L2 console check:
```
show version
show interfaces status
show ip interface brief
show vlan brief
show running-config
```
Candidate alias mapping P01=Gi0/0, P02=Gi0/1, P03=Gi0/2, P04=Gi0/3, P05=Gi1/0 assumes groups of four interfaces. This is not a verified port naming convention for your image. Check both EVE link endpoints and CLI, edit `port-map.csv`, mark verified YES only after checking; regenerate. Use at least 8 interfaces on switch templates if supported to accommodate spare test ports. For IOSv routers staging use actual names too (ISP1 needs P05 eventually). If optional spare ports are unavailable, omit their CLI stanzas and use another free port after verification.

Check on a disposable node via CLI help (`?`): `ip routing`, `ipv6 unicast-routing`, `interface vlan`, `standby version`, `standby 10 ip`, `standby 1010 ipv6`, `spanning-tree mode`, `channel-group 1 mode`, `switchport trunk encapsulation`, `no switchport`, /31 IPv4 and /127 IPv6 routed addressing. Confirm actual feature set, not just image name. If dot1q is fixed and `switchport trunk encapsulation dot1q` is unavailable, omit only that line. If essential feature missing, use a compatible authorized image or ask instructor for alternative; never silently claim support. IPv6 FHRP can use an approved VRRPv3 alternative if supported, but document change. Do not disable IPv6 testing silently.

## 4. Implementation sequence
1. Work on fresh isolated nodes or export current running/startup configs before edits. Configure via console to avoid loss of access. Start HQ campus first. Configure VLANs and trunks on both GWs/ASW, check native and allowed VLAN match, then LACP and STP. Use one device at a time. `Campus/*.cfg` includes all these reference lines plus SVI addresses. Stop on CLI errors. Do not overwrite known-good configs blindly.
2. Verify `show etherchannel summary`, `show interfaces trunk`, `show spanning-tree vlan 10` (use site-specific default VLAN). Po1 should be Layer 2 in use, both members bundled. No PortFast/BPDU Guard on trunks or Po1.
3. Check `show ip interface brief`, `show standby brief`, `show ip route connected`. SVI needs VLAN present and active port/trunk; verify both gateways up. Test static PC address from campus matrix before adding DHCP. Use one spare ASW port for optional second endpoint, as below. Check IPv4 inter-VLAN connectivity only in isolated lab; unrestricted routing is not final security policy.
4. Apply conditional `IPv6-FHRP/*.cfg` after confirming support. IPv6 physical addresses ::2/::3; the virtual link-local FE80::1 is chosen per VLAN and is not globally routable. RA/SLAAC hosts should use virtual link-local default gateway; verify RA source/route. The Phase 1 planned global ::1 remains reserved, not claimed configured. If the platform supports a global virtual address, verify vendor syntax before adding it. On Linux static IPv6 test endpoint, use the planned ::20/64 and a default route via fe80::1 scoped to the lab NIC, or use SLAAC. VPCS IPv6 capability varies by version; use Linux if necessary.
5. Configure additional actual unused switchports after identifying them. Example for one verified unused port:
```
configure terminal
interface GigabitEthernet1/1
 description UNUSED
 switchport mode access
 switchport access vlan 999
 shutdown
end
```
Never apply to used links or aggregate members; do not use a guessed range. Baseline config parks P04/P05 on ASW in VLAN999; HQ P04 temporarily repurposed for service. Other available ports must be checked manually. A spare PC port may be placed in a specific VLAN with PortFast/BPDU Guard; restore it to VLAN999 and shutdown after tests.
6. Repeat HN and DN; use corresponding VLAN IDs and addresses. Test site by site; do not boot more devices than the assigned RAM permits. Permanent L3 gateway-to-edge and HQ gateway-to-leaf interfaces have Phase 1 addresses and are deliberately shutdown. They are activated by Phase 3 (except optional temporary branch stage). No OSPF/BGP yet.
7. HQ DHCP/DNS staging: apply all three `Staging/HQ-*-temp-service.cfg` snippets, physically connect HQ-SVC to HQ-ASW1 P04, configure Linux service as `Services/setup.md`. The temporary HQ campus SVIs for VLAN80 have .2/.3 and HSRP .1. User SVI helper forwards DHCP broadcast as unicast to 10.10.47.10. Management and DC VLANs static. HQ PC DHCP test proves crossing VLAN/routed boundary. Duplicate relay messages from both gateway switches may appear; verify lease correctness, not exact packet count.
8. Optional branch DHCP/DNS stage: `Staging/branch-HN` or `branch-DN`, follow section 5. If resources do not permit, record PENDING and retest after WAN is built. No final WAN routes are deployed in Phase 2.
9. Export verified running/startup configurations, CLI evidence, test results. Save only after verifying state (`copy running-config startup-config`). Credentials are set manually per device and never committed. For SSH, set a domain, generate RSA keys, create a lab account using an operator-provided secret, restrict vty to SSH and verify actual syntax; do not publish credentials. Phase 5 adds AAA/NTP/syslog baseline.

## 5. Temporary branch routing (optional; isolated lab only)
Purpose: prove HQ DHCP/DNS can serve a branch before BGP/IPsec is configured. Not a production WAN or failover test. Use existing Phase 1 links HQ-GW1↔HQ-EDGE1↔ISP1↔branch-EDGE1↔branch-GW1. No real ISP/cloud/NAT. HQ temporary service VLAN must be active. GW1 must be HSRP Active on the relevant VLANs. No BGP, OSPF, default routes or other staging module running. Only GW1 has the static upstream path; do not test gateway failover during this temporary cross-site test.

Apply configs in `Staging/branch-HN/` to HQ-GW1, HQ-EDGE1, ISP1, HN-EDGE1, HN-GW1. Verify link addressing against Phase 1 L06,L08,L15,L17; ping adjacent hops; from branch GW1 ping 10.10.47.10 sourcing its user SVI address, then DHCP from branch PC, DNS with Linux test client. Static routes are limited to the chosen branch non-management VLANs and HQ service subnet. No public network. A temporary staged branch may require HQ+branch switches and routers at once, so use teammate's larger host if available. Do not mislabel a failed or skipped test as passed.

Before switching to DN, apply corresponding `Transition/branch-HN/` snippets to same five devices. Verify every temporary static route is absent, staged routed links shut; gateway routed ports retain Phase 1 IPs, temporary router addresses removed. Then repeat DN with L06,L08,L24,L26 and DN files. Cleanup after DN also. Do not apply cleanup after Phase 3/4 configs are installed. Keep temporary service at HQ only if Phase 3 needs it while fabric is not ready; before advertising DC services on fabric, disconnect HQ-SVC from ASW P04, remove temporary SVI/VLAN80 from three HQ campus switches using `Transition/*remove-temp-service.cfg`, reconnect HQ-SVC to HQ-LF1 P04 (Phase1 L34). Confirm no duplicate SVI/subnet. Do not reconnect to both networks. Keep service IP/default gateway unchanged. Revalidate after EVPN IRB/gateway and OSPF work. Record all staging deviations in lab notes.

## 6. References (syntax only, feature support still unverified)
- Cisco HSRP IPv6 command reference: https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/ipv6/command/ipv6-cr-book/ipv6-s6.html
- Cisco EtherChannel configuration: https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst9600/software/release/17-7/configuration_guide/lyr2/b_177_lyr2_9600_cg/configuring_etherchannels.html
- Cisco VLAN/trunk configuration: https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3750x_3560x/software/release/15-0_2_se/configuration/guide/3750x_cg/swvlan.html
- dnsmasq manual: https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html
