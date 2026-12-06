# Opaque firmware container static analysis

* Build a small provenance-labelled comparison corpus: same model/different build, related models/same container, and legacy controls. Record stock versus modified versus recovery images. Hash original bytes and compare headers, entry digests, configuration blocks, updater identities and trailers separately; successful old-format decryption is a control, not evidence that the modern format uses the same key. Encrypted packages still show stable headers, changing config regions, shared updater code and auth metadata; compare structure before applying a decoder. Validate extracted filesystem versions rather than trusting filenames.
* Open filesystem images with a trusted host parser before searching for components; a builder diff omits unchanged files. For SquashFS, use the read-only recipe below rather than executing unpackers shipped inside the firmware.
* Read recovered loaders by responsibility, not name: trace inputs, decoding and consumers to tell plugin-config loading from OTA unsealing.
* Rescue/recovery images: check header and payload checksums, list the initramfs with a parser, and read `init`/`patch.sh` as text; if they copy the rootfs from a device partition, the vendor filesystem isn't in the image. Compare variants byte-for-byte so patched builds of one rescue image aren't counted as separate firmware.
* Differentiate matching sibling entries before calling high-entropy trailers padding: locate repeated prefixes, boundary lengths and embedded SHA256 values. A digest matching a known embedded object is a structural anchor; opaque 256/512-byte neighbors are not proven signatures or keys.
* Recover config field names through data-pointer/handler tables and their decoding loops. Plain strings searches miss encoded labels; trace the indirect call to find the meaning.
* Separate IPC encoding from on-disk encoding. A child that announces a random challenge and receives decoded config does not mean the package on disk uses that same scheme.
* Test evidence-supported encodings. Known-token constraints can rule out index-XOR encodings without key brute force; report which labels/regions/schemes were tested.
* Search a complete artifact for objects, then validate candidate headers. For constant-XOR wrapping, adjacent-byte XOR makes the signature invariant without enumerating constants. Check class/endian/version and region bounds before treating an ELF magic match as another loader.
* Validate compression magic with mature parsers. Dictionary mismatch or truncated-input errors are not proof of invalid format; expand the input as needed and keep unresolved candidates noted.
* Record reproducible scripts, xrefs, negative tests and unresolved fields. Missing keys are a result only after testing likely embedded objects and encodings, not a reason to stop at community lookup.

## Read-only tar and SquashFS inspection

1. Hash the original archive, compare the supplied checksum, and inventory members with Python `tarfile`. Read the internal checksum manifest and verify each named image; an outer checksum match does not replace checking the inner images.
2. Extract selected regular files through `TarFile.extractfile()` into controlled paths. Check member type and size first; skip archive symlinks and bundled installers. Keep originals intact.
3. For a SquashFS image, `dissect.squashfs` inspects it without mounting (`https://docs.dissect.tools/en/stable/projects/dissect.squashfs/index.html`, `https://github.com/fox-it/dissect.squashfs`). Run with `uv run --with dissect.squashfs python inspect_rootfs.py`:

```python
from dissect.squashfs import SquashFS

with open("rootfs.img", "rb") as image:
    fs = SquashFS(image)
    for name, node in fs.get("/").listdir().items():
        print(name, node.size)
    node = fs.get("/build.txt")
    if node.is_file() and node.size <= 65536:
        print(node.open().read().decode("utf-8", errors="replace"))
```

4. Walk directories with `listdir()` and record path, type and size to JSON. Test `is_symlink()` before descending. Pick the updater and its libraries from this inventory and check embedded model/build metadata.
5. Inspect ELF headers, dependencies and symbols using `readelf -h`, `readelf -d`, and `readelf --dyn-syms --wide`. Save full output to files and filter displayed symbols to the task; bundled crypto libraries can flood the context. A named decrypt function is a lead, not proof that a sibling model's package can be decrypted: trace its callers and data flow, then test the derived transform on real package bytes.
