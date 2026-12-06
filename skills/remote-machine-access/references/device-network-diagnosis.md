# Diagnosing across device network segments

Use this before treating an unreachable IoT endpoint as a device defect. Start from the identified device; a low-rate discovery scan of the user's own segment is fine when its address is unknown.

1. Resolve the supplied hostname (`getent ahostsv4 HOST`) and compare known network interfaces and routes. Multiple addresses may be router interfaces on different segments.
2. Separate SSH server identity from client key auth. An unknown host key fails before the server checks the user's authorized key, and a LuCI SSH-Keys screenshot shows client keys, not the router host fingerprint. Save the router's host key in a dedicated `known_hosts` file and keep `StrictHostKeyChecking=yes`.
3. Read target identity from DHCP leases and neighbor tables. On OpenWrt, inspect `ip -4 route`, `ip neigh show DEVICE_IP`, `uci show firewall` and `nft list chain inet fw4 forward` plus source-zone chains. Config and live rules can differ; trace the actual source and destination zones before blaming a firewall rule.
4. Compare a small probe from the original client with one from the router's device-facing interface (a couple of pings and the relevant TCP ports). Router-originated traffic and forwarded client traffic take different firewall paths.
5. Use `ssh -W DEVICE_IP:PORT USER@ROUTER` to reach the device through an existing SSH connection without editing routing/firewall rules or opening a listening port. Close it when done.
6. Check device entries in `/proc/net/nf_conntrack` when available. An empty snapshot doesn't prove no traffic, and a port number alone doesn't prove the application protocol.
7. Check the application layer with the client library's codec. Check diagnostics, logs or connections to see whether an integration is using local transport or falling back to cloud.
8. Close temporary processes and confirm they are gone.
