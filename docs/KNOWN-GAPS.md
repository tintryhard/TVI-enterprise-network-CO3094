# Known gaps — những gì chưa đạt hoặc chỉ đạt một phần

Cập nhật sau khi hiện thực trên EVE-NG (2026-12-01). Mỗi mục ghi rõ: yêu cầu, hiện trạng, lý do, và hướng xử lý nếu có thêm thời gian. Khi viết báo cáo, **không** tuyên bố các mục dưới đây là đã hoàn thành.

## 1. Ngoài phạm vi bản Compact (chỉ có thiết kế, không dựng trong lab)
| Yêu cầu của đề | Hiện trạng | Lý do / ghi chú |
|---|---|---|
| Data Center Spine-Leaf EVPN-VXLAN (R09) | Thiết kế logic trong `Baseline/Phase1/Design/Topology/TVI.drawio` (trang 01–06) và `architecture-decisions.md`; 12 test DC chuyển sang `Acceptance/deferred-datacenter-tests.csv` | Bản Compact chỉ dùng Cisco vIOS; không có Arista vEOS, RAM giới hạn. **Cần giảng viên chấp nhận phạm vi.** HQ-SVC dùng VLAN80 + HSRP thay cho anycast gateway của fabric. |
| SD-WAN, MPLS underlay (R10) | Thay bằng GRE/IPsec + BGP qua hai ISP, ưu tiên bằng local-preference | Không có controller/orchestrator SD-WAN, không có node MPLS |
| NGFW, Zone-based firewall, micro-segmentation đầy đủ (R11) | Chỉ ACL vào (stateless) cho Guest/IoT trên SVI | Chính sách Corporate/Voice/Management trong `security-policy.md` chưa hiện thực |
| ZTNA / SASE cho remote workforce (R11) | Chỉ mô tả thiết kế | Không có IdP/app proxy trong lab |
| WLC + CAPWAP, Wi-Fi 6/7 (R13) | Không có | Không có image WLC/AP |
| Dynamic VLAN assignment (802.1X/RADIUS) (R04) | Không có | Không có RADIUS server |
| Backbone 10/40 Gbps, SLA 99,99% (R03, R02) | Không chứng minh được | Emulator; link ảo, vIOS-L2 chỉ chuyển ~1,3 Mbps |

## 2. Đã làm nhưng có giới hạn
| Hạng mục | Giới hạn | Bằng chứng |
|---|---|---|
| QoS | Đo ở tốc độ thu nhỏ (shape 512 kbps, priority 160 kbps) vì vIOS-L2 nghẽn ở ~1,3 Mbps; chỉ chiều HN → HQ qua ISP1; chưa đo AF31 video, HQ ↔ DN, đường dự phòng ISP2 | `Implementation/06-phase5-qos/` |
| Automation | `apply` chỉ cho 9 switch campus (thiết kế của script); EDGE chỉ `backup`/`validate`; SSH dùng KEX SHA-1 do giới hạn IOS 15; ISP không quản trị | `Implementation/07-phase5-automation/` |
| Failover WAN | Mất ISP1 tại một chi nhánh: ~25 s (chờ BGP hold timer ở HQ). Có thể rút ngắn bằng GRE keepalive hoặc BFD — chưa áp dụng | `Implementation/04-phase4b-ipsec-overlay/` |
| Điểm lỗi đơn | Mỗi site 1 EDGE, 1 ASW; HQ-SVC single-homed; HQ là hub duy nhất (HN ↔ DN đi qua HQ); INET-PC chỉ sau ISP1 | thiết kế lab |
| Route summarization ở biên chi nhánh | Không dùng /16 summary; quảng bá đúng các prefix VLAN đang hoạt động | `CLI-Reference/04d-overlay-BGP` |
| IPv6 | Dual-stack trên LAN, OSPFv3, overlay BGP IPv6, HSRPv6. Transport ISP chỉ IPv4; không có NAT66; ACL IPv6 Guest/IoT chỉ cho ND/RA/HSRPv6 | Phase 2–4 |
| Naming convention | Hostname dạng `HQ-GW1`, khác ví dụ `HCMC-CORE-SW01` trong đề | thống nhất với nhóm/giảng viên |
| Image | vIOS-L2 15.2 (Experimental 2020) và vIOS 15.9(3)M6, khác bản ghi trong đề | `Implementation/00-lab-setup/` |

## 3. Kiểm thử chưa làm
- `Acceptance/master-test-matrix.csv` (183 test) vẫn để `PENDING`: `Tools/check_handoff.py` yêu cầu không ghi kết quả vào file này. Kết quả thật nằm trong `Implementation/*/evidence/`.
- Chưa chạy một lượt kiểm thử toàn lab sau khi khởi động lại tất cả node (persistence của cấu hình đã lưu bằng `write memory`, dịch vụ Linux đã `enable`, nhưng chưa thử reboot đồng loạt).
- Chưa export lab `.unl` sang máy khác và mở lại.

## 4. Rủi ro vận hành lab
- Bí mật (mật khẩu `netadmin`, 4 PSK) chỉ nằm trên EVE host `/root/lab-cred/`, `/root/psk/`. Xóa VM là mất.
- Lệnh **Wipe** node trong EVE-NG xóa overlay: mất cấu hình Linux và gói đã cài.
- Địa chỉ kiểm thử `198.18.<id>.1` trên node Linux, khóa SSH của lab và quy tắc `ebtables` trên EVE host là công cụ kiểm thử, không thuộc thiết kế (`Implementation/00-lab-setup/`).
