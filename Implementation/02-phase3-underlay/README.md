# 02 — Phase 3: OSPF underlay, uplink tracking, central services (Steps 4–5)

Scope: six gateways and three edge routers; HQ-SVC (central DHCP/DNS).

## Configuration applied
| File | Devices |
|---|---|
| `Baseline/Phase3/Configurations/Phase3/Underlay/<host>.cfg` | 6 gateways, 3 edge routers |
| `Baseline/Phase3/Configurations/Phase3/Tracking/<host>.cfg` | 6 gateways (applied once the gateway uplinks were up) |
| `Baseline/Phase3/Configurations/Phase3/Tracking-IPv6/<host>.cfg` | 6 gateways |
| `Baseline/Phase2/Services/HQ-SVC/` | HQ-SVC (dnsmasq, netplan) |

All files were applied without rejected commands; the configuration of the twelve Cisco devices was saved with `write memory`.

## Design
- OSPF process 10, area 0, for IPv4 (OSPFv2) and IPv6 (OSPFv3); router ID equal to Loopback0.
- Gateway–edge links: IPv4 `/31`, IPv6 `/127`, `network point-to-point`, cost 10.
- `passive-interface default`; only the gateway–edge links form adjacencies. User SVIs and VLAN 80 are advertised as passive interfaces.
- On the edge routers the OSPFv3 `no passive-interface` statements follow the interface definitions, because IOS applies them only to interfaces on which IPv6 is already enabled.
- Uplink tracking: `track 10 interface GigabitEthernet0/3 line-protocol`; every HSRP group on gateway 1 uses `track 10 decrement 20`, lowering its priority from 110 to 90, below gateway 2 (100).

## Verification (`evidence/`)
| Acceptance gate | Result |
|---|---|
| Each edge has two FULL adjacencies, each gateway one, per address family | Edges: OSPFv2 2 / OSPFv3 2; gateways: OSPFv2 1 / OSPFv3 1 |
| 18 directed intra-site loopback pairs, sourced from Loopback0 | 36/36 successful at 100 % (18 IPv4 + 18 IPv6) — `loopback-*.txt` |
| VLAN 80 passive on the HQ gateways; `10.10.47.0/24` on HQ-EDGE1 | `O 10.10.47.0/24 [110/11]` on HQ-EDGE1 |
| No WAN or provider routes in the underlay | Routing tables contain intra-site OSPF routes only |

### Central DHCP and DNS through the relay (`HQ-PC-dhcp-dns.txt`, `HQ-SVC-dnsmasq.txt`)
- HQ-PC (VLAN 10) obtains `10.10.0.169/24`, router `10.10.0.1`, DNS `10.10.47.10`, domain `tvi.test`.
- dnsmasq log: `DHCPOFFER/DHCPACK(ens3) 10.10.0.169 ... HQ-PC`, received through the HQ gateway relay.
- `dig @10.10.47.10 svc.tvi.test` over UDP and TCP, and the system resolver, return `10.10.47.10`.
- HQ-PC reaches `10.10.0.1`, `10.10.47.10` and `10.10.250.3` with 0 % loss.

### Uplink tracking (`HN-PC-tracking-ping.txt`)
HN-PC sent five echo requests per second to the HN-EDGE1 loopback while Gi0/3 of HN-GW1 was shut down and later re-enabled.

| Event | Outage |
|---|---|
| HN-GW1 loses its uplink; priority 110 → 90; HN-GW2 becomes active for groups 20 and 1020 | 14 packets = 2.8 s |
| Uplink restored; HN-GW1 preempts after 30 s | 0 packets |

## Notes
- HQ-ASW1 and HQ-SVC are single-homed in the lab topology.
- Branch clients obtain DHCP leases once the WAN overlay is operational (Phase 4b).
