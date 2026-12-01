# TVI — Requirements and acceptance matrix

Design draft for team review; source: Assignment 2, sections I, III, VI. All tests are planned, not executed.

| ID | Requirement / source | Design response | Acceptance evidence |
|---|---|---|---|
| R01 | Three sites; 4,000+ users, 10,000+ IoT; 10,000+ users by 2030 (I.1–3) | Site summaries, segmented access networks | Capacity table and intersite tests |
| R02 | HA, no L2/L3 SPOF; 99.99% target (I.2–3) | Redundant aggregation, WAN edges, fabric and services | Link and gateway failure tests; production spine/edge HA evidence deferred; document endpoint exceptions |
| R03 | HQ 10/40 Gbps backbone (I.3) | Production 10G access aggregation, 40G core/fabric links | Link capacity design; no physical throughput claim from lab |
| R04 | Campus VLANs, 802.1Q, LACP, RSTP/MSTP, dynamic assignment (I.4,7,9) | Dual aggregation, separate trunks, 802.1X/RADIUS design | VLAN/trunk/STP/LACP outputs; dynamic assignment PoC if supported |
| R05 | FHRP (I.7) | HSRP on campus SVIs; track uplinks; preempt | show standby and continuous ping |
| R06 | Centralized DHCP/DNS at HQ; relay (I.7,9) | Redundant HQ services, relays on campus SVIs | DHCP lease and DNS query from each site |
| R07 | VLSM and IPv6 dual stack (I.6–7) | Hierarchical site blocks, /64 VLANs, OSPFv2/v3 | Address audit and IPv4/IPv6 reachability |
| R08 | OSPF internal; BGP intersite/ISP (I.6–7) | Separate site IGPs, eBGP transport and tunnel routing | Neighbor and route tables, loopback reachability |
| R09 | Spine-leaf EVPN-VXLAN (I.4,6) | Two spines and two border-capable VTEP leaves in HQ DC | Production diagram only in Compact; EVPN routes/VNI/capture/failure evidence deferred (approval pending) |
| R10 | SD-WAN, dual ISP and MPLS, IPsec, local breakout (I.2,4,6) | Dual edge routers, provider paths, route-based IPsec, local NAT | BGP, tunnel state, alternate path and NAT tests |
| R11 | Guest/IoT/Corp isolation, NGFW, ACL, ZTNA/SASE (I.4–6) | Default-deny zone policy, edge firewall pair, identity-based app access design | Positive/negative tests for both IP families; document unimplemented functions |
| R12 | Port security, snooping, DAI (I.6,9) | Access port hardening, trusted DHCP paths, IPv6 RA guard where available | Rogue DHCP/ARP tests |
| R13 | WLC/CAPWAP, Wi-Fi 6/7 (I.5–6) | Redundant controller design, AP management and role-based SSIDs | WLC/AP registration if supported; RF design only in emulator |
| R14 | Voice priority across WAN (I.7,9,VI) | EF voice, AF31 video, shaped parent with LLQ | Congestion experiment and policy counters |
| R15 | Automation (III) | External YAML inventory and payload; AAA/NTP/syslog/banner; VLAN 10/20/30/99; before/after running config and interface brief; timestamped backup; no plaintext passwords; errors and idempotency | Run twice, unreachable node test, backup and log inspection |
| R16 | Testing and delivery (I.9–10,VI) | Test matrix, configs, README, PDF report and 15-minute demo | End-to-end and failover evidence; demo under 3 minutes convergence per checklist |

## Assumptions and constraints
- Current headcount minima: HQ 2,000, Hanoi 1,500, Da Nang 500. Planning for 2030: 5,000 / 3,500 / 1,500 users respectively; not a source-provided allocation.
- IoT planning: HQ 1,000, Hanoi 1,000, Da Nang 9,000; reserve capacity above 11,000. Guest, voice and management capacities are engineering assumptions.
- Lab: 16 GB host RAM, 8 GB VM, 4 vCPU, EVE-NG CE 6.2.0-4; nested virtualization unresolved. No claims of working simulation. Validate image features and RAM before implementation.
- Assignment inconsistencies: 6 versus 8 weeks, public versus private repository, unrelated client/server submission text, incorrect weekday/deadline. Confirm with instructor. AI use is restricted to syntax/debugging in section VII; treat this package as a study/design reference and independently derive/validate submitted work.
