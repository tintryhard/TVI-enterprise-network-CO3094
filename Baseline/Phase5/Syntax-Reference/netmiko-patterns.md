# Netmiko and baseline syntax references — isolated examples

These fragments illustrate individual operations for adapting the course starter; they are not a complete runnable provisioning script.

```python
from pathlib import Path
import logging
import yaml
from getpass import getpass
from datetime import datetime, timezone
from netmiko import ConnectHandler, NetmikoTimeoutException, NetmikoAuthenticationException
from netmiko.exceptions import ConfigInvalidException

Path('logs').mkdir(exist_ok=True)
logging.basicConfig(filename='logs/automation.log', level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(message)s')
with open('inventory.yaml', encoding='utf-8') as f:
    inventory = yaml.safe_load(f)['devices']
username = input('SSH user: ')
password = getpass('SSH password: ')
```

One verified target connection pattern; require enrolled host key in known_hosts and confirm driver/privilege. If using separate enable secret, prompt it separately and pass as `secret`, not login password by assumption.
```python
conn = ConnectHandler(device_type=dev['device_type'], host=dev['ip'],
                      port=dev['port'], username=username, password=password,
                      ssh_strict=True, system_host_keys=True)
try:
    running = conn.send_command('show running-config')
    state = conn.send_command('show ip interface brief')
    # Securely save the output; don't print it or include it in logs.
finally:
    conn.disconnect()
```
Timestamp example: `datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')`. Include `before`/`after` or unique run identifier in filename, e.g. `<hostname>_<timestamp>_before_backup.cfg`; create directory with restrictive permissions or Windows ACL. Export startup-config separately for final submission only with secrets removed as required and with instructor-approved process. Do not sanitize the only private rollback backup.

Dynamic VLAN command syntax for one validated intended row (student implements delta comparison):
```python
commands = [f'vlan {vlan_id}', f'name {vlan_name}']
# Only after approved delta, backup, privilege and target checks:
output = conn.send_config_set(commands, error_pattern=r'% (Invalid input|Incomplete command|Ambiguous command|Error)')
```
Check result and `show vlan brief` independently. `error_pattern` is not exhaustive; verify post-state and handle ConfigInvalidException. `conn.save_config()` only after all verification succeeds and operator authorizes persistence. Handle authentication/timeout/config errors with sanitized log entries and finally-disconnect. Netmiko doesn't guarantee atomic rollback.

Cisco baseline syntax examples (confirm version and service reachability first):
```cisco
ntp server 10.10.47.10
logging host 10.10.47.10
banner motd ^CUnauthorized access to TVI infrastructure is prohibited.^C
```
AAA local reference (`aaa new-model`, `aaa authentication login default local`) requires a verified local recovery user and console, and existing VTY settings review. Do not include in unattended initial push or replace current working login blindly. Validate from a second SSH session. On EOS check separate vendor syntax and no VLAN changes on spines; collect only approved baseline telemetry there unless explicit changes reviewed.

Drift syntax: use `difflib.unified_diff` on sanitized snapshots or canonical desired/current sets; exclude volatile timestamps and counters only with documented rules. Never ignore security-related lines indiscriminately. Use status values PASS/FAIL/ERROR/PENDING and report both expected and actual values for operational validation. No automated corrective push in reference scope.
