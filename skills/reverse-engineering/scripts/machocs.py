#!/usr/bin/env python3
"""Mach-O code-signature checker and decrypted/encrypted comparer (thin 64-bit Mach-O).

Usage:
  machocs.py verify <macho>
      Verify page hashes of every CodeDirectory against the file's bytes.
  machocs.py compare <decrypted> <encrypted>
      Diff bytes outside the FairPlay crypt range (excluding the cryptid word),
      check CodeDirectory/CMS identity, and check both files against the
      encrypted copy's CodeDirectories.
  machocs.py dump <macho> <outdir>
      Extract CodeDirectory, CMS, requirements, and entitlements blobs.

Stdlib only; reads files as data.
"""
import hashlib
import json
import os
import struct
import sys

LC_SEGMENT_64 = 0x19
LC_CODE_SIGNATURE = 0x1D
LC_ENCRYPTION_INFO_64 = 0x2C
HASHES = {
    1: hashlib.sha1,
    2: hashlib.sha256,
    3: lambda b=b"": hashlib.sha256(b),
    4: hashlib.sha384,
}


def parse_macho(data):
    if len(data) < 32:
        raise ValueError("file too short to be a Mach-O")
    magic = struct.unpack_from("<I", data, 0)[0]
    if magic != 0xFEEDFACF:
        raise ValueError("not a thin 64-bit Mach-O (magic %x)" % magic)
    ncmds, _sizeofcmds = struct.unpack_from("<II", data, 16)
    off = 32
    info = {"segments": []}
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, off)
        if cmd == LC_ENCRYPTION_INFO_64:
            cryptoff, cryptsize, cryptid = struct.unpack_from("<III", data, off + 8)
            info["crypt"] = dict(
                cryptoff=cryptoff,
                cryptsize=cryptsize,
                cryptid=cryptid,
                cryptid_fileoff=off + 16,
            )
        elif cmd == LC_CODE_SIGNATURE:
            dataoff, datasize = struct.unpack_from("<II", data, off + 8)
            info["cs"] = dict(dataoff=dataoff, datasize=datasize)
        elif cmd == LC_SEGMENT_64:
            name = data[off + 8:off + 24].rstrip(b"\0").decode(errors="replace")
            fileoff, filesize = struct.unpack_from("<QQ", data, off + 40)
            info["segments"].append((name, fileoff, filesize))
        off += size
    return info


def parse_superblob(data, cs):
    base = cs["dataoff"]
    magic, _length, count = struct.unpack_from(">III", data, base)
    if magic != 0xFADE0CC0:
        raise ValueError("unexpected SuperBlob magic %x" % magic)
    blobs = []
    for i in range(count):
        typ, boff = struct.unpack_from(">II", data, base + 12 + 8 * i)
        bmagic, blen = struct.unpack_from(">II", data, base + boff)
        blobs.append(dict(type=typ, magic=bmagic, raw=data[base + boff: base + boff + blen]))
    return blobs


def parse_cd(raw):
    (
        _magic,
        _length,
        version,
        flags,
        hashOffset,
        identOffset,
        nSpecial,
        nCode,
        codeLimit,
        hashSize,
        hashType,
        _platform,
        pageSizeLog,
    ) = struct.unpack_from(">IIIIIIIIIBBBB", raw, 0)
    cd = dict(
        version=version,
        flags=flags,
        hashOffset=hashOffset,
        nSpecial=nSpecial,
        nCode=nCode,
        codeLimit=codeLimit,
        hashSize=hashSize,
        hashType=hashType,
        pageSize=(1 << pageSizeLog) if pageSizeLog else 0,
    )
    cd["ident"] = raw[identOffset:raw.index(b"\0", identOffset)].decode()
    if version >= 0x20200:
        teamOffset = struct.unpack_from(">I", raw, 48)[0]
        if teamOffset:
            cd["team"] = raw[teamOffset:raw.index(b"\0", teamOffset)].decode()
    if version >= 0x20300:
        cl64 = struct.unpack_from(">Q", raw, 56)[0]
        if cl64:
            cd["codeLimit"] = cl64
    cd["code_hashes"] = [
        raw[hashOffset + i * hashSize: hashOffset + (i + 1) * hashSize]
        for i in range(nCode)
    ]
    cd["special_hashes"] = {
        k: raw[hashOffset - k * hashSize: hashOffset - (k - 1) * hashSize]
        for k in range(1, nSpecial + 1)
    }
    cd["cdhash"] = HASHES[hashType](raw).digest()[:20]
    return cd


def code_dirs(blobs):
    return [(b["type"], parse_cd(b["raw"])) for b in blobs if b["magic"] == 0xFADE0C02]


def page_check(data, cd):
    ps, limit = cd["pageSize"], cd["codeLimit"]
    h = HASHES[cd["hashType"]]
    bad = []
    for i, want in enumerate(cd["code_hashes"]):
        chunk = data[i * ps: min((i + 1) * ps, limit)]
        if h(chunk).digest()[:cd["hashSize"]] != want:
            bad.append(i)
    return bad


