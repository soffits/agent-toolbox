# Before the user travels

A route that works at home can fail abroad, and on hotel or airport networks: relay and coordination servers may be unreachable, some protocols throttled, odd ports closed.

1. List each remote path the agent relies on to reach the user's machines.
2. Check each against the networks they will use: whether its relays, protocols and ports get through there.
3. Set up the fallback that works there before they leave, while the machine is still at home.

Install lines that fetch from `raw.githubusercontent.com` fail on mainland Chinese networks (connection reset). jsDelivr serves the same repo files at a pinned commit (`https://cdn.jsdelivr.net/gh/<owner>/<repo>@<sha>/<path>`, with `fastly.jsdelivr.net` as a second host): keep a sha256 check against the GitHub file in the pasted line, and give the mirror first when the host is there. A script that updates itself from raw needs the same fallback, or it fails there quietly on every run.
