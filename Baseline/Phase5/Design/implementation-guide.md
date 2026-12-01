# Phase 5 implementation order and gates

1. Confirm Phase2–4 runtime baseline, actual interfaces, IPsec+BGP, ACLs, DAI bindings and backup. Keep existing configurations and console access.
2. Verify image supports MQC class-map/policy-map, physical egress shaping and LLQ. Set up temporary isolated Linux traffic endpoints; record DHCP leases and approved security exceptions. Check baseline connectivity and capture.
3. Apply marking for test flows and run no-congestion check. Verify cleartext/outer DSCP and classification counters. Build parent-only shaped control, run B, then child policy C. Repeat across both directions and ISP paths. Restore temporary endpoint and ACL changes, verify regressions. Document unsupported CLI and fallback without overstating coverage.
4. Prepare authorized controller on VLAN99 and service nodes. Verify routes/SSH on all target devices. Narrow remote Edge management routing exception proposed in automation design; obtain approval or use local management approach. Verify host keys and least privilege. Confirm NTP/syslog services and paths before provisioning. Backup from console first.
5. Student adapts assignment starter: offline validate inventory and VLAN payload, read-only backup on one target, minimal provisioning on one campus switch, verify and save, repeat idempotency check. Expand only after successful test. Capture before/after on all intended devices; provider via separate trusted management or console with limitation recorded. Negative SSH tests on isolated lab only, no credential brute force.
6. Implement read-only drift and operational validation extensions with synthetic fixtures first. Preserve raw evidence; record measured results in test matrix. Do not mark unexecuted tests PASS.
7. Phase6 handoff: archive sanitized configs, scripts, exact image versions, evidence, actual failover measures and known limitations. No secrets in GitHub. No production SLA claims.

