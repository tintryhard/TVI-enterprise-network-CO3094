# TechViet Innovations (TVI) — Enterprise Network Design and Implementation

Course project for **Computer Networking (CO3094)**. The project designs and implements a multi-site enterprise network for the fictitious company TechViet Innovations, comprising the headquarters (**HQ**, Ho Chi Minh City), the R&D campus in **Hanoi (HN)** and the logistics hub in **Da Nang (DN)**. The network is emulated in **EVE-NG** with Cisco IOSv/IOSv-L2 devices and Ubuntu end hosts.

The repository contains two layers:

1. **Design package** (`Baseline/`, `Build/`, `CLI-Reference/`, `Acceptance/`): requirements, topology, addressing plan and per-phase device configuration.
2. **Implementation** (`Implementation/`, `Configurations/`): every phase as deployed on the lab, with verification evidence (CLI output, packet captures, measurements) and the configuration exported from each device.

> **Report authors:** start with [`docs/REPORT-BASIS.md`](docs/REPORT-BASIS.md). It consolidates the technical content, measured results and evidence references, organised by the seven criteria of the report rubric.

---

## 1. Results at a glance

| Assignment step | Implemented and verified |
|---|---|
| 1 · Logical topology | draw.io design (production and lab views); EVE-NG lab with 20 nodes and 31 physical links |
| 2 · IP addressing | Hierarchical IPv4 (`/16` per site, `/24` per VLAN) and IPv6 (`/48` per site, `/64` per VLAN) |
| 3 · Layer 2 and STP | 802.1Q trunks, LACP port-channels, Rapid-PVST+ with deterministic root placement, blackhole VLAN |
| 4 · FHRP and IP services | HSRPv2 for IPv4 and IPv6 with uplink tracking; centralised DHCP, DNS, NTP and syslog at HQ |
| 5 · Underlay routing | OSPFv2 and OSPFv3 in each site; full intra-site loopback reachability (36/36) |
| 6 · Overlay and WAN edge | eBGP to two ISPs; four GRE-over-IPsec (IKEv2) tunnels; IPv4/IPv6 overlay BGP |
| 7 · Security and hardening | Guest/IoT isolation ACLs, PAT with local Internet breakout, DHCP snooping, port security, DAI, SSHv2-only management |
| 8 · Quality of service | LLQ/CBWFQ; voice loss 0 % and jitter 3–5 ms under WAN congestion |
| 9 · Network automation | Python/Netmiko provisioning: inventory-driven backup, AAA/NTP/syslog/banner baseline, idempotent re-runs |
| 10 · Testing and documentation | End-to-end reachability matrix, failover measurements and per-phase documentation |

Measured convergence: gateway failure 5.4 s; gateway uplink failure 2.8 s; loss of the primary ISP at a branch 25 s for inter-site traffic and no loss for Internet traffic.

## 2. Architecture

```
                         INET-PC (203.0.113.6)
                               |
              ISP1 (AS65100) ──────── ISP2 (AS65200)
              /      |      \          /     |     \
         HQ-EDGE1  HN-EDGE1  DN-EDGE1   (every edge connects to both ISPs)
         AS65010   AS65020   AS65030
            ║  GRE/IPsec tunnels T01–T04 (hub-and-spoke, HQ as hub)
        ┌───┴───┐   ┌───┴───┐   ┌───┴───┐
     HQ-GW1  HQ-GW2  HN-GW1 HN-GW2  DN-GW1 DN-GW2   ← L3 switches: HSRP, OSPF
        └─Po1─┘      └─Po1─┘      └─Po1─┘
        HQ-ASW1      HN-ASW1      DN-ASW1           ← access switches
     │    │    │         │            │
  HQ-PC HQ-SVC HQ-AUTO HN-PC        DN-PC           ← Ubuntu 22.04 hosts
```

- **Campus:** collapsed core per site. Two gateways (IOSv-L2) share HSRP and OSPF; one access switch has independent trunk uplinks to both gateways; the gateways are joined by an LACP port-channel.
- **Underlay:** one OSPF domain per site (process 10, area 0) on `/31` and `/127` point-to-point links; no IGP adjacency crosses the WAN.
- **WAN:** each edge router (IOSv) runs transport eBGP with both providers. Private prefixes travel only inside encrypted GRE tunnels and are exchanged by overlay BGP, then redistributed into OSPF through prefix filters.
- **Shared services:** HQ-SVC (VLAN 80) provides DHCP for 13 scopes, DNS for `tvi.test`, NTP and syslog.
- **Internet access:** each site translates its own traffic to its local provider (local breakout).

