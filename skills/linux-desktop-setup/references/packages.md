# Installing packages on Arch-based machines

Docs come first (SKILL.md, "Watch out"). `pacman -Si <pkg>` shows what the repos actually ship; CachyOS ships `paru` and `yay` in its own `cachyos` repo. If something was installed before checking, say so and confirm it against the docs afterwards.

## Choosing an AUR package (`foo` / `foo-bin` / `foo-git`)

1. Read the metadata via the RPC: `https://aur.archlinux.org/rpc/v5/info?arg[]=foo&arg[]=foo-bin&arg[]=foo-git`. Check the maintainer, the upstream URL, the last-modified date and whether it's flagged out of date.
2. Read each PKGBUILD. `aur.archlinux.org/cgit/...` sits behind an Anubis proof-of-work wall, so curl only gets the challenge page; open it in the real browser and read `innerText`.
3. Compare the PKGBUILD's sha256 with the upstream release `checksums.txt` (`gh release download v<ver> -R owner/repo -p checksums.txt`). For a source package, hash the tag tarball yourself. Also check that `package()` installs only the binary, license and docs.
4. Recommend `-bin` when its hash matches the official release: it is the same bytes upstream ships, with no build toolchain needed. The plain package (built from the tagged source) is fine too. `-git` builds untagged main, so it fits only when unreleased fixes are wanted.

On CachyOS the AUR helper is `paru`; give `yay` as the fallback if it says command not found.
