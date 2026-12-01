# 05 — Phase 4c: NAT, Guest/IoT access control, DHCP snooping, DAI (Step 7)

Scope: `CLI-Reference/04f-nat` (3 edge routers), `04g-guest-iot-ACL` (6 gateways), `04h-snooping` and `04i-DAI-after-bindings` (3 access switches), in the order of `docs/RUNBOOK.md` §4.

## Configuration applied
| Step | Devices | Result |
|---|---|---|
| NAT/PAT (04f) | 3 edges | Applied without rejected commands |
| Guest/IoT ACLs (04g) | 6 gateways | Applied without rejected commands |
| DHCP snooping and port security (04h) | 3 access switches | Applied without rejected commands |
| DAI (04i), after the snooping bindings were established | 3 access switches | Applied without rejected commands |
| `write memory` | 14 Cisco devices | OK |

## Design
- **NAT:** each edge translates the VLANs permitted to reach the Internet (the site's corporate VLAN and Guest; at HQ, Executive, Corporate and Guest) when the destination is the Internet prefix `203.0.113.4/30`, using the address of the provider interface in use (`route-map PAT-ISP1/PAT-ISP2 ... match interface`). Inter-site traffic travels through the tunnels without translation. Every site breaks out to the Internet locally.
- **Guest (VLAN 70):** DHCP, DNS to HQ-SVC, and ICMP echo/HTTP/HTTPS to the Internet are permitted; all internal destinations, including the virtual gateway, are denied. IPv6: only ND, RA and HSRPv6.
- **IoT (VLAN 50):** DHCP and DNS to HQ-SVC only.
- **DHCP relay replies:** both ACLs permit `udp host 10.10.47.10 eq bootps` to the VLAN subnet. Both gateways advertise each user subnet, so the edge load-balances relay replies; a reply addressed to one gateway may reach it through the peer gateway and enter its SVI.
- **DHCP snooping:** user VLANs; uplinks `Gi0/0`, `Gi0/1` trusted; client ports untrusted with a 15 pps rate limit; `no ip dhcp snooping information option` (the relay is the gateway).
- **Port security:** one MAC address per client port, `violation restrict`.
- **DAI:** same VLANs as DHCP snooping; uplinks trusted; ARP validated against the bindings.

## Verification (`evidence/`)
### NAT
| Check | Result |
|---|---|
| HQ-PC, HN-PC, DN-PC → INET-PC | 0 % loss; traceroute exits through each site's own ISP1 link (`192.0.2.2`, `.6`, `.10`) |
| Source seen by INET-PC | `192.0.2.5` (HN-EDGE1 ISP1 address) |
| `show ip nat translations` | `icmp 192.0.2.5:22 10.20.0.168:22 203.0.113.6:22 ...` |
| Inter-site traffic not translated | HQ-SVC observes source `10.20.0.168` for HN-PC traffic through the tunnel |
| Loss of ISP1 at HN | Internet access continues through ISP2 (`198.51.100.6 → 203.0.113.1 → 203.0.113.6`), translated to `198.51.100.5`, 0 % loss |

### Access control
HN-PC was placed in VLAN 70 and then in VLAN 50, obtaining a new lease each time (`tools/acl_probe.sh`).

| Flow | Guest (10.20.32.168) | IoT (10.20.14.168) |
|---|---|---|
| DHCP lease | obtained | obtained |
| DNS to 10.10.47.10 | permitted | permitted |
| Ping / HTTP to the Internet (203.0.113.6) | permitted / permitted | denied / denied |
| SSH to the Internet | denied | — |
| HQ-PC, DN-PC (internal) | denied | denied |
| Ping and SSH to HQ-SVC | denied | denied |
| Virtual gateway, edge loopback | denied | denied |

The counters of `show ip access-lists HN-GUEST-IN` match each flow (HSRP, DHCP, DNS, echo, www, deny).

### DHCP snooping, port security, DAI
| Check | Result |
|---|---|
| Bindings | Each access switch holds the client binding: MAC, leased IP, VLAN, `Gi0/2` |
| Port security | Secure MAC equals the client MAC (`0254.5649.xx10`) |
| Legitimate clients after DAI | All three clients reach their gateway and the other sites with 0 % loss |
| **ARP from an unbound address** (HN-PC using `10.20.0.250`) | 100 % loss; `%SW_DAI-4-DHCP_SNOOPING_DENY: Invalid ARPs ... 10.20.0.250`; DAI drop counter 0 → 2 |
| **DHCP server messages from a client port** (five DHCPOFFER, `tools/rogue_offer.py`) | `Packets Dropped From untrusted ports` 0 → 5; `%DHCP_SNOOPING-5-DHCP_SNOOPING_UNTRUSTED_PORT ... DHCPOFFER`; none forwarded to the uplink |

## Notes
- The Guest/IoT ACLs are stateless inbound filters on the gateway SVIs. The full zone policy for Corporate, Voice and Management is specified in `Baseline/Phase1/Design/security-policy.md`.
- The test-access path of the EVE-NG host is isolated from the switch ports (`../00-lab-setup/README.md`), so it does not interact with port security or DAI.
