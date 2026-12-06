#!/usr/bin/env python3
"""Recover Swift small-string literals (<= 15 ASCII bytes) from arm64 __TEXT,__text.

Swift encodes short string literals inline as MOVZ/MOVK register immediates
rather than putting them in __TEXT,__cstring, so plain `strings` misses them.
Reads a thin 64-bit arm64 Mach-O as data and prints "<count>\\t<string>" lines.

Usage:
  smallstrings.py <macho>

Stdlib only.
"""
import struct
import sys
from collections import Counter


def text_section(data):
    if len(data) < 32 or struct.unpack_from("<I", data, 0)[0] != 0xFEEDFACF:
        raise SystemExit("not a thin 64-bit little-endian Mach-O")
    ncmds = struct.unpack_from("<I", data, 16)[0]
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, off)
        if cmd == 0x19:
            nsects = struct.unpack_from("<I", data, off + 64)[0]
            for i in range(nsects):
                s = off + 72 + i * 80
                sect = data[s:s + 16].rstrip(b"\0")
                seg = data[s + 16:s + 32].rstrip(b"\0")
                if seg == b"__TEXT" and sect == b"__text":
                    size_, fileoff = struct.unpack_from("<QI", data, s + 40)
                    return fileoff, size_
        off += size
    raise SystemExit("no __TEXT,__text section")


def printable(bs):
    return all(32 <= b < 127 for b in bs)


def scan(path):
    with open(path, "rb") as f:
        data = f.read()
    fo, sz = text_section(data)
    words = struct.unpack_from("<%dI" % (sz // 4), data, fo)
    regs = {}
    recent = []
    found = Counter()
    for idx, w in enumerate(words):
        top = w & 0xFF800000
        if top in (0xD2800000, 0xF2800000):
            rd = w & 31
            hw = (w >> 21) & 3
            imm = (w >> 5) & 0xFFFF
            if top == 0xD2800000:
                v = imm << (16 * hw)
            else:
                old = regs.get(rd, (0, -10))[0]
                v = (old & ~(0xFFFF << (16 * hw))) | (imm << (16 * hw))
            regs[rd] = (v, idx)
            recent.append((idx, rd, v))
            if len(recent) > 24:
                recent.pop(0)
            tb = v >> 56
            if 0xE0 <= tb <= 0xEF:
                n = tb & 0xF
                if n == 0:
                    continue
                second = v.to_bytes(8, "little")[:7]
                firsts = [val for (i, r, val) in reversed(recent) if r != rd and idx - i <= 12]
                if n <= 8 and second.rstrip(b"\0") == b"":
                    for fval in firsts[:2]:
                        bs = fval.to_bytes(8, "little")[:n]
                        if printable(bs):
                            found[bs.decode()] += 1
                            break
                elif n > 8:
                    tail = second[:n - 8]
                    if not printable(tail):
                        continue
                    for fval in firsts[:2]:
                        bs = fval.to_bytes(8, "little")
                        if printable(bs):
                            found[(bs + tail).decode()] += 1
                            break
    for s, c in sorted(found.items()):
        print("%d\t%s" % (c, s))


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) >= 2 else 2
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    scan(argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
