# Phase 3 architecture decisions

## Scope and protocol layering

```
                         HQ-SP1 (RR)    HQ-SP2 (RR)
                           |  \          /  |
                           |   \        /   |
                           |    \      /    |
                         HQ-LF1 (VTEP) HQ-LF2 (VTEP)
                         |   |    |       |    |
                      HQ-SVC DC-PC L32    L33  DC-PC2
                                   |       |
                                 HQ-GW1==HQ-GW2  (L2 Po1, not OSPF)
                                    \     /
                                    HQ-EDGE1
                                 ISP links OFF
```
Each leaf has one physical routed link to each spine (L28–L31); L32/L33 are L3 links to respective campus GW. Each site GW pair connects to one edge with two independent L3 links. User VLANs stay local. OSPF routing in HQ includes fabric and campus; Hanoi and Da Nang are independent area-0 instances on physically separate site graphs, not a single OSPF domain over WAN.

| Component | Choice | Reason |
|---|---|---|
| IPv4 internal routing | OSPFv2 process 10, area 0 | Small lab, straightforward adjacency and convergence |
| IPv6 internal routing | OSPFv3 process 10, area 0 | Independent IPv6 topology and reachability |
| Router ID | IPv4 Loopback0 (unique) | Stable identification independent of physical port state |
| Addressing | Phase1 /31 & /127 p2p; /32 & /128 loopbacks | Preserve allocation, conserve addresses |
| User-facing interfaces | Passive, including VLAN 80 when activated | Advertise subnets without forming neighbor sessions with clients |
| Fabric link costs | 10 | Symmetric equal-cost paths via both spines |
| Campus-to-fabric costs | 100 | Prefer spine paths between VTEPs; avoid forwarding encapsulated packets through campus normally |
| Other internal links | 10 | Symmetric intra-campus paths |
| EVPN | iBGP AS65010, dual route reflectors | MAC reachability and BUM discovery, no leaf full mesh |
| VXLAN | VLAN 80 -> VNI 10080; UDP 4789 | L2 overlay on routed fabric |
| Gateway | VARP shared IPv4/IPv6 IP & MAC on both leaves | Local anycast forwarding, distinct physical SVI addresses |
| HSRP tracking | P04 physical line protocol, decrement 20 | Fail over from primary 110 to backup 100 when primary upstream link goes down |

## EVPN values
| Device | Loopback0 IPv4 / Router ID | Role | RD |
|---|---|---|---|
| HQ-SP1 | 10.10.250.4 | RR | none |
| HQ-SP2 | 10.10.250.5 | RR | none |
| HQ-LF1 | 10.10.250.6 | VTEP | 10.10.250.6:80 |
| HQ-LF2 | 10.10.250.7 | VTEP | 10.10.250.7:80 |

Common RT = 65010:10080; per-leaf RD distinguishes route origins. Both spines peer with both leaves through Loopback0. No RR-to-RR session is necessary for this two-client design; do not configure next-hop-self on RR EVPN. EVPN type 3 IMET advertises membership for head-end replication (BUM: broadcast/unknown unicast/multicast); type 2 advertises learned endpoint MAC and, where supported/learned, IP binding. No static remote VTEP/flood list. IPv4 underlay transports both IPv4 and IPv6 Ethernet payloads. MP-BGP carries EVPN AF only for fabric peers. Edge BGP in Phase 4 is separate; sharing AS65010 does not mean fabric and WAN share BGP sessions or redistribution.

## L2 VNI and routed campus access
One VLAN and one IP subnet across both leaves. LF1/LF2 get physical IPv4 10.10.47.2/.3, IPv6 2001:db8:10:50::2/::3, common IPv4 VIP 10.10.47.1 and IPv6 virtual 2001:db8:10:50::1, common locally administered MAC 02:00:00:00:80:01. Both leaves advertise connected DC prefixes in OSPF through passive SVI80; no redistribution of BGP EVPN into OSPF. No L3 VNI, type-5 exchange, multi-tenant VRF or symmetric IRB is claimed; the simple single-subnet service uses L2 VNI plus local SVI routing (default VRF). Verify actual vEOS supports IPv4/IPv6 VARP with EVPN and remote host forwarding. If not, stop and choose authorized compatible image/approved alternative; single-gateway fallback is diagnostic only, not redundant design acceptance.

Example: HQ-PC (VLAN10) -> HSRP .1 -> GW1 -> LF1 via OSPF L32 -> HQ-SVC (VLAN80). If service is reached through LF2, it resolves destination MAC through EVPN/ARP and forwards over VXLAN to LF1. Return traffic uses service gateway 10.10.47.1 and OSPF routes to campus. Test both directions, including LF2 ingress toward LF1-hosted service.

## Limitations
- All 12 links and 13 L3 nodes are from Phase1; no new physical devices or subnets. HQ GW↔leaf links and EDGE links target L3 MTU 1500 on both ends. Fabric L28–L31 target 1600 for 1500-byte inner IP + Ethernet and IPv4 VXLAN overhead. Check actual supported MTU and DF tests; no `mtu-ignore` workaround. If platform cannot support 1600, resolve image/port or explicitly use lower endpoint MTU for PoC (e.g. 1400); do not claim 1500-byte inner support until proven. If both spines/links fail, potential OSPF alternate through campus with lower MTU is not guaranteed for encapsulated traffic. Only single-spine/link failure is targeted here.
- HQ can reroute via the fabric if a GW loses an edge link; tracking still prefers GW with healthy direct P04. Branch GW losing sole P04 becomes L3-isolated; HSRP moves clients to other GW. This is physical link tracking, not IP SLA, not application health; simultaneous edge outage not covered. Recovery delay 30s inherited from Phase2. Measure, don't predict exact times. Both GWs must retain LAN communication for HSRP. Single ASW, single EDGE per site and single-homed HQ-SVC are still lab SPOFs. EVPN cannot preserve a server whose only connected leaf fails.
- Lab topology is reduced. Production architecture and project mandatory requirements remain unchanged; obtain approval for any deviations. Guest/IoT isolation and WAN routing still pending. No real Internet connections for Phase3.
