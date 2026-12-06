from __future__ import annotations

import os
import pathlib
import shutil
import subprocess

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "skills/apple-developer-signing/scripts"


def run(tmp_path, script, *args, cwd=None):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp_path),
           "AGENT_TOOLBOX_CONFIG": str(tmp_path / "cfg/config.toml")}
    return subprocess.run(["bash", str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                          env=env, cwd=cwd or tmp_path)


@pytest.mark.parametrize("script,words", [
    ("make-pairing-file.sh", ["<device-udid>", "--out", "--tools", "--force", "AGENT_TOOLBOX_CONFIG"]),
    ("make-p12.sh", ["<certificate.cer>", "--key", "--out", "--force", "3DES"]),
])
def test_scripts_print_usage(tmp_path, script, words):
    out = run(tmp_path, script, "--help")
    assert out.returncode == 0 and out.stdout.startswith("usage:")
    assert all(word in out.stdout for word in words)
    assert run(tmp_path, script).returncode == 2


STUB = """#!/usr/bin/env bash
state=@STATE@
echo "$*" >>"$state/calls"
case "$*" in
*"remotepairing_lockdown pair "*) echo "paired $RANDOM" >"${@: -1}" ;;
*"remotepairing_lockdown verify "*) [ ! -e "$state/verify-fails" ] || exit 1 ;;
*" upload "*) [ ! -e "$state/upload-fails" ] || exit 1; cp "${@: -2:1}" "$state/device.plist" ;;
*" download "*) cp "$state/device.plist" "${@: -1}" ;;
esac
"""

needs_linux_x86 = pytest.mark.skipif(os.uname().sysname != "Linux" or os.uname().machine != "x86_64",
                                     reason="the script only picks a tools build for known platforms")


def stub_tools(tmp_path):
    state, bin_dir = tmp_path / "device", tmp_path / "tools/bin"
    state.mkdir()
    bin_dir.mkdir(parents=True)
    (bin_dir / "idevice-tools").write_text(STUB.replace("@STATE@", str(state)))
    (bin_dir / "idevice_id").write_text("#!/usr/bin/env bash\necho UDID1\n")
    for tool in bin_dir.iterdir():
        tool.chmod(0o755)
    return state


def pair(tmp_path, out, *extra):
    return run(tmp_path, "make-pairing-file.sh", "UDID1", "com.husk.app", "laptop", "--out", out,
               "--tools", tmp_path / "tools", *extra)


def pair_calls(state):
    calls = (state / "calls").read_text().splitlines() if (state / "calls").exists() else []
    return [c for c in calls if "remotepairing_lockdown pair " in c]


@needs_linux_x86
def test_pairing_file_is_not_remade_without_force(tmp_path):
    state = stub_tools(tmp_path)
    kept = tmp_path / "pairing.plist"
    kept.write_text("kept")
    (state / "verify-fails").touch()
    out = pair(tmp_path, kept)
    assert out.returncode == 1 and "no longer verifies" in out.stderr and "--force" in out.stderr
    assert kept.read_text() == "kept" and not pair_calls(state)


@needs_linux_x86
def test_pairing_file_rerun_places_the_kept_file_again(tmp_path):
    state = stub_tools(tmp_path)
    made = tmp_path / "pairing.plist"
    (state / "upload-fails").touch()
    first = pair(tmp_path, made)
    assert first.returncode != 0 and len(pair_calls(state)) == 1
    content = made.read_text()
    (state / "upload-fails").unlink()
    second = pair(tmp_path, made)
    assert second.returncode == 0, second.stderr
    assert len(pair_calls(state)) == 1 and made.read_text() == content
    assert "read back identical" in second.stdout and (state / "device.plist").read_text() == content
    forced = pair(tmp_path, made, "--force")
    assert forced.returncode == 0 and len(pair_calls(state)) == 2


needs_openssl = pytest.mark.skipif(not shutil.which("openssl"), reason="needs openssl")


def self_signed(tmp_path, name):
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", f"{name}.key",
                    "-subj", "/CN=Test Developer/C=US", "-days", "2", "-outform", "der", "-out", f"{name}.cer"],
                   cwd=tmp_path, check=True, capture_output=True)


@needs_openssl
def test_make_p12_writes_a_3des_p12(tmp_path):
    self_signed(tmp_path, "dev")
    out = run(tmp_path, "make-p12.sh", "dev.cer")
    assert out.returncode == 0, out.stderr
    assert "P12=dev.p12" in out.stdout and "notAfter=" in out.stdout
    assert oct((tmp_path / "p12-password.txt").stat().st_mode & 0o777) == "0o600"
    info = subprocess.run(["openssl", "pkcs12", "-in", "dev.p12", "-info", "-noout", "-passin", "file:p12-password.txt"],
                          cwd=tmp_path, capture_output=True, text=True)
    assert info.returncode == 0 and "3-KeyTripleDES" in info.stderr + info.stdout and "RC2" not in info.stderr + info.stdout
    again = run(tmp_path, "make-p12.sh", "dev.cer")
    assert again.returncode == 1 and "--force" in again.stderr


@needs_openssl
def test_make_p12_refuses_a_key_that_does_not_match(tmp_path):
    self_signed(tmp_path, "dev")
    self_signed(tmp_path, "other")
    out = run(tmp_path, "make-p12.sh", "dev.cer", "--key", "other.key")
    assert out.returncode == 1 and "does not match" in out.stderr and not (tmp_path / "dev.p12").exists()


def mode(path):
    return oct(path.stat().st_mode & 0o777)


@needs_openssl
def test_make_p12_force_leaves_every_output_at_mode_600(tmp_path):
    self_signed(tmp_path, "dev")
    for name in ("dev.p12", "dev.pem", "p12-password.txt"):
        (tmp_path / name).write_text("old")
        (tmp_path / name).chmod(0o644)
    out = run(tmp_path, "make-p12.sh", "dev.cer", "--force")
    assert out.returncode == 0, out.stderr
    for name in ("dev.p12", "dev.pem", "p12-password.txt"):
        assert mode(tmp_path / name) == "0o600", name
        assert (tmp_path / name).read_bytes() != b"old", name


@needs_openssl
def test_make_p12_refused_run_leaves_outputs_untouched(tmp_path):
    import hashlib
    self_signed(tmp_path, "dev")
    self_signed(tmp_path, "other")
    assert run(tmp_path, "make-p12.sh", "dev.cer").returncode == 0
    names = ("dev.p12", "dev.pem", "p12-password.txt")
    before = {n: hashlib.sha256((tmp_path / n).read_bytes()).hexdigest() for n in names}
    out = run(tmp_path, "make-p12.sh", "other.cer", "--force")
    assert out.returncode == 1 and "does not match" in out.stderr
    assert {n: hashlib.sha256((tmp_path / n).read_bytes()).hexdigest() for n in names} == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["dev.cer", "dev.key", "dev.p12", "dev.pem",
                                                          "other.cer", "other.key", "p12-password.txt"]


@needs_openssl
def test_make_p12_names_a_missing_output_folder(tmp_path):
    self_signed(tmp_path, "dev")
    out = run(tmp_path, "make-p12.sh", "dev.cer", "--out", "missing/x.p12")
    assert out.returncode == 1 and "no folder missing" in out.stderr
    assert "DER" not in out.stderr and "PEM" not in out.stderr and not (tmp_path / "missing").exists()
