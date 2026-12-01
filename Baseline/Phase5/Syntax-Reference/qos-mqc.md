# Cisco MQC syntax patterns (illustrative, not ready-to-paste)

Confirm image via `show version`, CLI `?`, and existing `show policy-map interface`. Work from console, backup before change. ACL matching here is QoS classification, not a forwarding permit/deny. Replace placeholders with approved real DHCP lease addresses and build directional rules for each tested flow. For the local sender -> remote receiver example:

```cisco
ip access-list extended LAB-VOICE-MATCH
 permit udp host <LOCAL_LEASE> host <REMOTE_LEASE> eq 5004
class-map match-any LAB-VOICE-IN
 match access-group name LAB-VOICE-MATCH
policy-map LAB-MARK
 class LAB-VOICE-IN
  set dscp ef
```
Add analogous AF31 and explicit BE test classes using destination UDP 5006 and 5201. Do not reset OSPF/BGP/control-plane DSCP indiscriminately. Apply input policy to both LAN-facing routed interfaces after checking no existing policy conflict. Confirm ACL permits actual test flows separately on both GW SVIs. Reverse-direction test uses a server on the other endpoint and its own classification entries.

```cisco
class-map match-any LAB-EF
 match dscp ef
class-map match-any LAB-AF31
 match dscp af31
policy-map LAB-CHILD
 class LAB-EF
  priority 400
 class LAB-AF31
  bandwidth 300
 class class-default
  fair-queue
policy-map LAB-PARENT
 class class-default
  shape average 2000000
  service-policy LAB-CHILD
interface <VERIFIED_WAN_INTERFACE>
 service-policy output LAB-PARENT
```
`fair-queue` and hierarchical commands vary by image. Check accepted syntax; if unsupported do not label it PASS. For baseline control, use a separate parent with same 2 Mbps shape but no child, after detaching existing output policy, then restore parent+child for comparison. Never attach two output policies to one interface. Verify `show policy-map interface <interface>` before/after and capture outer DSCP. Where supported and required, under the GRE tunnel `qos pre-classify` exposes pre-encapsulation classification fields. It does not itself guarantee DSCP propagation or queue priority.

Rollback: remove only lab policy attachments (`no service-policy input LAB-MARK`, `no service-policy output LAB-PARENT` or actual control policy), remove test-only classification entries/definitions after detaching, remove temporary security ACL exceptions, revert test VLAN access port and endpoint. Restore previously saved policies from baseline if any. Verify BGP/IPsec and ordinary traffic afterwards.
