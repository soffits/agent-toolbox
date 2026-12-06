#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import stat
import struct
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def inspect_png(path: Path) -> dict[str, object]:
    resolved = path.expanduser().resolve()
    st = resolved.stat()
    if not resolved.is_file():
        raise ValueError(f"not a regular file: {resolved}")
    if st.st_size < 24:
        raise ValueError("file is too short to contain a PNG header")

    with resolved.open("rb") as fh:
        header = fh.read(24)

    if header[:8] != PNG_SIGNATURE:
        raise ValueError("invalid PNG signature")
    if header[12:16] != b"IHDR":
        raise ValueError("PNG does not begin with an IHDR chunk")

    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or height <= 0:
        raise ValueError("PNG has invalid dimensions")

    return {
        "path": str(resolved),
        "format": "PNG",
        "width": width,
        "height": height,
        "square": width == height,
        "bytes": st.st_size,
        "mode": oct(stat.S_IMODE(st.st_mode)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that a file is a real PNG and print its path, width, height, square, bytes and mode as JSON "
        "with ok: true; on a bad file print ok: false with the reason and exit 1. Compare width and height with the size asked "
        "for, since providers sometimes ignore it.")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_png(args.path)
    except (OSError, ValueError, struct.error) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
