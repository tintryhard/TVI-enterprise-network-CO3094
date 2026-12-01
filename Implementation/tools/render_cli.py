#!/usr/bin/env python3
"""Render captured CLI output as terminal-style HTML pages for report figures.

  render_cli.py SRC_DIR OUT_DIR

Each SRC_DIR/<NN>-<HOST>-<topic>.txt (output of ios_console.py show, or a Linux shell
transcript) becomes OUT_DIR/<same name>.html. Cisco command echoes are prefixed with the
device prompt; bare prompt lines and interactive warnings are removed. Text is not altered
otherwise, so each figure shows genuine device output.
"""
import html
import pathlib
import sys

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
DROP = ("GetPassWarning", "Password input may be echoed")

CSS = """body{margin:0;background:#1e1e1e;font-family:Consolas,'DejaVu Sans Mono',monospace}
.win{margin:16px;border-radius:8px;overflow:hidden;box-shadow:0 4px 16px #0008}
.bar{background:#3c3c3c;color:#ddd;font:600 14px sans-serif;padding:8px 14px}
pre{margin:0;padding:14px 16px;background:#0c0c0c;color:#d4d4d4;font-size:14px;line-height:1.35}
.cmd{color:#4ec9b0;font-weight:bold}"""

for f in sorted(src.glob("*.txt")):
    host = f.stem.split("-", 1)[1].rsplit("-", 1)[0]  # e.g. 01-HQ-GW1-l2 -> HQ-GW1
    rows = []
    for line in f.read_text(errors="replace").replace("\r", "").splitlines():
        if any(d in line for d in DROP) or line.strip() in (host + "#", ""):
            if line.strip() == "" and rows and rows[-1] != "":
                rows.append("")
            continue
        if line.startswith(("show ", "ping ", "traceroute ")):
            rows.append('<span class="cmd">%s#%s</span>' % (host, html.escape(line)))
        elif line.startswith("root@"):
            rows.append('<span class="cmd">%s</span>' % html.escape(line))
        else:
            rows.append(html.escape(line))
    body = "\n".join(rows).strip()
    page = ('<!doctype html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style>'
            '</head><body><div class="win"><div class="bar">%s — %s</div><pre>%s</pre></div>'
            '</body></html>') % (f.stem, CSS, host, f.stem.split("-", 1)[1], body)
    (out / (f.stem + ".html")).write_text(page, encoding="utf-8")
    print(out / (f.stem + ".html"))
