#!/usr/bin/env python3
"""Check a bundle's CodeDirectory special slots and CodeResources file hashes.

Verifies special slots (Info.plist, requirements, CodeResources, entitlements)
of a bundle's main executable against its CodeDirectory, then checks every file
listed in _CodeSignature/CodeResources files2 against its SHA-256 hash2 and
reports any extra unlisted files.

Usage:
  bundlecheck.py <bundle-dir> [executable-name]

If <executable-name> is omitted, CFBundleExecutable is read from Info.plist.
Stdlib only; uses sibling machocs.py and reads files as data.
"""
import hashlib
import os
import plistlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import machocs  # noqa: E402


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) >= 2 else 2
    if len(argv) > 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    bundle = argv[1]
    info_plist_path = os.path.join(bundle, "Info.plist")
    if len(argv) == 3:
        exe = argv[2]
    else:
        with open(info_plist_path, "rb") as f:
            exe = plistlib.load(f)["CFBundleExecutable"]

    with open(os.path.join(bundle, exe), "rb") as f:
        data = f.read()
    info = machocs.parse_macho(data)
    blobs = machocs.parse_superblob(data, info["cs"])
    bymagic = {b["type"]: b["raw"] for b in blobs}
    files = {
        1: info_plist_path,
        3: os.path.join(bundle, "_CodeSignature", "CodeResources"),
    }
    for typ, cd in machocs.code_dirs(blobs):
        h = machocs.HASHES[cd["hashType"]]
        res = []
        for slot, want in sorted(cd["special_hashes"].items()):
            if want == b"\0" * len(want):
                continue
            if slot in files:
                with open(files[slot], "rb") as f:
                    got = h(f.read()).digest()[:cd["hashSize"]]
            elif slot in bymagic:
                got = h(bymagic[slot]).digest()[:cd["hashSize"]]
            else:
                res.append("slot%d=?" % slot)
                continue
            res.append("slot%d=%s" % (slot, "ok" if got == want else "BAD"))
        print("CD", hex(typ), " ".join(res))

    with open(files[3], "rb") as f:
        cr = plistlib.load(f)
    ok = bad = missing = nested = 0
    bads = []
    listed = set()
    for rel, v in cr.get("files2", {}).items():
        p = os.path.join(bundle, rel)
        listed.add(rel)
        if isinstance(v, dict) and "cdhash" in v:
            nested += 1
            continue
        if isinstance(v, dict) and "symlink" in v:
            continue
        want = v.get("hash2") if isinstance(v, dict) else None
        if want is None:
            continue
        if not os.path.exists(p):
            if isinstance(v, dict) and v.get("optional"):
                continue
            missing += 1
            bads.append("missing:" + rel)
            continue
        with open(p, "rb") as f:
            got = hashlib.sha256(f.read()).digest()
        if got == want:
            ok += 1
        else:
            bad += 1
            bads.append("bad:" + rel)

    extra = []
    for root, _dirs, fs in os.walk(bundle):
        for name in fs:
            rel = os.path.relpath(os.path.join(root, name), bundle)
            if rel == exe or rel.startswith("_CodeSignature/") or rel in listed:
                continue
            if any(rel.startswith(n + "/") for n in listed):
                continue
            extra.append(rel)
    print(
        "files2 ok=%d bad=%d missing=%d nested=%d extra_unlisted=%d"
        % (ok, bad, missing, nested, len(extra))
    )
    for b in bads[:20]:
        print("  ", b)
    for e in extra[:20]:
        print("   extra:", e)
    return 0 if (bad == 0 and missing == 0) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
