#!/usr/bin/env python3
"""Compare each indexed reference CLI file with a device running-config.

Usage: audit.py REPO_DIR RUNCFG_DIR
Prints, per device and file, how many config lines are present in the running-config.
"""
import csv
import os
import sys

repo, rdir = sys.argv[1], sys.argv[2]
SKIP = ("enable", "configure terminal", "end", "exit", "write memory")


def lines(path):
    out = []
    for raw in open(path, encoding="utf-8", errors="replace"):
        s = raw.strip()
        if not s or s.startswith("!") or s in SKIP or s.startswith("do "):
            continue
        out.append(s)
    return out


with open(os.path.join(repo, "Build/04-config-index.csv"), encoding="utf-8-sig") as f:
    idx = list(csv.DictReader(f))

for dev in sorted({r["Device"] for r in idx}):
    run_path = os.path.join(rdir, dev + ".txt")
    if not os.path.exists(run_path):
        print("%-9s  (not running / no config captured)" % dev)
        continue
    running = set(l.strip().lower() for l in open(run_path, encoding="utf-8", errors="replace"))
    for r in idx:
        if r["Device"] != dev:
            continue
        ref = lines(os.path.join(repo, r["Reference file"]))
        neg = [l for l in ref if l.startswith("no ") and "passive-interface" not in l]
        pos = [l for l in ref if not l.startswith("no ") or "passive-interface" in l]
        hit = [l for l in pos if l.lower() in running]
        miss = [l for l in pos if l.lower() not in running]
        pct = 100 * len(hit) // max(1, len(pos))
        print("%-9s %3d%% %3d/%-3d %s" % (dev, pct, len(hit), len(pos), r["Reference file"]))
        if 0 < pct < 100:
            for m in miss[:6]:
                print("              missing: %s" % m)
