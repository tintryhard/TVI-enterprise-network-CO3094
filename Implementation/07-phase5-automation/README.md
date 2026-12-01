# 07 — Phase 5: Network automation (Step 9 của đề)

Chạy `Baseline/Phase5/Automation/auto_provision.py` (Python + Netmiko) từ máy điều khiển **HQ-AUTO** (`10.10.46.20`, VLAN99) qua SSH tới 12 thiết bị.

## Chuẩn bị
| Bước | Chi tiết |
|---|---|
| Bootstrap SSH qua console (12 thiết bị) | `bootstrap-ssh.cfg`: SSH v2, RSA 2048, user `netadmin` (privilege 15), `aaa new-model`, `aaa authorization exec default local`, VTY chỉ SSH + ACL `VTY-MGMT` (chỉ `10.10.46.20`), tắt `ip http server/secure-server`. Console dùng method list riêng `CONSOLE none` để luôn có đường khôi phục. |
| Mật khẩu | Sinh ngẫu nhiên trên EVE host (`/root/lab-cred/`, quyền 600), chép sang HQ-AUTO `/root/.tvi/ssh_password` qua stdin; script đọc qua biến môi trường `TVI_SSH_PASSWORD`. **Không có trong repo, inventory, dòng lệnh hay evidence.** |
| Đường quản trị | `CLI-Reference/05-management-REVIEW`: HQ-ASW1 `Gi1/0` → VLAN99 cho HQ-AUTO; EDGE chi nhánh quảng bá loopback `/32` về HQ. |
| NTP + Syslog trên HQ-SVC | chrony (`local stratum 8`, `allow 10.0.0.0/8`) và rsyslog nhận UDP 514 → `/var/log/tvi-network/<nguồn>.log`. File: `Baseline/Phase2/Services/HQ-SVC/chrony-tvi.conf`, `rsyslog-tvi-remote.conf`. |
| HQ-AUTO | pip cài Netmiko 4.8 + PyYAML; package `Baseline/Phase5` ở `/opt/tvi/Phase5`. |
| Inventory | `inventory.yaml`: bật (`enabled: true`) 12 thiết bị; ISP1/ISP2 vẫn tắt (thiết bị nhà cung cấp). |
| Host key | `tools/verify_hostkeys.py`: key thấy qua mạng từ HQ-AUTO phải **trùng** key in trên console (`show ip ssh`); 12/12 MATCH → mới ghi vào `known_hosts`. Script giữ `ssh_strict=True`. |

### Hai trở ngại tương thích (đã xử lý)
- IOS 15.2/15.9 chỉ hỗ trợ trao đổi khóa SHA-1 (`diffie-hellman-group14-sha1`…). OpenSSH 8.9 và `ssh-keyscan` từ chối mặc định → khi ghi nhận key, chỉ bật `group14-sha1` cho đúng lần thăm dò đó.
- Paramiko 5.1 (bản pip mới nhất) đã bỏ hẳn KEX SHA-1 → `IncompatiblePeer` (`evidence/run1-unittest-plan-backup.txt`, `automation.log`). Cài paramiko **3.4.1** (tải trên EVE host, cài offline trên HQ-AUTO).

## Đáp ứng yêu cầu Step 9
| Yêu cầu của đề | Cách đáp ứng |
|---|---|
| Inventory & credential ngoài script | `inventory.yaml`, `vlan-payload.yaml`; mật khẩu qua env/`getpass` |
| Baseline AAA, NTP, Syslog, banner | `apply` đẩy `aaa authentication login default local`, `ntp server 10.10.47.10`, `logging host 10.10.47.10`, `banner motd` |
| Tạo VLAN theo payload | VLAN delta từ `vlan-payload.yaml` (đã có sẵn từ Phase 2 → không cần tạo thêm) |
| Backup trước/sau `show running-config` + `show ip interface brief` | `backups/<run-id>/<host>_{before,after}_backup.cfg` và `_interfaces.txt` (run-id là timestamp UTC) |
| Log và lỗi SSH | `logs/automation.log`; timeout/auth/KEX được bắt và ghi `ERROR`, không làm dừng thiết bị khác |
| Idempotent | lần chạy thứ hai `changed=False`, không đẩy lệnh nào |

## Kết quả (`evidence/`)
| Lệnh | Kết quả |
|---|---|
| `backup` (12 thiết bị) | 12/12 `PASS changed=False` |
| `apply --target HQ-GW1 --yes --allow-aaa --save` | `PASS changed=True saved=True` |
| `apply --target HQ-GW1 --yes` (lần 2) | `PASS changed=False` — idempotent |
| `validate --target HQ-GW1` | `PASS` (VLAN, baseline, OSPF peer) |
| `apply ... --allow-aaa --save` cho 8 switch campus còn lại | 8/8 `PASS changed=True saved=True` |
| Diff before/after HQ-GW1 (`sample-backup/`) | thêm đúng 4 dòng: `aaa authentication login default local`, `logging host`, `banner motd`, `ntp server` |
| NTP | HN-ASW1 `show ntp associations`: `*~10.10.47.10 st 8` (sys.peer) |
| Syslog | HQ-SVC có file log riêng cho 9 nguồn (`HQ-SVC-syslog-received.txt`) |

Lệnh đã chạy trên HQ-AUTO:
```bash
cd /opt/tvi/Phase5
export TVI_SSH_USER=netadmin TVI_SSH_PASSWORD="$(cat /root/.tvi/ssh_password)"
python3 Automation/auto_provision.py backup
printf 'AAA\n\n' | python3 Automation/auto_provision.py apply --target HQ-GW1 --yes --allow-aaa --save
python3 Automation/auto_provision.py apply --target HQ-GW1 --yes
python3 Automation/auto_provision.py validate --target HQ-GW1
```

## Hạn chế
- `apply` chỉ cho switch campus (theo thiết kế của script); EDGE chỉ `backup`/`validate`.
- SSH dùng KEX SHA-1 vì giới hạn image IOS 15; không dùng cho môi trường thật.
- File backup trên HQ-AUTO chứa cấu hình đầy đủ (kể cả PSK của EDGE) nên **không** đưa vào repo; chỉ có bản mẫu HQ-GW1 đã che `secret`.
