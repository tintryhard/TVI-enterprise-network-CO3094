# Lab tooling

These scripts support the deployment and verification of the lab; they are not part of the network design. Unless stated otherwise they run as root on the **EVE-NG host** from `/root/`.

## Cisco devices
| Script | Purpose | Usage |
|---|---|---|
| `ios_console.py` | Drives an IOS console over telnet `127.0.0.1:32768+<node-id>`: answers setup, `[yes/no]` and `[confirm]` prompts, enters privileged mode, disables paging; sends a CLI file line by line and reports every rejected command (`%`) | `ios_console.py PORT show "cmd" ...` · `ios_console.py PORT apply FILE` |
| `ev.sh` | Evidence collection: runs the same show commands on several devices in parallel, one output file per device | `ev.sh OUTDIR "HQ-GW1 HQ-GW2" "show standby brief"` |
| `audit.py` | Compares every reference CLI file (per `Build/04-config-index.csv`) with the device running-configuration and reports the share of lines present | `audit.py REPO_DIR RUNCFG_DIR` |
| `verify_hostkeys.py` | Enrols SSH host keys on HQ-AUTO only when the key observed over the network equals the key shown on the console (`show ip ssh`) | `verify_hostkeys.py inventory.yaml` |

`/root/nodes.txt` (pairs `node-id hostname`) is shared by these scripts; see `../00-lab-setup/README.md`.

## Linux hosts
| Script | Purpose | Usage |
|---|---|---|
| `ep.sh` | Runs a command on a Linux host over SSH through the test-access address `198.18.<id>.1`; attaches `198.18.<id>.254` to the host's bridge with a static ARP entry and an `ebtables` rule so that switch ports never see this traffic | `ep.sh HQ-PC "ip -br addr"` |
| `acl_probe.sh` | Runs on a client and prints ALLOW/BLOCK for each flow (icmp, tcp, dns) | `ep.sh HN-PC "bash -s -- 'label:icmp:10.10.0.169'" < acl_probe.sh` |
| `rogue_offer.py` | Negative test: broadcasts DHCPOFFER messages from a client port, which DHCP snooping must drop | `ep.sh HN-PC "python3 -" < rogue_offer.py` |

## QoS measurement
| Script | Purpose |
|---|---|
| `udp_probe.py` | UDP sender/receiver with per-packet sequence numbers and timestamps; reports loss and RFC 3550 jitter without a TCP control channel. Runs on the clients. |
| `qos_probe_run.sh` | Runs scenarios A, B and C three times each with `udp_probe.py` and records the policy-map and access-uplink counters |
| `qos_summary.py` | Summarises the probe results and policy-map counters as a Markdown table |

## Report figures
| Script | Purpose |
|---|---|
| `render_cli.py` | Renders captured CLI output as terminal-style HTML pages (device prompt added to each command, text otherwise unchanged); the pages are captured to PNG with headless Microsoft Edge into `docs/figures/cli/` |

## Notes
- The scripts assume the topology and node identifiers of the lab `TVI-Compact-20`.
- `ep.sh` disables SSH host-key checking because it reaches only lab Linux hosts over a non-routed address; network devices are accessed with verified host keys (`verify_hostkeys.py`).
