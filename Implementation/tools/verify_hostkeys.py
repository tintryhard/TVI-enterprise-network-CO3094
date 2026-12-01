#!/usr/bin/env python3
"""Enrol device SSH host keys on HQ-AUTO only after an out-of-band check.

For each enabled inventory device the RSA key seen over the network (ssh-keyscan run
on HQ-AUTO) must equal the key the device prints on its console (`show ip ssh`).
Matching keys are written to HQ-AUTO:/root/.ssh/known_hosts; mismatches are reported.
Run on the EVE host:  verify_hostkeys.py INVENTORY
"""
import json
import re
import subprocess
import sys

NODES = dict(l.split()[::-1] for l in open("/root/nodes.txt") if l.strip())  # host -> id


def console_key(host):
    out = subprocess.run(["python3", "/root/ios_console.py", str(32768 + int(NODES[host])),
                          "show", "show ip ssh"], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r"ssh-rsa (.+?)\n\S+#", out.replace("\r", ""), re.S)
    if not m:
        return None
    lines = [l.strip() for l in m.group(1).splitlines() if not l.lstrip().startswith("*")]
    return "".join(lines)


def network_key(ip):
    # IOS 15 offers only SHA-1 key exchange, which OpenSSH 8.9 (and so ssh-keyscan) refuses by
    # default. Record the key with ssh, enabling group14-sha1 for this one probe; the key is
    # only trusted below if it equals the console copy. Authentication is never attempted.
    probe = ("f=/tmp/kh-%s; rm -f $f; ssh -o BatchMode=yes -o ConnectTimeout=6 "
             "-o KexAlgorithms=+diffie-hellman-group14-sha1 -o HostKeyAlgorithms=+ssh-rsa "
             "-o PreferredAuthentications=none -o StrictHostKeyChecking=accept-new "
             "-o UserKnownHostsFile=$f probe@%s true >/dev/null 2>&1; cat $f 2>/dev/null") % (ip, ip)
    out = subprocess.run(["/root/ep.sh", "HQ-AUTO", probe],
                         capture_output=True, text=True, timeout=60).stdout
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] == "ssh-rsa":
            return parts[2]
    return None


devices = [d for d in json.load(open(sys.argv[1]))["devices"] if d.get("enabled")]
known = []
for d in devices:
    ck, nk = console_key(d["hostname"]), network_key(d["ip"])
    ok = bool(ck and nk and ck == nk)
    print("%-9s %-12s console=%s network=%s %s" % (d["hostname"], d["ip"], "yes" if ck else "NO",
                                                   "yes" if nk else "NO", "MATCH" if ok else "MISMATCH"))
    if ok:
        known.append("%s ssh-rsa %s" % (d["ip"], nk))
subprocess.run(["/root/ep.sh", "HQ-AUTO", "mkdir -p /root/.ssh && chmod 700 /root/.ssh && "
                "cat > /root/.ssh/known_hosts && chmod 600 /root/.ssh/known_hosts"],
               input="\n".join(known) + "\n", text=True, check=True)
print("known_hosts entries written: %d/%d" % (len(known), len(devices)))
