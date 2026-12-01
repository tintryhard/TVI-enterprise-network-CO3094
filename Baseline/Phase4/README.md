# TVI Phase 4 — WAN, BGP & Security reference baseline v1.0

Status: design decisions and syntax/debugging references frozen; actual configuration, test execution and approval pending. Assignment Step 6 and Step 7. Course permits AI strictly for syntax reference and debugging: students must author, adapt, explain and verify their own configuration, not submit this reference as tested work.

Read in order: Design/implementation-guide.md, Design/wan-links.csv, tunnels.csv, bgp-neighbors.csv, prefix-sets.csv, redistribution.csv, security-policy.md. Syntax-Reference files are illustrative examples (NOT complete startup-configs). Testing/test-matrix.csv is an empty actual-results register. Run `python Tools/check_design.py` for data checks. Use console and backup before each change. No real PSKs or credentials in repo. All WAN documentation ranges are isolated simulated Internet; do not bridge to public networks.

Preserves Phase1–3 node IDs, links, subnet plan and ASNs. New decision: GRE over IKEv2/IPsec transport mode for dual-stack, conditional on actual image support. Simulated INET route only, no default route. Phase5 handoff included.
