# Những gì thành viên simulation cần trả lại

Gói bàn giao đầu ra (tên ví dụ `TVI_EVE_Actual/`):

```
TVI_EVE_Actual/
├── Lab/                 # EVE export (.unl hoặc lab archive theo bản đang dùng), không kèm image
├── Configurations/      # actual startup-config từng router/switch, sanitized bản share
├── Services/            # actual Linux persistent network, DHCP/DNS/NTP/Syslog config
├── Automation/          # student-tested scripts + inventory (no secrets) + sanitized logs
├── Evidence/            # P2/, P3/, P4/, P5/ theo test ID; CLI text, screenshot, PCAP, JSON
├── Acceptance/          # master-test-matrix.csv, loopback/QoS CSV, issues.csv, checkpoints.csv
└── Build/               # actual node inventory, wiring, deviations from baseline
```

Evidence bắt buộc hữu ích cho người làm report/demo: topology EVE thật; VLAN/trunk/LACP/STP/HSRP; OSPFv2/v3 và loopback; BGP/IPsec SA + encrypted capture; inter-site ping/traceroute và DHCP/DNS cả 3 site; NAT translations; ACL positive/negative và snooping/DAI; failover core/gateway và WAN (đo actual time/loss, mục tiêu đề bài dưới 3 phút); QoS marking/queue/receiver metrics; automation before/after, logs, backup, no-change rerun. Không cần làm report hay script demo trong gói này.

Mỗi test ghi timestamp, thiết bị, expected/actual, PASS/FAIL/BLOCKED/PENDING/N/A, path evidence. PASS chỉ khi actual kết quả đúng và evidence có thật. N/A phải ghi lý do; không đổi BLOCKED thành N/A để che thiếu tính năng. Không đưa placeholder PSK/mật khẩu hoặc backup chứa credentials lên Git. Giữ bản export bí mật riêng, chia sẻ an toàn với thành viên được phép nếu cần phục hồi lab. Save startup và kiểm tra reopen bản copy; ghi lỗi/các deviation trước khi bàn giao.

Production EVPN-VXLAN: deferred, chưa có evidence; ghi rõ phê duyệt của giảng viên nếu có. Không nộp test deferred như PASS.
