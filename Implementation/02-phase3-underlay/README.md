# 02 — Phase 3: Underlay OSPF, HSRP tracking, HQ-SVC (Step 4–5 của đề)

Áp dụng cho 6 gateway + 3 EDGE; HQ-SVC (DHCP/DNS tập trung) kiểm tra trong phase này theo RUNBOOK mục 3.

## Đã làm

| File | Thiết bị | Ghi chú |
|---|---|---|
| `Baseline/Phase3/Configurations/Phase3/Underlay/<host>.cfg` | HN-GW1/2, HN-EDGE1, DN-GW1/2, DN-EDGE1 | nạp mới, 0 lỗi CLI (HQ đã có sẵn trong lab) |
| `.../Underlay/{HQ,HN,DN}-EDGE1.cfg` | 3 EDGE | **sửa lỗi OSPFv3** (xem dưới), nạp lại |
| `.../Tracking/<host>.cfg` | 6 gateway | nạp sau khi uplink P04 (Gi0/3) đã lên, 0 lỗi |
| `.../Tracking-IPv6/<host>.cfg` | 6 gateway | nạp sau khi HSRPv6 (Phase 2) đã chạy, 0 lỗi |
| `Baseline/Phase2/Services/HQ-SVC/` | HQ-SVC | DHCP/DNS dnsmasq — kiểm tra end-to-end với HQ-PC |

Sau cùng `write memory` trên cả 12 thiết bị Cisco đang chạy.

### Lỗi trong file tham chiếu: OSPFv3 trên EDGE không lên
Sau khi nạp, OSPFv2 FULL nhưng **OSPFv3 có 0 láng giềng** ở cả 3 EDGE. `show running-config | section ipv6 router` chỉ có `passive-interface default` — hai dòng `no passive-interface Gi0/0/Gi0/1` bị IOS bỏ qua mà không báo lỗi, vì trong file EDGE khối `ipv6 router ospf` đứng **trước** phần cấu hình IPv6 của interface. (File GW không bị vì interface được cấu hình trước.)
Sửa: thêm lại khối `ipv6 router ospf 10 / no passive-interface Gi0/0 / Gi0/1` ở cuối 3 file EDGE. Nạp lại → OSPFv3 FULL ngay.

## Thiết kế

- OSPF process 10, area 0, cho cả IPv4 (OSPFv2) và IPv6 (OSPFv3); router-id = Loopback0.
- Link GW–EDGE: IPv4 /31, IPv6 /127, `network point-to-point`, cost 10.
- `passive-interface default`; chỉ uplink GW–EDGE là active. SVI người dùng và VLAN80 được quảng bá nhưng passive (không lập láng giềng với host).
- Tracking: `track 10 interface Gi0/3 line-protocol`; mọi nhóm HSRP trên GW1 `track 10 decrement 20` → GW1 mất uplink thì 110 → 90 < 100 của GW2.

## Kết quả kiểm tra (`evidence/`)

| Gate (RUNBOOK) | Kết quả |
|---|---|
| Mỗi EDGE 2 láng giềng FULL, mỗi GW 1 FULL, theo từng AF | 3 EDGE: v4 2 / v6 2; 6 GW: v4 1 / v6 1 |
| 18 cặp loopback có hướng trong site, ping nguồn Loopback0 | 36/36 (18 IPv4 + 18 IPv6) thành công 100% — `loopback-*.txt` |
| VLAN80 passive trên 2 GW HQ, route `10.10.47.0/24` trên HQ-EDGE1 | `O 10.10.47.0/24 [110/11]` trên HQ-EDGE1 |
| Không có route WAN/private | chưa có ISP/BGP; bảng định tuyến chỉ có route OSPF nội site |

### HQ-SVC: DHCP/DNS qua relay (`HQ-PC-dhcp-dns.txt`, `HQ-SVC-dnsmasq.txt`)
- HQ-PC (VLAN10) nhận `10.10.0.169/24`, gateway `10.10.0.1`, DNS `10.10.47.10`, domain `tvi.test`.
- dnsmasq log: `DHCPOFFER/DHCPACK(ens3) 10.10.0.169 ... HQ-PC` (đến qua relay của GW HQ).
- `dig @10.10.47.10 svc.tvi.test` (UDP và TCP) và resolver hệ thống → `10.10.47.10`.
- HQ-PC ping `10.10.0.1`, `10.10.47.10`, `10.10.250.3`: 0% mất gói.

### Thử tracking (HN-GW1 mất uplink Gi0/3)
HN-PC ping liên tục 5 gói/s tới loopback HN-EDGE1 trong khi shutdown rồi `no shutdown` Gi0/3 trên HN-GW1.

| Cấu hình GW2 | Gián đoạn khi uplink đứt | Khi GW1 giành lại |
|---|---|---|
| `preempt delay minimum 30` (file gốc) | 172 gói = **34,4 s** | 0 |
| `preempt` không delay (đã sửa, xem Phase 2) | 14 gói = **2,8 s** | 0 |

Trong lúc đứt: `show track 10` = Down, HN-GW1 priority 90, HN-GW2 Active cho cả nhóm 20 và 1020. File: `HN-PC-tracking-ping.txt`, `HN-PC-tracking-ping-after-fix.txt`.

## Hạn chế
- HQ-ASW1 và HQ-SVC vẫn là điểm lỗi đơn (single-homed) — đúng như thiết kế lab.
- DHCP cho HN/DN chỉ chạy được sau khi WAN (Phase 4) thông.
- EVPN-VXLAN không dựng trong bản Compact (xem `docs/KNOWN-GAPS.md`).
