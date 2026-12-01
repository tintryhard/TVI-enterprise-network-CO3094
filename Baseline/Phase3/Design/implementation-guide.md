# Phase 3 implementation guide — execute in order

## 0. Prerequisites and rollback preparation
- Confirm teammate completed Phase0 KVM checks (`ls -l /dev/kvm`, actual IOSv/IOSv-L2/vEOS node boot), and Phase2 test evidence. Never assume Phase2 passed from its static package. Work on isolated EVE project; back up lab/export running & startup configs of each node. Save a pre-Phase3 checkpoint; restore known-good configs or lab copy if a stage fails. No `write erase` or blanket commands. Use console, not a session that may lose route access. Do not apply changes on a real production network.
- Check actual alias mappings using EVE link list plus `show interfaces` / `show ip interface brief` / `show ipv6 interface brief` and record in `Design/port-map.csv`. Candidate Cisco P01–P04=Gi0/0–0/3, P05=Gi1/0; EOS P01=Ethernet1 etc. Change snippets consistently (including tracking). `ip routing`, IPv6 routing, /31 and /127, `no switchport` on L3 switches, OSPFv2/v3, HSRP tracking, Vxlan1, EVPN, VARP and MTU must be probed with CLI help and actual image version. Record image/version/license and unsupported CLI. EOS CLI differs from Cisco: `ipv6 ospf 10 area 0`, `ospfv3 network point-to-point`, `ospfv3 cost` vs Cisco `ipv6 ospf network point-to-point` / `ipv6 ospf cost`. If legacy EOS uses `ipv6 ospf network`/`cost`, verify via `?` and update. Do not ignore errors. Use 4 EOS VMs on a capable host for full DC. Keep the other sites stopped until module tests complete if necessary.
- Clean any Phase2 temporary **branch** routes using matching `Reference/Phase2/Transition/branch-HN` / `branch-DN` snippets, only if that staging was applied, prior to Phase3. Check `show running-config | include ^ip route` and verify temporary routes gone. Do not run these cleanup scripts after Phase3/4 underlay is active (they shut routed ports). No default/static path through ISP for Phase3. Keep temporary HQ VLAN80/SVC for now; it is intentionally not advertised in permanent underlay. The HQ service may continue locally on temporary VLAN until migration, but do not expect remote-edge access before migration.

## 1. Campus underlay modules
Apply `Underlay/<site>-GW1.cfg`, GW2, EDGE1 at each site. GW snippets are additive to Phase2; do not replace L2 configuration. EDGE is fresh or cleaned Phase2 staging. P03/P04 ISP ports stay shutdown. HQ GW P05 links can remain physically disconnected until DC module starts. Use correct port type; no `no switchport` on router ports. Check at each end MTU, IP address, /31 mask, /127 prefix and line protocol; configure matching point-to-point type on both ends. Default timers remain unchanged.

Verification (Cisco):
```
show ip ospf neighbor
show ipv6 ospf neighbor
show ip ospf interface brief
show ipv6 ospf interface brief
show ip route ospf
show ipv6 route ospf
show ip interface brief
show ipv6 interface brief
```
Expect two neighbors on EDGE1, one on each branch GW; HQ GWs have one until DC links up, then two. User SVI and Loopback0 are passive; no neighbor on Po1/access/ISP ports. Verify active local user subnets at EDGE1 and same-site loopback pings; use `ping <destination> source Loopback0` and `ping ipv6 <destination> source Loopback0` if CLI supports (otherwise extended ping). Loopback matrix includes full HQ fabric; wait until connected for those rows. Remote-site prefixes must be absent. If neighbors stuck INIT/EXSTART, check matching network type, MTU, timers, router ID uniqueness, link address, protocol support and capture OSPF. Never mask a mismatch with `mtu-ignore` without fixing actual data plane.

## 2. HSRP tracking
Apply `Tracking/<GW>.cfg` to both GWs after both P04 links are up and OSPF is converged. `Tracking-IPv6/` only after Phase2 IPv6 FHRP groups verified and support checked. Group ID 1000+VLAN for IPv6. Both GWs preempt from Phase2; verify. On GW1, `track 10 interface GigabitEthernet0/3 line-protocol` detects direct edge-link failure. Priority 110-20=90, backup 100 wins. On GW2 loss of P04 reduces its priority to 80. Use PC continuous ping to local EDGE loopback; shut GW1 P04, wait for convergence and verify `show track`, `show standby brief`, actual ping; restore port and confirm preemption after delay. Do not use a same-VLAN ping only (does not prove routed upstream recovery). For IPv6 use Linux/SLAAC/static FE80::1 default when Phase2 IPv6 FHRP verified, test default route and real upstream ping; if unsupported record BLOCKED. Simultaneous failures and edge failure remain outside this test.

