# Phase3 — Compact OSPF underlay
Three independent OSPFv2/v3 area0 domains; 2 routed GW–EDGE links per site, /31 IPv4 and /127 IPv6, 9 loopbacks. Passive user SVIs including HQ VLAN80, no OSPF on ISP or access links. Both HQ GWs advertise service /24 and /64. Tracking P04 decrement20 on HSRP groups. EVPN-VXLAN retained in production design only, not simulated.
