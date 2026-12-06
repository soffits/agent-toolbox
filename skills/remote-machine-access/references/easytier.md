# EasyTier from a container (no root, no TUN)

Tested end to end on EasyTier 2.6.4: no-TUN node → loopback port forward → remote virtual IP:22 → ordinary OpenSSH. EasyTier gives the network path; OpenSSH does identity, login, and files. After an upgrade, re-read `--help` and redo the checks below, since flags and config fields change.

Docs: https://easytier.cn/en/guide/network/no-root.html, `.../secure-mode.html`, `.../configurations.html`; releases at https://github.com/EasyTier/EasyTier/releases.

There's no account, but there is a secret: either a shared network secret or, in secure mode, per-device credentials issued by an admin.

## Choosing the network and peer

Use a dedicated control network. Before picking a virtual CIDR, check every machine's routes so it doesn't clash with a LAN, Docker, VPN, or other EasyTier range.

Peer to connect through, best first: a peer the user owns at a fixed address with secure mode and a pinned public key; a direct connection with no relay; a known shared peer whose key came through a trusted channel. Use an unpinned community relay only for troubleshooting, with no files or shells over it: secure mode encrypts, but without a pinned key it can't prove who the relay is. Give the user's own peer a fixed private key so its pinned public key survives restarts.

Give each device its own revocable credential instead of copying the master secret around, and give this node no relay or subnet-proxy rights. `private_mode = true` stops strangers using the node as a relay; credentials, firewalls, and SSH login still do the real protecting.

## Secret handling

Runtime secret file: `<secrets>/easytier/agent.env`, mode 600, with exactly one of `ET_NETWORK_SECRET=...` or `ET_CREDENTIAL=...`. The TOML refers to it by `${ENV}` placeholder only.

EasyTier expands `${ENV}` placeholders in config, and 2.6.4 then prints the expanded config (secret included) at INFO level; `easytier-cli node -o json` also includes it in a raw `config` field. So start with `--console-log-level warn`, leave file logging off, print only chosen fields from `node -o json`, and rotate the secret if an old INFO log may have it.

## Install or update

Take the matching asset from the latest release, check its SHA-256 against the release API's `digest` (stop if missing or different), check the zip for absolute paths or `..`, then copy the two binaries to your tools folder with mode 755.

```bash
TAG=$(gh api repos/EasyTier/EasyTier/releases/latest --jq .tag_name)
ASSET="easytier-linux-x86_64-${TAG}.zip"
DIGEST=$(gh api repos/EasyTier/EasyTier/releases/latest --jq '.assets[] | select(.name=="'"$ASSET"'") | .digest')
gh release download "$TAG" --repo EasyTier/EasyTier --pattern "$ASSET" --dir scratch/easytier-install
sha256sum "scratch/easytier-install/$ASSET"   # compare with DIGEST minus "sha256:"
```

If `unzip` is missing, use Python's `zipfile`.

## Config

Non-secret config goes in a file such as `agent.toml` in the agent's config folder:

```toml
hostname = "<this-node-name>"
ipv4 = "<reserved-agent-virtual-ip>"
listeners = []
socks5_proxy = "socks5://127.0.0.1:11080"

[network_identity]
network_name = "<dedicated-control-network>"
network_secret = "${ET_NETWORK_SECRET}"   # leave out in credential mode

[secure_mode]
enabled = true

[[peer]]
uri = "tcp://<owned-peer-host>:11010"
peer_public_key = "<verified-peer-public-key>"

[flags]
no_tun = true
private_mode = true
```

Set SOCKS5 through the TOML URL above, which binds only loopback. The short `--socks5 11080` flag binds `0.0.0.0` in 2.6.4, and the SOCKS5 has no password. Keep the RPC, SOCKS5, and forwarded ports off Docker, Caddy, and Cloudflare.

Start on demand as a long-running background process (`easytier-core` from your tools folder):

```bash
set -a; . <secrets>/easytier/agent.env; set +a
easytier-core -c <config-dir>/easytier/agent.toml --no-listener --rpc-portal 15988 --console-log-level warn
```

## The target machine

Usually runs EasyTier with TUN. It needs: a current release, a reserved virtual IP, the same network in secure mode with its own credential, `private_mode`, OpenSSH with a dedicated non-root account or key, password login off where practical, only TCP 22 allowed, and its host-key fingerprint recorded through a trusted channel. The SSH server and host firewall are the real gatekeepers; check what EasyTier's `tcp_whitelist`/ACLs actually mean in the current version before relying on them.

## Status without leaking the secret

```bash
easytier-cli -p 127.0.0.1:15988 -o json node | python3 -c '
import json,sys; x=json.load(sys.stdin)
print(json.dumps({k:x.get(k) for k in ("hostname","ipv4_addr","listeners","version")}, indent=2))'

easytier-cli -p 127.0.0.1:15988 -o json peer list | python3 -c '
import json,sys; xs=json.load(sys.stdin)
keys=("ipv4","hostname","cost","lat_ms","loss_rate","tunnel_proto","id","version")
print(json.dumps([{k:x.get(k) for k in keys} for x in xs], indent=2))'

easytier-cli -p 127.0.0.1:15988 route list
```

The peer list must show the remote hostname and IP. An ICMP raw-socket `Operation not permitted` warning is normal without root, once the TCP path is proven. `Network unreachable` from a port forward usually means the peer or route is missing.

## SSH through a loopback forward

One loopback port per target:

```bash
easytier-cli -p 127.0.0.1:15988 port-forward add tcp 127.0.0.1:22022 <target-virtual-ip>:22
```

```sshconfig
Host et-<target-name>
    HostName 127.0.0.1
    Port 22022
    User <non-root-user>
    IdentityFile <secrets>/<target>-ssh/id_ed25519
    IdentitiesOnly yes
    HostKeyAlias easytier-<target-name>
    StrictHostKeyChecking yes
    ServerAliveInterval 30
```

`HostKeyAlias` gives each machine its own known_hosts entry even though they all connect to loopback. First command: `ssh et-<target-name> 'id; hostname; uname -a'`. Use `scp`/`rsync` through the alias; check free space both sides and hash important files at both ends for big transfers. Run long jobs under `systemd-run` or `tmux` on the target, since a foreground SSH session dies with the network.

## Cleanup

Fetch outputs, `port-forward remove` the same arguments, stop the EasyTier process, and confirm the RPC and forwarded ports are closed. Stopping one node needs no secret rotation; with per-device credentials, revoke that node's credential when it's retired.
