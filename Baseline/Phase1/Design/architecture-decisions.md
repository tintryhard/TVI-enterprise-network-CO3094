# Architecture decisions (proposed)

| Decision | Rationale / alternative | Limitation / validation |
|---|---|---|
| HQ three-tier campus; branches collapsed core | HQ scale and modular access; branches avoid unnecessary dedicated core tier | Size access blocks from actual port counts; lab collapses HQ tiers |
| HQ DC two spines, two border-capable leaves | L3 ECMP fabric; iBGP EVPN route reflectors on spines; VTEP on leaves | Confirm image supports EVPN, IRB, route exchange; validate MTU including VXLAN overhead |
| Campus HSRP and Rapid PVST+ | Align root and active gateway per VLAN; independent uplinks to two switches | LACP only between same pair unless MLAG supported; HSRP uplink tracking; IPv6 FHRP support check |
| OSPFv2/v3 per site | Area 0 in lab, passive user SVIs; no cross-site OSPF | Advertise loopbacks; controlled redistribution at edges, tag/filter to avoid loops |
| WAN eBGP and route-based IPsec | Separate transport from overlay; site ASNs; private site routes exchanged only inside secure overlay | Provider routes only transport; NAT exemption for private tunnels; verify VTI/BGP support |
| Dual ISP plus MPLS | Independent paths, local breakout; production SD-WAN controller/policy layer | Lab uses IPsec/BGP and optional IP SLA; not full commercial SD-WAN or MPLS unless verified |
| Security boundary | Edge firewall pair, inter-VLAN ACL/VRF, guest Internet only, IoT service allowlist | Apply IPv6 rules too; no NAT66 assumption; production provider IPv6 required |
| HQ central services | Two DHCP/DNS instances; NTP/syslog/AAA; management isolated | Lab may use one Linux node; service SPOF explicitly remains in lab |
| Wireless and remote | WLC pair, CAPWAP APs, RADIUS role assignment; ZTNA app proxy/IdP | RF, Wi-Fi 6/7 and SASE service design only unless PoC verified |
| Automation | Python/Netmiko YAML inventory, safe credentials and backups | Optional drift detection and automated validation after baseline |

## Routing boundaries
- Campus: OSPF on routed uplinks; user VLAN gateways at distribution/collapsed core. HQ core connects to DC border leaves and firewall pair. No campus VLAN stretched over WAN.
- DC: OSPF underlay on spine–leaf routed links, iBGP EVPN AS 65010 (separate address family); VLAN 80 mapped to VNI 10080; optional L3 VNI 50080. Border leaves advertise DC service prefixes to HQ campus via controlled routing. Default gateway in DC via IRB/anycast if supported, not campus HSRP.
- WAN: HQ AS65010, Hanoi AS65020, Da Nang AS65030; ISP AS65100/65200, MPLS AS65300. Site summaries originate only where valid reachability exists; overlay route filtering and no RFC1918 advertisements to public providers. Prefer private path, encrypted alternate, direct local Internet breakout. Redundant tunnels per site pair; branch direct tunnel optional. Ensure return-path symmetry for stateful firewall/NAT.
- Production HA: each edge/firewall/core pair cross-connected; redundant ISP circuits, power and services. Single-homed endpoints and APs still have local failure exposure; no claim of absolute SPOF elimination or measured 99.99% SLA.

## Lab strategy
Build independently: campus (2 L3 switches, 1 access, 2 VPCS), WAN (3 site edges + 2 providers, then add redundant edge as capacity allows), fabric (2 spine + 2 leaf, two clients). Integrate on a larger host if needed; with 8 GB VM four vEOS may exceed RAM. Do not claim separate labs are a full integrated demo. Confirm instructor acceptance if integration cannot run. Nested KVM remains a Phase 0 blocker.
