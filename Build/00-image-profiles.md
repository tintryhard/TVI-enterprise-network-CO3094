# Required image profiles — Compact
| Image family | Profile theo tài liệu | Nodes | RAM thử nghiệm/node |
|---|---|---:|---:|
| Cisco vIOS-L2 | viosl2-adventerprisek9-m.vmdk.SSA.152-4.0.55a | 9 | 1024 MiB |
| Cisco vIOS-L3 | vios-adventerprisek9-m.spa.152-4.M3 | 5 | 512–1024 MiB |
| Linux | Ubuntu Server minimal | 6 | 512 MiB (cần kiểm tra boot/service) |

6 Linux gồm HQ-SVC, HQ-AUTO, HQ-PC, HN-PC, DN-PC, INET-PC; cùng image, không FRR/Keepalived, không VPCS. Dùng image được cấp phép, SFTP tới EVE, xác nhận template/filename và fixpermissions theo tài liệu EVE. Không upload image lên GitHub. Tổng mục tiêu 14.5–17 GiB node RAM (9 GiB + 2.5–5 GiB + 3 GiB = 14.5–17 GiB); chưa tính EVE/VMware/Windows. Không bảo đảm host 16 GiB chạy cùng lúc. Dựng module trước; integration trên host đủ RAM hoặc ghi BLOCKED. KVM/feature support vẫn cần kiểm tra.
