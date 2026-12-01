#!/bin/bash
# qos_probe_run.sh OUTDIR - QoS experiment HN-PC -> HQ-PC with udp_probe.py (no TCP control).
#   voice      : UDP 5004, 50 pps x 160 B payload (64 kbps), 30 s
#   background : UDP 5201, 86 pps x 1300 B payload (~900 kbps, below tunnel ip mtu 1400), 40 s, starts 4 s earlier
#   A: voice only, LAB-PARENT | B: voice + background, LAB-CONTROL | C: voice + background, LAB-PARENT
out=${1:-/root/evidence/phase5-qos-probe}; mkdir -p "$out"
HQ=$(cat /root/qos-hq.ip); EDGE=32776   # HN-EDGE1 console
for h in HQ-PC HN-PC; do /root/ep.sh $h "cat > /root/udp_probe.py" < /root/udp_probe.py; done
pol() {
  printf "configure terminal\n" > /tmp/pol.cfg
  for i in GigabitEthernet0/2 GigabitEthernet0/3; do
    printf "interface %s\n no service-policy output %s\n service-policy output %s\n exit\n" $i $1 $2 >> /tmp/pol.cfg
  done
  printf "end\n" >> /tmp/pol.cfg
  python3 /root/ios_console.py $EDGE apply /tmp/pol.cfg | tail -1
}
cur=LAB-PARENT
for sc in ${SCEN:-A B C}; do
  want=LAB-PARENT; [ $sc = B ] && want=LAB-CONTROL
  [ $cur != $want ] && { pol $cur $want; cur=$want; }
  for n in 1 2 3; do
    tag=$sc$n
    python3 /root/ios_console.py $EDGE show "clear counters GigabitEthernet0/2" >/dev/null
    python3 /root/ios_console.py 32775 show "clear counters GigabitEthernet0/0" >/dev/null
    /root/ep.sh HQ-PC "rm -f /tmp/v.json /tmp/b.json; nohup python3 /root/udp_probe.py recv 5004 50 > /tmp/v.json 2>&1 & nohup python3 /root/udp_probe.py recv 5201 55 > /tmp/b.json 2>&1 &"
    sleep 1
    if [ $sc != A ]; then
      /root/ep.sh HN-PC "nohup python3 /root/udp_probe.py send $HQ 5201 86 1300 40 >/dev/null 2>&1 &"
      sleep 4
    fi
    /root/ep.sh HN-PC "python3 /root/udp_probe.py send $HQ 5004 50 160 30"
    for t in $(seq 1 30); do
      /root/ep.sh HQ-PC "test -s /tmp/v.json && { test -s /tmp/b.json || ! pgrep -f '[r]ecv 5201' >/dev/null; }" && break
      sleep 2
    done
    /root/ep.sh HQ-PC "pkill -f '[u]dp_probe.py recv' ; cat /tmp/v.json" > "$out/voice-$tag.json"
    [ $sc != A ] && /root/ep.sh HQ-PC "cat /tmp/b.json" > "$out/data-$tag.json"
    python3 /root/ios_console.py $EDGE show "show policy-map interface GigabitEthernet0/2 output" > "$out/policy-$tag.txt"
    python3 /root/ios_console.py 32775 show "show interfaces GigabitEthernet0/0 | include output drops" > "$out/hn-asw1-uplink-$tag.txt"
    echo "$(date +%T) done $tag ($cur) voice=$(cat $out/voice-$tag.json)"
  done
done
[ $cur != LAB-PARENT ] && pol $cur LAB-PARENT
