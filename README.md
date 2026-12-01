# TechViet Innovations (TVI) — Enterprise Network Design & Implementation

Bài tập lớn môn **Computer Networking (CO3094)**: thiết kế và hiện thực mạng doanh nghiệp đa site cho công ty giả định TechViet Innovations — trụ sở **HQ** (TP.HCM), chi nhánh R&D **Hà Nội (HN)** và trung tâm logistics **Đà Nẵng (DN)** — trên trình giả lập **EVE-NG**.

Repo gồm hai lớp:
1. **Gói thiết kế tham chiếu** (`Baseline/`, `Build/`, `CLI-Reference/`, `Acceptance/`): yêu cầu, sơ đồ, quy hoạch IP, cấu hình CLI theo phase.
2. **Hiện thực đã chạy thật trên lab** (`Implementation/`, `Configurations/`): từng phase đã nạp lên thiết bị, kèm bằng chứng (output CLI, ping, capture, số đo) và cấu hình xuất từ thiết bị.

> **Người viết báo cáo:** bắt đầu từ [`docs/REPORT-BASIS.md`](docs/REPORT-BASIS.md) — tài liệu này tổng hợp toàn bộ nội dung, số liệu và đường dẫn bằng chứng, sắp theo 7 mục của rubric báo cáo.

---

## 1. Tóm tắt kết quả

| Hạng mục (Step của đề) | Trạng thái | Kết quả chính |
|---|---|---|
| 1 · Topology | Hoàn thành | Sơ đồ draw.io (production + lab), lab EVE-NG 20 node / 31 link |
| 2 · IP addressing | Hoàn thành | VLSM IPv4 theo site `/16`, IPv6 `/48` mỗi site, `/64` mỗi VLAN |
| 3 · L2 & STP | Hoàn thành | 802.1Q, LACP Po1, Rapid-PVST+ với root ép buộc, VLAN 999 blackhole |
| 4 · FHRP & IP services | Hoàn thành | HSRPv2 IPv4/IPv6; DHCP/DNS tập trung ở HQ qua relay, cả 3 site |
| 5 · Underlay | Hoàn thành | OSPFv2 + OSPFv3 mỗi site, 36/36 ping loopback |
| 6 · Overlay & WAN | Hoàn thành | eBGP với 2 ISP, 4 tunnel GRE/IPsec IKEv2, overlay BGP IPv4/IPv6 |
| 7 · Security | Hoàn thành | ACL Guest/IoT, PAT local breakout, DHCP snooping, port-security, DAI |
| 8 · QoS | Hoàn thành (tốc độ thu nhỏ) | Voice mất 57–62% không LLQ → **0%** có LLQ |
| 9 · Automation | Hoàn thành | Python/Netmiko: backup 12/12, baseline AAA/NTP/Syslog/banner, idempotent |
| 10 · Testing & docs | Hoàn thành | README + evidence từng phase, kiểm thử đầu-cuối, failover |
| EVPN-VXLAN, SD-WAN, NGFW, ZTNA, WLC | **Chỉ thiết kế** | Ngoài phạm vi bản Compact — xem [`docs/KNOWN-GAPS.md`](docs/KNOWN-GAPS.md) |

Số đo failover: HSRP 5,4 s · mất uplink gateway 2,8 s · mất ISP1 tại chi nhánh ~25 s (Internet chuyển ISP2 không mất gói).

## 2. Kiến trúc tóm tắt

```
                         INET-PC (203.0.113.6)
                               |
              ISP1 (AS65100) ──────── ISP2 (AS65200)
              /      |      \          /     |     \
         HQ-EDGE1  HN-EDGE1  DN-EDGE1  (mỗi EDGE nối cả 2 ISP)
         AS65010   AS65020   AS65030
            ║  GRE/IPsec T01–T04 (HQ là hub; HN↔DN đi qua HQ)
        ┌───┴───┐  ┌───┴───┐  ┌───┴───┐
     HQ-GW1  HQ-GW2  HN-GW1 HN-GW2  DN-GW1 DN-GW2   ← L3 switch, HSRP, OSPF
        └─Po1─┘     └─Po1─┘     └─Po1─┘
        HQ-ASW1     HN-ASW1     DN-ASW1              ← access switch
     │    │    │        │           │
  HQ-PC HQ-SVC HQ-AUTO HN-PC      DN-PC              ← Ubuntu 22.04
       (DHCP/DNS/NTP/Syslog) (automation)
```

- **Campus mỗi site:** collapsed core — 2 gateway (vIOS-L2) chạy HSRP + OSPF, 1 access switch với 2 uplink trunk độc lập; Po1 LACP giữa 2 gateway.
- **Underlay:** OSPF process 10 area 0 trong từng site (không OSPF giữa các site), link `/31` + `/127`.
- **WAN:** EDGE (vIOS) chạy eBGP transport với 2 ISP; mạng private chỉ đi trong tunnel GRE/IPsec; overlay BGP mang prefix LAN; BGP → OSPF có lọc.
- **Dịch vụ tập trung ở HQ:** HQ-SVC (VLAN80) cung cấp DHCP cho 13 dải, DNS `tvi.test`, NTP, Syslog.
- **Internet:** mỗi site PAT ra ISP của chính mình (local breakout), không vòng qua HQ.

