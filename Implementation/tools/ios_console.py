#!/usr/bin/env python3
"""Drive a Cisco IOS console in EVE-NG over telnet (port 32768 + node id).

  ios_console.py PORT show "cmd1" "cmd2" ...   run exec commands, print output
  ios_console.py PORT apply FILE               send a CLI file line by line, report % errors
"""
import re
import sys
import telnetlib
import time

PROMPT = re.compile(rb"\r?\n[A-Za-z0-9_.\-]+(\([A-Za-z0-9_.\-/]+\))?[>#] ?$")
PATTERNS = [
    PROMPT,
    re.compile(rb"\[yes/no\]: ?$"),  # setup dialog, "replace RSA keys?" ... -> no
    re.compile(rb"terminate autoinstall\? \[yes\]: ?$"),
    re.compile(rb"Press RETURN to get started"),
    re.compile(rb"--More-- ?$"),
    re.compile(rb"\[confirm\] ?$"),
    re.compile(rb"\? ?\[[^\]]*\]\? ?$"),
]


def wait(tn, timeout=20):
    """Read until a usable prompt, answering setup questions. Return text."""
    buf = b""
    end = time.time() + timeout
    while time.time() < end:
        idx, _, data = tn.expect(PATTERNS, timeout=min(5, max(0.5, end - time.time())))
        buf += data
        if idx == -1:
            # A syslog line printed after the prompt hides it: press Enter to redraw.
            tn.write(b"\r")
            continue
        if idx == 0:
            return buf.decode(errors="replace")
        if idx == 1:
            tn.write(b"no\r")
        elif idx == 2:
            tn.write(b"yes\r")
        elif idx in (3, 6):
            tn.write(b"\r")
        elif idx == 4:
            tn.write(b" ")
        elif idx == 5:
            tn.write(b"\r")
        else:
            tn.write(b"\r")
    raise TimeoutError("no prompt; last output:\n" + buf[-400:].decode(errors="replace"))


def last_prompt(text):
    return text.rstrip().splitlines()[-1].strip() if text.strip() else ""


def open_console(port):
    tn = telnetlib.Telnet("127.0.0.1", port, timeout=10)
    tn.write(b"\r")
    out = wait(tn, 60)
    p = last_prompt(out)
    if "(config" in p:
        tn.write(b"end\r")
        p = last_prompt(wait(tn))
    if p.endswith(">"):
        tn.write(b"enable\r")
        p = last_prompt(wait(tn))
    for c in (b"terminal length 0\r", b"terminal width 0\r"):
        tn.write(c)
        wait(tn)
    return tn


def run(tn, line, timeout=60):
    time.sleep(0.05)
    tn.read_very_eager()  # drop prompts redrawn by earlier Enter nudges
    tn.write(line.encode() + b"\r")
    return wait(tn, timeout)


def main():
    port, mode, args = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
    tn = open_console(port)
    if mode == "show":
        for cmd in args:
            out = run(tn, cmd, 120)
            print(out.replace("\r", ""))
    elif mode == "apply":
        errors = 0
        sent = 0
        out = ""
        for raw in open(args[0], encoding="utf-8"):
            line = raw.rstrip("\r\n")
            if not line.strip() or line.lstrip().startswith("!"):
                continue
            out = run(tn, line, 90).replace("\r", "")
            sent += 1
            bad = [l for l in out.splitlines() if l.lstrip().startswith("%")
                   and "Warning" not in l and "%LINK" not in l and "%LINEPROTO" not in l
                   and "%OSPF" not in l and "%HSRP" not in l and "%SYS-5" not in l]
            if bad:
                errors += 1
                print("ERR  %s\n     %s" % (line, "\n     ".join(bad)))
        print("SENT %d lines, %d with errors" % (sent, errors))
        if "(config" in last_prompt(out):
            tn.write(b"end\r")
            wait(tn)
    tn.close()


if __name__ == "__main__":
    main()
