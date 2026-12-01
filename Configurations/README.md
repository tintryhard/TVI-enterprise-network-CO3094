# Configurations

Startup-config xuất từ 14 thiết bị Cisco trong lab EVE-NG `TVI-Compact-20` sau khi hoàn tất Phase 2–5 (`show startup-config`, 2026-12-01). Theo cấu trúc nộp bài của đề.

Đã che: hash `secret`, `password`, và `pre-shared-key` của IPsec (`<removed>`). Khi dựng lại, thay PSK theo `CLI-Reference/04b-ipsec-SUBSTITUTE-PSK` và tạo lại tài khoản theo `Implementation/07-phase5-automation/bootstrap-ssh.cfg`.

Script automation: `Baseline/Phase5/Automation/` (`inventory.yaml`, `auto_provision.py`); backup mẫu ở `Implementation/07-phase5-automation/evidence/`.
