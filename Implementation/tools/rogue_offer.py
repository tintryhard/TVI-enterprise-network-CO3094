#!/usr/bin/env python3
"""Lab-only negative test: broadcast a fake DHCPOFFER from a client port.
DHCP snooping on the access switch must drop it (untrusted port)."""
import os
import socket
import struct

xid = os.urandom(4)
pkt = struct.pack("!BBBB4sHH4s4s4s4s16s64s128s", 2, 1, 6, 0, xid, 0, 0x8000,
                  b"\0" * 4, socket.inet_aton("10.20.0.222"), socket.inet_aton("10.20.0.250"),
                  b"\0" * 4, bytes.fromhex("020000deadbe") + b"\0" * 10, b"\0" * 64, b"\0" * 128)
pkt += b"\x63\x82\x53\x63" + bytes([53, 1, 2, 54, 4, 10, 20, 0, 250, 255])
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b"ens3")
s.bind(("0.0.0.0", 67))
for _ in range(5):
    s.sendto(pkt, ("255.255.255.255", 68))
print("sent 5 rogue DHCPOFFER")
