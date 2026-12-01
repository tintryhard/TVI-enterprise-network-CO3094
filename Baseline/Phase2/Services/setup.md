# HQ-SVC — centralized DHCP and DNS proof of concept

Applied lab configuration (interface `ens3`, `bind-dynamic`, systemd override, netplan) and service-level check results: see `HQ-SVC/README.md`.

Use a dedicated Ubuntu/Debian Linux guest on the isolated TVI lab only. No DHCP server on the host's actual LAN. Install packages before connecting the isolated NIC, or using a temporary separate package-installation interface then disconnect it. Do not bridge lab DHCP to the physical network.

1. On the Linux service node: `sudo apt update && sudo apt install dnsmasq dnsutils tcpdump` (requires package access). Save existing configuration if any. Identify lab NIC with `ip -br link` and `ip -br addr`.
2. Set static IPv4 (example uses `ens3`; replace with actual dedicated NIC). These `ip` commands are runtime-only; use guest's existing network manager/netplan for persistent setup after confirming interface and avoiding conflicting DHCP client. Use console; never flush your management/Internet interface.
```
sudo ip link set ens3 up
sudo ip addr add 10.10.47.10/24 dev ens3
sudo ip route replace default via 10.10.47.1 dev ens3
ip -br addr
ip route
ping -c 3 10.10.47.1
```
Only the dedicated lab interface should carry this IP; stop any conflicting automatic DHCP for that NIC. The service host .10 provides DHCP and DNS. .11-.14 remain reserved for future services; do not claim NTP/syslog/AAA are active. Optional IPv6 static 2001:db8:10:50::10/64; default route needs verified virtual link-local/RA on HQ campus VLAN80, not assumed.
3. Copy example to `/tmp/tvi-dnsmasq.conf` and change `LAB_NIC_REPLACE` to actual lab interface. If package default instance is running, stop it **on this dedicated guest only** (`sudo systemctl stop dnsmasq`). Check port 53 and UDP 67 conflicts with `sudo ss -luntp`.
```
sudo dnsmasq --test --conf-file=/tmp/tvi-dnsmasq.conf
sudo dnsmasq --no-daemon --conf-file=/tmp/tvi-dnsmasq.conf
```
Keep console open, collect output. This foreground test is not persistent after reboot; if needed install a dedicated service after reviewing package service settings. Do not run two DHCP servers on same segment. For production-like final setup make config persistent and verify service restart before demo.
4. On Linux endpoint PC: use `sudo dhclient -v eth0` (if installed, otherwise configure netplan DHCP) and `ip -br addr` (verify syntax with `?` if version differs). Expected IP .100-.199 from the right VLAN, /24, gateway .1, DNS 10.10.47.10. Use `ping 10.10.47.10` from HQ or routed branch after WAN. Verify actual DNS resolution from a Linux endpoint in the tested source VLAN, not just service host:
```
dig @10.10.47.10 svc.tvi.test A +short
```
Expected 10.10.47.10. If Linux client uses DHCP, obtain lease with guest network manager or installed DHCP client, inspect `ip -br addr; ip route; resolvectl status` as applicable. `dig` with explicit server verifies reachability/query; also verify DHCP-provided DNS option in lease and ordinary resolver if available. Test DNS via TCP as well: `dig +tcp @10.10.47.10 svc.tvi.test A +short`.
5. Use server-side console log and packet capture: `sudo tcpdump -ni ens3 -vv 'udp port 67 or udp port 68 or port 53'`. Expect relay unicast on server segment and broadcast DORA on client VLAN. Check giaddr against requesting VLAN's gateway SVI (.2 or .3). Capture actual output, not sample output. For multiple DHCP relays duplicates can be normal. Inspect `/var/lib/misc/dnsmasq.leases` if created.

13 dynamic scopes (all user campus VLANs (excluding management and service VLAN80)); .100-.199 per /24, lease 12h, explicit netmask and per-scope router/DNS options. .1-.4 reserved as needed, .20/.21 for static tests, no dynamic ranges for management or HQ services VLAN80. No upstream DNS (`no-resolv`) by design; only local `tvi.test` is tested. Guest DNS here is temporary functional testing, not final security policy; Phase 4 must separate guest resolver access or enforce restricted DNS policy. No external internet connectivity is claimed. IPv6 uses SLAAC/RA for campus; DHCPv6 is not required by this reference and is not claimed implemented. If instructor requires DHCPv6, add a verified module.
