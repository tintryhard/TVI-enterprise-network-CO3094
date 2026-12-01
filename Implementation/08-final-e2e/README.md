# 08 — Kiểm thử đầu-cuối cuối cùng (Step 10)

Một lượt kiểm tra sau khi toàn bộ Phase 2–5 đã áp dụng, mọi PC dùng DHCP (`end-to-end.txt`).

| Từ \ Tới | HQ-PC 10.10.0.169 | HN-PC 10.20.0.168 | DN-PC 10.30.0.167 | HQ-SVC 10.10.47.10 | INET-PC 203.0.113.6 |
|---|---|---|---|---|---|
| HQ-PC | 0% | 0% | 0% | 0% | 0% |
| HN-PC | 0% | 0% | 0% | 0% | 0% |
| DN-PC | 0% | 0% | 0% | 0% | 0% |

- DN → HN: `10.30.0.2` (DN-GW1) → `10.30.240.1` (DN-EDGE1) → `10.250.0.9` (T03 tới HQ) → `10.250.0.2` (T01 tới HN) → `10.20.240.0` (HN-GW1) → HN-PC.
- DN → Internet: ra thẳng ISP1 của DN (`192.0.2.10`), không vòng qua HQ (PAT local breakout).

Các phép thử failover đã ghi ở từng phase: HSRP (01), tracking uplink (02), mất ISP1 (04, 05).
