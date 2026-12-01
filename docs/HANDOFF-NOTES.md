> Ghi chú bàn giao gốc của gói tham chiếu (README cũ ở thư mục gốc, trước khi hiện thực trên EVE-NG). Đường dẫn tính từ thư mục gốc repo; RUNBOOK, KNOWN-GAPS, RETURN-CHECKLIST nay nằm trong `docs/`.

# TVI Simulation Handoff Compact v3.0
Bản simulation rút gọn 20 node, chỉ Cisco vIOS-L2, Cisco vIOS-L3 và Ubuntu Server minimal. Thay thế hoàn toàn Lite v2.0. **Production vẫn có Spine–Leaf EVPN-VXLAN; không dựng fabric trong EVE-NG bản này. Phải xin giảng viên đồng ý phạm vi rút gọn; không coi EVPN đã hoàn thành.**

- 9 switch, 5 router, 6 Linux (4 endpoint + HQ-SVC + HQ-AUTO); 31 dây vật lý và 4 tunnel logic. Không có Arista, FRR, Keepalived hay VPCS trong simulation.
- HQ-SVC nối HQ-ASW1 Gi0/3 (L34), VLAN80 static 10.10.47.10/24, HSRP VIP .1 trên HQ-GW1/GW2. HQ-AUTO Gi1/0 (X01), VLAN99. Không nối các link L28–33/L35–36 đã bỏ.
- Mở RUNBOOK.md, Build/00-image-profiles.md, 01-wiring.csv, 02-node-inventory.csv, 04-config-index.csv. Draw.io trang 01–06 là production, trang 07–08 là lab. Chỉ dùng trang 08 để dựng dây.
- Cấu hình theo thứ tự Campus → optional IPv6-FHRP → Underlay → Tracking → WAN/security → QoS/automation. Phase2 đã tích hợp VLAN80; không dùng staging/transition cũ. Các CLI là reference, cần kiểm tra image và console.
- Acceptance/master-test-matrix.csv là 183 test dự kiến; deferred-datacenter-tests.csv là 12 test DC cũ không thực hiện trong lab. Không đánh dấu PASS nếu chưa chạy thực tế. RETURN-CHECKLIST.md bàn giao evidence; Known-Gaps.md nêu giới hạn.
- `python Tools/check_handoff.py` kiểm tra offline. Không phải file .unl, không có runtime hoặc startup-config thực tế. Tuân thủ giới hạn AI syntax/debugging trong đề; nhóm tự kiểm chứng và triển khai. Report/demo ngoài phạm vi.
