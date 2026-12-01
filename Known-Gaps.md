# Known gaps / các quyết định chưa xác nhận

- Không có runtime EVE-NG hoặc thông tin version/image thật trong phiên làm việc này. Tất cả port/CLI candidate phải được xác minh; không có `.unl` sẵn, cũng không có startup-config đã export từ thiết bị thật.
- Phase4/5 CLI snippets mới là tham chiếu mở rộng từ dữ liệu gốc, không phải full security config. ACL Guest/IoT chỉ inbound, không bảo vệ cùng VLAN/chiều ngược; cần bổ sung policy theo các zone khác, quản trị và kiểm thử control traffic. NAT lab chỉ IPv4 simulated Internet, INET-PC không phải HTTP service. IOSv features/crypto/DAI/HQoS và IPv6 tùy phiên bản.
- Branch summarization /16 có trong checklist đề bài nhưng baseline chọn exact active VLAN prefixes vì chưa thống nhất discard/withdrawal policy; không đánh dấu đã đạt. Hostname baseline ngắn khác ví dụ naming convention đề bài; thống nhất với nhóm/giảng viên, sửa đồng bộ nếu cần. IPv6 2001:db8:: là documentation prefix, không phải production public assignment.
- Production MPLS/SD-WAN/WLC/dynamic VLAN/SASE/NGFW/real VoIP/HA services chưa mô phỏng đầy đủ. Không thể chứng minh SLA production bằng emulation. 1 edge/site và ASW đơn, HQ-SVC single-homed, HQ hub và INET-PC single-homed là SPOF. Mất toàn bộ ISP1 không chứng minh Internet failover.
- HQ-AUTO nằm trong topology Compact, wiring X01 chính thức. Hai management /32 chỉ bổ sung overlay có kiểm soát ở Phase5 sau khi được duyệt. Không tự ý mở route/SSH mọi nguồn.
- Automation v1.1 có offline mocked tests; chưa xác nhận SSH thật, NTP/Syslog, AAA, persistence. Không đổi tên/port device mà không cập nhật inventory. Config exports có thể chứa secrets; chỉ bản sanitized vào repo.
- Tài liệu đề bài có đoạn submission liên quan client/server không khớp assignment enterprise; bộ bàn giao này chỉ theo network simulation, không tự suy diễn yêu cầu application. Report/demo do thành viên khác xử lý theo yêu cầu người dùng.

- Compact: production spine-leaf/EVPN-VXLAN chỉ thiết kế; không mô phỏng. Section 4/6 yêu cầu công nghệ, Step6 rubric có lựa chọn IPsec WAN nhưng không miễn DC. Xin giảng viên chấp nhận; nếu không, cần bổ sung fabric trên host đủ RAM. Không tuyên bố đủ toàn bộ yêu cầu hay điểm số.
- RAM mục tiêu 14.5–17 GiB chỉ cho guest, không bảo đảm chạy full lab trên host 16 GiB.
