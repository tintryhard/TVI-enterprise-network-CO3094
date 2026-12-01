# TVI — Hiện thực trên EVE-NG (bản Compact, 20 node)

Mỗi thư mục là một phase, có `README.md` (đã làm gì, vì sao, kết quả) và `evidence/` (output CLI thật, ping, capture, số đo). Thực hiện theo `../docs/RUNBOOK.md`; cấu hình tham chiếu trong `Baseline/` và `CLI-Reference/`; cấu hình cuối cùng của thiết bị ở `../Configurations/`.

| Thư mục | Nội dung |
|---|---|
| `00-lab-setup/` | Môi trường EVE-NG, image, chuẩn bị 6 node Linux, công cụ |
| `01-phase2-campus/` | VLAN, trunk, LACP, Rapid-PVST+, HSRP v2 IPv4/IPv6, DHCP relay |
| `02-phase3-underlay/` | OSPFv2/v3, HSRP tracking, HQ-SVC DHCP/DNS end-to-end |
| `03-phase4a-transport/` | eBGP với ISP1/ISP2, lọc prefix |
| `04-phase4b-ipsec-overlay/` | 4 tunnel GRE/IPsec IKEv2, overlay BGP, BGP → OSPF |
| `05-phase4c-nat-security/` | PAT local breakout, ACL Guest/IoT, DHCP snooping, port-security, DAI |
| `06-phase5-qos/` | LLQ/CBWFQ cho voice, thí nghiệm A/B/C |
| `07-phase5-automation/` | Python/Netmiko: backup, baseline AAA/NTP/Syslog/banner, idempotent |
| `08-final-e2e/` | Kiểm thử đầu-cuối cuối cùng giữa 3 site, HQ-SVC và Internet |
| `tools/` | công cụ console, thu bằng chứng, audit, đo QoS, xác minh host key |

## Ánh xạ 10 bước chấm điểm
| Step | Bằng chứng chính |
|---|---|
| 1 Topology | `Baseline/Phase1/Design/Topology/TVI.drawio`, lab `TVI-Compact-20.unl` |
| 2 IP plan | `Baseline/Phase1/Design/ip-addressing.*` |
| 3 L2 & STP | `01-phase2-campus`: Po1 `SU`, trunk native 998, GW1 root mọi VLAN |
| 4 FHRP & IP services | `01`: HSRP failover 5,4 s; `02`: DHCP qua relay + DNS `tvi.test`; `04`: DHCP chi nhánh qua WAN |
| 5 Underlay | `02`: OSPF FULL đúng số lượng, 36/36 ping loopback |
| 6 Overlay & WAN | `03`: 7 phiên transport; `04`: 4 SA IKEv2, ESP capture, 8 phiên overlay, failover ISP1 |
| 7 Security | `05`: ma trận ALLOW/BLOCK Guest/IoT, PAT, chặn ARP spoof và DHCP server giả |
| 8 QoS | `06`: voice mất 57–62% không LLQ → 0% có LLQ; header ESP mang DSCP EF |
| 9 Automation | `07`: 12/12 backup, apply + idempotent, NTP/Syslog hoạt động |
| 10 Testing & docs | các `README.md` + `evidence/` ở trên |

## Lỗi trong cấu hình tham chiếu đã tìm thấy và sửa
| Phase | Lỗi | Sửa |
|---|---|---|
| 2/3 | GW2 `preempt delay 30` → mất uplink GW1 thì gián đoạn 34 s | GW2 preempt không delay → 2,8 s |
| 3 | OSPFv3 không lên ở EDGE (no passive-interface trước khi interface có IPv6) | lặp lại khối ở cuối file EDGE |
| 4a | ISP1 P05 là `Gi1/0` nhưng vIOS-L3 là `Gi0/4` | sửa 04a, wiring, wan-links |
| 4c | ACL Guest/IoT chặn DHCP reply đi vòng qua GW kia (ECMP) | permit `10.10.47.10:67 → subnet:67` |
| 5 QoS | mảnh IP không đầu khớp ACL voice → luồng nền bị đánh dấu EF | `deny ip any any fragments` đầu ACL voice/video |

## Còn lại / hạn chế (chi tiết: `../docs/KNOWN-GAPS.md`)
- EVPN-VXLAN, SD-WAN, NGFW, ZTNA/SASE, WLC: không dựng trong bản Compact (cần giảng viên chấp thuận phạm vi).
- `Acceptance/master-test-matrix.csv` vẫn để `PENDING` (Tools/check_handoff.py yêu cầu vậy); kết quả thật nằm trong các `evidence/`.
- QoS đo ở tốc độ thu nhỏ (giới hạn vIOS-L2), chỉ chiều HN → HQ.
- Chưa có bài kiểm thử tích hợp một lượt toàn lab sau khi khởi động lại.
