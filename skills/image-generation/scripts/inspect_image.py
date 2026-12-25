#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import stat
import struct
from pathlib import Path
from typing import BinaryIO

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
JPEG_FRAME_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
HEADER_BYTES = 30


def png_size(header: bytes) -> tuple[int, int]:
    if len(header) < 24:
        raise ValueError("file is too short to contain a PNG header")
    if header[12:16] != b"IHDR":
        raise ValueError("PNG does not begin with an IHDR chunk")
    return struct.unpack(">II", header[16:24])


def jpeg_size(fh: BinaryIO) -> tuple[int, int]:
    fh.seek(2)
    while True:
        head = fh.read(4)
        if len(head) < 4 or head[0] != 0xFF:
            raise ValueError("JPEG has no frame header")
        marker, length = head[1], struct.unpack(">H", head[2:])[0]
        if marker in JPEG_FRAME_MARKERS:
            frame = fh.read(5)
            if len(frame) < 5:
                raise ValueError("JPEG frame header is cut off")
            height, width = struct.unpack(">HH", frame[1:])
            return width, height
        if marker in (0xD9, 0xDA):
            raise ValueError("JPEG has no frame header")
        fh.seek(length - 2, 1)


def webp_size(header: bytes) -> tuple[int, int]:
    if len(header) < HEADER_BYTES:
        raise ValueError("file is too short to contain a WebP header")
    kind = header[12:16]
    if kind == b"VP8 ":
        if header[23:26] != b"\x9d\x01\x2a":
            raise ValueError("WebP lossy frame has no start code")
        width, height = struct.unpack("<HH", header[26:30])
        return width & 0x3FFF, height & 0x3FFF
    if kind == b"VP8L":
        if header[20] != 0x2F:
            raise ValueError("WebP lossless frame has no signature")
        bits = int.from_bytes(header[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(header[24:27], "little") + 1, int.from_bytes(header[27:30], "little") + 1
    raise ValueError("WebP has no VP8, VP8L or VP8X chunk")


def inspect_image(path: Path) -> dict[str, object]:
    resolved = path.expanduser().resolve()
    st = resolved.stat()
    if not resolved.is_file():
        raise ValueError(f"not a regular file: {resolved}")

    with resolved.open("rb") as fh:
        header = fh.read(HEADER_BYTES)
        if header.startswith(PNG_SIGNATURE):
            kind, (width, height) = "PNG", png_size(header)
        elif header.startswith(JPEG_SIGNATURE):
            kind, (width, height) = "JPEG", jpeg_size(fh)
        elif header[:4] == b"RIFF" and header[8:12] == b"WEBP":
            kind, (width, height) = "WebP", webp_size(header)
        else:
            raise ValueError("not a PNG, JPEG or WebP file (no valid signature)")
    if width <= 0 or height <= 0:
        raise ValueError(f"{kind} has invalid dimensions")

    return {
        "path": str(resolved),
        "format": kind,
        "width": width,
        "height": height,
        "square": width == height,
        "bytes": st.st_size,
        "mode": oct(stat.S_IMODE(st.st_mode)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that a file is a real PNG, JPEG or WebP (read from its header, whatever its extension) and "
        "print its path, format, width, height, square, bytes and mode as JSON with ok: true; on a bad file print "
        "ok: false with the reason and exit 1. Compare width and height with the size asked for, since providers "
        "sometimes ignore it.")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_image(args.path)
    except (OSError, ValueError, struct.error) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
