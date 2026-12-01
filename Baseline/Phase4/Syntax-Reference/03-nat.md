# Dual ISP PAT example — HN edge

Only local engineering and guest sources to isolated INET /30. Match outgoing ISP so NAT uses its address. Do not translate private tunnel traffic. IOS route-map and overload behavior require runtime tests.
```cisco
ip access-list extended HN-PAT
 permit ip 10.20.0.0 0.0.0.255 203.0.113.4 0.0.0.3
 permit ip 10.20.32.0 0.0.0.255 203.0.113.4 0.0.0.3
route-map PAT-ISP1 permit 10
 match ip address HN-PAT
 match interface GigabitEthernet0/2
route-map PAT-ISP2 permit 10
 match ip address HN-PAT
 match interface GigabitEthernet0/3
interface GigabitEthernet0/0
 ip nat inside
interface GigabitEthernet0/1
 ip nat inside
interface GigabitEthernet0/2
 ip nat outside
interface GigabitEthernet0/3
 ip nat outside
ip nat inside source route-map PAT-ISP1 interface GigabitEthernet0/2 overload
ip nat inside source route-map PAT-ISP2 interface GigabitEthernet0/3 overload
```
HQ allowed source subnets 10.10.0.0/24, 10.10.2.0/24, 10.10.44.0/24; DN 10.30.0.0/24 and 10.30.48.0/24. No tunnel NAT outside. IPv6 remains routed private overlay only. Test new flows after failover; existing sessions may reset. INET-PC only provides ping; HTTP/HTTPS needs test service, not currently included.
