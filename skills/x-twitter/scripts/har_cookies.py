#!/usr/bin/env python3
"""Pull the X session Cookie header out of a browser HAR and save it for twr.

Writes cookie-header, auth_token, ct0 (mode 600) to the output folder. Prints only cookie
names, never values. Warns if the HAR contains a real logout request (that would have
killed the session).
"""
import argparse, json, os, sys

DEFAULT_OUT = os.environ.get("X_SESSION_DIR")
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("har", help="HAR file exported from a logged-in browser")
ap.add_argument("out", nargs="?", default=DEFAULT_OUT,
                help="output folder, kept with the account holder's other secrets (default: $X_SESSION_DIR)")
args = ap.parse_args()
if not args.out:
    ap.error("give the output folder or set X_SESSION_DIR")
har, out = args.har, args.out
entries = json.load(open(har))["log"]["entries"]
best = None
for e in entries:
    url = e["request"]["url"]
    if "logout" in url.lower() and "twimg.com" not in url and not url.endswith(".js"):
        print("WARNING: logout request in HAR:", e["startedDateTime"], url[:100])
    if not url.startswith("https://x.com/"):
        continue
    hdr = {h["name"].lower(): h["value"] for h in e["request"]["headers"]}
    c = hdr.get("cookie", "")
    if "auth_token=" in c and "ct0=" in c:
        best = (e["startedDateTime"], c)
if not best:
    sys.exit("no x.com request with auth_token and ct0 found")
os.makedirs(out, mode=0o700, exist_ok=True)
t, c = best
d = dict(s.strip().split("=", 1) for s in c.split(";") if "=" in s)
for name, val in (("cookie-header", c), ("auth_token", d["auth_token"]), ("ct0", d["ct0"])):
    fd = os.open(os.path.join(out, name), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    os.write(fd, val.encode()); os.close(fd)
print("from request at", t, "| cookies:", ",".join(sorted(d)))
