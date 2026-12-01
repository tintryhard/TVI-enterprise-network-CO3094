# 06 — Phase 5: QoS cho VoIP qua WAN (Step 8 của đề)

Áp dụng `CLI-Reference/05-qos-SUBSTITUTE-LEASES` trên HQ-EDGE1 và HN-EDGE1 (cặp đo HN → HQ), theo `Baseline/Phase5/Testing/traffic-lab.md`.

## Đã làm
| Bước | Kết quả |
|---|---|
| Chuyển HQ-PC, HN-PC sang VLAN60 (Voice), lấy lease mới | HQ-PC `10.10.24.169`, HN-PC `10.20.18.168`; binding snooping VLAN60 có đủ |
| Thay `<LOCAL_*_LEASE>/<REMOTE_LEASE>` bằng lease thật, nạp 05-qos lên 2 EDGE | 0 lỗi CLI (file đã thay chỉ nằm trên EVE host) |
| Thu nhỏ tốc độ cho phù hợp giả lập (`lab-scaled-policy.cfg`) | xem "Vì sao thu nhỏ" |
| **Sửa repo:** thêm `deny ip any any fragments` đầu ACL voice/video | xem "Lỗi phân loại do phân mảnh" |
| Đo A/B/C × 3 lần, trả PC về VLAN cũ, `write memory` | xem kết quả |

## Thiết kế QoS
- **Đánh dấu ở cửa vào EDGE** (`LAB-MARK` input trên Gi0/0, Gi0/1 từ hai gateway): UDP 5004 → EF, 5006 → AF31, 5201 → default.
- **Hàng đợi ở cửa ra ISP** (Gi0/2, Gi0/3): `LAB-PARENT` shape → `LAB-CHILD`: EF `priority` (LLQ), AF31 `bandwidth` (CBWFQ), còn lại `fair-queue`.
- `LAB-CONTROL`: cùng shaper nhưng không có LLQ, dùng làm đối chứng.
- DSCP của gói bên trong được GRE và IPsec chép ra header ngoài: bắt gói trên L17 (HN-EDGE1 ↔ ISP1) thấy `ESP ... tos 0xb8` = **EF** (`evidence/final-udp-probe/L17-esp-dscp-ef.txt`).

## Vì sao thu nhỏ tốc độ
Lần đo đầu với thông số gốc (shape 2 Mbps, luồng nền 3 Mbps) cho voice mất 29–32% ngay cả khi có LLQ, trong khi class EF trên EDGE **không rơi gói nào** và chỉ thấy ~1.067/1.500 gói voice. Đếm cổng cho thấy gói rơi ở **HN-ASW1 uplink Gi0/0** (2.178 output drops trong 15 s): vIOS-L2 chuyển mạch bằng phần mềm, bị giới hạn 1 CPU, chỉ đẩy được ~1,3 Mbps. Tức là nghẽn xảy ra ở LAN, trước điểm đánh dấu/hàng đợi, nên phép đo không đo QoS.
Giữ nguyên cấu trúc và tỷ lệ, giảm tốc độ: shape 2000 → **512 kbps**, priority 400 → **160 kbps**, AF31 300 → **120 kbps**, luồng nền 3 Mbps → **900 kbps** (vẫn gần gấp đôi shaper, nhưng dưới khả năng LAN). Mỗi lần đo đều ghi output drops của HN-ASW1 uplink: **0** ở cả 9 lần → WAN shaper là điểm nghẽn duy nhất.

## Lỗi phân loại do phân mảnh (đã sửa trong repo)
Gói nền 1.400 byte payload lớn hơn `ip mtu 1400` của tunnel nên PC tự phân mảnh. Mảnh không đầu không có cổng UDP; IOS cho mảnh như vậy khớp với `permit udp ... eq 5004` chỉ theo địa chỉ IP, nên **nửa luồng nền bị đánh dấu EF** và bị policer LLQ cắt chung với voice (ACL voice: 49.834 lần khớp, EF: ~4.500 gói/lần đo, voice mất 77–81% — `evidence/attempt3-fragmented/`).
Sửa: `deny ip any any fragments` là dòng đầu của `LAB-VOICE-MATCH` và `LAB-VIDEO-MATCH` (cả 3 EDGE). Lần đo cuối cũng dùng payload 1.300 byte để không phân mảnh.

## Công cụ đo
iperf3 không dùng được cho kịch bản B: kênh TCP điều khiển của nó nằm chung class-default đang nghẽn và bị rớt, iperf3 bỏ cuộc trước khi báo kết quả (`attempt1/2`: B2, B3, C2 INVALID). Lần đo cuối dùng `tools/udp_probe.py`: gói UDP có số thứ tự + timestamp, bên nhận tự tính mất gói và jitter (RFC 3550), không cần kênh điều khiển. Điều phối: `tools/qos_probe_run.sh`; tổng hợp: `tools/qos_summary.py`.

- Voice: UDP 5004, 50 gói/s × 160 byte payload (64 kbps), 30 s.
- Nền: UDP 5201, 86 gói/s × 1.300 byte (~900 kbps), 40 s, bắt đầu trước voice 4 s.
- A: chỉ voice, `LAB-PARENT` · B: voice + nền, `LAB-CONTROL` · C: voice + nền, `LAB-PARENT`.

## Kết quả (`evidence/final-udp-probe/`)
| Run | Voice mất % | Voice jitter ms | Nền mất % | Policy HN-EDGE1 Gi0/2 |
|---|---|---|---|---|
| A1 | 0.00 | 6.13 | — | EF 1.505 gói / 0 drop |
| A2 | 0.00 | 5.36 | — | EF 1.505 / 0 |
| A3 | 0.00 | 3.89 | — | EF 1.505 / 0 |
| B1 | **62.20** | 18.23 | 60.5 | class-default 5.008 gói / 3.045 drop |
| B2 | **56.80** | 13.02 | 57.4 | class-default 2.905 / 1.613 |
| B3 | **58.53** | 15.81 | 56.1 | class-default 4.084 / 2.376 |
| C1 | **0.00** | 3.26 | 85.9 | EF 1.108 / 0; class-default drop 1.742 |
| C2 | **0.00** | 3.85 | 88.5 | EF 1.505 / 0; class-default drop 2.292 |
| C3 | **0.00** | 5.35 | 88.1 | EF 1.505 / 0; class-default drop 2.135 |

**Kết luận từ số liệu:** cùng shaper và cùng tải, không có LLQ (B) voice mất 57–62% và jitter 13–18 ms; có LLQ (C) voice mất 0% và jitter 3–5 ms, ngang mức không nghẽn (A). Toàn bộ phần bị cắt rơi vào luồng nền. (C1 đếm EF 1.108 vì vIOS cập nhật bộ đếm chậm khi tải cao; bên nhận vẫn nhận đủ 1.500/1.500 gói.)

## Hạn chế
- Chỉ đo chiều HN → HQ qua ISP1 (Tunnel100). Chưa đo HQ ↔ DN, chiều ngược lại, đường dự phòng qua ISP2, và luồng video AF31 (`traffic-lab.md` có mô tả).
- Tốc độ đã thu nhỏ vì giới hạn của trình giả lập; không phải kết quả hiệu năng thật.
- UDP 64 kbps với payload 160 byte chỉ mô phỏng luồng thoại; không phải cuộc gọi SIP/RTP thật.
