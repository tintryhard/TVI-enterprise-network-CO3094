#!/bin/bash
# acl_probe.sh - run on a lab PC; prints ALLOW/BLOCK for each flow.
# Usage: acl_probe.sh "label:type:target[:port]" ...   type = icmp | tcp | dns
for spec in "$@"; do
  IFS=: read -r label type target port <<< "$spec"
  case $type in
    icmp) ping -c2 -W1 "$target" >/dev/null 2>&1 && r=ALLOW || r=BLOCK ;;
    tcp)  timeout 3 bash -c "exec 3<>/dev/tcp/$target/$port" 2>/dev/null && r=ALLOW || r=BLOCK ;;
    dns)  [ -n "$(dig @"$target" svc.tvi.test A +short +time=2 +tries=1 2>/dev/null)" ] && r=ALLOW || r=BLOCK ;;
  esac
  printf '%-34s %s\n' "$label" "$r"
done
