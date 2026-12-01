# 03 — Phase 4a: Transport eBGP với hai ISP (Step 6 của đề, phần ISP)

Áp dụng `CLI-Reference/04a-transport/` cho ISP1 (AS 65100), ISP2 (AS 65200) và 3 EDGE (HQ 65010, HN 65020, DN 65030). Nối các link L08/09, L17/18, L26/27, L37, L38.

## Đã làm
| Bước | Kết quả |
|---|---|
| Bật ISP1, ISP2; kiểm tra tên cổng thật bằng `show ip interface brief` | vIOS-L3 chỉ có `Gi0/0`–`Gi0/7` (một slot) |
| **Sửa repo:** cổng thứ 5 của ISP1 (P05, L38 tới INET-PC) là `Gi0/4`, không phải `Gi1/0` | sửa `04a-transport/ISP1.cfg`, `Build/01-wiring.csv`, `wan-links.csv` (Phase4, Phase5), `port-map.csv` |
| Nạp 04a cho 5 router bằng `tools/ios_console.py apply` | 0 lỗi CLI |
| `write memory` | 5 router |

## Thiết kế
- Mỗi EDGE có 2 eBGP transport: tới ISP1 (`192.0.2.x/30`) và ISP2 (`198.51.100.x/30`). ISP1–ISP2 peering qua `203.0.113.0/30`. INET-PC sau ISP1: `203.0.113.4/30`.
- EDGE **không quảng bá gì** ra ISP (`prefix-list NONE out`) và chỉ nhận các /30 transport + INET (`ISP1-CUSTOMER` / `ISP2-CUSTOMER in`). Mạng private chỉ đi qua tunnel IPsec ở Phase 4b.
- Ưu tiên ISP1: `route-map TVI-LP200` (local-preference 200) cho ISP1, 100 cho ISP2.
- ISP lọc chặt: chỉ nhận/quảng bá các prefix transport đã khai báo; ISP2 học INET chỉ qua ISP1.

## Kết quả kiểm tra (`evidence/`)
| Gate (RUNBOOK 4.1) | Kết quả |
|---|---|
| 7 phiên IPv4 transport BGP Established | ISP1: 4 (3 EDGE + ISP2), ISP2: 4 (3 EDGE + ISP1) → 7 phiên khác nhau, tất cả Established |
| Không có prefix private ở ISP | bảng BGP của ISP1/ISP2 chỉ có `192.0.2.0/30`, `.4/30`, `.8/30`, `198.51.100.0/30`, `.4/30`, `.8/30`, `203.0.113.4/30` |
| Ping nguồn cổng tới peer ngoài | HQ-EDGE1 `ping 192.0.2.2 source Gi0/2`, `198.51.100.2 source Gi0/3`, `203.0.113.6`: 100% |
| ISP2 chỉ học INET qua ISP1 | ISP2: `203.0.113.4/30 via 203.0.113.1, AS path 65100` |
| EDGE ưu tiên ISP1 | HQ-EDGE1: `203.0.113.4/30` best qua `192.0.2.2` LocPrf 200, dự phòng qua ISP2 (65200 65100) |
| INET-PC | ping tới `203.0.113.5`, `192.0.2.1/.5/.9`, `198.51.100.1`: 0% mất; tới `10.10.0.1`: không tới được (đúng — ISP không có route private) |

## Ghi chú
- INET-PC lúc boot đầu tiên chưa có SSH host key nên `sshd` dừng sau 5 lần thử; khóa được sinh ngay sau đó, khởi động lại node là chạy. Không ảnh hưởng cấu hình mạng.
- `ios_console.py` được sửa để chịu được dòng syslog in sau prompt (gửi Enter để vẽ lại prompt, xả bộ đệm trước mỗi lệnh).
