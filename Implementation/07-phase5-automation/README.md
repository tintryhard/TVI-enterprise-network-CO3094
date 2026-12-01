# 07 — Phase 5: Network automation (Step 9)

`Baseline/Phase5/Automation/auto_provision.py` (Python 3 with Netmiko) runs on the controller **HQ-AUTO** (`10.10.46.20`, VLAN 99) and manages twelve devices over SSH.

## Preparation
| Step | Detail |
|---|---|
| SSH bootstrap from the console (12 devices) | [`bootstrap-ssh.cfg`](bootstrap-ssh.cfg): SSHv2, RSA 2048, local user `netadmin` (privilege 15), `aaa new-model`, `aaa authorization exec default local`, VTY limited to SSH and ACL `VTY-MGMT` (source `10.10.46.20` only), HTTP/HTTPS servers disabled. The console uses its own method list (`CONSOLE`) to preserve out-of-band recovery. |
| Credentials | Generated randomly on the EVE-NG host (`/root/lab-cred/`, mode 600) and transferred to HQ-AUTO (`/root/.tvi/ssh_password`) over standard input; read by the script from the environment variable `TVI_SSH_PASSWORD`. Absent from the repository, the inventory, command lines and evidence. |
| Management reachability | `CLI-Reference/05-management-REVIEW`: HQ-ASW1 `Gi1/0` in VLAN 99 for HQ-AUTO; branch edges advertise their `/32` loopbacks to HQ. |
| NTP and syslog on HQ-SVC | chrony (`local stratum 8`, `allow 10.0.0.0/8`) and rsyslog receiving UDP 514 into `/var/log/tvi-network/<source>.log`. Files: `Baseline/Phase2/Services/HQ-SVC/chrony-tvi.conf`, `rsyslog-tvi-remote.conf`. |
| Controller | Netmiko 4.8, paramiko 3.4.1, PyYAML; package under `/opt/tvi/Phase5`. paramiko 3.4.1 provides `diffie-hellman-group14-sha1`, the key-exchange method offered by IOS 15. |
| Inventory | `inventory.yaml`: twelve devices enabled; ISP1/ISP2 disabled (provider equipment). |
| Host keys | `tools/verify_hostkeys.py`: the key observed over the network from HQ-AUTO must equal the key shown on the device console (`show ip ssh`). 12/12 matched and were written to `known_hosts`; the script connects with `ssh_strict=True`. |

## Requirements of Step 9
| Requirement | Realisation |
|---|---|
| Inventory and credentials outside the script | `inventory.yaml`, `vlan-payload.yaml`; credentials from environment variables or `getpass` |
| Baseline: AAA, NTP, syslog, banner | `apply` pushes `aaa authentication login default local`, `ntp server 10.10.47.10`, `logging host 10.10.47.10`, `banner motd` |
| VLAN provisioning from the payload | VLAN delta computed against `vlan-payload.yaml`; the deployed VLANs already match the payload |
| Before/after `show running-config` and `show ip interface brief` | `backups/<run id>/<host>_{before,after}_backup.cfg` and `_interfaces.txt` (run id = UTC timestamp) |
| Logging and SSH error handling | `logs/automation.log`; timeout, authentication and key-exchange failures are caught and logged as `ERROR` without stopping the remaining devices |
| Idempotency | A second run reports `changed=False` and pushes no command |

## Results (`evidence/`)
| Command | Result |
|---|---|
| `backup` (12 devices) | 12/12 `PASS changed=False` |
| `apply --target HQ-GW1 --yes --allow-aaa --save` | `PASS changed=True saved=True` |
| `apply --target HQ-GW1 --yes` (second run) | `PASS changed=False` — idempotent |
| `validate --target HQ-GW1` | `PASS` (VLANs, baseline, OSPF peers) |
| `apply ... --allow-aaa --save`, remaining eight campus switches | 8/8 `PASS changed=True saved=True` |
| Before/after diff, HQ-GW1 (`sample-backup/`) | Exactly four added lines: `aaa authentication login default local`, `logging host`, `banner motd`, `ntp server` |
| NTP | HN-ASW1 `show ntp associations`: `*~10.10.47.10 st 8` (system peer) |
| Syslog | HQ-SVC stores a log file per source for nine devices (`HQ-SVC-syslog-received.txt`) |

Commands executed on HQ-AUTO:
```bash
cd /opt/tvi/Phase5
export TVI_SSH_USER=netadmin TVI_SSH_PASSWORD="$(cat /root/.tvi/ssh_password)"
python3 Automation/auto_provision.py backup
printf 'AAA\n\n' | python3 Automation/auto_provision.py apply --target HQ-GW1 --yes --allow-aaa --save
python3 Automation/auto_provision.py apply --target HQ-GW1 --yes
python3 Automation/auto_provision.py validate --target HQ-GW1
```

## Notes
- Configuration changes (`apply`) are restricted by the script to campus switches; edge routers are covered by `backup` and `validate`.
- The SSH key exchange uses SHA-1 because it is the only method supported by the IOS 15 images.
- All backup runs and the automation log are exported to `evidence/backups/` and `evidence/logs/` with password hashes and pre-shared keys replaced by `<removed>`; `evidence/sample-backup/` holds the HQ-GW1 before/after pair used for the diff.
