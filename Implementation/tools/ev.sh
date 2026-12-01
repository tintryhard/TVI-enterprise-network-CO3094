#!/bin/bash
# ev.sh OUTDIR "host1 host2 ..." "cmd1" "cmd2" ... : save show output per host
out=$1; hosts=$2; shift 2; mkdir -p "$out"
for h in $hosts; do
  id=$(awk -v h=$h "\$2==h{print \$1}" /root/nodes.txt)
  ( timeout 300 python3 /root/ios_console.py $((32768+id)) show "$@" > "$out/$h.txt" 2>&1 ) &
done; wait
