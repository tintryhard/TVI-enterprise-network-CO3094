#!/bin/bash
# ep.sh HOST "command"  - run a shell command on a lab Linux node over SSH.
# Each Linux node has a test-only address 198.18.<id>.1/24 on ens3; this host
# joins that segment's EVE bridge as 198.18.<id>.254/24 (never routed).
declare -A ID=([HQ-SVC]=15 [HQ-PC]=16 [HN-PC]=17 [DN-PC]=18 [INET-PC]=19 [HQ-AUTO]=20)
declare -A NET=([HQ-SVC]=28 [HQ-PC]=5 [HN-PC]=14 [DN-PC]=23 [INET-PC]=30 [HQ-AUTO]=31)
h=$1; shift
id=${ID[$h]}; br=vnet0_${NET[$h]}
[ -z "$id" ] && { echo "unknown host $h"; exit 2; }
ip -br addr show "$br" 2>/dev/null | grep -q "198.18.$id.254" || ip addr add "198.18.$id.254/24" dev "$br" 2>/dev/null
# Static ARP to the node (EVE firstmac 02:54:56:49:<id hex>:10): this host then never
# broadcasts ARP into the access-switch port, so port-security only ever sees the PC.
mac=$(printf '02:54:56:49:%02x:10' "$id")
ip neigh replace "198.18.$id.1" lladdr "$mac" nud permanent dev "$br" 2>/dev/null
# EVE bridges have ageing_time 0 (they flood like a cable), so also drop every frame this
# host sends out of the bridge except towards the node's own tap: the switch/router port
# on the same segment never sees the test-access traffic (no port-security/DAI side effects).
ebtables -L OUTPUT 2>/dev/null | grep -q -- "--logical-out $br -j DROP" || \
  ebtables -A OUTPUT --logical-out "$br" ! -o "vunl0_${id}_0" -j DROP
exec ssh -q -i /root/.ssh/lab_ep -o BatchMode=yes -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 "root@198.18.$id.1" "$@"
