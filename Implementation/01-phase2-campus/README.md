# 01 — Phase 2: Campus L2, STP, LACP, HSRP (Step 3–4 của đề)

Áp dụng cho 9 switch ở 3 site: `HQ/HN/DN-GW1`, `-GW2`, `-ASW1`.

## Đã làm

| File | Thiết bị | Ghi chú |
|---|---|---|
| `Baseline/Phase2/Configurations/Phase2/Campus/<host>.cfg` | 9 switch | đã có sẵn trong lab khi bắt đầu; audit lại từng dòng bằng `tools/audit.py` — khớp (phần lệch chỉ là lệnh mặc định IOS không hiển thị) |
| `Baseline/Phase2/Configurations/Phase2/IPv6-FHRP/<host>.cfg` | 6 gateway | nạp mới bằng `tools/ios_console.py apply`, 0 lỗi CLI |
| Sửa preempt GW2 (xem dưới) | HQ/HN/DN-GW2 | nạp và sửa luôn file trong repo |

Sau cùng `write memory` trên cả 9 switch.

### Thay đổi so với file tham chiếu: preempt của GW2
File gốc đặt `standby <n> preempt delay minimum 30` cho **cả** GW1 và GW2. Khi kiểm thử tracking ở Phase 3, GW1 mất uplink → priority 110 → 90, nhưng GW2 (100) vẫn chờ 30 s mới giành Active; trong 30 s đó GW1 vẫn là gateway mà không còn đường ra → **mất 34,4 s**.
Sửa: GW2 dùng `standby <n> preempt delay minimum 0` (IOS hiển thị là `standby <n> preempt`) cho mọi nhóm IPv4 và IPv6. GW1 giữ delay 30 s để khi hồi phục, nó chỉ giành lại vai trò sau khi OSPF đã hội tụ. Sau khi sửa: **2,8 s** (xem Phase 3).

## Thiết kế đã kiểm chứng

- **VLAN:** HQ 10/40/50/60/70/80/99, HN 20/50/60/70/99, DN 30/50/60/70/99; 998 = native không dùng, 999 = blackhole cho cổng không dùng (shutdown).
- **Trunk 802.1Q:** native 998, allowed list tường minh, `nonegotiate`. ASW có 2 uplink độc lập (không EtherChannel xuyên 2 switch).
- **EtherChannel:** Po1 giữa GW1–GW2, LACP `mode active`, 2 cổng Gi0/0–0/1.
- **STP:** Rapid-PVST+. GW1 priority 24576 (root mọi VLAN người dùng), GW2 28672 (dự phòng). ASW dùng Gi0/0 (về GW1) làm root port, Gi0/1 alternate. Cổng người dùng: `portfast` + `bpduguard`.
- **HSRP v2:** GW1 priority 110 Active, GW2 100 Standby, VIP = `.1`, SVI thật GW1 `.2`, GW2 `.3`. IPv6: nhóm `10<vlan>` với VIP link-local `FE80::1`.
- **DHCP relay:** `ip helper-address 10.10.47.10` trên mọi SVI người dùng (trừ VLAN80/99).

## Kết quả kiểm tra (`evidence/`)

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Po1 | `show etherchannel summary` | `Po1(SU) LACP Gi0/0(P) Gi0/1(P)` trên 6 GW |
| Trunk | `show interfaces trunk` | native 998, đúng allowed list, trunking ở ASW và GW |
| STP root | `show spanning-tree root` | root mọi VLAN người dùng = MAC của GW1 (`5000.0001.0000` ở HQ), ASW root port Gi0/0 cost 4 |
| HSRP | `show standby brief` | GW1 Active / GW2 Standby cho mọi nhóm IPv4 và IPv6 ở cả 3 site |
| Endpoint | `*-PC-baseline.txt` | ping VIP `.1`, `.2`, `.3`, loopback EDGE: 0% mất gói ở HQ, HN, DN |
| IPv6 | `HN-PC-baseline.txt` | PC tự cấu hình SLAAC `2001:db8:<site>:<vlan>::/64`, route mặc định `via fe80::1` (VIP HSRPv6) |

### Thử chuyển HSRP (HN, VLAN 20)
HN-PC ping liên tục 5 gói/s tới `10.20.250.3`; shutdown `interface Vlan20` trên HN-GW1, 17 s sau `no shutdown`.

| Sự kiện | Gián đoạn |
|---|---|
| GW1 mất SVI → GW2 Active | 27 gói = **5,4 s** |
| GW1 hồi phục, preempt sau 30 s | 1 gói = **0,2 s** |

Chi tiết: `evidence/HN-PC-hsrp-failover-ping.txt` (ping có timestamp `-D`).

## Hạn chế / ghi chú
- vIOS không trả lời ping tới chính `FE80::1`, nhưng chuyển tiếp traffic qua VIP này bình thường (0% mất gói khi ổn định).
- Vài gói IPv6 đầu tiên có thể mất trong lúc Linux phân giải neighbor cho `fe80::1`; sau đó 0%.
- VLAN 1 không đặt priority, nên ASW là root của VLAN 1. VLAN 1 không mang traffic nào (mọi cổng đều ở VLAN khác hoặc 999).
- HN/DN vẫn dùng IP tĩnh tạm cho tới khi WAN thông (Phase 4); HQ-PC đã dùng DHCP.

## Tái hiện
```bash
# trên EVE host
python3 /root/ios_console.py 32769 apply Baseline/Phase2/Configurations/Phase2/Campus/HQ-GW1.cfg
/root/ev.sh /root/evidence/phase2 "HQ-GW1 HQ-GW2 HQ-ASW1" "show etherchannel summary" "show standby brief"
```
