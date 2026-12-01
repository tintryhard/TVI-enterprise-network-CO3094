# QoS design

Trust boundary: classify authorized test endpoint pairs at both LAN-facing routed interfaces of each IOSv Edge, not at encrypted WAN ingress. Existing Phase 4 ACLs remain authoritative; add a narrowly scoped, temporary Voice test exception on both gateway SVIs and any other enforced boundary. Do not trust arbitrary host EF marking. For the controlled IPv4 test: UDP destination 5004 is synthetic voice, UDP destination 5006 is optional synthetic video, UDP destination 5201 is competing data. Permit corresponding TCP iperf3 control and its return traffic only between approved endpoints. These are lab-specific port choices, not universal RTP/SIP identification. Use actual DHCP leases; do not assign static IPs in DAI-protected VLANs without proper binding. Source/destination ACLs must match approved endpoints and direction.

| Class | DSCP | Queue at WAN output |
|---|---:|---|
| Synthetic voice media | EF 46 | LLQ priority 400 kbps |
| Synthetic video | AF31 26 | CBWFQ bandwidth 300 kbps |
| Competing data | BE 0 | class-default |

Each WAN physical output (Gi0/2 and Gi0/3 at each of HQ/HN/DN edges, candidate names) is shaped to 2,000,000 bps with a child queue policy. These are deliberately small demo rates, not production capacity. HQ two primary tunnels share the same physical link; one policy per physical egress aggregates them. Priority bandwidth is a congestion-time limit, not unlimited bandwidth; avoid EF overmarking. Video bandwidth is a minimum under congestion, not an absolute cap. Unused capacity can be borrowed by other classes. `bandwidth` interface command alone does not simulate a rate cap.

Mark before encryption; inspect inner and outer DSCP. GRE/IPsec overhead and DSCP propagation depend on image. A physical egress classifier on DSCP should work if outer DSCP is preserved; `qos pre-classify` may be necessary for inner-field ACL classification and must be verified, not blindly added. If physical HQoS is unsupported, test documented tunnel parent/child shaping or choose a suitable router image; tunnel shaping alone does not prove physical aggregate scheduling, so document the deviation. No double shaping unless intentionally validated. No end-to-end carrier SLA claim. IPv4 test first; IPv6 QoS marking and classification are a separate optional validation, not claimed implemented. Keep control-plane protocols functioning; do not blanket remark network control traffic. Preserve Phase4 NAT/BGP/IPsec.
