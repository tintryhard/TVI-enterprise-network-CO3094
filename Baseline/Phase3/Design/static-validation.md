# Static validation — Phase 3 v1.0

- Source: exact Phase 1 Final CSVs and Phase 2 port/address matrices, not a reconstructed topology.
- 13 L3 nodes, 12 bidirectional internal links; each has matching /31 IPv4 and /127 IPv6 endpoints, no overlap with baseline VLAN subnets.
- 13 unique loopbacks per family; three disconnected site IGP graphs; all local nodes connected in normal state.
- 54 directed same-site loopback pairs per AF (108 checks planned). No WAN adjacency in graph.
- Weighted graph: LF1→LF2 via either spine cost 20; after removal of either spine, remaining path cost 20. This is a graph calculation, not IOS/EOS route output.
- 4 EVPN peer pairs; both spines serve both leaves; VNI 10080; RT 65010:10080; distinct leaf RDs; no static flood list.
- 16 campus subnets advertised via passive SVI configuration. VLAN80 absent from permanent campus underlay; leaf IRB staged separately.
- 6 IPv4 HSRP tracking snippets and 6 conditional IPv6 tracking snippets; decrement 20 means primary 110→90 < standby 100 when only primary uplink fails. Tracks physical line protocol, not reachability/quality.
- 42 runtime test rows. Actual results blank / PENDING. No EVE-NG, image CLI parser, live routing, packet capture, measured failover or service validation performed.

No change to Phase1 addressing/links. Phase3 adds OSPF costs, process IDs, EVPN RD/RT, VARP MAC and physical SVI addresses from reserved .2/.3; no new subnet. Interface names are candidates until teammate checks. Source snapshots copied for traceability. The graph models only intact intended links; not a protocol simulation or proof of all fault cases.
