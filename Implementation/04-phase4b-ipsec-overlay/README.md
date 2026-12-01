# 04 — Phase 4b: IPsec, overlay BGP, redistribution (Step 6 của đề)

Áp dụng trên 3 EDGE: `CLI-Reference/04b-ipsec-SUBSTITUTE-PSK`, `04c-enable-tunnels`, `04d-overlay-BGP`, `04e-redistribution`.

## Đã làm
| Bước | Kết quả |
|---|---|
| Sinh 4 PSK ngẫu nhiên (`openssl rand -hex 16`), mỗi tunnel một khóa, cùng khóa ở hai đầu | chỉ lưu trên EVE host `/root/psk/` (quyền 600); file đã thay khóa ở `/root/psk-cfg/`. **Không có trong repo, không có trong evidence.** |
| Nạp 04b (IKEv2 + IPsec profile + GRE tunnel ở trạng thái shutdown) | 0 lỗi CLI trên 3 EDGE |
| Nạp 04c (`no shutdown` 4 tunnel, hai đầu) | 4 tunnel up/up |
| Nạp 04d (8 phiên overlay BGP: 4 tunnel × IPv4/IPv6) | 0 lỗi |
| Nạp 04e (BGP → OSPF, chỉ các prefix trong `OSPF-IN-*`, tag 65040, E1 metric 20) | 0 lỗi |
| Chuyển HN-PC, DN-PC sang DHCP | `../00-lab-setup/linux-netplan/` đã cập nhật |
| `write memory` | 3 EDGE |

## Thiết kế
| Tunnel | Hai đầu | Qua | Inner IPv4 / IPv6 | LocPref |
|---|---|---|---|---|
| T01 Tunnel100 | HQ-EDGE1 ↔ HN-EDGE1 | ISP1 | 10.250.0.0/30, 2001:db8:250:1::/127 | 200 |
| T02 Tunnel101 | HQ-EDGE1 ↔ HN-EDGE1 | ISP2 | 10.250.0.4/30, 2001:db8:250:2::/127 | 100 |
| T03 Tunnel102 | HQ-EDGE1 ↔ DN-EDGE1 | ISP1 | 10.250.0.8/30, 2001:db8:250:3::/127 | 200 |
| T04 Tunnel103 | HQ-EDGE1 ↔ DN-EDGE1 | ISP2 | 10.250.0.12/30, 2001:db8:250:4::/127 | 100 |

- GRE over IPsec: IKEv2 (AES-CBC-256, SHA256, DH group 14, PSK), ESP AES-256 + SHA256-HMAC, transport mode; `ip mtu 1400`.
- Mỗi tunnel có route pin `/32` tới đầu xa qua đúng ISP (và Null0 254 dự phòng) để tunnel không đi nhầm ISP.
- Hub-and-spoke: HQ là hub; HN ↔ DN đi qua HQ. Mỗi site chỉ quảng bá VLAN của mình (`<SITE>4/6 out`) và chỉ nhận VLAN của site khác (`REMOTE-<SITE>4/6 in`).
- Mạng private chỉ đi trong tunnel; ISP không bao giờ thấy chúng.

## Kết quả kiểm tra (`evidence/`)
| Gate (RUNBOOK 4.2–4.3) | Kết quả |
|---|---|
| 4 tunnel protected | `show crypto ikev2 sa`: 4 SA `READY`; `show crypto session brief`: 4 phiên `UA` |
| Ping inner IPv4/IPv6 | HQ-EDGE1 → 8 địa chỉ đầu xa: 8 × 20/20 (100%) |
| SA counters tăng | `pkts encaps` mỗi tunnel +40 sau 40 gói ping (`HQ-EDGE1-ipsec-before/after.txt`) |
| Capture ESP | `L08-capture.txt`: chỉ thấy `ESP(spi=...)` giữa 192.0.2.1 ↔ 192.0.2.5, không có GRE cleartext |
| 8 phiên overlay theo AF (+ 7 transport = 15) | HQ-EDGE1: 4 IPv4 + 4 IPv6 overlay, mỗi phiên nhận 5 prefix |
| Route hai chiều | HN-GW1/DN-GW1/HQ-GW1 có `O E1` của mọi VLAN site khác + `203.0.113.4/30`, IPv6 `OE1 ... tag 65040` |
| Inter-site | HN-PC → HQ-PC, HQ-SVC, DN-PC; DN-PC → HQ, HN: 0% mất gói. DN → HN đi DN-EDGE1 → T03 → HQ-EDGE1 → T01 → HN-EDGE1 |
| DHCP chi nhánh qua WAN | HN-PC `10.20.0.168`, DN-PC `10.30.0.167`, DNS `10.10.47.10`, `svc.tvi.test` phân giải được (`branch-dhcp.txt`) |

### Thử mất ISP1 ở HN (`HN-PC-wan-failover-ping.txt`)
Shutdown `Gi0/2` (ISP1) trên HN-EDGE1 trong khi HN-PC ping liên tục 5 gói/s tới HQ-SVC; 53 s sau `no shutdown`.
- Lúc đứt: Tunnel100 `up/down`, phiên BGP `10.250.0.1` Idle, route `10.10.47.0/24` chuyển sang Tunnel101 (ISP2).
- Gián đoạn: **~25 s** (seq 45 → 170). Khi ISP1 hồi phục: **0** gói mất.
- Lý do 25 s: HN biết ngay (cổng xuống), nhưng HQ-EDGE1 vẫn thấy Tunnel100 up (GRE không keepalive) nên chiều về vẫn đi tunnel chết cho tới khi hết BGP hold timer (30 s, `timers 10 30`). Có thể rút ngắn bằng GRE `keepalive` hoặc BFD trên tunnel; chưa áp dụng.

## Hạn chế
- Loopback của EDGE chi nhánh không được quảng bá qua WAN (đúng thiết kế); phần quản trị ở Phase 5 (`05-management-REVIEW`).
- Không có SD-WAN/MPLS thật; đây là GRE/IPsec + BGP mô phỏng.
