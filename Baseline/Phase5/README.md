# TVI Phase 5 — QoS & Network Automation (reference baseline v1.0)

Based on Phase 1–4 reference designs and the assignment's detailed Step 9 instructions. This is a study, syntax and debugging package, not a completed graded submission or exported device configuration. The team must implement its own script from the assignment starter, verify commands and produce actual evidence. No devices were accessed.

Read in order: `Design/implementation-guide.md`, `Design/qos-design.md`, `Syntax-Reference/qos-mqc.md`, `Testing/traffic-lab.md`, `Design/automation-design.md`, `Automation/START-HERE.md`, `Syntax-Reference/netmiko-patterns.md`, then `Testing/test-matrix.csv`. Run `python Tools/check_design.py` for offline consistency checks. All runtime results remain PENDING. Do not blindly paste example CLI or enable all inventory records.

Step 8: classify/mark simulated media and prioritize it on six WAN physical egress links. Step 9: external inventory, baseline/VLAN provisioning, before/after capture, timestamped backups and logging. Extensions: reviewed configuration drift and read-only network validation. `Design/phase6-handoff.md` identifies final evidence and open risks.

## v1.1 addendum — runnable automation reference
`Automation/auto_provision.py` and `Automation/test_auto_provision.py` supersede the earlier fragment-only implementation guide. See updated `Automation/START-HERE.md` for exact commands and safety gates. The earlier v1.0 wording is retained as project history, not a claim that the script is missing. This implementation provides offline plan, backup, validate, and explicit campus-only apply (VLANs, AAA, NTP, Syslog, banner). All runtime evidence remains pending. See `Design/automation-offline-test-output.txt` for actual offline unit test output. Do not submit AI-generated reference code unchanged contrary to course rules.

