# Công cụ dùng khi hiện thực lab

Các script dưới đây không thuộc thiết kế mạng; chúng là công cụ để nạp cấu hình, thu bằng chứng và đo đạc. Trừ khi ghi khác, chạy trên **EVE-NG host** (root), đặt ở `/root/`.

## Điều khiển thiết bị Cisco
| Script | Mục đích | Cách dùng |
|---|---|---|
| `ios_console.py` | Điều khiển console IOS qua telnet `127.0.0.1:32768+<node-id>`: tự trả lời setup dialog/`[yes/no]`/`[confirm]`, vào `enable`, tắt phân trang; gửi file CLI từng dòng và báo mọi dòng lỗi `%` | `ios_console.py PORT show "cmd" ...` · `ios_console.py PORT apply FILE` |
| `ev.sh` | Thu bằng chứng song song: cùng các lệnh show trên nhiều thiết bị, mỗi thiết bị một file | `ev.sh OUTDIR "HQ-GW1 HQ-GW2" "show standby brief"` |
| `audit.py` | So từng file CLI tham chiếu (theo `Build/04-config-index.csv`) với running-config, báo % dòng đã có | `audit.py REPO_DIR RUNCFG_DIR` |
| `verify_hostkeys.py` | Ghi nhận host key SSH cho HQ-AUTO chỉ khi key thấy qua mạng trùng key in trên console (`show ip ssh`) | `verify_hostkeys.py inventory.yaml` |

`/root/nodes.txt` (bảng `node-id hostname`) dùng chung cho các script; xem `../00-lab-setup/README.md`.

## Điều khiển node Linux
| Script | Mục đích | Cách dùng |
|---|---|---|
| `ep.sh` | Chạy lệnh trên node Linux qua SSH bằng địa chỉ kiểm thử `198.18.<id>.1`; tự gắn `198.18.<id>.254` vào bridge của node, đặt ARP tĩnh và quy tắc `ebtables` để switch không bao giờ thấy traffic kiểm thử | `ep.sh HQ-PC "ip -br addr"` |
| `acl_probe.sh` | Chạy trên PC: in ALLOW/BLOCK cho từng luồng (icmp/tcp/dns) | `ep.sh HN-PC "bash -s -- 'label:icmp:10.10.0.169'" < acl_probe.sh` |
| `rogue_offer.py` | Kiểm thử âm: phát DHCPOFFER giả từ cổng PC (DHCP snooping phải chặn) | `ep.sh HN-PC "python3 -" < rogue_offer.py` |

## Đo QoS
| Script | Mục đích |
|---|---|
| `udp_probe.py` | Phát/nhận UDP có số thứ tự + timestamp; tính mất gói và jitter (RFC 3550) mà không cần kênh TCP điều khiển. Chạy trên PC. |
| `qos_probe_run.sh` | Điều phối thí nghiệm A/B/C × 3 lần bằng `udp_probe.py` (bản dùng cho kết quả cuối) |
| `qos_run.sh` | Bản điều phối dùng iperf3 (các lần đo đầu; iperf3 hỏng khi nghẽn — xem `../06-phase5-qos/README.md`) |
| `qos_summary.py` | Tổng hợp JSON (iperf3 hoặc udp_probe) và bộ đếm policy-map thành bảng Markdown |

## Lưu ý
- Các script giả định topology và node-id của lab `TVI-Compact-20`; muốn dùng cho lab khác cần sửa bảng ánh xạ.
- `ep.sh` dùng `StrictHostKeyChecking=no` vì chỉ đi tới node Linux trong lab cô lập qua địa chỉ không định tuyến; **không** áp dụng cho thiết bị mạng (thiết bị dùng `verify_hostkeys.py`).