## 3. EOS preflight and fabric underlay
On each vEOS, verify version and routing model. If not multi-agent and version requires it, apply `Preflight/*-multi-agent.cfg`, inspect running config, save (`copy running-config startup-config`) then reload from console. Some versions require full reload to activate the model. Verify active mode after boot; do not apply EVPN until feature ready. Use only authorized images. Configure `Underlay/HQ-SP1`, SP2, LF1, LF2; connect L28–L33 according to mapping. No EVPN initially. Both ends L28–L31 target 1600 MTU; L32/L33 target 1500 (verify Cisco default and EOS). Explicit cost 10 fabric, 100 border, 10 edge. Do not cable direct leaf-leaf L2 or spine-spine L2.

Verification (EOS, actual CLI help if variation):
```
show ip ospf neighbor
show ipv6 ospf neighbor
show ip route ospf
show ipv6 route ospf
show interfaces Ethernet1
show ip route 10.10.250.7
```
LF1 should see two equal-cost next hops via SP1/SP2 to LF2 loopback (and vice versa), with normal shortest-path cost 20 plus destination loopback cost if applicable. `show ip route` is the source of truth. Test each spine path separately and ensure sufficient outer IP MTU (at least 1550 for 1500-byte inner IPv4/IPv6 packet plus 14-byte inner Ethernet and outer IPv4/UDP/VXLAN headers; add headroom for tags). Use platform extended ping with DF and verified size semantics; for EOS try `ping <remote-loopback> source <local-loopback> size 1550 df-bit` only if supported. Determine whether size means payload or packet length. Capture packets; test 1500-byte inner traffic across VNI with Linux `ping -M do -s 1472` IPv4 after overlay (on a 1500 MTU NIC; IPv6 `ping -6 -s 1452`). VPCS may not support these options. Record actual outcomes. If MTU cannot be increased, explicitly lower lab endpoint MTU and repeat; not full-size acceptance. Run full HQ loopback matrix and verify neighbors counts.

## 4. EVPN L2 proof before gateway migration
Apply `EVPN/HQ-SP1`, SP2, LF1, LF2 after underlay is stable. Both RRs use AS65010, each leaf peers with both; no IPv4 unicast AF for those neighbors. Confirm no next-hop-self on RRs; preserve remote VTEP as next hop. Unique RD per leaf, same RT; no static flood list. Vxlan1 source Loopback0, UDP 4789. Keep HQ-SVC disconnected from LF1 until migration; DC PCs may attach LF1 P05 and LF2 P04. Configure static PC IP .20/.21 /24 in VLAN80; same subnet test does not need gateway. IPv6 use 2001:db8:10:50::14/::15 /64. Use Linux if VPCS cannot test IPv6 or MTU. Do not activate SVI80 yet.
```
show bgp evpn summary
show bgp evpn
show bgp evpn route-type imet
show bgp evpn route-type mac-ip
show vxlan vtep
show vxlan address-table
show mac address-table vlan 80
show interfaces Vxlan1
```
Verify four Established pairs overall; two per node. IMET/type3 expected for remote VNI membership; type2 remote MAC after traffic, IP binding when learned/supported. If no remote entries, check VLAN active, VNI/RT/RD, extended communities, EVPN AF, loopback reachability and next hop. Capture on spine-leaf link (Wireshark `udp.port == 4789` or `vxlan`) during DC-PC↔DC-PC2 ping. Outer source/dest must be leaf loopbacks, inner Ethernet addresses belong to PCs, VNI 10080. A same-leaf ping does not prove VXLAN.

Failover: run continuous remote-leaf PC ping, stop one spine (both control/data links); verify remaining RR Established and route through surviving spine; capture loss/time. Restore and verify both before testing other spine. Do not stop both spines simultaneously and claim protection. Save verified configs after each stage.

