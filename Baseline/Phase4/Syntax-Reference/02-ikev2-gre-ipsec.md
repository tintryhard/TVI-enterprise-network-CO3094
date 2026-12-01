# T01 syntax reference — HN side (adapt peer and PSK)

Reference example, not a ready-to-paste file. Keep tunnel shutdown until both sides have matching profiles. Check crypto feature set. Distinct secret per tunnel, configure outside Git, no placeholder as real PSK. At HQ reverse source/destination, inner addresses and peer identity using CSV. GRE/IPsec transport mode protects GRE encapsulated dual-stack packet. Do not enable a cleartext fallback.

```cisco
ip route 192.0.2.1 255.255.255.255 GigabitEthernet0/2 192.0.2.6
ip route 192.0.2.1 255.255.255.255 Null0 254
crypto ikev2 proposal TVI-IKE
 encryption aes-cbc-256
 integrity sha256
 group 14
crypto ikev2 policy TVI-IKE-POL
 proposal TVI-IKE
crypto ikev2 keyring TVI-T01-KEY
 peer HQ-ISP1
  address 192.0.2.1
  pre-shared-key local <LOCAL_SECRET>
  pre-shared-key remote <REMOTE_SECRET>
crypto ikev2 profile TVI-T01-IKE
 match identity remote address 192.0.2.1 255.255.255.255
 identity local address 192.0.2.5
 authentication local pre-share
 authentication remote pre-share
 keyring local TVI-T01-KEY
crypto ipsec transform-set TVI-GRE esp-aes 256 esp-sha256-hmac
 mode transport
crypto ipsec profile TVI-T01-IPSEC
 set transform-set TVI-GRE
 set ikev2-profile TVI-T01-IKE
interface Tunnel100
 shutdown
 ip address 10.250.0.2 255.255.255.252
 ipv6 address 2001:db8:250:1::1/127
 ip mtu 1400
 ipv6 mtu 1400
 tunnel source GigabitEthernet0/2
 tunnel destination 192.0.2.1
 tunnel mode gre ip
 tunnel protection ipsec profile TVI-T01-IPSEC
 ! no shutdown only after both ends verified
```
For PSKs local/remote keys must match the other side's remote/local respectively. Feature availability and crypto spelling vary by IOS. Verify `show crypto ikev2 sa`, `show crypto ipsec sa`, `show interface Tunnel100`, sourced ping v4/v6 and capture protected traffic. Tunnel up/up alone is not proof of encryption. If PMTUD fails, check outer MTU/ESP overhead and ICMP; don't lower IPv6 MTU below 1280.
