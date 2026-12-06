# Tailscale from a container (userspace)

For outbound tailnet access without `/dev/net/tun`, `NET_ADMIN`, host networking, or the Docker socket. Binaries are in `~/.local/bin`, state in `state/tailscale/` in the generic recipe below. An install that already runs a node says so in `local.md`.

## Install or update

From `https://pkgs.tailscale.com/stable/`, take the latest tarball for the architecture and its `.sha256` file (normal browser User-Agent). The checksum file is either a `sha256sum -c` line or a bare 64-char digest; handle both and compare before extracting. Copy only `tailscale` and `tailscaled` into your tools folder (for example `~/.local/bin`), then check `tailscale version`.

## Run

As a long-running background process:

```bash
S=state/tailscale; mkdir -p "$S" && chmod 700 "$S"
tailscaled --tun=userspace-networking \
  --state="$S/tailscaled.state" \
  --socket="$S/tailscaled.sock" \
  --socks5-server=127.0.0.1:1055
```

`tailscale --socket=state/tailscale/tailscaled.sock status --json` showing `NeedsLogin` means the daemon is up but not yet on the tailnet.

## Policy first, then tagged login

Save the complete online policy declaring the tag before logging in. A repo file takes effect only if a sync job exists, so hand the tailnet admin the full file; a fragment pasted into the console could replace other rules. Minimal policy for SSH to members' own devices:

```hujson
"tagOwners": { "tag:agent": ["autogroup:admin"] },
"grants": [ { "src": ["tag:agent"], "dst": ["autogroup:member"], "ip": ["tcp:22"] } ],
```

`autogroup:member` leaves out tagged devices and devices shared in from other tailnets; add those explicitly if needed. Then:

```bash
tailscale --socket=state/tailscale/tailscaled.sock up --hostname=<agent-hostname> --advertise-tags=tag:agent --accept-dns=false
```

Open the login URL it prints. If the tag is rejected, check the live `tagOwners` before changing anything else.

## Check

`status --json` shows `BackendState: Running`, the hostname, tag, and a Tailscale IP. Test with `tailscale ping`. Userspace mode has no `tailscale0` interface, so normal programs can't route through it: use `tailscale ssh` or the SOCKS5 proxy on 127.0.0.1:1055.

## Someone else's tailnet

The details of a particular tailnet (access model, API credential, ACL as code, how SSH reaches servers, devices that are offline on purpose) belong in `local.md`. What holds anywhere: on the free plan the roles are only Owner, Admin and Member, so an agent that should read by default gets an OAuth trust credential with the narrowest scope (it takes no seat); keep the ACL as code with a review before it applies, and diff the live policy against the repo copy before the first sync so a stale repo doesn't overwrite console edits; use plain OpenSSH over the tailnet when servers run tailscaled in a container (Tailscale SSH would land inside the container); identify a device by OS, client version, last seen and key expiry, since a hostname can be a placeholder.