## 5. HQ DHCP/DNS migration (controlled interruption)
1. Back up HQ campus/service configs and leases. Verify staging status. Disconnect HQ-SVC from HQ-ASW1 P04 before any IRB activation. If staging was applied, run matching `Reference/Phase2/Transition/HQ-*-remove-temp-service.cfg` on respective HQ devices. Ensure no `interface Vlan80`, no VLAN80 on campus trunks and no campus connected route to 10.10.47.0/24; verify 2001:db8:10:50::/64 too. If temporary branch routes somehow still exist, stop and resolve before proceeding; do not apply old cleanup after underlay. Do not attach both lab segments simultaneously.
2. Apply `IRB/HQ-LF1.cfg` and LF2, only after IPv4 & IPv6 VARP support checked. Physical SVI .2/.3 and virtual .1 (both leaves), common virtual MAC. IPv6 virtual `2001:db8:10:50::1` with unique physical ::2/::3; verify supported syntax on target EOS. Use static IPv6 default via global virtual gateway for DC Linux endpoint proof; do not assume RA uses a shared link-local address. If command unsupported, record blocked and resolve with compatible image; IPv4-only trial is not dual-stack acceptance. OSPF advertises both service prefixes from passive SVI80; no OSPF adjacency between leaf SVIs. Confirm SVI operational, `show ip virtual-router` (use CLI help for IPv6 verification), `show ip route 10.10.47.0/24`, `show ipv6 route 2001:db8:10:50::/64` at HQ GWs and EDGE. Both leaves should originate reachable service prefix with fabric intact; don't use static route that masks missing OSPF.
3. Connect HQ-SVC only to HQ-LF1 P04 (L34). Retain 10.10.47.10/24, default route 10.10.47.1; verify NIC name, link and dnsmasq setup from `Reference/Phase2/setup.md`. For IPv6 service PoC on dedicated lab NIC (replace ens3 with actual interface, use console):
```
sudo ip -6 addr add 2001:db8:10:50::10/64 dev ens3
sudo ip -6 route replace default via 2001:db8:10:50::1 dev ens3
ip -6 route
ip -6 neigh
ping -6 -c 3 2001:db8:10:50::1
```
These are runtime-only; make persistent via verified guest network manager if needed. Avoid adding duplicate addresses/routes; inspect existing config. IPv6 DNS transport optional; don't claim DHCPv6. Ensure actual return path to campus client works; test IPv4 and IPv6 through each leaf gateway (disable L32 temporarily to force HQ through L33, keep both spines up). If remote-host path fails despite local SVI ping, inspect EVPN MAC/ARP/ND and routing. Revert link after test. Service is single-homed LF1; LF1 failure causes outage and is recorded as limitation.
4. Test HQ-PC `ip dhcp` and `show ip` (VPCS CLI help for release/renew); from Linux client `dig @10.10.47.10 svc.tvi.test A +short`. Expect .100–.199 from appropriate scope, gateway .1, DNS .10. Capture DORA using `tcpdump -ni <lab-nic> -vv 'udp port 67 or udp port 68'` on service. Both gateway relays may forward; ensure correct giaddr and lease. Branch DHCP is PENDING until Phase4. Do not resurrect temporary branch static routing after OSPF/EVPN.

## 6. Acceptance / restore procedure
- Execute 42 test rows and 54 loopback pair rows; PENDING/BLOCKED/FAIL remain distinct from PASS. Capture command output before, during and after failures. Measure actual packet loss and convergence, compare with assignment demo target under 3 min (no guarantee). Restore one failed link/device and wait for full stable topology before next test.
- If underlay/overlay deployment fails, stop at stage. Restore pre-stage exported configs via lab snapshot/known-good startup config using console and safe device-specific procedure; never remove Phase2 VLANs by broad command. To roll back service migration: disconnect HQ-SVC, shut/remove leaf SVI80 and its OSPF attachment, confirm DC prefix gone from HQ OSPF, restore three Phase2 temp-service configs and reconnect HQ-SVC only to ASW P04. Revalidate original HQ DHCP/DNS. Keep overlay L2 isolated during rollback. Record deviation; do not begin Phase4 until permanent migration works or instructor approves a documented alternative.
- Save verified config (`copy running-config startup-config`), export using EVE/console, scrub secrets before Git. Record actual names, versions and changes. `Design/phase4-handoff.md` covers next phase dependencies.
