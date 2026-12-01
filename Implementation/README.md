# Implementation record — EVE-NG lab `TVI-Compact-20`

Each folder documents one deployment phase: the configuration applied, the design rationale, and the verification results. Raw device output, packet captures and measurements are stored in each folder's `evidence/` directory. The build order follows [`../docs/RUNBOOK.md`](../docs/RUNBOOK.md); the final device configurations are in [`../Configurations/`](../Configurations/).

| Folder | Content |
|---|---|
| [`00-lab-setup/`](00-lab-setup/) | Emulation environment, images, Linux host preparation, tooling |
| [`01-phase2-campus/`](01-phase2-campus/) | VLANs, 802.1Q trunks, LACP, Rapid-PVST+, HSRPv2 for IPv4/IPv6, DHCP relay |
| [`02-phase3-underlay/`](02-phase3-underlay/) | OSPFv2/OSPFv3, HSRP uplink tracking, central DHCP/DNS |
| [`03-phase4a-transport/`](03-phase4a-transport/) | eBGP transport with two providers and prefix filtering |
| [`04-phase4b-ipsec-overlay/`](04-phase4b-ipsec-overlay/) | GRE over IPsec (IKEv2), overlay BGP, BGP-to-OSPF redistribution |
| [`05-phase4c-nat-security/`](05-phase4c-nat-security/) | PAT with local breakout, Guest/IoT ACLs, DHCP snooping, port security, DAI |
| [`06-phase5-qos/`](06-phase5-qos/) | EF/AF31 marking, hierarchical shaping with LLQ/CBWFQ, congestion experiment |
| [`07-phase5-automation/`](07-phase5-automation/) | Python/Netmiko backup, validation and baseline provisioning |
| [`08-final-e2e/`](08-final-e2e/) | End-to-end verification across the three sites, central services and the Internet |
| [`tools/`](tools/) | Console driver, evidence collection, configuration audit, measurement scripts |

## Mapping to the assignment steps
| Step | Principal evidence |
|---|---|
| 1 Topology | `Baseline/Phase1/Design/Topology/TVI.drawio`; lab with 20 nodes and 31 links |
| 2 IP plan | `Baseline/Phase1/Design/ip-addressing.md`, `lab-vlans.csv` |
| 3 Layer 2 and STP | `01-phase2-campus`: `Po1(SU)`, native VLAN 998, deterministic root bridge |
| 4 FHRP and IP services | `01`: HSRP failover 5.4 s; `02`: DHCP/DNS through relay; `04`: branch DHCP across the WAN |
| 5 Underlay | `02`: expected OSPF adjacencies, 36/36 loopback tests |
| 6 Overlay and WAN | `03`: seven transport sessions; `04`: four IKEv2 SAs, ESP capture, eight overlay sessions, provider failover |
| 7 Security | `05`: Guest/IoT allow/deny matrix, PAT, ARP-spoofing and rogue-DHCP prevention |
| 8 QoS | `06`: voice loss 0 % with LLQ under congestion; EF preserved in the ESP header |
| 9 Automation | `07`: 12/12 backups, idempotent baseline provisioning, NTP and syslog operational |
| 10 Testing and documentation | per-phase READMEs and evidence; `08`: end-to-end matrix |

## Phase-specific design choices
| Phase | Choice | Purpose |
|---|---|---|
| 2/3 | Standby gateway preempts without delay; active gateway preempts after 30 s | Immediate takeover on uplink failure, controlled return after convergence |
| 3 | OSPFv3 passive-interface exceptions issued after the interface definitions on the edges | Ensures OSPFv3 adjacencies on the edge uplinks |
| 4a | ISP1 provider port to INET-PC is `Gi0/4` | Matches IOSv single-slot interface numbering |
| 4c | Guest/IoT ACLs permit DHCP relay replies from HQ-SVC | Relay replies may reach a gateway through its peer (ECMP at the edge) |
| 5 | Voice/video ACLs deny non-initial fragments | Prevents fragments from being classified as EF/AF31 |

Implemented scope and design-only components: [`../docs/SCOPE.md`](../docs/SCOPE.md).
