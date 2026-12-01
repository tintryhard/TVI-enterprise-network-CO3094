#!/usr/bin/env python3
"""Summarise qos_run.sh output: voice loss/jitter, background throughput, policy drops.
A run whose iperf3 JSON has no end-of-test summary is reported INVALID, never guessed."""
import json
import re
import sys
from pathlib import Path

d = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/evidence/phase5-qos")


def load(p):
    try:
        j = json.loads(p.read_text())
    except Exception as exc:  # noqa: BLE001 - report, never guess
        return None, "unreadable %s" % type(exc).__name__
    if "sent" in j:  # udp_probe.py format
        if not j["sent"]:
            return None, "no packets"
        size = 160 if j["port"] == 5004 else 1300
        secs = 30.0 if j["port"] == 5004 else 40.0
        return {"lost_percent": j["lost_percent"], "jitter_ms": j["jitter_ms"],
                "bits_per_second": j["received"] * size * 8 / secs / (1 - j["lost_percent"] / 100.0)
                if j["lost_percent"] < 100 else 0.0}, ""
    if j.get("error") or "sum" not in j.get("end", {}):
        return None, j.get("error") or "no end-of-test summary"
    return j["end"]["sum"], ""


def policy(p):
    """Per class: packets and drops. EF (priority) reports 'exceed drops'."""
    if not p.exists():
        return "no counters"
    out = []
    for block in p.read_text().split("Class-map: ")[1:]:
        name = block.split()[0]
        pk = re.search(r"(\d+) packets", block)
        dr = re.search(r"exceed drops: (\d+)", block) or \
            re.search(r"total drops/no-buffer drops\) \d+/(\d+)/", block)
        if pk:
            out.append("%s %s pkts/%s drops" % (name, pk.group(1), dr.group(1) if dr else "?"))
    return "; ".join(out)


print("| Run | Voice loss % | Voice jitter ms | Voice Mbps | Background delivered Mbps | Background loss % | HN-EDGE1 Gi0/2 policy counters |")
print("|---|---|---|---|---|---|---|")
for p in sorted(d.glob("voice-*.json"), key=lambda x: x.stem):
    tag = p.stem.split("-", 1)[1]
    vs, verr = load(p)
    voice = ("%.2f | %.2f | %.3f" % (vs["lost_percent"], vs["jitter_ms"], vs["bits_per_second"] / 1e6)
             if vs else "INVALID (%s) | - | -" % verr)
    dp = d / ("data-%s.json" % tag)
    if dp.exists():
        ds, derr = load(dp)
        dat = ("%.2f | %.1f" % (ds["bits_per_second"] / 1e6 * (1 - ds["lost_percent"] / 100), ds["lost_percent"])
               if ds else "INVALID (%s) | -" % derr)
    else:
        dat = "- (no load) | -"
    print("| %s | %s | %s | %s |" % (tag, voice, dat, policy(d / ("policy-%s.txt" % tag))))
