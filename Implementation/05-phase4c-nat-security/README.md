# 05 — Phase 4c: NAT, ACL Guest/IoT, DHCP snooping, DAI (Step 7 của đề)

Áp dụng `CLI-Reference/04f-nat` (3 EDGE), `04g-guest-iot-ACL` (6 gateway), `04h-snooping` và `04i-DAI-after-bindings` (3 access switch), đúng thứ tự RUNBOOK 4.4–4.6.

## Đã làm
| Bước | Thiết bị | Kết quả |
|---|---|---|
| NAT/PAT (04f) | 3 EDGE | 0 lỗi |
| ACL Guest/IoT (04g) | 6 gateway | 0 lỗi; **sửa repo** (xem dưới) |
| DHCP snooping + port-security (04h) | 3 ASW | 0 lỗi |
| DAI (04i), chỉ sau khi đã có binding | 3 ASW | 0 lỗi |
| `write memory` | 14 thiết bị Cisco | OK |

### Lỗi trong file tham chiếu: DHCP chi nhánh hỏng ở VLAN Guest/IoT
Ở VLAN IoT của HN, client không bao giờ nhận được OFFER dù HQ-SVC đã gửi. Bắt gói trên L15/L16 cho thấy: EDGE chia tải (ECMP) subnet `10.20.14.0/24` cho cả hai gateway, nên OFFER gửi tới relay `10.20.14.3` (GW2) lại đi vào GW1 rồi qua VLAN50 sang GW2 — tức là đi **vào** SVI Vlan50 của GW2 và bị `deny ip any any` của ACL IoT chặn. (Guest lúc đầu chạy được chỉ vì hash ECMP may mắn.)
Sửa: thêm `permit udp host 10.10.47.10 eq bootps <subnet> 0.0.0.255 eq bootps` trước `deny` trong cả ACL Guest và IoT IPv4 của 6 gateway (file repo và thiết bị; trên thiết bị dùng seq 65/95).

## Thiết kế
- **NAT:** mỗi EDGE PAT cho VLAN được phép ra Internet (Corporate, Guest; HQ thêm VLAN40) khi đích là "Internet" `203.0.113.4/30`, theo interface ISP đang dùng (`route-map PAT-ISP1/PAT-ISP2 ... match interface`). Traffic giữa các site đi tunnel, **không NAT**. Mỗi site ra Internet trực tiếp (local breakout), không vòng qua HQ.
- **Guest (VLAN70):** chỉ DHCP, DNS tới HQ-SVC, ICMP echo/HTTP/HTTPS tới Internet. Mọi đích nội bộ bị chặn, kể cả VIP gateway. IPv6: chỉ ND/RA/HSRPv6.
- **IoT (VLAN50):** chỉ DHCP và DNS tới HQ-SVC (collector IoT chưa tồn tại).
- **DHCP snooping:** VLAN người dùng; uplink `Gi0/0`, `Gi0/1` trusted; cổng PC untrusted, rate limit 15 pps; `no ip dhcp snooping information option` (relay nằm ở gateway).
- **Port-security:** cổng PC tối đa 1 MAC, `violation restrict`.
- **DAI:** cùng VLAN với snooping, uplink trusted; ARP kiểm tra theo binding.

## Kết quả kiểm tra (`evidence/`)
### NAT (RUNBOOK 4.4)
| Kiểm tra | Kết quả |
|---|---|
| HQ-PC / HN-PC / DN-PC → INET-PC | 0% mất; traceroute ra ISP1 của **chính site** (`192.0.2.2`, `.6`, `.10`) |
| INET-PC thấy nguồn | `192.0.2.5` (địa chỉ ISP1 của HN-EDGE1), không thấy IP private |
| `show ip nat translations` | `icmp 192.0.2.5:22 10.20.0.168:22 203.0.113.6:22 ...` |
| Traffic private không bị NAT | HQ-SVC thấy nguồn `10.20.0.168` khi HN-PC ping qua tunnel |
| Mất ISP1 tại HN | HN-PC vẫn ra Internet qua ISP2 (`198.51.100.6 → 203.0.113.1 → 203.0.113.6`), NAT dùng `198.51.100.5`, 0% mất |

### ACL (HN-PC lần lượt đặt vào VLAN70 rồi VLAN50, lấy lease mới mỗi lần)
| Luồng | Guest (10.20.32.168) | IoT (10.20.14.168) |
|---|---|---|
| DHCP lease | có | có (sau khi sửa ACL) |
| DNS tới 10.10.47.10 | ALLOW | ALLOW |
| Ping / HTTP tới Internet 203.0.113.6 | ALLOW / ALLOW | BLOCK / BLOCK |
| SSH tới Internet | BLOCK | — |
| HQ-PC, DN-PC (nội bộ) | BLOCK | BLOCK |
| Ping HQ-SVC, SSH HQ-SVC | BLOCK | BLOCK |
| VIP gateway, loopback EDGE | BLOCK | BLOCK |

Bộ đếm `show ip access-lists HN-GUEST-IN` khớp từng luồng (HSRP, DHCP, DNS, echo, www, deny). Công cụ: `tools/acl_probe.sh`.

### DHCP snooping, port-security, DAI
| Kiểm tra | Kết quả |
|---|---|
| Binding | mỗi ASW có binding của PC: MAC, IP lease, VLAN, `Gi0/2` |
| Port-security | secure MAC = MAC của PC (`0254.5649.xx10`) |
| Host hợp lệ sau DAI | 3 PC ping gateway và site khác: 0% mất |
| **Giả mạo IP** (HN-PC dùng `10.20.0.250` không có binding) | ping 100% mất; `%SW_DAI-4-DHCP_SNOOPING_DENY: Invalid ARPs ... 10.20.0.250`; DAI Dropped 0 → 2 |
| **DHCP server giả** (HN-PC phát 5 DHCPOFFER, `tools/rogue_offer.py`) | `Packets Dropped From untrusted ports` 0 → 5; `%DHCP_SNOOPING-5-DHCP_SNOOPING_UNTRUSTED_PORT ... DHCPOFFER`; uplink không thấy gói nào |

## Sự cố trong lúc làm (đã xử lý)
Khi vừa bật port-security, switch khóa MAC của bridge EVE (đường truy cập kiểm thử `198.18.x`, xem `00-lab-setup`) thay vì MAC của PC → PC bị chặn. Xử lý: EVE host dùng ARP tĩnh tới node (`tools/ep.sh`) để không bao giờ broadcast vào cổng switch; tắt/bật lại `switchport port-security` (vIOS-L2 không có `clear port-security`) trong lúc PC đang gửi traffic. Sau đó secure MAC đúng là của PC.

## Hạn chế
- ACL chỉ là ACL vào (stateless) cho Guest/IoT theo tài liệu tham chiếu; chính sách đầy đủ cho Corporate/Voice/Management (`Baseline/Phase1/Design/security-policy.md`) chưa được hiện thực.
- Không có NGFW/Zone-based firewall/ZTNA thật.
- PC ARP cho địa chỉ kiểm thử `198.18.x.254` cũng bị DAI chặn (không có binding) — làm tăng bộ đếm drop, không ảnh hưởng traffic thật.
