# 08 — End-to-end verification (Step 10)

Single verification pass with all phases deployed and every client using DHCP (`end-to-end.txt`).

| From \ To | HQ-PC 10.10.0.169 | HN-PC 10.20.0.168 | DN-PC 10.30.0.167 | HQ-SVC 10.10.47.10 | INET-PC 203.0.113.6 |
|---|---|---|---|---|---|
| HQ-PC | 0 % | 0 % | 0 % | 0 % | 0 % |
| HN-PC | 0 % | 0 % | 0 % | 0 % | 0 % |
| DN-PC | 0 % | 0 % | 0 % | 0 % | 0 % |

(packet loss over three echo requests per destination)

- **DN → HN:** `10.30.0.2` (DN-GW1) → `10.30.240.1` (DN-EDGE1) → `10.250.0.9` (T03 to HQ) → `10.250.0.2` (T01 to HN) → `10.20.240.0` (HN-GW1) → HN-PC.
- **DN → Internet:** directly through the local ISP1 link of Da Nang (`192.0.2.10`), without transiting HQ (local breakout with PAT).

Failover measurements are documented in the corresponding phases: HSRP (01), uplink tracking (02), loss of the primary provider (04, 05).
