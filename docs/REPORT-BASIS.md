# Basis for the Technical Explanation Report

This document consolidates the technical content, measured results and evidence references of the TVI project, organised by the **seven criteria of the report rubric**. Each table identifies the source file so that values can be cited or reproduced as figures.

Path convention: paths are relative to the repository root. `Implementation/NN-*/evidence/` holds output captured from the devices of the EVE-NG lab `TVI-Compact-20` on 2026-12-01. Components that are documented at design level only are listed in [`SCOPE.md`](SCOPE.md).

---

## Contents
1. [Executive summary and business alignment](#1-executive-summary-and-business-alignment)
2. [Architecture and topology](#2-architecture-and-topology)
3. [IP addressing schema](#3-ip-addressing-schema)
4. [Core infrastructure and technology rationale](#4-core-infrastructure-and-technology-rationale)
5. [Security, QoS and automation strategy](#5-security-qos-and-automation-strategy)
6. [Testing, verification and failover](#6-testing-verification-and-failover)
7. [Engineering considerations and resolutions](#7-engineering-considerations-and-resolutions)
8. [Appendix: evidence index and demonstration plan](#8-appendix-evidence-index-and-demonstration-plan)

---

## 1. Executive summary and business alignment

### 1.1 Organisation
| Site | Function | Users (current → 2030 planning) | Characteristics |
|---|---|---|---|
| HQ — Ho Chi Minh City | Headquarters, data centre, executive offices | 2,000 → 5,000 | Central services, executive and finance users |
| HN — Hanoi | R&D and engineering campus | 1,500 → 3,500 | High east-west bandwidth demand |
| DN — Da Nang | Logistics and distribution hub | 500 → 1,500; ~9,000 IoT endpoints | IoT tracking, warehouse automation |

Overall scale: more than 4,000 users and 10,000 IoT endpoints, growing to more than 10,000 users by 2030 (`Baseline/Phase1/Design/requirements.md`, R01).

### 1.2 From business needs to technical objectives
| Business need | Technical objective | Realisation |
|---|---|---|
| Continuous service | No single point of failure at the gateway; diverse WAN paths | Redundant HSRP gateways with uplink tracking; two providers and two tunnels per branch; measured convergence 2.8–25 s |
| Low latency to cloud services | Local Internet breakout | PAT at each site's edge towards its own provider; Da Nang reaches the Internet through its local ISP1 link |
| Protection of corporate data | Segmentation and encrypted inter-site transport | Zone VLANs, Guest/IoT isolation ACLs, GRE over IPsec with AES-256 |
| Reliable voice and video | Priority treatment across the WAN | EF marking and LLQ: 0 % voice loss under WAN congestion |
| Operational agility | Infrastructure as code | Inventory-driven Python/Netmiko provisioning, backup and validation |
| Growth to 2030 | Scalable, summarisable addressing; dual stack | `/16` per site (IPv4), `/48` per site (IPv6), `/64` per VLAN |

### 1.3 Key points for the executive summary
- Three-site architecture with a redundant collapsed-core campus at each site, per-site OSPF underlay, an eBGP WAN edge to two providers, an encrypted GRE overlay and centralised services at HQ.
- Implemented and verified on a 20-node EVE-NG lab: 14 Cisco devices and 6 Ubuntu hosts.
- Verified outcomes: gateway failover in 2.8 s, uninterrupted Internet access on loss of the primary provider, complete protection of voice traffic under congestion, idempotent automation across 12 devices.

---

## 2. Architecture and topology

### 2.1 Diagrams
- Source: `Baseline/Phase1/Design/Topology/TVI.drawio`. Pages 01–06 present the enterprise design (including the data-centre fabric); pages 07–08 present the emulated lab, page 08 being the physical wiring of the lab.
- Figures for the report should label interfaces, subnets, VLAN identifiers, the Layer 2/Layer 3 boundary, the provider demarcation (edge ↔ ISP) and the trust zones.

### 2.2 Nodes (`Build/02-node-inventory.csv`)
| Node | Platform | Role | AS | Loopback0 |
|---|---|---|---|---|
| HQ-GW1, HQ-GW2 | IOSv-L2 | HQ gateway/distribution, HSRP, OSPF | — | 10.10.250.1, .2 |
| HQ-ASW1 | IOSv-L2 | HQ access (clients, HQ-SVC, HQ-AUTO) | — | management 10.10.46.4 |
| HQ-EDGE1 | IOSv | HQ WAN edge, IPsec hub | 65010 | 10.10.250.3 |
| HN-GW1/GW2, HN-ASW1, HN-EDGE1 | as above | Hanoi | 65020 | 10.20.250.1/.2/.3 |
| DN-GW1/GW2, DN-ASW1, DN-EDGE1 | as above | Da Nang | 65030 | 10.30.250.1/.2/.3 |
| ISP1 / ISP2 | IOSv | Emulated providers | 65100 / 65200 | — |
| HQ-SVC | Ubuntu 22.04 | DHCP, DNS, NTP, syslog (10.10.47.10) | — | — |
| HQ-AUTO | Ubuntu 22.04 | Automation controller (10.10.46.20, VLAN 99) | — | — |
| HQ-PC, HN-PC, DN-PC | Ubuntu 22.04 | Representative clients (DHCP) | — | — |
| INET-PC | Ubuntu 22.04 | Internet host behind ISP1 (203.0.113.6) | — | — |

IPv6 loopbacks: `2001:db8:<10|20|30>:fe00::<1|2|3>/128`.

### 2.3 Links (31 physical links and 4 tunnels, `Build/01-wiring.csv`)
| Group | Links | Description |
|---|---|---|
| Campus (5 per site) | L01–L05 (HQ), L10–L14 (HN), L19–L23 (DN) | GW1–GW2 ×2 (Po1, LACP), GW1–ASW and GW2–ASW (trunks), ASW–client (access) |
| Underlay | L06/L07, L15/L16, L24/L25 | GW1–EDGE and GW2–EDGE (routed `/31`) |
| Transport | L08/L09, L17/L18, L26/L27 | EDGE–ISP1 (`Gi0/2`), EDGE–ISP2 (`Gi0/3`) |
| Provider | L37, L38 | ISP1–ISP2; ISP1 `Gi0/4`–INET-PC |
| Services and management | L34, X01 | HQ-ASW1 `Gi0/3`–HQ-SVC (VLAN 80); HQ-ASW1 `Gi1/0`–HQ-AUTO (VLAN 99) |
| Tunnels | T01–T04 | HQ↔HN via ISP1/ISP2; HQ↔DN via ISP1/ISP2 |

### 2.4 Layering
- **Layer 2 domain:** confined to each site (access switch and its two gateways). No VLAN extends across the WAN.
- **Layer 3 inside a site:** gateway SVIs, routed gateway–edge links, OSPF.
- **Demarcation:** edge interfaces towards the providers. Only public addresses are exposed; private prefixes are carried exclusively inside the tunnels.
- **Trust zones:** Corporate (VLANs 10/20/30/40), Voice (60), IoT (50), Guest (70), Management (99), Services (80, HQ).

---

## 3. IP addressing schema

Sources: `Baseline/Phase1/Design/ip-addressing.md` (enterprise VLSM for 10,000+ endpoints), `lab-vlans.csv` (VLANs deployed in the lab), `Baseline/Phase2/Design/campus-address-matrix.csv`.

### 3.1 Hierarchy
| Level | IPv4 | IPv6 |
|---|---|---|
| Site HQ / HN / DN | `10.10.0.0/16` / `10.20.0.0/16` / `10.30.0.0/16` | `2001:db8:10::/48` / `2001:db8:20::/48` / `2001:db8:30::/48` |
| VLAN | `/24` (251 usable hosts) | `/64`, SLAAC interface identifiers |
| Gateway–edge link | `/31` (`10.<site>.240.0/31`, …) | `/127` (`2001:db8:<site>:ff00::/127`, …) |
| Loopback | `/32` (`10.<site>.250.x`) | `/128` |
| Provider transport | `/30` public (documentation ranges) | IPv6 carried in the overlay only |
| Tunnel | `10.250.0.0/30` … `10.250.0.12/30` | `2001:db8:250:<n>::/127` |

The enterprise plan (`ip-addressing.md`) allocates several `/24` VLANs per role according to the expected endpoint count (for example 18 corporate VLANs at HQ and 36 IoT VLANs at Da Nang), accommodating more than 10,000 IoT endpoints within the site blocks. `2001:db8::/32` (RFC 3849) and the RFC 5737 ranges are documentation prefixes.

### 3.2 Lab VLANs (`lab-vlans.csv`)
Per VLAN: HSRP virtual IP `.1`, gateway 1 `.2`, gateway 2 `.3`, access switch (VLAN 99) `.4`; DHCP pool `.100–.199`; IPv6 gateway 1 `::2`, gateway 2 `::3`, virtual link-local `FE80::1`.

| Site | VLAN | Role | IPv4 | IPv6 |
|---|---|---|---|---|
| HQ | 10 | Executive / Finance | 10.10.0.0/24 | 2001:db8:10:a::/64 |
| HQ | 40 | Corporate | 10.10.2.0/24 | 2001:db8:10:28::/64 |
| HQ | 50 | IoT | 10.10.20.0/24 | 2001:db8:10:32::/64 |
| HQ | 60 | Voice | 10.10.24.0/24 | 2001:db8:10:3c::/64 |
| HQ | 70 | Guest | 10.10.44.0/24 | 2001:db8:10:46::/64 |
| HQ | 80 | HQ services (static) | 10.10.47.0/24 | 2001:db8:10:50::/64 |
| HQ | 99 | Management | 10.10.46.0/24 | 2001:db8:10:63::/64 |
| HN | 20 | R&D Engineering | 10.20.0.0/24 | 2001:db8:20:14::/64 |
| HN | 50 / 60 / 70 / 99 | IoT / Voice / Guest / Management | 10.20.14 / .18 / .32 / .34.0/24 | `…:32` / `:3c` / `:46` / `:63::/64` |
| DN | 30 | Logistics Operations | 10.30.0.0/24 | 2001:db8:30:1e::/64 |
| DN | 50 / 60 / 70 / 99 | IoT / Voice / Guest / Management | 10.30.6 / .42 / .48 / .50.0/24 | `…:32` / `:3c` / `:46` / `:63::/64` |

VLAN 998 is the unused native VLAN of all trunks; VLAN 999 is the blackhole VLAN of unused ports, which are administratively shut down.

### 3.3 Infrastructure addressing
| Segment | Addresses |
|---|---|
| HQ-GW1–HQ-EDGE1 / HQ-GW2–HQ-EDGE1 | 10.10.240.0/31, 10.10.240.2/31 (edge `.1`, `.3`) |
| HN, DN | 10.20.240.0/31, 10.20.240.2/31; 10.30.240.0/31, 10.30.240.2/31 |
| Edge–ISP1 (HQ / HN / DN) | 192.0.2.0/30, .4/30, .8/30 (edge `.1/.5/.9`, ISP1 `.2/.6/.10`) |
| Edge–ISP2 (HQ / HN / DN) | 198.51.100.0/30, .4/30, .8/30 |
| ISP1–ISP2 | 203.0.113.0/30 |
| ISP1–INET-PC | 203.0.113.4/30 (INET-PC `.6`, gateway `.5`) |
| Tunnels T01 / T02 / T03 / T04 | 10.250.0.0/30, .4/30, .8/30, .12/30 (HQ `.1/.5/.9/.13`) |

### 3.4 DHCP (`Baseline/Phase2/Services/dhcp-scopes.csv`)
Thirteen scopes, one per user VLAN of the three sites (VLANs 80 and 99 are statically addressed): range `.100–.199`, lease 12 h, router `.1`, DNS `10.10.47.10`, domain `tvi.test`.

---

## 4. Core infrastructure and technology rationale

Each subsection gives the technology selected, the rationale in the TVI context, the essential configuration and the supporting evidence.

### 4.1 Campus switching: 802.1Q, LACP, Rapid-PVST+ (Step 3)
- **Rationale:** loop prevention and fast convergence in the access layer, with redundant uplinks.
- **Configuration** (`Baseline/Phase2/Configurations/Phase2/Campus/`):
  - Trunks: `switchport mode trunk`, native VLAN 998, explicit allowed list, `switchport nonegotiate` (DTP disabled).
  - Po1 between the gateways: two members, `channel-group 1 mode active` (LACP). The access switch uses two independent uplinks, one to each gateway, since the gateways do not form a multi-chassis pair.
  - Rapid-PVST+: gateway 1 priority 24576 (root for all user VLANs), gateway 2 priority 28672 (secondary root). Placing the STP root and the HSRP active gateway on the same switch keeps the Layer 2 path to the gateway optimal.
  - Edge ports: `spanning-tree portfast`, `bpduguard enable`; unused ports in VLAN 999 and shut down; `vtp mode transparent`.
- **Evidence:** `Implementation/01-phase2-campus/evidence/<host>.txt` (`show etherchannel summary`, `show spanning-tree root`, `show interfaces trunk`).

### 4.2 Gateway redundancy: HSRP version 2 for IPv4 and IPv6 (Step 4)
- **Rationale:** first-hop redundancy with IPv6 support and object tracking.
- **Configuration:** IPv4 group = VLAN ID; IPv6 group = `10<VLAN>` (for example 1020) with virtual link-local `FE80::1`. Gateway 1: priority 110, `preempt delay minimum 30`. Gateway 2: priority 100, `preempt` without delay. Tracking: `track 10 interface GigabitEthernet0/3 line-protocol`, `decrement 20`, so that gateway 1 falls to 90 when it loses its uplink to the edge router and gateway 2 takes over immediately; gateway 1 reclaims the role 30 s after recovery, once routing has converged.
- **Evidence:** `Implementation/01-phase2-campus/evidence/*GW*.txt` (`show standby brief`), `Implementation/02-phase3-underlay/evidence/` (tracking).

### 4.3 Central IP services (Step 4)
- **Rationale:** a single administrative point for addressing and name resolution, as required by the assignment.
- **Configuration:** HQ-SVC runs dnsmasq (`Baseline/Phase2/Services/HQ-SVC/dnsmasq-tvi.conf`) with 13 scopes, the authoritative zone `tvi.test` and no upstream resolver; every user SVI carries `ip helper-address 10.10.47.10`. chrony provides NTP (local stratum 8) and rsyslog receives syslog on UDP 514.
- **Evidence:** `Implementation/02-phase3-underlay/evidence/HQ-PC-dhcp-dns.txt`, `HQ-SVC-dnsmasq.txt`; `Implementation/04-phase4b-ipsec-overlay/evidence/branch-dhcp.txt`.

### 4.4 Underlay: OSPFv2 and OSPFv3 (Step 5)
- **Rationale:** a standards-based IGP with fast convergence and native IPv6 support; one OSPF domain per site confines failures to the site.
- **Configuration** (`Baseline/Phase3/Configurations/Phase3/Underlay/`): process 10, area 0; router ID equal to Loopback0; `passive-interface default` with only the gateway–edge links active; `ip ospf network point-to-point`, cost 10; user SVIs and VLAN 80 advertised as passive interfaces.
- **Evidence:** `Implementation/02-phase3-underlay/evidence/` (adjacencies, routes, `loopback-*.txt`).

### 4.5 WAN: eBGP transport, GRE over IPsec, overlay BGP (Step 6)
- **Rationale:**
  - Separation of **transport** (providers see public addresses only) from **overlay** (private prefixes exchanged inside encrypted tunnels), so that no RFC 1918 prefix is advertised to a provider.
  - Two providers and two tunnels per branch provide path diversity; local preference selects ISP1 as the primary path.
  - GRE carries routing protocols and IPv6; IPsec provides confidentiality and integrity.
- **Configuration:**
  - Transport (`CLI-Reference/04a-transport`): each edge peers with ISP1 and ISP2; outbound `prefix-list NONE` (nothing advertised); inbound filters accept transport `/30`s and the Internet prefix; local preference 200 (ISP1) and 100 (ISP2).
  - IPsec (`04b`, `04c`): IKEv2 with AES-CBC-256, SHA-256, DH group 14 and a distinct pre-shared key per tunnel; ESP AES-256 with SHA-256 HMAC in transport mode; `tunnel protection ipsec profile`; `ip mtu 1400`; `/32` host routes pin each tunnel destination to the intended provider.
  - Overlay BGP (`04d`): four tunnels × two address families = eight sessions, timers 10/30; each site advertises its own VLAN prefixes and accepts those of the other sites; local preference 200 for the ISP1 tunnels.
  - Redistribution (`04e`): BGP into OSPF restricted to the `OSPF-IN-<site>` prefix lists, `metric-type 1`, tag 65040.
- **Evidence:** `Implementation/03-phase4a-transport/evidence/`, `Implementation/04-phase4b-ipsec-overlay/evidence/`.
- **SD-WAN concepts:** transport independence, encrypted overlay and policy-based path preference are realised with IPsec and BGP.

### 4.6 Summary of technology choices
| Area | Selected | Alternatives | Justification |
|---|---|---|---|
| Spanning tree | Rapid-PVST+ | MSTP | Few VLANs per site; per-VLAN root placement aligned with HSRP |
| Link aggregation | LACP | PAgP, static | Open standard; detects misconfiguration |
| First-hop redundancy | HSRPv2 | VRRP, GLBP | IPv6 support and tracking on IOSv; active gateway co-located with STP root |
| Interior routing | OSPFv2/v3 | EIGRP | Open standard, dual stack |
| Inter-site routing | eBGP | IGP across the WAN | Policy per AS, prefix filtering, fault isolation |
| Secure WAN | GRE over IPsec | Pure VTI, DMVPN | Carries IPv6 and routing protocols; straightforward to verify |

---

## 5. Security, QoS and automation strategy

### 5.1 Security (Step 7)
**Model:** segmentation by VLAN and zone; Guest and IoT denied access to internal resources by default; encrypted inter-site transport; Layer 2 protection on access ports; management over SSH from a single controller. The target enterprise policy is documented in `Baseline/Phase1/Design/security-policy.md`.

| Layer | Control | Configuration |
|---|---|---|
| Guest (VLAN 70) | Inbound SVI ACL `<SITE>-GUEST-IN` | Permits DHCP, DNS to HQ-SVC, ICMP/HTTP/HTTPS to the Internet; denies all internal destinations including the gateway. IPv6: ND, RA and HSRPv6 only. |
| IoT (VLAN 50) | Inbound SVI ACL `<SITE>-IOT-IN` | Permits DHCP and DNS only. |
| Both | DHCP relay replies | `permit udp host 10.10.47.10 eq bootps <subnet> eq bootps`: relay replies destined to one gateway may be load-balanced by the edge to the other gateway and forwarded across the VLAN. |
| Internet | PAT per provider | `ip nat inside source route-map PAT-ISPx interface … overload`; corporate and guest VLANs to the Internet only; tunnel traffic is not translated. |
| Layer 2 | DHCP snooping | Uplinks trusted, client ports untrusted, rate limit 15 pps, option 82 disabled (relay at the gateway). |
| Layer 2 | Port security | One MAC address per client port, `violation restrict`. |
| Layer 2 | Dynamic ARP Inspection | ARP validated against snooping bindings; uplinks trusted. |
| WAN | IPsec | AES-256, SHA-256, DH group 14, per-tunnel pre-shared keys. |
| Management | Hardening | SSHv2 with RSA 2048, local AAA, VTY restricted to `10.10.46.20`, HTTP/HTTPS servers disabled, separate console method list for out-of-band recovery. |

**Evidence:** `Implementation/05-phase4c-nat-security/evidence/` (`guest-vlan70-probe.txt`, `iot-vlan50-probe.txt`, `l2-attack-tests.txt`, `HN-ASW1-l2sec-after.txt`).

### 5.2 Quality of service (Step 8)
| Component | Configuration |
|---|---|
| Classification and marking | `LAB-MARK`, input on the LAN-facing edge interfaces: UDP 5004 → EF, UDP 5006 → AF31, UDP 5201 → default. Voice and video ACLs begin with `deny ip any any fragments` so that non-initial fragments, which carry no port information, are never classified as EF or AF31. |
| Queuing | `LAB-PARENT` (shaper) with child `LAB-CHILD`: EF `priority` (LLQ), AF31 `bandwidth` (CBWFQ), class-default `fair-queue`; applied outbound on the provider interfaces. |
| Control policy | `LAB-CONTROL`: identical shaper without the child policy. |
| Marking across the tunnel | GRE and IPsec copy the inner DSCP to the outer header; captures on the provider link show `ESP, tos 0xb8` (EF). |
| Rates | Shaper 512 kbps, priority 160 kbps, AF31 120 kbps (`Implementation/06-phase5-qos/lab-scaled-policy.cfg`), dimensioned below the forwarding capacity of the emulated access layer so that the WAN shaper is the only congestion point. |

Results: §6.6.

### 5.3 Automation (Step 9)
- **Tooling:** `Baseline/Phase5/Automation/auto_provision.py` (Python 3, Netmiko 4.8, paramiko 3.4.1, PyYAML) executed on HQ-AUTO.
- **Inputs:** `inventory.yaml` (hostname, IP, `device_type: cisco_ios`, port, site, role, enabled) and `vlan-payload.yaml` (VLANs per site).
- **Credentials:** read from `TVI_SSH_USER`/`TVI_SSH_PASSWORD` or `getpass`; never stored in files or arguments. Host keys are verified strictly (`ssh_strict=True`) against a `known_hosts` file built from keys confirmed out of band on the console.
- **Modes:** `plan` (offline), `backup` (before/after `show running-config` and `show ip interface brief`), `validate` (VLANs, baseline, OSPF/BGP peers), `apply` (computes the delta and pushes only missing commands, hence idempotent; `--allow-aaa`, `--save`).
- **Baseline:** `aaa authentication login default local`, `ntp server 10.10.47.10`, `logging host 10.10.47.10`, `banner motd`.
- **Outputs:** `backups/<UTC run id>/<host>_{before,after}_backup.cfg`, `_interfaces.txt`, `results.json`; `logs/automation.log` including connection and authentication errors.
- **Evidence:** `Implementation/07-phase5-automation/evidence/` (§6.7).

---

## 6. Testing, verification and failover

### 6.1 Layer 2 and HSRP (`Implementation/01-phase2-campus/evidence/`)
| Check | Result |
|---|---|
| Port-channel | `Po1(SU)` with both members `(P)` on all six gateways |
| Spanning tree | Gateway 1 is root for every user VLAN; access switch root port `Gi0/0`, cost 4 |
| HSRP | Gateway 1 active and gateway 2 standby for every IPv4 and IPv6 group at all sites |
| Clients | Virtual gateway, both physical gateways and the edge loopback reachable with 0 % loss |
| IPv6 | Clients autoconfigure `2001:db8:<site>:<vlan>::/64` addresses with default route via `fe80::1` |

### 6.2 Underlay (`Implementation/02-phase3-underlay/evidence/`)
| Check | Result |
|---|---|
| OSPF adjacencies | Each edge: two FULL (OSPFv2) and two FULL (OSPFv3); each gateway: one and one |
| Loopback reachability | 36/36 successful (18 directed pairs × IPv4/IPv6), sourced from Loopback0 |
| Service route | HQ-EDGE1: `O 10.10.47.0/24 [110/11]` |
| Central DHCP/DNS | HQ-PC lease `10.10.0.169/24`, router `10.10.0.1`, DNS `10.10.47.10`, domain `tvi.test`; `svc.tvi.test` resolved over UDP, TCP and the system resolver |

### 6.3 WAN (`Implementation/03-*/evidence/`, `Implementation/04-*/evidence/`)
| Check | Result |
|---|---|
| Transport BGP | Seven sessions Established; provider tables contain public transport prefixes only |
| IPsec | Four IKEv2 SAs `READY`, four sessions `UA`; 8/8 inner IPv4/IPv6 pings at 100 %; encapsulation counters +40 per tunnel after 40 test packets; ESP only on the provider link |
| Overlay | Eight sessions (4 IPv4, 4 IPv6), five prefixes each; 15 BGP sessions in total |
| Inter-site path | DN → HN: DN-GW1 → DN-EDGE1 → T03 → HQ-EDGE1 → T01 → HN-EDGE1 → HN-GW1 → HN-PC |
| Branch DHCP across the WAN | HN-PC `10.20.0.168`, DN-PC `10.30.0.167` |

### 6.4 Security (`Implementation/05-phase4c-nat-security/evidence/`)
| Flow | Guest | IoT |
|---|---|---|
| DHCP; DNS to HQ-SVC | permitted | permitted |
| ICMP / HTTP to the Internet | permitted | denied |
| SSH to the Internet | denied | — |
| Internal hosts (HQ-PC, DN-PC), HQ-SVC beyond DNS | denied | denied |
| Gateway virtual IP, loopbacks | denied | denied |

| Test | Result |
|---|---|
| ARP from an unbound source address | 100 % blocked; DAI drop counter 0 → 2; `%SW_DAI-4-DHCP_SNOOPING_DENY: Invalid ARPs` |
| DHCP server messages from a client port | 5/5 DHCPOFFER dropped (`%DHCP_SNOOPING-5-DHCP_SNOOPING_UNTRUSTED_PORT`); none forwarded to the uplink |
| NAT | INET-PC observes the public source `192.0.2.5`; HQ-SVC observes the original private source over the tunnel |

### 6.5 Failover
| Scenario | Fault injected | Measured outage | Evidence |
|---|---|---|---|
| Gateway SVI failure | `shutdown` VLAN 20 SVI on HN-GW1 | 5.4 s; restoration by preemption 0.2 s | `Implementation/01-phase2-campus/evidence/HN-PC-hsrp-failover-ping.txt` |
| Gateway uplink failure | `shutdown` Gi0/3 on HN-GW1 (tracking) | 2.8 s; restoration without loss | `Implementation/02-phase3-underlay/evidence/HN-PC-tracking-ping.txt` |
| Primary provider failure at HN (inter-site) | `shutdown` Gi0/2 on HN-EDGE1 | 25 s (bounded by the 30 s BGP hold time at the hub); restoration without loss | `Implementation/04-phase4b-ipsec-overlay/evidence/HN-PC-wan-failover-ping.txt` |
| Primary provider failure at HN (Internet) | as above | no loss; translation via `198.51.100.5` | `Implementation/05-phase4c-nat-security/evidence/HN-PC-internet-via-isp2.txt` |

Method: the client sends five echo requests per second (`ping -D -i 0.2`); the outage equals the number of missing sequence numbers × 0.2 s. All scenarios converge well within the three-minute demonstration target.

### 6.6 Quality of service (`Implementation/06-phase5-qos/evidence/runs/`)
Voice: 64 kbps (50 packets/s × 160 B payload). Background: about 900 kbps (86 packets/s × 1,300 B). Direction HN → HQ through ISP1; three runs per scenario.

| Scenario | Voice loss | Voice jitter | Background loss |
|---|---|---|---|
| A — no congestion | 0 % (×3) | 3.9–6.1 ms | — |
| B — shaper without LLQ | 56.8–62.2 % | 13–18 ms | 56–61 % |
| C — shaper with LLQ/CBWFQ | 0 % (×3) | 3.3–5.4 ms | 86–89 % |

Access-layer uplink output drops were zero in all nine runs, confirming the WAN shaper as the only congestion point. With LLQ, the voice flow is fully protected and achieves jitter equal to the uncongested case, while the excess load is absorbed by the background class.

### 6.7 Automation (`Implementation/07-phase5-automation/evidence/`)
| Operation | Result |
|---|---|
| `backup`, 12 devices | 12/12 PASS |
| `apply --allow-aaa --save`, HQ-GW1 | PASS, `changed=True`, `saved=True` |
| `apply`, second run | PASS, `changed=False` (idempotent) |
| `validate`, HQ-GW1 | PASS |
| `apply`, remaining 8 campus switches | 8/8 PASS |
| Before/after diff | Exactly four added lines: AAA default method, syslog host, MOTD banner, NTP server |
| NTP and syslog | `*~10.10.47.10 st 8` (system peer); HQ-SVC stores logs from nine sources |
| Host-key verification | 12/12 network keys identical to console keys |

### 6.8 End-to-end verification (`Implementation/08-final-e2e/end-to-end.txt`)
Ping matrix between HQ-PC, HN-PC and DN-PC, and from each to HQ-SVC and INET-PC: 15/15 at 0 % loss. Da Nang reaches the Internet directly through its local ISP1 link (`192.0.2.10`).

---

## 7. Engineering considerations and resolutions

The following technical considerations were identified during deployment; each is resolved in the final configuration and verified by the evidence above. They form the basis of the report's "Challenges and solutions" section.

1. **Preemption of the standby gateway.** Uplink tracking only reduces the priority of the active gateway; the standby gateway must preempt without delay for the takeover to be immediate. The configuration assigns `preempt` (no delay) to gateway 2 and `preempt delay minimum 30` to gateway 1, giving a 2.8 s takeover and a controlled return after routing convergence.
2. **Ordering of OSPFv3 interface commands.** IOS accepts `no passive-interface` under `ipv6 router ospf` only for interfaces on which IPv6 is already enabled. The edge configuration therefore issues the OSPFv3 passive-interface exceptions after the interface definitions.
3. **Equal-cost return paths and inbound ACLs.** Both gateways advertise each user subnet, so the edge load-balances DHCP relay replies across them; a reply addressed to one gateway may arrive through the other and enter the first gateway's SVI. The Guest and IoT ACLs explicitly permit relay replies from HQ-SVC.
4. **Fragment-aware QoS classification.** Packets larger than the tunnel MTU (1400 bytes) are fragmented, and non-initial fragments match port-based ACL entries on Layer 3 information alone. Voice and video classification ACLs therefore start with `deny ip any any fragments`, and measurement traffic is sized below the tunnel MTU.
5. **Measurement in a software emulator.** The emulated access switches forward about 1.3 Mbps. QoS rates were dimensioned below this capacity, and access-uplink drop counters were recorded in every run to establish that congestion occurs only at the WAN shaper.
6. **Measurement tooling under congestion.** A dedicated UDP probe (`Implementation/tools/udp_probe.py`) with per-packet sequence numbers and timestamps computes loss and RFC 3550 jitter without a TCP control channel, so measurements remain valid when the queue is saturated.
7. **SSH interoperability with IOS 15.** The IOS images offer only SHA-1 key exchange. The automation controller uses paramiko 3.4.1, which supports `diffie-hellman-group14-sha1`; device host keys are enrolled only after matching the key displayed on the console.
8. **Interface naming on IOSv.** IOSv numbers its interfaces `Gi0/0`–`Gi0/7` in a single slot; the fifth provider port of ISP1 (L38) is `Gi0/4`.
9. **Emulation host.** Nested virtualization requires Hyper-V and virtualization-based security to be disabled on the Windows host. EVE-NG bridges flood every frame (ageing time 0), so management access to the Linux hosts is isolated from the switch ports with static ARP and `ebtables` rules.

### Presentation guidance (formatting criterion)
- Single PDF with table of contents, page numbers, numbered headings and captioned figures and tables.
- For each technology: rationale, the essential configuration (five to ten lines taken from `Configurations/`), and a screenshot of the verifying output.
- The assignment prohibits unedited AI-generated prose; the team should write the report in its own words.

---

## 8. Appendix: evidence index and demonstration plan

| Topic | File |
|---|---|
| Report figures (topology, CLI screenshots) with suggested captions | `docs/figures/README.md` |
| Diagram exports (PNG per page, combined PDF) | `Baseline/Phase1/Design/Topology/export/` |
| Final device configuration | `Configurations/<Site>_Startup_Configs/<host>.cfg` |
| Automation backups (all runs) and log | `Implementation/07-phase5-automation/evidence/backups/`, `evidence/logs/automation.log` |
| EtherChannel, spanning tree, HSRP | `Implementation/01-phase2-campus/evidence/<host>.txt` |
| OSPF adjacencies and routes, loopback tests | `Implementation/02-phase3-underlay/evidence/` |
| DHCP lease and DNS | `Implementation/02-phase3-underlay/evidence/HQ-PC-dhcp-dns.txt`, `Implementation/04-phase4b-ipsec-overlay/evidence/branch-dhcp.txt` |
| Transport BGP | `Implementation/03-phase4a-transport/evidence/<host>.txt` |
| IKEv2 SAs, ESP capture, counters | `Implementation/04-phase4b-ipsec-overlay/evidence/` |
| NAT translations | `Implementation/05-phase4c-nat-security/evidence/HN-EDGE1.txt`, `nat-endpoint-tests.txt` |
| Guest/IoT access control | `Implementation/05-phase4c-nat-security/evidence/guest-vlan70-probe.txt`, `iot-vlan50-probe.txt` |
| DAI and DHCP snooping logs | `Implementation/05-phase4c-nat-security/evidence/HN-ASW1-l2sec-after.txt` |
| QoS counters and results | `Implementation/06-phase5-qos/evidence/runs/` |
| Automation output, diff, log | `Implementation/07-phase5-automation/evidence/` |
| End-to-end ping and traceroute | `Implementation/08-final-e2e/end-to-end.txt` |
| Build procedure | `docs/RUNBOOK.md`, `Implementation/00-lab-setup/README.md` |
| Scope | `docs/SCOPE.md` |

### Demonstration plan (15 minutes)
1. On HQ-EDGE1: `show standby brief` (gateway), `show ip ospf neighbor`, `show bgp ipv4 unicast summary`, `show crypto session`.
2. From HN-PC: `ping 10.10.47.10`, `traceroute 10.30.0.167`, `ping 203.0.113.6`.
3. Failover: on HN-PC run `ping -D -i 0.2 10.20.250.3` while shutting down Gi0/3 on HN-GW1 (about 3 s outage).
4. Automation on HQ-AUTO: `python3 Automation/auto_provision.py apply --target HQ-GW1 --yes`, reporting `changed=False`.
