# TVI – Simulation handoff v1.0 (Phase 6)

**Mục tiêu:** bàn giao cho người dựng lab EVE-NG. Không bao gồm report, slide hay demo script. Đây là gói tham chiếu có cấu hình chưa xác minh runtime, KHÔNG phải EVE-NG lab đã import/chạy thành công. Không có file .unl hay network image; người dựng lab phải tạo topology với đúng template/image hợp lệ đang có. Đề bài giới hạn AI cho tham khảo cú pháp/debugging; nhóm tự kiểm chứng, điều chỉnh, giải thích và xuất cấu hình thực tế.

## Bắt đầu ở đây

1. Mở `RUNBOOK.md` (trình tự triển khai + điểm dừng).
2. Mở `Baseline/Phase1/Design/Topology/TVI.drawio`, trang Integrated Lab Target. Dùng `Build/01-wiring.csv` làm nguồn chính xác cho 38 dây vật lý; T01–T04 là tunnel, không nối dây.
3. Điền image/version, RAM, port thực tế trong `Build/02-node-inventory.csv` và `Build/01-wiring.csv`. Dùng `Build/04-config-index.csv` tìm file theo hostname, KHÔNG apply theo thứ tự dòng CSV; dùng thứ tự RUNBOOK.
4. Dựng lab từng module, ghi lỗi vào `Acceptance/issues.csv`. Chạy test tương ứng trong `Acceptance/master-test-matrix.csv` (200 test kế thừa, tất cả PENDING). `priority-tests.md` là thứ tự ưu tiên khi thiếu thời gian, không thay thế full testing.
5. Xuất lab/config đã kiểm chứng, evidence và bảng kết quả theo `RETURN-CHECKLIST.md` để bàn giao người viết report/demo.

## Cấu trúc
- `Baseline/Phase1`–`Phase5`: giữ nguyên bản Final đã có; Phase5 là v1.1 có auto_provision.py và unit tests.
- `Build/`: node, wiring, extra test links, index cấu hình.
- `CLI-Reference/`: 39 đoạn CLI theo thiết bị cho Phase4/5 được mở rộng từ các matrix và ví dụ trước. Chỉ áp dụng sau review; placeholder PSK và DHCP lease bắt buộc thay. Không chứa PSK/password thật.
- `Acceptance/`: bảng test tổng, loopback/QoS measurements, issue log, checkpoint log và traceability.
- `Tools/check_handoff.py`: kiểm tra tĩnh gói bàn giao.
- `Known-Gaps.md`: những mục cần xử lý hoặc ghi nhận chưa đạt.

Baseline là 25 node, 38 link vật lý + 4 tunnel; thêm HQ-AUTO (1 node/1 link) cho Step9; Linux test nodes dùng lần lượt hoặc thay VPCS, không cần bật tất cả cùng lúc. Số cổng thực tế và RAM phụ thuộc image.
