# 00 — Lab environment and preparation

This section describes the emulation environment of the lab `TVI-Compact-20` and the preparation of its nodes. Network configuration is documented in the subsequent phases.

## Environment
| Component | Value |
|---|---|
| Hypervisor | VMware Workstation Pro on Windows 11, nested VT-x enabled (Hyper-V and virtualization-based security disabled) |
| EVE-NG | Community edition on Ubuntu 22.04; management address `192.168.40.128` (VMware NAT); 8 vCPU, 23 GiB RAM; KVM acceleration |
| Lab | `/opt/unetlab/labs/TVI-Compact-20.unl` — 20 nodes, 31 physical links (`Build/01-wiring.csv`) |
| Switches | `viosl2-152`: Cisco IOS vios_l2 15.2 — 9 nodes |
| Routers | `vios-159`: Cisco IOSv 15.9(3)M6 — 5 nodes |
| Hosts | `linux-ubuntu-2204`: Ubuntu Server 22.04.5 — 6 nodes |

## Linux hosts
All six hosts share one base image; each host has its own copy-on-write overlay in `/opt/unetlab/tmp/0/<lab-id>/<node-id>/`. Overlays are customised offline with `virt-customize` while the node is stopped:

- hostname; `/etc/machine-id` cleared so that every host generates a unique identifier (and therefore a unique DHCP client identifier);
- packages `iperf3`, `traceroute`;
- netplan file `/etc/netplan/99-tvi.yaml` (copies in [`linux-netplan/`](linux-netplan/));
- the lab public key for `root` (the private key exists only on the EVE-NG host, `/root/.ssh/lab_ep`).

| Host | Interface `ens3` | Function |
|---|---|---|
| HQ-SVC | 10.10.47.10/24 static, gateway 10.10.47.1 | DHCP, DNS, NTP, syslog — `Baseline/Phase2/Services/HQ-SVC/` |
| HQ-PC | DHCP (VLAN 10) | HQ client |
| HN-PC | DHCP (VLAN 20) | Hanoi client |
| DN-PC | DHCP (VLAN 30) | Da Nang client |
| INET-PC | 203.0.113.6/30, gateway 203.0.113.5 | Internet host behind ISP1 |
| HQ-AUTO | 10.10.46.20/24, gateway 10.10.46.1 (VLAN 99) | Automation controller |

IPv6 addresses on the clients are obtained by SLAAC from the gateways' router advertisements.

### Test-access path (not part of the design)
Each Linux host carries an additional address `198.18.<node-id>.1/24` on `ens3`. The EVE-NG host attaches `198.18.<node-id>.254/24` to the host's segment bridge on demand (`tools/ep.sh`), with a static ARP entry and an `ebtables` rule that confines this traffic to the host's own port. The range 198.18.0.0/15 (RFC 2544) is not routed and is never visible to the switches or routers; it replaces the VNC console for scripted access.

## Tooling (`../tools/`)
Scripts run on the EVE-NG host and reach the Cisco consoles through `telnet 127.0.0.1:<32768 + node-id>`. See [`../tools/README.md`](../tools/README.md).

Node identifiers: 1 HQ-GW1, 2 HQ-GW2, 3 HQ-ASW1, 4 HQ-EDGE1, 5 HN-GW1, 6 HN-GW2, 7 HN-ASW1, 8 HN-EDGE1, 9 DN-GW1, 10 DN-GW2, 11 DN-ASW1, 12 DN-EDGE1, 13 ISP1, 14 ISP2, 15 HQ-SVC, 16 HQ-PC, 17 HN-PC, 18 DN-PC, 19 INET-PC, 20 HQ-AUTO.

## Operational notes
- The EVE-NG *Wipe* action removes a node's overlay (configuration and installed packages).
- Nodes are started in batches; the complete lab uses about 17 GiB of guest memory.
- Every Cisco device configuration is saved with `write memory` at the end of each phase.
