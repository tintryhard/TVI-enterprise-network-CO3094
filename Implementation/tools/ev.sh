#!/bin/bash
# ev.sh OUTDIR "host1 host2 ..." "cmd1" "cmd2" ...
#
# Collect evidence: run the same show commands on several Cisco devices in parallel and
# save one file per device (OUTDIR/<host>.txt). Runs on the EVE-NG host.
# /root/nodes.txt maps "<node-id> <hostname>"; the console of node N is telnet 127.0.0.1:32768+N.
#
# Example: ev.sh /root/evidence/phase2 "HQ-GW1 HQ-GW2" "show standby brief" "show etherchannel summary"
out=$1; hosts=$2; shift 2; mkdir -p "$out"
for h in $hosts; do
  id=$(awk -v h=$h "\$2==h{print \$1}" /root/nodes.txt)
  ( timeout 300 python3 /root/ios_console.py $((32768+id)) show "$@" > "$out/$h.txt" 2>&1 ) &
done; wait
