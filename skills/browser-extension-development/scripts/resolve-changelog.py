#!/usr/bin/env python3
"""usage: resolve-changelog.py <file>

Resolve every git conflict block in <file> (CHANGELOG.md during a rebase) by
keeping both sides, the upstream side first. merge-chain.sh calls it when
CHANGELOG.md is the only conflicted file.
"""
import re, sys
if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
    help_asked = len(sys.argv) == 2
    print(__doc__.strip(), file=sys.stdout if help_asked else sys.stderr)
    sys.exit(0 if help_asked else 2)
path = sys.argv[1]
text = open(path).read()
text = re.sub(
    r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n",
    lambda m: m.group(1) + m.group(2),
    text,
    flags=re.S,
)
open(path, "w").write(text)
