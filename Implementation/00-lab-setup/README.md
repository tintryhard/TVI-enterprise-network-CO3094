# 00 — Chuẩn bị lab EVE-NG

Phần này mô tả môi trường chạy lab `TVI-Compact-20` và cách các node được chuẩn bị. Không có cấu hình mạng nào của đề bài ở đây; các phase nằm ở `../01-*`, `../02-*`...

## Môi trường

| Thành phần | Giá trị |
|---|---|
| Hypervisor | VMware Workstation Pro trên Windows 11 (đã tắt Hyper-V/VBS để có nested VT-x) |
| EVE-NG | Community, Ubuntu 22.04, IP quản trị `192.168.40.128` (VMware NAT), 8 vCPU, 23 GiB RAM, có `/dev/kvm` |
| Lab | `/opt/unetlab/labs/TVI-Compact-20.unl` — 20 node, 31 link vật lý theo `Build/01-wiring.csv` |
| Switch | `viosl2-152`: Cisco IOS vios_l2 15.2 (Experimental 20200924) — 9 node |
| Router | `vios-159`: Cisco IOSv 15.9(3)M6 — 5 node |
| Linux | `linux-ubuntu-2204`: Ubuntu Server 22.04.5 — 6 node |

Image Cisco dùng bản 15.2/15.9, khác bản ghi trong đề (152-4.0.55a / 152-4.M3). Mọi cấu hình đều được kiểm chứng trên đúng hai image này.

## Node Linux

Cả 6 node dùng chung image gốc; mỗi node có overlay riêng trong `/opt/unetlab/tmp/0/<lab-id>/<node-id>/`. Overlay được chỉnh khi node tắt bằng `virt-customize` (EVE host có Internet, các node thì không):

- hostname, xóa `/etc/machine-id` (để mỗi node sinh machine-id riêng; tránh trùng DHCP client-id),
- cài `iperf3`, `traceroute` (dùng cho QoS và kiểm thử),
- file netplan `/etc/netplan/99-tvi.yaml` — bản sao ở `linux-netplan/`,
- khóa SSH công khai của lab cho `root` (khóa riêng chỉ nằm trên EVE host: `/root/.ssh/lab_ep`).

| Node | ens3 | Ghi chú |
|---|---|---|
| HQ-SVC | 10.10.47.10/24 tĩnh, GW 10.10.47.1 | DHCP/DNS — xem `Baseline/Phase2/Services/HQ-SVC/` |
| HQ-PC | DHCP (VLAN10) | nhận lease qua relay từ HQ-SVC |
| HN-PC | DHCP (VLAN20) | tĩnh tạm 10.20.0.100 tới hết Phase 3; DHCP qua WAN từ Phase 4b |
| DN-PC | DHCP (VLAN30) | tĩnh tạm 10.30.0.100 tới hết Phase 3; DHCP qua WAN từ Phase 4b |
| INET-PC | 203.0.113.6/30, GW 203.0.113.5 | máy "Internet" sau ISP1 |
| HQ-AUTO | 10.10.46.20/24, GW 10.10.46.1 (VLAN99) | máy chạy automation (Phase 5) |

IPv6 trên các PC lấy bằng SLAAC từ RA của gateway.

### Địa chỉ truy cập kiểm thử (không thuộc thiết kế)
Để chạy lệnh trên node Linux từ EVE host, mỗi node có thêm `198.18.<node-id>.1/24` trên `ens3`. Khi cần, EVE host tự gắn `198.18.<node-id>.254/24` vào đúng bridge của đoạn cáp đó (`tools/ep.sh`). Dải 198.18.0.0/15 (RFC 2544) không được định tuyến, không quảng bá vào OSPF/BGP và không đi qua switch/router; chỉ là đường console thay cho VNC.

## Công cụ (`../tools/`)

Chạy trên EVE host, điều khiển console thiết bị qua telnet `127.0.0.1:<32768 + node-id>`:

| File | Dùng để |
|---|---|
| `ios_console.py PORT show "cmd" ...` | chạy lệnh show, in kết quả |
| `ios_console.py PORT apply FILE` | gửi từng dòng của file CLI, chờ prompt, báo mọi dòng `%` lỗi |
| `ev.sh OUTDIR "hosts" "cmd" ...` | thu bằng chứng song song cho nhiều thiết bị |
| `audit.py REPO RUNCFG` | so file CLI tham chiếu với running-config (không phân biệt hoa/thường) |
| `ep.sh HOST "cmd"` | chạy lệnh trên node Linux qua SSH |

Bảng node-id ↔ hostname: 1 HQ-GW1, 2 HQ-GW2, 3 HQ-ASW1, 4 HQ-EDGE1, 5 HN-GW1, 6 HN-GW2, 7 HN-ASW1, 8 HN-EDGE1, 9 DN-GW1, 10 DN-GW2, 11 DN-ASW1, 12 DN-EDGE1, 13 ISP1, 14 ISP2, 15 HQ-SVC, 16 HQ-PC, 17 HN-PC, 18 DN-PC, 19 INET-PC, 20 HQ-AUTO.

## Lưu ý vận hành
- Không bấm **Wipe** node trong EVE-NG: overlay (cấu hình, gói đã cài) sẽ bị xóa.
- Bật node theo đợt; cả lab cần khoảng 17 GiB RAM.
- Cấu hình Cisco đã được `write memory` sau mỗi phase.
