# Cơ sở nội dung cho Technical Explanation Report

Tài liệu này gom toàn bộ dữ kiện kỹ thuật, số liệu đo và đường dẫn bằng chứng của dự án TVI, sắp theo **7 tiêu chí của rubric báo cáo** trong đề. Người viết báo cáo có thể đi lần lượt từng mục; mỗi bảng/số liệu đều chỉ ra file gốc để trích dẫn hoặc chụp màn hình.

Quy ước đường dẫn: tính từ thư mục gốc repo. `Implementation/NN-*/evidence/` chứa output thật từ thiết bị (thu ngày 2026-12-01 trên lab EVE-NG `TVI-Compact-20`).

> Lưu ý trung thực: chỉ trình bày là "đã chứng minh" những gì có trong `evidence/`. Những mục ở [`KNOWN-GAPS.md`](KNOWN-GAPS.md) phải ghi là thiết kế / chưa hiện thực.

---

## Mục lục
1. [Executive Summary & Business Alignment](#1-executive-summary--business-alignment) (10%)
2. [Architecture & Topology](#2-architecture--topology) (15%)
3. [IP Addressing Schema](#3-ip-addressing-schema-ipv4ipv6) (15%)
4. [Core Infrastructure & Technology Rationale](#4-core-infrastructure--technology-rationale) (20%)
5. [Security, QoS & Automation Strategy](#5-security-qos--automation-strategy) (15%)
6. [Testing, Verification & Failover](#6-testing-verification--failover) (15%)
7. [Challenges & Solutions](#7-challenges--solutions) + gợi ý trình bày (10%)
8. [Phụ lục: bảng tra bằng chứng](#8-phụ-lục-bảng-tra-bằng-chứng)

---

## 1. Executive Summary & Business Alignment

### 1.1 Bối cảnh
TechViet Innovations (TVI) đang dùng WAN hub-and-spoke phẳng, định tuyến cũ, bảo mật theo vành đai; gặp độ trễ cao, broadcast storm và lỗ hổng bảo mật. Ba site:

| Site | Vai trò | Người dùng (hiện tại → 2030, giả định thiết kế) | Đặc thù |
|---|---|---|---|
| HQ — TP.HCM | Trụ sở, Data Center, ban điều hành | 2.000 → 5.000 | Dịch vụ tập trung, Executive/Finance |
| HN — Hà Nội | R&D, AI lab | 1.500 → 3.500 | Băng thông east-west lớn |
| DN — Đà Nẵng | Logistics, kho | 500 → 1.500; ~9.000 IoT | IoT, quét hàng thời gian thực |

Quy mô mục tiêu: 4.000+ người dùng, 10.000+ IoT, mở rộng 10.000+ người dùng đến 2030 (`Baseline/Phase1/Design/requirements.md`, R01).

### 1.2 Từ nhu cầu kinh doanh đến mục tiêu kỹ thuật
| Nhu cầu kinh doanh | Mục tiêu kỹ thuật | Hiện thực trong lab |
|---|---|---|
| Không gián đoạn dịch vụ (HA) | Không SPOF ở gateway, dự phòng đường WAN | HSRP 2 gateway/site + tracking; 2 ISP, 2 tunnel/chi nhánh; đo failover 2,8–25 s |
| Giảm trễ SaaS, không backhaul về HQ | Local Internet breakout | PAT tại từng EDGE ra ISP của chính site (traceroute DN → Internet đi thẳng ISP1 của DN) |
| Bảo vệ dữ liệu, tách Guest/IoT | Phân đoạn VLAN, ACL, mã hóa WAN | ACL Guest/IoT; GRE/IPsec AES-256; DHCP snooping/DAI |
| Thoại/video ổn định | QoS ưu tiên EF qua WAN | LLQ: voice 0% mất gói khi WAN nghẽn (so với 57–62% không LLQ) |
| Vận hành nhanh, nhất quán | Infrastructure-as-Code | Python/Netmiko: inventory YAML, baseline, backup, idempotent |
| Mở rộng 2030 | Quy hoạch IP phân cấp, dual-stack | `/16` mỗi site IPv4, `/48` mỗi site IPv6, `/64` mỗi VLAN |

### 1.3 Ý chính cho phần tóm tắt (gợi ý 1 trang)
- Kiến trúc 3 site, campus collapsed-core có dự phòng, underlay OSPF trong site, WAN eBGP + overlay GRE/IPsec qua hai ISP, dịch vụ tập trung ở HQ.
- Đã dựng và kiểm chứng trên EVE-NG 20 node: 14 thiết bị Cisco, 6 máy Ubuntu.
- Kết quả nổi bật: failover gateway 2,8 s; Internet vẫn chạy khi mất ISP1; voice được bảo vệ hoàn toàn khi nghẽn; automation idempotent trên 12 thiết bị.
- Phạm vi chưa dựng (chỉ thiết kế): EVPN-VXLAN Data Center, SD-WAN controller, NGFW, ZTNA/SASE, WLC.

---

## 2. Architecture & Topology

### 2.1 Sơ đồ
- **File:** `Baseline/Phase1/Design/Topology/TVI.drawio`. Trang 01–06: thiết kế production (gồm DC spine-leaf). Trang 07–08: lab; **trang 08 là sơ đồ dây nối của lab**.
- Xuất PNG/PDF từ draw.io để đưa vào báo cáo. Rubric yêu cầu ghi rõ: interface, subnet, VLAN, ranh giới L2/L3, demarcation point (EDGE ↔ ISP), trust zone.

### 2.2 Danh sách node (`Build/02-node-inventory.csv`)
| Node | Loại / image | Vai trò | AS | Loopback0 |
|---|---|---|---|---|
| HQ-GW1, HQ-GW2 | vIOS-L2 | Gateway/distribution HQ, HSRP, OSPF | — | 10.10.250.1, .2 |
| HQ-ASW1 | vIOS-L2 | Access HQ (PC, HQ-SVC, HQ-AUTO) | — | — (mgmt 10.10.46.4) |
| HQ-EDGE1 | vIOS | WAN edge HQ, hub IPsec | 65010 | 10.10.250.3 |
| HN-GW1, HN-GW2, HN-ASW1, HN-EDGE1 | như trên | Hà Nội | 65020 | 10.20.250.1/.2/.3 |
| DN-GW1, DN-GW2, DN-ASW1, DN-EDGE1 | như trên | Đà Nẵng | 65030 | 10.30.250.1/.2/.3 |
| ISP1 / ISP2 | vIOS | Nhà cung cấp mô phỏng | 65100 / 65200 | — |
| HQ-SVC | Ubuntu 22.04 | DHCP, DNS, NTP, Syslog (10.10.47.10) | — | — |
| HQ-AUTO | Ubuntu 22.04 | Máy chạy automation (10.10.46.20, VLAN99) | — | — |
| HQ-PC, HN-PC, DN-PC | Ubuntu 22.04 | Máy người dùng đại diện (DHCP) | — | — |
| INET-PC | Ubuntu 22.04 | "Internet" sau ISP1 (203.0.113.6) | — | — |

IPv6 loopback: `2001:db8:<10|20|30>:fe00::<1|2|3>/128`.

### 2.3 Dây nối (31 link vật lý + 4 tunnel, `Build/01-wiring.csv`)
| Nhóm | Link | Mô tả |
|---|---|---|
| Campus (mỗi site 5 link) | L01–L05 (HQ), L10–L14 (HN), L19–L23 (DN) | GW1–GW2 ×2 (Po1 LACP), GW1–ASW, GW2–ASW (trunk), ASW–PC (access) |
| Underlay | L06/L07, L15/L16, L24/L25 | GW1–EDGE, GW2–EDGE (routed `/31`) |
| Transport | L08/L09, L17/L18, L26/L27 | EDGE–ISP1, EDGE–ISP2 |
| Provider | L37 ISP1–ISP2, L38 ISP1–INET-PC | ISP1 `Gi0/4` tới INET-PC |
| Dịch vụ/quản trị | L34 HQ-ASW1 Gi0/3–HQ-SVC (VLAN80), X01 HQ-ASW1 Gi1/0–HQ-AUTO (VLAN99) | |
| Tunnel logic | T01–T04 | HQ↔HN qua ISP1/ISP2, HQ↔DN qua ISP1/ISP2 |

### 2.4 Phân lớp
- **L2 domain:** trong từng site, giữa ASW và 2 GW (VLAN người dùng, 99, 80 ở HQ). Không kéo VLAN qua WAN.
- **L3 trong site:** SVI trên GW (gateway người dùng), link routed GW–EDGE, OSPF.
- **Demarcation:** cổng EDGE nối ISP (`Gi0/2` ISP1, `Gi0/3` ISP2). Bên ngoài chỉ có địa chỉ công khai; mạng private chỉ đi trong tunnel.
- **Trust zone:** Corporate (VLAN 10/20/30/40), Voice (60), IoT (50), Guest (70), Management (99), Services (80, HQ).

---

## 3. IP Addressing Schema (IPv4/IPv6)

Nguồn: `Baseline/Phase1/Design/ip-addressing.md` (production, đầy đủ VLSM cho 10k+ endpoint), `lab-vlans.csv` (các VLAN dùng trong lab), `Baseline/Phase2/Design/campus-address-matrix.csv`.

### 3.1 Phân cấp
| Cấp | IPv4 | IPv6 |
|---|---|---|
| Site HQ / HN / DN | `10.10.0.0/16` / `10.20.0.0/16` / `10.30.0.0/16` | `2001:db8:10::/48` / `2001:db8:20::/48` / `2001:db8:30::/48` |
| VLAN | `/24` (251 host khả dụng) | `/64`, interface ID SLAAC |
| Link GW–EDGE | `/31` (`10.<site>.240.0/31`…) | `/127` (`2001:db8:<site>:ff00::/127`…) |
| Loopback | `/32` (`10.<site>.250.x`) | `/128` |
| Transport ISP | `/30` công khai giả lập | — (IPv6 chỉ đi trong overlay) |
| Tunnel | `10.250.0.0/30`…`.12/30` | `2001:db8:250:<n>::/127` |

`2001:db8::/32` là prefix tài liệu (RFC 3849), thay bằng GUA thật khi triển khai.
Quy hoạch production (`ip-addressing.md`) chia nhiều VLAN `/24` cho mỗi vai trò theo số endpoint dự kiến (ví dụ HQ Corporate 18 VLAN, DN IoT 36 VLAN) để đủ 10.000+ IoT mà không lãng phí.

### 3.2 VLAN trong lab (`lab-vlans.csv`)
Quy ước mỗi VLAN: VIP HSRP `.1`, GW1 `.2`, GW2 `.3`, ASW (chỉ VLAN99) `.4`; DHCP cấp `.100–.199`; IPv6 GW1 `::2`, GW2 `::3`, VIP link-local `FE80::1`.

| Site | VLAN | Vai trò | IPv4 | IPv6 |
|---|---|---|---|---|
| HQ | 10 | Executive/Finance | 10.10.0.0/24 | 2001:db8:10:a::/64 |
| HQ | 40 | Corporate | 10.10.2.0/24 | 2001:db8:10:28::/64 |
| HQ | 50 | IoT | 10.10.20.0/24 | 2001:db8:10:32::/64 |
| HQ | 60 | Voice | 10.10.24.0/24 | 2001:db8:10:3c::/64 |
| HQ | 70 | Guest | 10.10.44.0/24 | 2001:db8:10:46::/64 |
| HQ | 80 | HQ services (static) | 10.10.47.0/24 | 2001:db8:10:50::/64 |
| HQ | 99 | Management | 10.10.46.0/24 | 2001:db8:10:63::/64 |
| HN | 20 | R&D Engineering | 10.20.0.0/24 | 2001:db8:20:14::/64 |
| HN | 50 / 60 / 70 / 99 | IoT / Voice / Guest / Mgmt | 10.20.14 / .18 / .32 / .34.0/24 | …:32 / :3c / :46 / :63::/64 |
| DN | 30 | Logistics | 10.30.0.0/24 | 2001:db8:30:1e::/64 |
| DN | 50 / 60 / 70 / 99 | IoT / Voice / Guest / Mgmt | 10.30.6 / .42 / .48 / .50.0/24 | …:32 / :3c / :46 / :63::/64 |

VLAN 998: native không dùng trên trunk. VLAN 999: blackhole cho cổng không dùng (shutdown).

### 3.3 Hạ tầng
| Mục | Địa chỉ |
|---|---|
| HQ-GW1–HQ-EDGE1 / HQ-GW2–HQ-EDGE1 | 10.10.240.0/31, 10.10.240.2/31 (EDGE `.1`, `.3`) |
| HN / DN tương tự | 10.20.240.0/31…, 10.30.240.0/31… |
| EDGE–ISP1 (HQ/HN/DN) | 192.0.2.0/30, .4/30, .8/30 (EDGE `.1/.5/.9`, ISP1 `.2/.6/.10`) |
| EDGE–ISP2 (HQ/HN/DN) | 198.51.100.0/30, .4/30, .8/30 |
| ISP1–ISP2 | 203.0.113.0/30 |
| ISP1–INET-PC | 203.0.113.4/30 (INET-PC `.6`, gateway `.5`) |
| Tunnel T01/T02/T03/T04 | 10.250.0.0/30, .4/30, .8/30, .12/30 (HQ `.1/.5/.9/.13`) |

### 3.4 DHCP (13 dải, `Baseline/Phase2/Services/dhcp-scopes.csv`)
Mọi VLAN người dùng của 3 site (trừ 80, 99): `.100–.199`, lease 12 h, router `.1`, DNS `10.10.47.10`, domain `tvi.test`.

---

## 4. Core Infrastructure & Technology Rationale

Mỗi mục: **chọn gì → vì sao (gắn với TVI) → cấu hình cụ thể → bằng chứng**.

### 4.1 Campus L2: 802.1Q, LACP, Rapid-PVST+ (Step 3)
- **Vì sao:** chống broadcast storm và loop (vấn đề hiện tại của TVI), hội tụ nhanh, dự phòng uplink.
- **Cấu hình** (`Baseline/Phase2/Configurations/Phase2/Campus/`):
  - Trunk: `switchport mode trunk`, native VLAN 998, allowed list tường minh, `switchport nonegotiate` (tắt DTP).
  - Po1 giữa GW1–GW2: 2 cổng, `channel-group 1 mode active` (LACP). ASW có 2 uplink **độc lập** tới 2 GW (không EtherChannel xuyên 2 switch vì không có MLAG).
  - Rapid-PVST+: GW1 priority 24576 (root mọi VLAN người dùng), GW2 28672 (root dự phòng); root và HSRP Active cùng nằm ở GW1 để đường L2 tối ưu.
  - Cổng người dùng: `portfast` + `bpduguard`; cổng không dùng: VLAN 999 + shutdown; `vtp mode transparent`.
- **Bằng chứng:** `Implementation/01-phase2-campus/evidence/*.txt` (`show etherchannel summary` → `Po1(SU) LACP Gi0/0(P) Gi0/1(P)`; `show spanning-tree root`; `show interfaces trunk`).

### 4.2 Gateway redundancy: HSRP v2 IPv4 + IPv6 (Step 4)
- **Vì sao:** đề bắt buộc FHRP; HSRP phù hợp Cisco, hỗ trợ IPv6 và tracking.
- **Cấu hình:** nhóm IPv4 = số VLAN, nhóm IPv6 = `10<vlan>` (vd 1020), VIP IPv6 `FE80::1`. GW1 priority 110 + `preempt delay minimum 30`; GW2 100 + `preempt` (không delay — xem 7.1). Tracking: `track 10 interface Gi0/3 line-protocol`, `decrement 20` (110 → 90 < 100).
- **Bằng chứng:** `01-phase2-campus/evidence/*GW*.txt` (`show standby brief`), `02-phase3-underlay/evidence/` (tracking).

### 4.3 Dịch vụ IP tập trung (Step 4)
- **Vì sao:** đề yêu cầu DHCP tập trung ở HQ, relay ở chi nhánh; quản trị một chỗ.
- **Cấu hình:** HQ-SVC chạy dnsmasq (`Baseline/Phase2/Services/HQ-SVC/dnsmasq-tvi.conf`): 13 dải, zone `tvi.test`, `no-resolv`; mọi SVI người dùng có `ip helper-address 10.10.47.10`. Thêm chrony (NTP stratum 8) và rsyslog (UDP 514).
- **Bằng chứng:** `02-phase3-underlay/evidence/HQ-PC-dhcp-dns.txt`, `HQ-SVC-dnsmasq.txt`; `04-phase4b-ipsec-overlay/evidence/branch-dhcp.txt`.

### 4.4 Underlay: OSPFv2 + OSPFv3 (Step 5)
- **Vì sao:** IGP chuẩn, hội tụ nhanh, hỗ trợ IPv6; mỗi site một miền OSPF riêng để lỗi không lan qua WAN.
- **Cấu hình** (`Baseline/Phase3/Configurations/Phase3/Underlay/`): process 10 area 0; router-id = Loopback0; `passive-interface default`, chỉ link GW–EDGE active; `ip ospf network point-to-point`, cost 10; SVI người dùng/VLAN80 quảng bá nhưng passive.
- **Bằng chứng:** `02-phase3-underlay/evidence/*.txt` (EDGE 2 láng giềng FULL, GW 1, cả v4 và v6), `loopback-*.txt` (36/36).

### 4.5 WAN: eBGP transport + GRE/IPsec + overlay BGP (Step 6)
- **Vì sao:**
  - Tách **transport** (ISP chỉ thấy địa chỉ công khai) và **overlay** (mạng private chỉ đi trong tunnel mã hóa) — đáp ứng "secure inter-site" và "no RFC1918 to providers".
  - Hai ISP → hai tunnel mỗi chi nhánh → dự phòng đường; local-preference chọn ISP1 làm chính.
  - GRE mang được routing protocol và IPv6; IPsec mã hóa.
- **Cấu hình:**
  - Transport (`CLI-Reference/04a-transport`): mỗi EDGE eBGP với ISP1, ISP2; `prefix-list NONE out` (không quảng bá gì), chỉ nhận /30 transport + INET; ISP1 LP 200, ISP2 LP 100.
  - IPsec (`04b`, `04c`): IKEv2 AES-CBC-256 / SHA-256 / DH group 14, PSK riêng mỗi tunnel; ESP AES-256 + SHA256-HMAC, transport mode; `tunnel protection ipsec profile`; `ip mtu 1400`; route pin `/32` tới đầu xa qua đúng ISP.
  - Overlay BGP (`04d`): 4 tunnel × 2 AF = 8 phiên, timers 10/30; mỗi site quảng bá đúng VLAN của mình, nhận VLAN site khác; LP 200 cho tunnel qua ISP1.
  - Redistribution (`04e`): BGP → OSPF chỉ prefix trong `OSPF-IN-<site>`, `metric-type 1`, tag 65040.
- **Bằng chứng:** `03-phase4a-transport/evidence/`, `04-phase4b-ipsec-overlay/evidence/` (`show crypto ikev2 sa`, `L08-capture.txt`, `HQ-EDGE1-ipsec-before/after.txt`).
- **Về SD-WAN:** đây là "SD-WAN concepts" bằng IPsec + BGP + chính sách chọn đường; không có controller.

### 4.6 Bảng tổng hợp lựa chọn
| Lĩnh vực | Chọn | Không chọn | Lý do |
|---|---|---|---|
| STP | Rapid-PVST+ | MSTP | Ít VLAN/site, mỗi VLAN tối ưu riêng, đơn giản |
| Gom link | LACP | PAgP/static | Chuẩn mở, phát hiện lỗi cấu hình |
| FHRP | HSRPv2 | VRRP, GLBP | Hỗ trợ IPv6 + tracking trên vIOS; Active trùng STP root |
| IGP | OSPF | EIGRP | Chuẩn mở, dual-stack (v2/v3), đề gợi ý OSPF |
| Inter-site | eBGP | iBGP/OSPF qua WAN | Chính sách theo AS, lọc prefix, cô lập lỗi |
| WAN bảo mật | GRE over IPsec | VTI thuần, DMVPN | Mang IPv6 + routing, dễ kiểm chứng trên vIOS |

---

## 5. Security, QoS & Automation Strategy

### 5.1 Bảo mật (Step 7)
**Mô hình:** phân đoạn theo VLAN/zone; Guest và IoT mặc định bị chặn ra nội bộ; mã hóa WAN; bảo vệ L2 ở cổng truy cập; quản trị qua SSH từ một máy duy nhất. Chính sách mục tiêu đầy đủ: `Baseline/Phase1/Design/security-policy.md`.

| Lớp | Biện pháp | Chi tiết |
|---|---|---|
| Guest (VLAN70) | ACL vào trên SVI `<SITE>-GUEST-IN` | Cho: DHCP, DNS tới HQ-SVC, ICMP/HTTP/HTTPS tới Internet. Chặn: mọi đích nội bộ, kể cả VIP gateway. IPv6: chỉ ND/RA/HSRPv6. |
| IoT (VLAN50) | `<SITE>-IOT-IN` | Chỉ DHCP + DNS (collector IoT chưa có). |
| Internet | PAT `ip nat inside source route-map ... overload` theo ISP | Chỉ VLAN được phép (Corporate, Guest; HQ thêm 40), chỉ tới Internet; traffic tunnel không NAT. |
| L2 | DHCP snooping | Uplink trusted, PC untrusted, rate limit 15 pps, tắt option 82 (relay ở GW). |
| L2 | Port-security | Tối đa 1 MAC/cổng PC, `violation restrict`. |
| L2 | DAI | Kiểm tra ARP theo binding snooping, uplink trusted. |
| WAN | IPsec | AES-256, SHA-256, DH14, PSK riêng mỗi tunnel (không lưu trong repo). |
| Quản trị | Hardening | SSH v2, RSA 2048, AAA local, VTY ACL chỉ `10.10.46.20`, tắt HTTP/HTTPS server, console có method list riêng. |

**Bằng chứng:** `05-phase4c-nat-security/evidence/` — `guest-vlan70-probe.txt`, `iot-vlan50-probe.txt` (ma trận ALLOW/BLOCK), `l2-attack-tests.txt`, `HN-ASW1-l2sec-before/after.txt` (log `%SW_DAI-4-DHCP_SNOOPING_DENY`, `%DHCP_SNOOPING-5-DHCP_SNOOPING_UNTRUSTED_PORT`).
**ZTNA/SASE, NGFW:** chỉ trình bày ở mức thiết kế (xem `architecture-decisions.md`).

### 5.2 QoS (Step 8)
| Thành phần | Cấu hình |
|---|---|
| Phân loại & đánh dấu | `LAB-MARK` input trên cổng LAN của EDGE: UDP 5004 → **EF**, 5006 → **AF31**, 5201 → default; ACL voice/video có `deny ip any any fragments` đầu tiên |
| Hàng đợi | `LAB-PARENT` (shape) → `LAB-CHILD`: EF `priority` (LLQ), AF31 `bandwidth` (CBWFQ), class-default `fair-queue`; gắn output trên cổng ISP |
| Đối chứng | `LAB-CONTROL`: cùng shaper, không LLQ |
| Đánh dấu qua tunnel | DSCP được GRE và IPsec chép ra header ngoài — capture thấy `ESP tos 0xb8` (EF) |
| Tốc độ lab | shape 512 kbps, priority 160 kbps, AF31 120 kbps (thu nhỏ từ 2 Mbps/400/300 vì vIOS-L2 chỉ ~1,3 Mbps — xem 7.5) |

Kết quả → mục 6.6.

### 5.3 Automation (Step 9)
- **Công cụ:** `Baseline/Phase5/Automation/auto_provision.py` (Python 3, Netmiko 4.8, paramiko 3.4.1, PyYAML) chạy trên HQ-AUTO.
- **Đầu vào:** `inventory.yaml` (hostname, IP, `device_type: cisco_ios`, port, site, role, enabled), `vlan-payload.yaml` (VLAN theo site).
- **Bảo mật credential:** username/password qua biến môi trường `TVI_SSH_USER`, `TVI_SSH_PASSWORD` hoặc `getpass`; host key kiểm tra nghiêm (`ssh_strict=True`, `known_hosts` đã đối chiếu với console).
- **Chế độ:** `plan` (offline) · `backup` (before/after `show running-config` + `show ip interface brief`) · `validate` (VLAN, baseline, OSPF/BGP peer) · `apply` (tính delta, chỉ đẩy phần thiếu → idempotent; `--allow-aaa`, `--save`).
- **Baseline đẩy:** `aaa authentication login default local`, `ntp server 10.10.47.10`, `logging host 10.10.47.10`, `banner motd`.
- **Đầu ra:** `backups/<run-id UTC>/<host>_{before,after}_backup.cfg`, `_interfaces.txt`, `results.json`; `logs/automation.log` (cả lỗi timeout/auth/KEX).
- **Bằng chứng:** `07-phase5-automation/evidence/` → mục 6.7.

---

## 6. Testing, Verification & Failover

Gợi ý chụp màn hình: mở file evidence tương ứng, chụp đoạn lệnh + kết quả.

### 6.1 Layer 2 & HSRP (`01-phase2-campus/evidence/`)
| Kiểm tra | Kết quả |
|---|---|
| Po1 | 6/6 gateway `Po1(SU)`, 2 cổng `(P)` |
| STP | GW1 root mọi VLAN người dùng; ASW root port Gi0/0 cost 4 |
| HSRP | GW1 Active / GW2 Standby cho mọi nhóm IPv4 và IPv6, cả 3 site |
| Endpoint | PC ping VIP, `.2`, `.3`, loopback EDGE: 0% mất |

### 6.2 Underlay (`02-phase3-underlay/evidence/`)
| Gate | Kết quả |
|---|---|
| Láng giềng OSPF | EDGE: 2 FULL (v4) + 2 FULL (v6); GW: 1 + 1 — đúng thiết kế |
| Loopback trong site | 36/36 ping thành công (18 cặp × IPv4/IPv6) |
| Route dịch vụ | HQ-EDGE1: `O 10.10.47.0/24 [110/11]` |

### 6.3 WAN (`03-*`, `04-*/evidence/`)
| Kiểm tra | Kết quả |
|---|---|
| Transport BGP | 7 phiên Established; ISP không có prefix private |
| IPsec | 4 SA IKEv2 `READY`, 4 phiên `UA`; 8/8 ping inner 100%; `pkts encaps` +40 mỗi tunnel; capture L08 chỉ thấy ESP |
| Overlay | 8 phiên (4 IPv4 + 4 IPv6), mỗi phiên 5 prefix; tổng 15 phiên BGP |
| Inter-site | DN → HN: DN-GW1 → DN-EDGE1 → T03 → HQ-EDGE1 → T01 → HN-EDGE1 → HN-GW1 → HN-PC |
| DHCP chi nhánh qua WAN | HN-PC `10.20.0.168`, DN-PC `10.30.0.167` |

### 6.4 Bảo mật (`05-phase4c-nat-security/evidence/`)
| Luồng | Guest | IoT |
|---|---|---|
| DHCP, DNS tới HQ-SVC | ALLOW | ALLOW |
| Ping/HTTP tới Internet | ALLOW | BLOCK |
| SSH tới Internet | BLOCK | — |
| HQ-PC, DN-PC, HQ-SVC (ngoài DNS) | BLOCK | BLOCK |
| VIP gateway, loopback | BLOCK | BLOCK |

| Tấn công thử | Kết quả |
|---|---|
| Giả mạo IP (không có binding) | 100% bị chặn; DAI drop 0 → 2, log `Invalid ARPs` |
| DHCP server giả trên cổng PC | 5/5 OFFER bị loại; không gói nào lên uplink |
| NAT | INET-PC thấy nguồn `192.0.2.5` (công khai); HQ-SVC thấy IP private gốc khi qua tunnel |

### 6.5 Failover (đề yêu cầu demo hội tụ < 3 phút)
| Kịch bản | Cách tạo lỗi | Gián đoạn đo được | File |
|---|---|---|---|
| Gateway mất SVI | `shutdown` Vlan20 trên HN-GW1 | **5,4 s**; khôi phục (preempt) 0,2 s | `01-phase2-campus/evidence/HN-PC-hsrp-failover-ping.txt` |
| Gateway mất uplink | `shutdown` Gi0/3 trên HN-GW1 (tracking) | **34,4 s → 2,8 s** sau khi sửa preempt GW2; khôi phục 0 | `02-phase3-underlay/evidence/HN-PC-tracking-ping*.txt` |
| Mất ISP1 tại HN (tunnel) | `shutdown` Gi0/2 trên HN-EDGE1 | **~25 s** (chờ BGP hold 30 s ở HQ); khôi phục 0 | `04-phase4b-ipsec-overlay/evidence/HN-PC-wan-failover-ping.txt` |
| Mất ISP1 tại HN (Internet) | như trên | **0 gói mất**, NAT chuyển `198.51.100.5` | `05-phase4c-nat-security/evidence/HN-PC-internet-via-isp2.txt` |

Phương pháp: PC ping liên tục 5 gói/s (`ping -D -i 0.2`), đếm số thứ tự bị thiếu × 0,2 s.

### 6.6 QoS (`06-phase5-qos/evidence/final-udp-probe/`)
Voice 64 kbps (50 gói/s × 160 B), nền ~900 kbps (86 gói/s × 1.300 B), HN → HQ, mỗi kịch bản 3 lần:

| Kịch bản | Voice mất | Voice jitter | Nền mất |
|---|---|---|---|
| A — không nghẽn | 0% (×3) | 3,9–6,1 ms | — |
| B — shaper, không LLQ | **56,8–62,2%** | 13–18 ms | 56–61% |
| C — shaper + LLQ | **0% (×3)** | 3,3–5,4 ms | 86–89% |

HN-ASW1 uplink output drops = 0 ở cả 9 lần → điểm nghẽn là WAN shaper, không phải LAN.

### 6.7 Automation (`07-phase5-automation/evidence/`)
| Lệnh | Kết quả |
|---|---|
| `backup` 12 thiết bị | 12/12 PASS |
| `apply --allow-aaa --save` HQ-GW1 | PASS `changed=True saved=True` |
| `apply` lần 2 | PASS `changed=False` (idempotent) |
| `validate` HQ-GW1 | PASS |
| `apply` 8 switch campus còn lại | 8/8 PASS |
| Diff before/after | thêm đúng 4 dòng AAA/logging/banner/NTP |
| NTP / Syslog | `*~10.10.47.10 st 8` sys.peer; HQ-SVC nhận log từ 9 nguồn |
| Host key | 12/12 MATCH (mạng = console) |

### 6.8 Kiểm thử đầu-cuối cuối cùng (`08-final-e2e/end-to-end.txt`)
Ma trận ping HQ-PC / HN-PC / DN-PC ↔ nhau, ↔ HQ-SVC, ↔ INET-PC: **15/15 đạt 0% mất gói**. DN ra Internet đi thẳng ISP1 của DN (`192.0.2.10`).

---

## 7. Challenges & Solutions

Đề yêu cầu 1 trang "Challenges & Solutions". Dưới đây là các vấn đề thật đã gặp, có số liệu.

### 7.1 Failover chậm vì preempt delay ở gateway dự phòng
- **Hiện tượng:** GW1 mất uplink → priority 90, nhưng GW2 (100) chờ `preempt delay minimum 30` → mất 34,4 s, GW1 vẫn nhận traffic mà không có đường ra.
- **Giải pháp:** GW2 preempt không delay; GW1 giữ delay 30 s khi giành lại (chờ OSPF hội tụ). Kết quả 2,8 s.

### 7.2 OSPFv3 không lên ở EDGE
- **Hiện tượng:** OSPFv2 FULL, OSPFv3 0 láng giềng; `no passive-interface` dưới `ipv6 router ospf` bị IOS bỏ qua không báo lỗi.
- **Nguyên nhân:** lệnh đứng trước khi interface có IPv6.
- **Giải pháp:** lặp lại khối ở cuối file; FULL ngay.

### 7.3 ACL Guest/IoT chặn DHCP chi nhánh
- **Hiện tượng:** client IoT không nhận OFFER dù HQ-SVC đã gửi.
- **Nguyên nhân:** ECMP ở EDGE đưa reply dành cho relay GW2 tới GW1, GW1 chuyển qua VLAN50 sang GW2 → đi **vào** SVI GW2 → bị `deny ip any any`.
- **Giải pháp:** thêm `permit udp host 10.10.47.10 eq bootps <subnet> eq bootps` trước deny. Phát hiện bằng capture đồng thời trên L15/L16.

### 7.4 Phân mảnh IP làm sai phân loại QoS
- **Hiện tượng:** có LLQ mà voice vẫn mất 77–81%; class EF đếm ~4.500 gói/lần (gấp 3 voice).
- **Nguyên nhân:** gói nền vượt `ip mtu 1400` → phân mảnh; mảnh không đầu không có cổng UDP nhưng IOS cho khớp `permit udp ... eq 5004` theo địa chỉ IP → nửa luồng nền thành EF.
- **Giải pháp:** `deny ip any any fragments` đầu ACL voice/video; gói nền 1.300 B. Voice còn 0%.

### 7.5 Giới hạn hiệu năng của trình giả lập
- **Hiện tượng:** với tốc độ gốc (2 Mbps, nền 3 Mbps), gói rơi ở HN-ASW1 uplink (2.178 drops/15 s) trước điểm QoS.
- **Giải pháp:** thu nhỏ tốc độ giữ nguyên tỷ lệ; ghi output drops LAN mỗi lần đo để chứng minh điểm nghẽn ở WAN.

### 7.6 iperf3 không đo được khi nghẽn
- **Hiện tượng:** kịch bản không LLQ, kênh TCP điều khiển của iperf3 bị rớt → không có kết quả.
- **Giải pháp:** viết `udp_probe.py` (UDP có số thứ tự + timestamp, jitter RFC 3550, không cần kênh điều khiển).

### 7.7 Tương thích SSH với IOS 15
- **Hiện tượng:** OpenSSH 8.9 và paramiko 5.x từ chối KEX SHA-1 duy nhất mà IOS 15 hỗ trợ.
- **Giải pháp:** paramiko 3.4.1 cho automation; khi ghi nhận host key chỉ bật `group14-sha1` cho lần thăm dò, rồi đối chiếu với console.

### 7.8 Sai tên cổng trong tài liệu
- vIOS-L3 đánh số `Gi0/0–0/7` một slot; cổng thứ 5 của ISP1 là `Gi0/4`, không phải `Gi1/0` → sửa cấu hình và bảng dây.

### 7.9 Vận hành lab
- Nested virtualization bị Hyper-V/VBS chiếm → tắt VBS, Memory integrity, `hypervisorlaunchtype off`.
- Port-security khóa nhầm MAC của bridge EVE (bridge `ageing_time 0` phát tràn mọi frame) → ARP tĩnh + `ebtables` cho đường truy cập kiểm thử.

### 7.10 Gợi ý trình bày (tiêu chí Formatting 10%)
- Một file PDF, có mục lục, đánh số trang, tiêu đề phân cấp, chú thích hình/bảng.
- Mỗi giao thức: lý do → cấu hình chính (trích 5–10 dòng từ `Configurations/`) → bằng chứng (ảnh chụp output).
- Không dán nguyên văn văn bản AI chưa chỉnh sửa (đề cấm); diễn đạt lại bằng lời của nhóm.

---

## 8. Phụ lục: bảng tra bằng chứng

| Cần minh họa | File |
|---|---|
| Cấu hình cuối của từng thiết bị | `Configurations/<Site>_Startup_Configs/<host>.cfg` |
| `show etherchannel`, `spanning-tree`, `standby` | `Implementation/01-phase2-campus/evidence/<host>.txt` |
| OSPF neighbor/route, loopback ping | `Implementation/02-phase3-underlay/evidence/` |
| DHCP lease + DNS | `02-phase3-underlay/evidence/HQ-PC-dhcp-dns.txt`, `04-*/evidence/branch-dhcp.txt` |
| BGP transport | `Implementation/03-phase4a-transport/evidence/<host>.txt` |
| IKEv2 SA, ESP capture, counters | `Implementation/04-phase4b-ipsec-overlay/evidence/` |
| NAT translations | `05-phase4c-nat-security/evidence/HN-EDGE1.txt`, `nat-endpoint-tests.txt` |
| ACL allow/block | `05-*/evidence/guest-vlan70-probe.txt`, `iot-vlan50-probe.txt` |
| DAI / snooping logs | `05-*/evidence/HN-ASW1-l2sec-after.txt` |
| QoS policy counters, kết quả | `06-phase5-qos/evidence/final-udp-probe/` |
| Automation output, diff, log | `07-phase5-automation/evidence/` |
| Ping/traceroute đầu-cuối | `08-final-e2e/end-to-end.txt` |
| Trình tự dựng lab | `docs/RUNBOOK.md`, `Implementation/00-lab-setup/README.md` |
| Những gì chưa làm | `docs/KNOWN-GAPS.md` |

### Lệnh nên trình diễn trong buổi demo (15 phút)
1. `show standby brief`, `show ip ospf neighbor`, `show bgp ipv4 unicast summary`, `show crypto session` trên HQ-EDGE1.
2. Từ HN-PC: `ping 10.10.47.10`, `traceroute 10.30.0.167`, `ping 203.0.113.6`.
3. Failover: HN-PC `ping -D -i 0.2 10.20.250.3` trong khi `shutdown` Gi0/3 trên HN-GW1 (~3 s).
4. Automation trên HQ-AUTO: `python3 Automation/auto_provision.py apply --target HQ-GW1 --yes` → `changed=False`.
