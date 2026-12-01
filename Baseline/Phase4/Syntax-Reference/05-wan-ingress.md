# Optional WAN ingress ACL syntax reference — isolated HN ISP1 lab

Use only after BGP, encrypted tunnel and PAT tests pass. This narrow example supports INET-PC ICMP echo replies, transport control, and selected ICMP errors; it is NOT a generic Internet firewall and does not allow arbitrary application return traffic. Repeat per actual local/peer addresses, include both HQ peers per ISP on HQ edge. Verify IOS ACL/NAT order and crypto behavior with counters and capture. Apply from console; remove attachment immediately if an essential flow fails. For broader TCP/UDP traffic use verified stateful inspection policy, not a blanket permit. Do not claim production NGFW.

```cisco
ip access-list extended HN-ISP1-IN
 permit tcp host 192.0.2.6 host 192.0.2.5 eq bgp
 permit tcp host 192.0.2.6 eq bgp host 192.0.2.5
 permit udp host 192.0.2.1 host 192.0.2.5 eq 500
 permit udp host 192.0.2.1 host 192.0.2.5 eq 4500
 permit esp host 192.0.2.1 host 192.0.2.5
 permit icmp host 203.0.113.6 host 192.0.2.5 echo-reply
 permit icmp host 192.0.2.1 host 192.0.2.5 echo-reply
 permit icmp host 192.0.2.6 host 192.0.2.5 echo-reply
 permit icmp any host 192.0.2.5 unreachable
 permit icmp any host 192.0.2.5 time-exceeded
 deny ip any any
interface GigabitEthernet0/2
 ip access-group HN-ISP1-IN in
```

This example deliberately denies clear GRE. If lab uses NAT-T or path MTU behavior beyond these assumptions, inspect captures and adapt explicit permits. Limit ICMP sources as operationally feasible; rate limiting/control-plane protection is separate. For TCP/HTTP/HTTPS tests mentioned in guest ACL, provision actual endpoint and verify stateful return policy first. No IPv6 transport on WAN links. Rollback `no ip access-group HN-ISP1-IN in` under actual interface.
