# 01 — Phase 2: Campus switching and gateway redundancy (Steps 3–4)

Scope: the nine campus switches — `HQ/HN/DN-GW1`, `-GW2` and `-ASW1`.

## Configuration applied
| File | Devices |
|---|---|
| `Baseline/Phase2/Configurations/Phase2/Campus/<host>.cfg` | 9 switches |
| `Baseline/Phase2/Configurations/Phase2/IPv6-FHRP/<host>.cfg` | 6 gateways |

All files were applied with `tools/ios_console.py apply` without rejected commands and saved with `write memory`. Conformance of the running configuration to the files was confirmed line by line with `tools/audit.py`.

## Design
- **VLANs:** HQ 10/40/50/60/70/80/99; HN 20/50/60/70/99; DN 30/50/60/70/99. VLAN 998 is the unused native VLAN; VLAN 999 is the blackhole VLAN of unused ports, which are shut down.
- **Trunks (802.1Q):** native VLAN 998, explicit allowed list, `switchport nonegotiate`. The access switch has two independent uplinks, one to each gateway.
- **EtherChannel:** Po1 between gateway 1 and gateway 2, two members, LACP `mode active`.
- **Spanning tree:** Rapid-PVST+. Gateway 1 priority 24576 (root bridge for all user VLANs); gateway 2 priority 28672 (secondary root). The access switch forwards on `Gi0/0` towards gateway 1 and blocks `Gi0/1`. Client ports use `portfast` and `bpduguard`.
- **HSRP version 2:** gateway 1 priority 110 (`preempt delay minimum 30`), gateway 2 priority 100 (`preempt`, no delay). Virtual IP `.1`, gateway 1 `.2`, gateway 2 `.3`. IPv6 groups `10<vlan>` with virtual link-local address `FE80::1`. Gateway 2 preempts immediately so that a degraded gateway 1 (see uplink tracking in Phase 3) is replaced without delay; gateway 1 regains the active role 30 s after recovery.
- **DHCP relay:** `ip helper-address 10.10.47.10` on every user SVI (VLANs 80 and 99 are statically addressed).

## Verification (`evidence/`)
| Check | Command | Result |
|---|---|---|
| Port-channel | `show etherchannel summary` | `Po1(SU) LACP Gi0/0(P) Gi0/1(P)` on all six gateways |
| Trunks | `show interfaces trunk` | Native VLAN 998, allowed lists as designed, trunking on all access and gateway uplinks |
| Root bridge | `show spanning-tree root` | Root of every user VLAN is gateway 1 (`5000.0001.0000` at HQ); access root port `Gi0/0`, cost 4 |
| HSRP | `show standby brief` | Gateway 1 active, gateway 2 standby for every IPv4 and IPv6 group at all three sites |
| Clients | `*-PC-baseline.txt` | Virtual gateway, both physical gateways and the edge loopback reachable with 0 % loss at HQ, HN and DN |
| IPv6 | `HN-PC-baseline.txt` | SLAAC address in `2001:db8:<site>:<vlan>::/64`; default route `via fe80::1` (HSRPv6 virtual gateway); IPv6 forwarding through the virtual gateway at 0 % loss |

### HSRP failover (HN, VLAN 20)
HN-PC sent five echo requests per second to `10.20.250.3`. The VLAN 20 SVI of HN-GW1 was shut down and re-enabled after 17 s.

| Event | Outage |
|---|---|
| Active gateway loses its SVI; HN-GW2 becomes active | 27 packets = 5.4 s |
| HN-GW1 recovers and preempts after 30 s | 1 packet = 0.2 s |

Timestamped trace: `evidence/HN-PC-hsrp-failover-ping.txt` (`ping -D`).

## Notes
- The virtual IPv6 gateway forwards traffic but does not answer echo requests addressed to `FE80::1` itself; IPv6 reachability is therefore verified with destinations beyond the gateway.
- VLAN 1 carries no traffic; every port belongs to a designed VLAN or to VLAN 999.

## Reproduction
```bash
# on the EVE-NG host
python3 /root/ios_console.py 32769 apply Baseline/Phase2/Configurations/Phase2/Campus/HQ-GW1.cfg
/root/ev.sh /root/evidence/phase2 "HQ-GW1 HQ-GW2 HQ-ASW1" "show etherchannel summary" "show standby brief"
```
