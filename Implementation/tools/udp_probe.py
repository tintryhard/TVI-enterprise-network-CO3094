#!/usr/bin/env python3
"""UDP probe for QoS measurements; it needs no TCP control channel, so it stays valid in saturated queues.

  udp_probe.py send HOST PORT PPS SIZE SECONDS     packets carry seq + send time
  udp_probe.py recv PORT SECONDS                   prints JSON: sent/received/loss/jitter

Jitter is the RFC 3550 interarrival estimate, so sender and receiver clocks need not agree.
"""
import json
import socket
import struct
import sys
import time

HDR = struct.Struct("!Id")  # sequence number, sender timestamp


def send(host, port, pps, size, seconds):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    pad = b"\0" * max(0, size - HDR.size)
    gap, n = 1.0 / pps, int(pps * seconds)
    start = time.perf_counter()
    for seq in range(n):
        target = start + seq * gap
        while (delay := target - time.perf_counter()) > 0:
            time.sleep(delay)
        s.sendto(HDR.pack(seq, time.time()) + pad, (host, port))
    for _ in range(5):  # end marker carries the count; repeated in case the queue drops it
        time.sleep(0.2)
        s.sendto(HDR.pack(0xFFFFFFFF, float(n)), (host, port))


def recv(port, seconds):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", port))
    s.settimeout(1.0)
    seen, sent, jitter, prev, last = set(), None, 0.0, None, None
    end = time.time() + seconds
    while time.time() < end:
        try:
            data = s.recv(65535)
        except socket.timeout:
            continue
        arrival = time.time()
        seq, ts = HDR.unpack_from(data)
        if seq == 0xFFFFFFFF:
            sent = int(ts)
            break
        seen.add(seq)
        if prev is not None:
            d = (arrival - prev[0]) - (ts - prev[1])
            jitter += (abs(d) - jitter) / 16.0
        prev = (arrival, ts)
        last = seq
    if sent is None:  # end marker lost: fall back to highest sequence seen
        sent = (last + 1) if last is not None else 0
    got = len(seen)
    print(json.dumps({"port": port, "sent": sent, "received": got,
                      "lost_percent": round(100.0 * (sent - got) / sent, 2) if sent else None,
                      "jitter_ms": round(jitter * 1000, 2)}))


if __name__ == "__main__":
    if sys.argv[1] == "send":
        send(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]))
    else:
        recv(int(sys.argv[2]), float(sys.argv[3]))
