# Lab security policy and boundaries

Baseline production policy: default deny between zones, stateful return at firewall, ZTNA/MFA for remote apps. Lab policy below is a constrained stateless approximation and must be implemented/tested by team. DNS/DHCP exception retains Guest prefixes in overlay: DHCP Discover/Request UDP 68→67, DNS TCP/UDP 53 to 10.10.47.10; guest DHCP relay GIADDR and renewal return paths must remain routed. Existing dnsmasq has only a lab record and no upstream forwarding; do not claim real recursive DNS or expose sensitive records. For production use separate guest resolver/view and stateful firewall. IPv6 DNS service not configured in Phase2; clients can use IPv4 DNS on dual-stack. Do not invent IPv6 DNS availability.

| Source zone | Explicit permitted flows (lab target) | Default restrictions |
|---|---|---|
| Guest | DHCP, DNS to HQ-SVC, ICMP/HTTP/HTTPS to simulated INET target, essential FHRP/ND/PMTUD | No corporate, IoT, management or other site private access; no IPv6 Internet |
| IoT | DHCP/DNS, approved collector only after service IP and MQTT TLS/HTTPS verified | No direct corporate or Internet; collector is pending |
| Executive/Corporate/Engineering/Logistics | DHCP/DNS, designated demo app or temporary diagnostic ICMP to approved endpoint, IPv4 simulated Internet | No unrestricted management/Guest or cross-role application access |
| Voice | DHCP/DNS, approved call service when deployed | No direct Internet; voice service/QoS pending |
| Management | Named admin from HQ management VLAN (10.10.46.20; proposed static test host, confirm before use), approved automation host 10.10.47.10 if SSH needed | VTY restricted, no unauthenticated access; no Internet PAT |
| DC services | Replies to approved flows; service host firewall only required ports | No blanket initiator access to clients |
| WAN transport | Exact provider BGP, pinned IKEv2/ESP/NAT-T and needed ICMP between known peers | No private route leaks; no exposed management services |

Use SVI ingress ACL on both gateways per VLAN; traffic returning from routed networks enters other interfaces. Inbound ACL is not stateful and does not inspect same VLAN or unsolicited server-to-client flows; add complementary direction rules or actual stateful zone firewall before claiming full isolation. For IPv6 retain essential ICMPv6 neighbor discovery, router solicitation/advertisement as needed, packet-too-big and error messages, and HSRPv6 control (verify actual UDP/multicast). RA Guard only on end-host ports if supported. Do not blanket deny ICMPv6. Restrict management plane separately. Check HSRP remains active/standby; no OSPF on user VLAN adjacency. Guest DNS exception is narrow and intentional. Test negative and positive traffic, counters and failover. Firewall, ZTNA, SASE, WLC and MPLS remain production design/pending separate verified modules; not satisfied by ACL. No same-VLAN micro-segmentation claim.
