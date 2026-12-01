#!/bin/bash
# qos_run.sh OUTDIR [BG_RATE] - QoS experiment HN-PC -> HQ-PC over HN-EDGE1 Gi0/2 (ISP1, Tunnel100).
#   A: voice only, LAB-PARENT (shaper + LLQ/CBWFQ child)
#   B: voice + BG_RATE background, LAB-CONTROL (same shaper, no LLQ)
#   C: voice + BG_RATE background, LAB-PARENT
# Shaper rate comes from the policy on the device (reference 2 Mbps, lab-scaled 512 kbps).
# HN-ASW1 uplink output drops are recorded to prove the LAN is not the bottleneck.
# Each scenario runs 3 times. Raw iperf3 JSON and policy-map counters are kept.
out=${1:-/root/evidence/phase5-qos}; BG=${2:-3M}; mkdir -p "$out"
HQ=$(cat /root/qos-hq.ip); EDGE=32776   # HN-EDGE1 console
pol() {  # pol OLD NEW : swap output policy on both ISP-facing ports
  printf "configure terminal\n" > /tmp/pol.cfg
  for i in GigabitEthernet0/2 GigabitEthernet0/3; do
    printf "interface %s\n no service-policy output %s\n service-policy output %s\n exit\n" $i $1 $2 >> /tmp/pol.cfg
  done
  printf "end\n" >> /tmp/pol.cfg
  python3 /root/ios_console.py $EDGE apply /tmp/pol.cfg | tail -1
}
/root/ep.sh HQ-PC "pkill iperf3; iperf3 -s -p 5004 -D; iperf3 -s -p 5201 -D; sleep 1; ss -lun | grep -cE ':5004|:5201'"
cur=LAB-PARENT
for sc in A B C; do
  want=LAB-PARENT; [ $sc = B ] && want=LAB-CONTROL
  [ $cur != $want ] && { pol $cur $want; cur=$want; }
  for n in 1 2 3; do
    tag=$sc$n
    python3 /root/ios_console.py $EDGE show "clear counters GigabitEthernet0/2" >/dev/null
    python3 /root/ios_console.py 32775 show "clear counters GigabitEthernet0/0" >/dev/null
    if [ $sc != A ]; then
      /root/ep.sh HN-PC "nohup iperf3 -c $HQ -p 5201 -u -b $BG -t 40 -J > /tmp/data.json 2>&1 &"
      sleep 4
    fi
    /root/ep.sh HN-PC "iperf3 -c $HQ -p 5004 -u -b 64K -l 160 -t 30 -J" > "$out/voice-$tag.json"
    sleep 9
    [ $sc != A ] && /root/ep.sh HN-PC "cat /tmp/data.json" > "$out/data-$tag.json"
    python3 /root/ios_console.py $EDGE show "show policy-map interface GigabitEthernet0/2 output" > "$out/policy-$tag.txt"
    python3 /root/ios_console.py 32775 show "show interfaces GigabitEthernet0/0 | include output drops" > "$out/hn-asw1-uplink-$tag.txt"
    echo "$(date +%T) done $tag ($cur)"
  done
done
[ $cur != LAB-PARENT ] && pol $cur LAB-PARENT
/root/ep.sh HQ-PC "pkill iperf3; true"
