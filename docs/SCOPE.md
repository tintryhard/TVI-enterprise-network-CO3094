# Implementation scope

This document defines what the emulated network implements and which components of the enterprise design are documented at design level only. Report authors should present the second group as architecture, not as verified functionality.

## 1. Implemented and verified in the lab

| Area | Implemented functionality | Evidence |
|---|---|---|
| Campus switching | VLANs, 802.1Q trunks, LACP, Rapid-PVST+, port hardening | `Implementation/01-phase2-campus/` |
| Gateway redundancy | HSRPv2 for IPv4 and IPv6, object tracking of gateway uplinks | `Implementation/01-phase2-campus/`, `Implementation/02-phase3-underlay/` |
| Shared services | DHCP (13 scopes) with relay from all sites, DNS, NTP, syslog | `Implementation/02-phase3-underlay/`, `Implementation/07-phase5-automation/` |
| Underlay | OSPFv2 and OSPFv3 per site | `Implementation/02-phase3-underlay/` |
| WAN | eBGP transport to two providers, GRE over IPsec (IKEv2), overlay BGP for IPv4 and IPv6, filtered redistribution | `Implementation/03-phase4a-transport/`, `Implementation/04-phase4b-ipsec-overlay/` |
| Security | Guest and IoT isolation ACLs, PAT, DHCP snooping, port security, Dynamic ARP Inspection, SSHv2-only management with source restriction | `Implementation/05-phase4c-nat-security/`, `Implementation/07-phase5-automation/` |
| QoS | EF/AF31 marking, hierarchical shaping with LLQ/CBWFQ on the WAN edge | `Implementation/06-phase5-qos/` |
| Automation | Python/Netmiko inventory-driven backup, validation and idempotent baseline provisioning | `Implementation/07-phase5-automation/` |

## 2. Design-level components (not emulated)

| Component | Design reference | Reason |
|---|---|---|
| Data-centre spine-leaf fabric with EVPN-VXLAN | `Baseline/Phase1/Design/Topology/TVI.drawio` (pages 01–06), `architecture-decisions.md` | The compact lab uses Cisco IOSv images only; HQ services are attached to campus VLAN 80 |
| SD-WAN controller and MPLS underlay | `architecture-decisions.md` | Path selection is realised with IPsec tunnels and BGP policy over two Internet providers |
| Next-generation firewall, zone-based policy, ZTNA/SASE | `architecture-decisions.md`, `security-policy.md` | No firewall or identity-proxy image in the lab |
| Wireless LAN controller with CAPWAP | `architecture-decisions.md` | No WLC or access-point image |
| 802.1X dynamic VLAN assignment | `requirements.md` (R04) | No RADIUS server in the lab |

## 3. Characteristics of the emulated environment

- **Throughput.** Emulated IOSv-L2 switches forward approximately 1.3 Mbps; QoS was therefore evaluated with a 512 kbps WAN shaper (`Implementation/06-phase5-qos/`). Backbone capacity (10/40 Gbps) and availability targets (99.99 %) are design figures.
- **Redundancy per site.** One edge router and one access switch per site; HQ-SVC is single-homed; inter-branch traffic transits the HQ hub.
- **IPv6.** Dual-stack is deployed on all LAN segments, the underlay and the overlay. Provider transport is IPv4 only.
- **Addressing.** `2001:db8::/32` (RFC 3849) and the RFC 5737 ranges are documentation prefixes used for the lab.
- **Test-access artefacts.** Linux hosts carry an additional non-routed address `198.18.<node-id>.1/24` used only to manage them from the EVE-NG host (`Implementation/00-lab-setup/`).

## 4. Operational notes for the lab

- IPsec pre-shared keys and the management password are stored only on the EVE-NG host (`/root/psk/`, `/root/lab-cred/`).
- The EVE-NG *Wipe* action deletes a node's disk overlay, including Linux host configuration and installed packages.
- `Acceptance/master-test-matrix.csv` remains a planning artefact (status `PENDING`, as required by `Tools/check_handoff.py`); executed test results are recorded in `Implementation/*/evidence/`.
