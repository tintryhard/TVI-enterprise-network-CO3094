# Linux endpoint profile (no extra image)
All four endpoints use the same Ubuntu Server minimal image as the Linux service/controller. Actual NIC candidates eth0; inspect `ip -br link`. Configure static temporary address via netplan or `sudo ip addr replace ADDRESS dev eth0; sudo ip link set eth0 up; sudo ip route replace default via GATEWAY dev eth0`; avoid simultaneous DHCP/static settings. Switch to DHCP by enabling `dhcp4: true` in the verified netplan and removing temporary static addresses/routes; `sudo netplan apply` from console. Alternatively use `sudo dhclient -v eth0` if installed and no other DHCP client active. Confirm lease via `ip -br addr`, `ip route`; DNS via `resolvectl status` or `dig @10.10.47.10 svc.tvi.test`.

| Node | IPv4 test address | Gateway |
|---|---|---|
| HQ-PC | 10.10.0.100/24 temporary | 10.10.0.1 |
| HN-PC | 10.20.0.100/24 temporary | 10.20.0.1 |
| DN-PC | 10.30.0.100/24 temporary | 10.30.0.1 |
| INET-PC | 203.0.113.6/30 | 203.0.113.5 |

For campus static IPv6 use the corresponding /64 and HSRPv6 virtual link-local FE80::1 only if verified. `ping -c 5 ADDRESS`, `ping -6 -c 5 ADDRESS`, `ping -D -i 0.2 ADDRESS` (continuous until Ctrl+C). When DAI enabled, user endpoints must use DHCP and acquire binding, not temporary static. QoS: install iperf3/tcpdump ahead of time and reuse endpoints, no new image. Save guest network settings separately, verify after reboot.
