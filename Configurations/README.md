# Configurations

Startup configurations of the 14 Cisco devices of the lab `TVI-Compact-20`, exported with `show startup-config` after all phases were deployed (2026-12-01). The folder structure follows the submission layout of the assignment.

| Folder | Devices |
|---|---|
| `HQ_Startup_Configs/` | HQ-GW1, HQ-GW2, HQ-ASW1, HQ-EDGE1 |
| `Hanoi_Startup_Configs/` | HN-GW1, HN-GW2, HN-ASW1, HN-EDGE1 |
| `DaNang_Startup_Configs/` | DN-GW1, DN-GW2, DN-ASW1, DN-EDGE1 |
| `ISP_Startup_Configs/` | ISP1, ISP2 |

Secret values are replaced by `<removed>`: password hashes (`secret`, `password`) and IPsec pre-shared keys. To redeploy a device, substitute the pre-shared keys as described in `CLI-Reference/04b-ipsec-SUBSTITUTE-PSK` and recreate the management account with `Implementation/07-phase5-automation/bootstrap-ssh.cfg`.

The automation script, inventory and payload are in `Baseline/Phase5/Automation/`; the sanitised automation backups and log are in `Implementation/07-phase5-automation/evidence/backups/` and `evidence/logs/`.
