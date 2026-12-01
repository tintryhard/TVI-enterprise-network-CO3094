# Static validation status

`python Tools/check_design.py` checked exact Phase1 WAN addresses, overlapping networks, paired tunnel addresses, provider pin mappings, reciprocal BGP filters, ASNs, provider isolation at the prefix-list data level, exact local/remote prefix-set separation, logical redundant tunnels and all test cases marked PENDING. See static-check-output.txt.

Not verified: actual CLI support, BGP convergence, SA establishment, encryption, NAT return-path behavior, actual ACL/FHRP interaction, DHCP snooping and DAI binding behavior, throughput, failover time, resource fit or live topology. No complete startup-config included; examples require student adaptation. Branch summarization, actual zone firewall/NGFW, MPLS, SASE/ZTNA, WLC and full HA not demonstrated. Internet IPv6 intentionally absent in lab baseline. ISP1 is single attachment of INET-PC; no complete Internet availability claim. The team must generate and export verified startup-configs for submission.
