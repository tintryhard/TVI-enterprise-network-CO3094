# Guest and access security examples — HN

Example HN VLAN70 ingress ACL, applied on both HN gateways after creating and reviewing. HSRPv2 IPv4 control permit from physical gateway addresses; verify actual version. DHCP broadcast and unicast renewal must work. This is not a stateful firewall. Do not apply before baseline tests; preserve control plane. For other sites use their subnet and gateway IPs from campus matrix.
```cisco
ip access-list extended HN-GUEST-IN
 permit udp host 10.20.32.2 host 224.0.0.102 eq 1985
 permit udp host 10.20.32.3 host 224.0.0.102 eq 1985
 permit udp any eq bootpc host 255.255.255.255 eq bootps
 permit udp 10.20.32.0 0.0.0.255 eq bootpc host 10.10.47.10 eq bootps
 permit udp 10.20.32.0 0.0.0.255 host 10.10.47.10 eq domain
 permit tcp 10.20.32.0 0.0.0.255 host 10.10.47.10 eq domain
 permit icmp 10.20.32.0 0.0.0.255 host 203.0.113.6 echo
 permit tcp 10.20.32.0 0.0.0.255 host 203.0.113.6 eq 80
 permit tcp 10.20.32.0 0.0.0.255 host 203.0.113.6 eq 443
 deny ip any any
interface Vlan70
 ip access-group HN-GUEST-IN in
```
IPv6 reference pattern: allow required HSRPv6 control and essential ICMPv6 ND/PMTUD; no guest global traffic beyond explicit approved services (IPv6 DNS not implemented in Phase2). Verify actual HSRPv6 source and syntax first.
```cisco
ipv6 access-list HN-GUEST6-IN
 permit udp fe80::/10 host ff02::66 eq 2029
 permit icmp any any nd-ns
 permit icmp any any nd-na
 permit icmp any any router-solicitation
 permit icmp any any packet-too-big
 permit icmp any any destination-unreachable
 permit icmp any any time-exceeded
 permit icmp any any parameter-problem
 deny ipv6 any any
interface Vlan70
 ipv6 traffic-filter HN-GUEST6-IN in
```
This does not block malicious same-link RA; use RA Guard on host ports if supported. Control-plane ICMPv6 policy may need additions based on captures. IoT ACL follows DHCP/DNS/control exceptions, then verified collector-only destinations and deny rest. For management, use console first and restricted VTY access-class (IPv4 and IPv6 where supported); no credentials included.

DHCP Snooping on HN-ASW1: do not trust host access ports. No Option82 in this small lab to avoid unexpected relay policies. Verify binding before enabling DAI. Use DHCP client rather than static PC for this test.
```cisco
ip dhcp snooping
ip dhcp snooping vlan 20,50,60,70
no ip dhcp snooping information option
interface GigabitEthernet0/0
 ip dhcp snooping trust
interface GigabitEthernet0/1
 ip dhcp snooping trust
interface GigabitEthernet0/2
 ip dhcp snooping limit rate 15
 switchport port-security
 switchport port-security maximum 1
 switchport port-security violation restrict
```
After authorized DHCP binding observed:
```cisco
interface GigabitEthernet0/0
 ip arp inspection trust
interface GigabitEthernet0/1
 ip arp inspection trust
ip arp inspection vlan 20,50,60,70
```
HQ DHCP VLANs 10,40,50,60,70; DN 30,50,60,70. Management VLAN99 static and excluded from DAI in reduced lab; document boundary. Trust on these two upstream trunks assumes only managed gateways connected; no DAI claim on distribution switches or DC. Static user endpoints need precise valid ARP ACL/binding, not trusted host ports. Existing Phase2 PortFast/BPDU Guard and unused port shutdown preserved. Verify `show ip dhcp snooping binding`, `show ip arp inspection statistics`, `show port-security interface Gi0/2`. Only use negative tests within isolated lab and restore test clients.
