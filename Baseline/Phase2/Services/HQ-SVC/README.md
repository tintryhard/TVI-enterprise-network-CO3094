# HQ-SVC — cấu hình DHCP/DNS đã áp dụng trong lab

Đây là các file đang chạy trên node HQ-SVC (Ubuntu Server 22.04.5, NIC `ens3`) trong lab EVE-NG `TVI-Compact-20`. Mẫu gốc là `../dnsmasq-tvi.conf.example`; quy trình đầy đủ ở `../setup.md`.

| File trong repo | Vị trí trên HQ-SVC | Ghi chú |
|---|---|---|
| `dnsmasq-tvi.conf` | `/etc/dnsmasq.d/tvi.conf` | 13 scope DHCP + zone `tvi.test` |
| `dnsmasq-override.conf` | `/etc/systemd/system/dnsmasq.service.d/override.conf` | dnsmasq chờ `network-online.target` |
| `netplan-99-tvi.yaml` | `/etc/netplan/99-tvi.yaml` | IP tĩnh 10.10.47.10/24, GW 10.10.47.1 (VIP HSRP VLAN80) |

## Khác với file mẫu
Chỉ hai dòng, còn lại giống hệt `dnsmasq-tvi.conf.example`:
- `interface=LAB_NIC_REPLACE` → `interface=ens3`.
- `bind-interfaces` → `bind-dynamic`: dnsmasq vẫn khởi động khi `ens3` lên chậm lúc boot, và vẫn chỉ nghe trên `ens3` / `10.10.47.10`.

## Cách đã triển khai
HQ-SVC không có Internet (chỉ nối L34). Gói được cài vào đĩa của node khi node đang tắt, từ EVE-NG host:

```bash
virt-customize -a /opt/unetlab/tmp/0/<lab-id>/<node-id>/virtioa.qcow2 --network \
  --install dnsmasq \
  --mkdir /etc/systemd/system/dnsmasq.service.d \
  --upload dnsmasq-override.conf:/etc/systemd/system/dnsmasq.service.d/override.conf \
  --upload dnsmasq-tvi.conf:/etc/dnsmasq.d/tvi.conf \
  --run-command "dnsmasq --test --conf-file=/etc/dnsmasq.d/tvi.conf" \
  --run-command "systemctl enable dnsmasq"
```

Gói cài được: `dnsmasq 2.91-0ubuntu0.22.04.2`. Chỉ đĩa overlay của HQ-SVC bị thay đổi, image gốc `linux-ubuntu-2204` dùng chung không đổi.

**Lưu ý:** lệnh "Wipe" node trong EVE-NG xóa overlay, mất dnsmasq. Khi đó chạy lại lệnh trên.

## Kiểm tra mức dịch vụ (2026-12-01, trước khi tích hợp)
Kiểm tra từ EVE-NG host, gắn IP tạm vào bridge L34 rồi gỡ sau khi test. Switch HQ chưa có cấu hình, nên đây **không phải** kết quả acceptance; các test trong `Acceptance/master-test-matrix.csv` vẫn PENDING cho tới khi client thật nhận lease qua relay trên gateway.

- DNS UDP và TCP: `dig @10.10.47.10 svc.tvi.test A +short` → `10.10.47.10`. Tên ngoài `tvi.test` → REFUSED (đúng thiết kế `no-resolv`).
- DHCP relay giả lập (DISCOVER có `giaddr`, OFFER trả về):

| giaddr | yiaddr | router | DNS | lease |
|---|---|---|---|---|
| 10.10.0.2 (HQ VLAN10) | 10.10.0.129 | 10.10.0.1 | 10.10.47.10 | 43200 s |
| 10.20.0.2 (HN VLAN20) | 10.20.0.129 | 10.20.0.1 | 10.10.47.10 | 43200 s |
| 10.30.0.2 (DN VLAN30) | 10.30.0.129 | 10.30.0.1 | 10.10.47.10 | 43200 s |

## Kiểm tra trên node khi tích hợp
```bash
systemctl status dnsmasq --no-pager
sudo ss -lunp | grep -E ':53 |:67 '
sudo tcpdump -ni ens3 -vv 'udp port 67 or udp port 68 or port 53'
cat /var/lib/misc/dnsmasq.leases
```