## 3. Repository layout

```
.
├── README.md                     this page
├── docs/
│   ├── REPORT-BASIS.md           report content organised by rubric criterion
│   ├── figures/                  report figures: EVE-NG topology, CLI screenshots (with captions)
│   ├── RUNBOOK.md                phase-by-phase build procedure and acceptance gates
│   ├── SCOPE.md                  implemented scope and design-only components
│   └── RETURN-CHECKLIST.md       evidence hand-over checklist
│
├── Implementation/               deployment record (one README and evidence/ per phase)
│   ├── 00-lab-setup/             EVE-NG environment, images, Linux hosts, tooling
│   ├── 01-phase2-campus/         VLANs, trunks, LACP, STP, HSRP, DHCP relay
│   ├── 02-phase3-underlay/       OSPFv2/v3, HSRP tracking, central services
│   ├── 03-phase4a-transport/     eBGP with the providers
│   ├── 04-phase4b-ipsec-overlay/ IPsec tunnels, overlay BGP, redistribution
│   ├── 05-phase4c-nat-security/  NAT, access control, Layer 2 security
│   ├── 06-phase5-qos/            LLQ/CBWFQ and the congestion experiment
│   ├── 07-phase5-automation/     Netmiko provisioning, backup and validation
│   ├── 08-final-e2e/             end-to-end verification
│   └── tools/                    console, evidence-collection and measurement scripts
│
├── Configurations/               startup configurations of the 14 Cisco devices, grouped by site
│
├── Baseline/                     design package
│   ├── Phase1/Design/            requirements, architecture decisions, addressing, security policy, draw.io
│   ├── Phase2/                   campus and IPv6 FHRP configuration, HQ services
│   ├── Phase3/                   underlay and tracking configuration
│   ├── Phase4/                   WAN design tables
│   └── Phase5/Automation/        auto_provision.py, inventory.yaml, vlan-payload.yaml, unit tests
├── CLI-Reference/                Phase 4–5 configuration per device (transport, IPsec, BGP, NAT, ACL, QoS, management)
├── Build/                        node inventory, wiring plan, configuration index
├── Acceptance/                   test matrix and traceability
└── Tools/check_handoff.py        static consistency check of the design package
```

## 4. Lab environment

| Component | Value |
|---|---|
| Host | Windows 11, Intel i7-11800H (8C/16T), 32 GB RAM, VMware Workstation Pro with nested VT-x |
| Emulator | EVE-NG Community (Ubuntu 22.04), 8 vCPU, 23 GiB RAM |
| Switches | Cisco IOSv-L2 15.2 — 9 nodes (`*-GW1`, `*-GW2`, `*-ASW1`) |
| Routers | Cisco IOSv 15.9(3)M6 — 5 nodes (`*-EDGE1`, `ISP1`, `ISP2`) |
| Hosts | Ubuntu Server 22.04.5 — 6 nodes (`HQ-SVC`, `HQ-AUTO`, `HQ-PC`, `HN-PC`, `DN-PC`, `INET-PC`) |

Rebuild procedure: [`docs/RUNBOOK.md`](docs/RUNBOOK.md) for the phase order and [`Implementation/00-lab-setup/README.md`](Implementation/00-lab-setup/README.md) for host preparation and tooling.

## 5. Consistency checks

```bash
python3 Tools/check_handoff.py                                            # design package, no lab required
cd Baseline/Phase5 && python3 -m unittest discover -s Automation -p 'test_*.py' -v   # automation unit tests
```

## 6. Handling of secrets

The repository contains no credentials or keys. IPsec pre-shared keys and the management password exist only on the EVE-NG host; exported configurations show `<removed>` in their place. Placeholders such as `<T01_PSK>` and `<LOCAL_HQ_LEASE>` in `CLI-Reference/` are substituted locally at deployment time.

## 7. Academic integrity

The assignment permits AI assistance for syntax reference and debugging only, and requires every team member to be able to explain the entire configuration and code base during the oral defence. The rationale for each design choice is therefore documented in the phase READMEs.