def summarize(path):
    with open(path, "rb") as f:
        data = f.read()
    info = parse_macho(data)
    blobs = parse_superblob(data, info["cs"])
    out = dict(
        file=path,
        size=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        crypt=info.get("crypt"),
        blob_types=[hex(b["type"]) for b in blobs],
        cds=[],
    )
    for typ, cd in code_dirs(blobs):
        bad = page_check(data, cd)
        ps = cd["pageSize"]
        c = info.get("crypt") or {}
        lo, hi = c.get("cryptoff", 0), c.get("cryptoff", 0) + c.get("cryptsize", 0)
        out["cds"].append(
            dict(
                slot=hex(typ),
                ident=cd["ident"],
                team=cd.get("team"),
                hashType=cd["hashType"],
                pageSize=ps,
                nCode=cd["nCode"],
                codeLimit=cd["codeLimit"],
                cdhash=cd["cdhash"].hex(),
                bad_pages=len(bad),
                bad_first=bad[:8],
                bad_in_crypt=sum(1 for i in bad if lo <= i * ps < hi),
                bad_contains_cryptid=any(
                    i * ps <= c.get("cryptid_fileoff", -1) < (i + 1) * ps for i in bad
                ),
            )
        )
    return out


def compare(dec_path, enc_path):
    with open(dec_path, "rb") as f:
        d = f.read()
    with open(enc_path, "rb") as f:
        e = f.read()
    di, ei = parse_macho(d), parse_macho(e)
    res = dict(
        decrypted=dec_path,
        encrypted=enc_path,
        size_equal=len(d) == len(e),
        crypt_dec=di.get("crypt"),
        crypt_enc=ei.get("crypt"),
    )
    c = ei.get("crypt")
    if c:
        lo, hi, cidoff = c["cryptoff"], c["cryptoff"] + c["cryptsize"], c["cryptid_fileoff"]
    else:
        lo, hi, cidoff = 0, 0, -1
    n = min(len(d), len(e))
    diffs_outside = []
    B = 1 << 16
    for start in range(0, n, B):
        if d[start:start + B] == e[start:start + B]:
            continue
        for i in range(start, min(start + B, n)):
            if d[i] != e[i] and not (lo <= i < hi) and not (cidoff <= i < cidoff + 4):
                diffs_outside.append(i)
                if len(diffs_outside) > 50:
                    break
        if len(diffs_outside) > 50:
            break
    res["diff_bytes_outside_crypt_and_cryptid"] = len(diffs_outside)
    res["diff_first"] = diffs_outside[:10]
    res["crypt_range_identical"] = d[lo:hi] == e[lo:hi]
    eb = parse_superblob(e, ei["cs"])
    res["signature_blob_identical"] = (
        e[ei["cs"]["dataoff"]:ei["cs"]["dataoff"] + ei["cs"]["datasize"]]
        == d[di["cs"]["dataoff"]:di["cs"]["dataoff"] + di["cs"]["datasize"]]
    )
    res["enc_cds_vs_decrypted_pages"] = []
    res["enc_cds_vs_encrypted_pages"] = []
    for typ, cd in code_dirs(eb):
        ps = cd["pageSize"]
        for label, buf in (("enc_cds_vs_decrypted_pages", d), ("enc_cds_vs_encrypted_pages", e)):
            bad = page_check(buf, cd)
            res[label].append(
                dict(
                    slot=hex(typ),
                    hashType=cd["hashType"],
                    nCode=cd["nCode"],
                    bad=len(bad),
                    bad_in_crypt=sum(1 for i in bad if lo <= i * ps < hi),
                    bad_first=bad[:8],
                )
            )
    return res


def dump(path, outdir):
    with open(path, "rb") as f:
        data = f.read()
    info = parse_macho(data)
    os.makedirs(outdir, exist_ok=True)
    for b in parse_superblob(data, info["cs"]):
        name = {
            0xFADE0C02: "cd",
            0xFADE0B01: "cms",
            0xFADE7171: "ent",
            0xFADE7172: "entder",
            0xFADE0C01: "req",
        }.get(b["magic"], "blob")
        raw = b["raw"][8:] if name in ("cms", "ent", "entder") else b["raw"]
        with open(os.path.join(outdir, "%s-%x.bin" % (name, b["type"])), "wb") as f:
            f.write(raw)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) >= 2 else 2
    cmd = argv[1]
    if cmd == "verify" and len(argv) == 3:
        print(json.dumps(summarize(argv[2])))
    elif cmd == "compare" and len(argv) == 4:
        print(json.dumps(compare(argv[2], argv[3])))
    elif cmd == "dump" and len(argv) == 4:
        dump(argv[2], argv[3])
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
