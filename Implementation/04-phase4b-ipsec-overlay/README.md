# 04 — Phase 4b: IPsec tunnels, overlay BGP and redistribution (Step 6)

Scope: the three edge routers. Files: `CLI-Reference/04b-ipsec-SUBSTITUTE-PSK`, `04c-enable-tunnels`, `04d-overlay-BGP`, `04e-redistribution`.

## Configuration applied
| Step | Result |
|---|---|
| Four random pre-shared keys (`openssl rand -hex 16`), one per tunnel, identical at both ends | Stored only on the EVE-NG host (`/root/psk/`, mode 600); substituted copies in `/root/psk-cfg/`. Not present in the repository or the evidence. |
| 04b: IKEv2, IPsec profiles, GRE tunnels (administratively down) | Applied without rejected commands |
| 04c: tunnels enabled at both ends | Four tunnels up/up |
| 04d: eight overlay BGP sessions (four tunnels × IPv4/IPv6) | Applied without rejected commands |
| 04e: BGP into OSPF restricted to the `OSPF-IN-*` prefix lists, tag 65040, external type 1, metric 20 | Applied without rejected commands |
| Branch clients HN-PC, DN-PC configured for DHCP | `../00-lab-setup/linux-netplan/` |

## Design
| Tunnel | Endpoints | Provider | Inner IPv4 / IPv6 | Local preference |
|---|---|---|---|---|
| T01 Tunnel100 | HQ-EDGE1 ↔ HN-EDGE1 | ISP1 | 10.250.0.0/30, 2001:db8:250:1::/127 | 200 |
| T02 Tunnel101 | HQ-EDGE1 ↔ HN-EDGE1 | ISP2 | 10.250.0.4/30, 2001:db8:250:2::/127 | 100 |
| T03 Tunnel102 | HQ-EDGE1 ↔ DN-EDGE1 | ISP1 | 10.250.0.8/30, 2001:db8:250:3::/127 | 200 |
| T04 Tunnel103 | HQ-EDGE1 ↔ DN-EDGE1 | ISP2 | 10.250.0.12/30, 2001:db8:250:4::/127 | 100 |

- GRE over IPsec: IKEv2 (AES-CBC-256, SHA-256, DH group 14, pre-shared key); ESP AES-256 with SHA-256 HMAC in transport mode; `ip mtu 1400`.
- Each tunnel destination is pinned to its provider by a `/32` static route, with a Null0 route (distance 254) as fallback.
- Hub-and-spoke: HQ is the hub; traffic between HN and DN transits HQ. Each site advertises only its own VLAN prefixes (`<SITE>4/6 out`) and accepts only those of the other sites (`REMOTE-<SITE>4/6 in`).
- Private prefixes are carried exclusively inside the tunnels and are never visible to the providers.

## Verification (`evidence/`)
| Acceptance gate | Result |
|---|---|
| Four tunnels protected | `show crypto ikev2 sa`: four SAs `READY`; `show crypto session brief`: four sessions `UA` |
| Inner IPv4/IPv6 reachability | HQ-EDGE1 to the eight remote tunnel addresses: 8 × 20/20 (100 %) |
| Encryption counters | `pkts encaps` increased by 40 per tunnel after 40 test packets (`HQ-EDGE1-ipsec-before/after.txt`) |
| Encrypted capture | `L08-capture.txt`: only `ESP(spi=...)` between 192.0.2.1 and 192.0.2.5; no cleartext GRE |
| Eight overlay sessions per address family (15 BGP sessions with transport) | HQ-EDGE1: four IPv4 and four IPv6 overlay sessions, five prefixes received on each |
| Routes in both directions | HN-GW1, DN-GW1, HQ-GW1 hold `O E1` routes for every remote VLAN and `203.0.113.4/30`; IPv6 `OE1 ... tag 65040` |
| Inter-site reachability | HN-PC → HQ-PC, HQ-SVC, DN-PC and DN-PC → HQ, HN with 0 % loss. Path DN → HN: DN-EDGE1 → T03 → HQ-EDGE1 → T01 → HN-EDGE1 |
| Branch DHCP across the WAN | HN-PC `10.20.0.168`, DN-PC `10.30.0.167`, DNS `10.10.47.10`, `svc.tvi.test` resolved (`branch-dhcp.txt`) |

### Loss of the primary provider at HN (`HN-PC-wan-failover-ping.txt`)
`Gi0/2` (ISP1) of HN-EDGE1 was shut down while HN-PC sent five echo requests per second to HQ-SVC, and re-enabled 53 s later.
- During the failure: Tunnel100 `up/down`, BGP neighbour `10.250.0.1` Idle, route `10.10.47.0/24` via Tunnel101 (ISP2).
- Outage: 25 s, bounded by the 30 s BGP hold time at the hub, which detects the loss of the remote tunnel endpoint. Restoration: no loss.
- GRE keepalives or BFD on the tunnels would reduce the detection time at the hub.

## Notes
- Edge loopbacks of the branches are exported across the WAN only for management (Phase 5, `05-management-REVIEW`).
- SD-WAN concepts (transport independence, encrypted overlay, path preference) are realised with IPsec and BGP.
