# Security policy (proposed)
Default deny between zones, allow established return traffic at stateful firewall. Apply equivalent IPv4/IPv6 rules. Destination service IPs/ports to be finalized with application owner.

| Source | Destination | Allow | Notes |
|---|---|---|---|
| Corporate / Engineering / Logistics | Authorized internal apps | HTTPS 443; application-specific approved ports | No broad cross-zone access |
| Executive/Finance | Finance apps | HTTPS 443 | Identity and role restrictions |
| IoT | IoT collector | MQTT TLS 8883 / HTTPS 443 | Deny other internal and Internet traffic unless explicitly approved |
| Guest | Internet | DNS to guest resolver, HTTP/HTTPS | Block private/internal prefixes, management and IPv6 internal allocations |
| Voice | Call service | SIP-TLS/RTP per service configuration | QoS EF for media |
| Managed endpoints | HQ infrastructure | DNS TCP/UDP 53, NTP UDP 123 | DHCP relay traffic handled separately; allow IPv6 ND/essential ICMPv6 |
| Admin jump host | Managed devices | SSH 22, HTTPS 443, SNMPv3 UDP 161 | Restricted source; AAA and logging |
| Remote workforce | ZTNA application proxy | HTTPS 443 | Identity/MFA, per-app authorization; no implicit network access |
| Any | Any other | Deny and log selectively | Avoid logging floods |

Test both permitted and denied flows from actual source VLANs. DHCP snooping trusts only legitimate server/relay paths; DAI trusts appropriate infrastructure uplinks; static endpoints need explicit bindings/ARP ACLs. Disable unused ports into VLAN 999; restrict trunks; BPDU Guard on edge ports; use RA Guard when supported.
