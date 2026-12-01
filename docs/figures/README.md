# Figures for the report

All figures are generated from the project sources or from the running lab; suggested captions are given for direct use in the report.

## Topology
| File | Suggested caption |
|---|---|
| `eve-ng-topology.jpg` | Fig. 1 — The emulated network in EVE-NG (lab `TVI-Compact-20`, 20 nodes, interface labels as cabled). |
| `../../Baseline/Phase1/Design/Topology/export/08-compact-integrated-lab.png` | Fig. 2 — Lab topology: 20 nodes, 31 physical links (L01–L38, X01) and 4 logical tunnels. |
| `../../Baseline/Phase1/Design/Topology/export/01-enterprise-overview.png` | Fig. 3 — Enterprise logical architecture: three sites, two Internet providers, MPLS and Internet/SaaS edge. |
| `../../Baseline/Phase1/Design/Topology/export/02…06-*.png` | Site campus designs (HCMC, Hanoi, Da Nang), HQ data centre and WAN design. |
| `../../Baseline/Phase1/Design/Topology/export/TVI-topology.pdf` | All eight diagram pages as vector graphics. |

## CLI output (`cli/`)
Captured from the devices on 2026-12-01 and rendered with `Implementation/tools/render_cli.py`; the raw text of each figure is in `cli/source/`.

| File | Device | Content | Suggested caption |
|---|---|---|---|
| `01-HQ-GW1-l2.png` | HQ-GW1 | `show etherchannel summary`, `show spanning-tree root` | LACP port-channel Po1 and Rapid-PVST+ root placement at HQ |
| `02-HQ-GW1-hsrp.png` | HQ-GW1 | `show standby brief` | HSRPv2: HQ-GW1 active for every IPv4 and IPv6 group |
| `03-HQ-EDGE1-ospf.png` | HQ-EDGE1 | `show ip ospf neighbor`, `show ipv6 ospf neighbor` | OSPFv2 and OSPFv3 adjacencies of the HQ edge |
| `04-HQ-EDGE1-bgp.png` | HQ-EDGE1 | `show bgp ipv4/ipv6 unicast summary` | Transport and overlay BGP sessions at the hub |
| `05-HQ-EDGE1-ipsec.png` | HQ-EDGE1 | `show crypto session brief`, `show crypto ikev2 sa` | Four IKEv2/IPsec tunnels (AES-256, SHA-256, DH group 14) |
| `06-HQ-EDGE1-nat-route.png` | HQ-EDGE1 | `show ip nat translations`, `show ip route 10.20.0.0` | PAT towards the Internet and overlay route to Hanoi |
| `07-HN-ASW1-l2sec.png` | HN-ASW1 | DHCP snooping bindings, DAI statistics, port security | Layer 2 security on the Hanoi access switch |
| `08-HN-EDGE1-qos.png` | HN-EDGE1 | `show policy-map interface Gi0/2 output` | Hierarchical QoS policy on the Hanoi WAN interface |
| `09-HN-ASW1-ntp.png` | HN-ASW1 | `show ntp associations` | NTP synchronisation to HQ-SVC |
| `10-DN-PC-e2e.png` | DN-PC | address, traceroute to HN-PC, ping to the Internet | End-to-end path from Da Nang to Hanoi and local Internet breakout |
| `11-HQ-AUTO-automation.png` | HQ-AUTO | `auto_provision.py apply --target HQ-GW1` | Idempotent automation run (`changed=False`) |
