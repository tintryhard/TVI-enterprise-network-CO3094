# Cisco IOS syntax reference — HN example, not a complete config

Use `Design/bgp-neighbors.csv` and `prefix-sets.csv` to construct all neighbor filters and network statements. Never activate a neighbor before attaching filters. Example HN ISP1 inbound allows 192.0.2.0/30, .4/30, .8/30 and 203.0.113.4/30; outbound deny all. Provider originates connected network statements on its own ASN. Use `no bgp default ipv4-unicast` only for new process and explicitly activate AFs. Example:

```cisco
ip prefix-list ISP1-IN seq 10 permit 192.0.2.0/30
ip prefix-list ISP1-IN seq 20 permit 192.0.2.4/30
ip prefix-list ISP1-IN seq 30 permit 192.0.2.8/30
ip prefix-list ISP1-IN seq 40 permit 203.0.113.4/30
ip prefix-list NONE seq 5 deny 0.0.0.0/0 le 32
route-map ISP1-PREF permit 10
 set local-preference 200
router bgp 65020
 bgp router-id 10.20.250.3
 no bgp default ipv4-unicast
 neighbor 192.0.2.6 remote-as 65100
 address-family ipv4 unicast
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 prefix-list ISP1-IN in
  neighbor 192.0.2.6 prefix-list NONE out
  neighbor 192.0.2.6 route-map ISP1-PREF in
 exit-address-family
```
Overlay example T01 HN side (complete prefix lists from matrix first; HN4 exactly local 5 prefixes; REMOTE-HN4 exactly HQ and DN; equivalent IPv6 lists).
```cisco
router bgp 65020
 neighbor 10.250.0.1 remote-as 65010
 neighbor 10.250.0.1 timers 10 30
 neighbor 2001:db8:250:1:: remote-as 65010
 neighbor 2001:db8:250:1:: timers 10 30
 address-family ipv4 unicast
  neighbor 10.250.0.1 activate
  neighbor 10.250.0.1 prefix-list REMOTE-HN4 in
  neighbor 10.250.0.1 prefix-list HN4 out
  neighbor 10.250.0.1 route-map ISP1-PREF in
  network 10.20.0.0 mask 255.255.255.0
 exit-address-family
 address-family ipv6 unicast
  neighbor 2001:db8:250:1:: activate
  neighbor 2001:db8:250:1:: prefix-list REMOTE-HN6 in
  neighbor 2001:db8:250:1:: prefix-list HN6 out
  neighbor 2001:db8:250:1:: route-map ISP1-PREF in
  network 2001:db8:20:14::/64
 exit-address-family
```
Add remaining local active network statements and T02 peer; HQ uses other branch plus HQ prefixes outbound. `OSPF-IN-HN4/6` exact prefix lists from CSV are prerequisites; do not create empty permit route-map. OSPFv2/legacy OSPFv3 syntax reference:
```cisco
route-map WAN-TO-OSPF4 permit 10
 match ip address prefix-list OSPF-IN-HN4
 set tag 65040
route-map WAN-TO-OSPF6 permit 10
 match ipv6 address prefix-list OSPF-IN-HN6
 set tag 65040
router ospf 10
 redistribute bgp 65020 subnets metric 20 metric-type 1 route-map WAN-TO-OSPF4
ipv6 router ospf 10
 redistribute bgp 65020 metric 20 metric-type 1 route-map WAN-TO-OSPF6
```
Check CLI `?` for actual version; do not import public routes or default. Verify `show ip bgp`, `show bgp ipv6 unicast`, `show ip route ospf`, `show ipv6 route ospf`. If IPv6 prefix-list/redistribution unsupported, document and fix with compatible image; don't silently permit all.