Chi tiết topology, IP, giao thức: [`docs/REPORT-BASIS.md`](docs/REPORT-BASIS.md).

## 3. Cấu trúc repo

```
.
├── README.md                    ← trang này
├── docs/
│   ├── REPORT-BASIS.md          ← nội dung chi tiết cho báo cáo (theo rubric)
│   ├── RUNBOOK.md               ← trình tự dựng lab theo phase và các gate
│   ├── KNOWN-GAPS.md            ← những gì chưa đạt / chỉ thiết kế
│   ├── RETURN-CHECKLIST.md      ← checklist bàn giao bằng chứng
│   └── HANDOFF-NOTES.md         ← ghi chú bàn giao gốc của gói tham chiếu
│
├── Implementation/              ← HIỆN THỰC TRÊN LAB (đọc README từng thư mục)
│   ├── 00-lab-setup/            môi trường EVE-NG, image, node Linux, công cụ
│   ├── 01-phase2-campus/        VLAN, trunk, LACP, STP, HSRP, DHCP relay
│   ├── 02-phase3-underlay/      OSPFv2/v3, HSRP tracking, HQ-SVC
│   ├── 03-phase4a-transport/    eBGP với ISP
│   ├── 04-phase4b-ipsec-overlay/ IPsec, overlay BGP, redistribution
│   ├── 05-phase4c-nat-security/ NAT, ACL, snooping, DAI
│   ├── 06-phase5-qos/           LLQ/CBWFQ, thí nghiệm A/B/C
│   ├── 07-phase5-automation/    Netmiko, baseline, backup
│   ├── 08-final-e2e/            kiểm thử đầu-cuối
│   └── tools/                   script điều khiển console, đo, kiểm tra
│
├── Configurations/              ← startup-config 14 thiết bị (đã che bí mật), theo site
│
├── Baseline/                    ← GÓI THIẾT KẾ THAM CHIẾU
│   ├── Phase1/Design/           yêu cầu, kiến trúc, IP plan, chính sách bảo mật, sơ đồ draw.io
│   ├── Phase2/                  cấu hình campus, IPv6-FHRP, dịch vụ HQ-SVC
│   ├── Phase3/                  underlay, tracking
│   ├── Phase4/                  thiết kế WAN, tunnel, NAT
│   └── Phase5/Automation/       auto_provision.py, inventory.yaml, vlan-payload.yaml, unit test
├── CLI-Reference/               ← CLI Phase 4–5 theo thiết bị (transport, IPsec, BGP, NAT, ACL, QoS…)
├── Build/                       ← bảng node, dây nối, chỉ mục cấu hình
├── Acceptance/                  ← ma trận 183 test (PENDING theo quy ước), traceability
└── Tools/check_handoff.py       ← kiểm tra tĩnh tính nhất quán của gói
```

> Gói tham chiếu giữ nguyên đường dẫn vì `Tools/check_handoff.py`, `docs/RUNBOOK.md` và các file CSV tham chiếu chéo lẫn nhau.

## 4. Môi trường lab

| Thành phần | Giá trị |
|---|---|
| Host | Windows 11, i7-11800H (8C/16T), 32 GB RAM, VMware Workstation Pro (nested VT-x) |
| EVE-NG | Community, Ubuntu 22.04, 8 vCPU, 23 GiB RAM |
| Switch | Cisco vIOS-L2 15.2 — 9 node (`*-GW1`, `*-GW2`, `*-ASW1`) |
| Router | Cisco IOSv 15.9(3)M6 — 5 node (`*-EDGE1`, `ISP1`, `ISP2`) |
| Linux | Ubuntu Server 22.04.5 — 6 node (`HQ-SVC`, `HQ-AUTO`, `HQ-PC`, `HN-PC`, `DN-PC`, `INET-PC`) |

Cách dựng lại: [`docs/RUNBOOK.md`](docs/RUNBOOK.md) (thứ tự phase) và [`Implementation/00-lab-setup/README.md`](Implementation/00-lab-setup/README.md) (chuẩn bị node, công cụ).

## 5. Kiểm tra nhanh tính nhất quán

```bash
python3 Tools/check_handoff.py        # kiểm tra tĩnh gói tham chiếu (không cần lab)
```

Unit test của script automation (không cần thiết bị):
```bash
cd Baseline/Phase5 && python3 -m unittest discover -s Automation -p 'test_*.py' -v
```

## 6. Bảo mật thông tin
- Repo **không** chứa mật khẩu hay khóa thật. PSK IPsec và mật khẩu quản trị chỉ nằm trên EVE host; file cấu hình xuất đã thay bằng `<removed>`.
- Placeholder `<T0x_PSK>`, `<LOCAL_*_LEASE>` trong `CLI-Reference/` phải được thay cục bộ khi nạp, không commit bản đã thay.

## 7. Quy định học thuật
Đề bài cho phép dùng AI để tra cú pháp và debug; sinh viên phải giải thích được 100% cấu hình và code khi bảo vệ. Các README trong `Implementation/` ghi rõ lý do của từng quyết định để phục vụ việc này.
