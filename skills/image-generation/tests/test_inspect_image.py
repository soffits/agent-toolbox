from __future__ import annotations

import json
import pathlib
import struct
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts/inspect_image.py"


def png(width, height):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00" + b"\0" * 4


def jpeg(width, height, marker=0xC0):
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0"
    dht = b"\xff\xc4" + struct.pack(">H", 5) + b"\xff\xc0\x00"
    sof = b"\xff" + bytes([marker]) + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + dht + sof + b"\xff\xd9"


def webp(kind, width, height):
    if kind == "VP8 ":
        body = b"\x10\x02\x00\x9d\x01\x2a" + struct.pack("<HH", width | 0x4000, height)
    elif kind == "VP8L":
        body = b"\x2f" + (((width - 1) | ((height - 1) << 14) | (1 << 28))).to_bytes(4, "little")
    else:
        body = b"\x10\0\0\0" + (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
    chunk = kind.encode() + struct.pack("<I", len(body)) + body + b"\0" * 8
    return b"RIFF" + struct.pack("<I", len(chunk) + 4) + b"WEBP" + chunk


def inspect(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)
    out = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
    return out.returncode, json.loads(out.stdout)


@pytest.mark.parametrize("name, data, kind", [
    ("a.png", png(130, 71), "PNG"),
    ("a.jpg", jpeg(130, 71), "JPEG"),
    ("progressive.jpg", jpeg(130, 71, marker=0xC2), "JPEG"),
    ("lossy.webp", webp("VP8 ", 130, 71), "WebP"),
    ("lossless.webp", webp("VP8L", 130, 71), "WebP"),
    ("extended.webp", webp("VP8X", 130, 71), "WebP"),
])
def test_it_reads_the_size_of_every_format_the_generator_saves(tmp_path, name, data, kind):
    code, result = inspect(tmp_path, name, data)
    assert code == 0 and result["ok"] is True
    assert (result["format"], result["width"], result["height"], result["square"]) == (kind, 130, 71, False)
    assert result["bytes"] == len(data) and result["path"].endswith(name)


def test_it_reads_the_format_from_the_bytes_not_the_extension_and_tells_a_square(tmp_path):
    code, result = inspect(tmp_path, "really-a-jpeg.png", jpeg(64, 64))
    assert code == 0 and result["format"] == "JPEG" and result["square"] is True


@pytest.mark.parametrize("name, data, reason", [
    ("text.png", b"<html>not an image at all, but long enough to read</html>", "not a PNG, JPEG or WebP"),
    ("empty.jpg", b"", "not a PNG, JPEG or WebP"),
    ("gif.webp", b"GIF89a" + b"\0" * 30, "not a PNG, JPEG or WebP"),
    ("short.png", png(1, 1)[:20], "too short"),
    ("zero.png", png(0, 5), "invalid dimensions"),
    ("noframe.jpg", b"\xff\xd8\xff\xe0" + struct.pack(">H", 2) + b"\xff\xd9", "no frame header"),
    ("cut.jpg", b"\xff\xd8\xff\xc0" + struct.pack(">H", 11) + b"\x08\x00", "cut off"),
    ("short.webp", webp("VP8 ", 8, 8)[:20], "too short"),
    ("chunk.webp", webp("ICCP", 8, 8), "no VP8, VP8L or VP8X chunk"),
    ("start.webp", webp("VP8 ", 8, 8).replace(b"\x9d\x01\x2a", b"\0\0\0"), "no start code"),
])
def test_it_refuses_what_is_not_a_readable_image_with_a_reason(tmp_path, name, data, reason):
    code, result = inspect(tmp_path, name, data)
    assert code == 1 and result["ok"] is False and reason in result["error"], result


def test_a_missing_file_is_reported_not_raised(tmp_path):
    out = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "nope.png")], capture_output=True, text=True)
    assert out.returncode == 1 and json.loads(out.stdout)["ok"] is False and "Traceback" not in out.stderr


def test_help_says_which_formats_it_reads():
    out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert out.returncode == 0 and all(word in out.stdout for word in ("PNG", "JPEG", "WebP"))
