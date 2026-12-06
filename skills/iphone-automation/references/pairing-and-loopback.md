# Pairing, transport, the DDI and the loopback

The iOS-version facts below (iOS 27 pairing, the 26.4 Cryptex1 change) come from Poki's notes read 2026-11-25 and were not run by us; recheck on a new iOS release.

## Trust

A pairing record proves a host is trusted. Two kinds: a lockdown pairing plist, made by "Trust This Computer" over USB, and a RemotePairing (RPPairing) record (iOS 17+). On iOS 27 a phone can also pair with an app on itself: the app advertises `_remotepairing-pairable-host._tcp` over Bonjour and the person types the PIN it shows (StikPair and Poki do it this way). A pairing file gives the same access as a trusted USB cable, so keep it as a secret.

## Transport

USB (usbmux); RemotePairing over Wi-Fi or Tailscale (a userspace CDTunnel, then RSD service discovery); or the phone reaching its own services through the loopback below. After a restart iOS can move RemotePairing off port 49152, and the new port is then named only in the Bonjour record `_remotepairing._tcp`.

## Developer Mode and the DDI

The DDI puts `/System/Developer` on the phone: the XCTest frameworks, testmanagerd, dtservicehub and the CoreDevice display and accessibility services. Apple's signing server personalises it per device, and it is gone after a reboot.

- iOS 17.4 to 26.3 mount it through the image mounter (pymobiledevice3, StikDebug). iOS 26.4 and later install it as a Cryptex1 through cryptexd (per Poki's notes).
- An image older than the iOS build is refused (`STATUS=94`). "File exists" means another image is already mounted: restart the phone with Xcode closed.

## The 10.7.0.1 loopback

How an app on the phone reaches the phone's own lockdownd (62078) and RemotePairing (49152). A packet tunnel claims one address, `10.7.0.1/32`, from interface `10.7.0.2`. It swaps the source and destination IPv4 addresses of every TCP packet and writes the packet back; swapping both leaves the checksums valid. The app then talks to its own developer services with a pairing file, as a trusted computer would. SideStore, StikDebug and Poki use it.

- The tunnel needs the `packet-tunnel-provider` Network Extension entitlement, which a free Apple account can't sign. People on free accounts use a VPN app that already does it: LocalDevVPN, Shadowrocket's Settings › Other › "Include Route 10.7.0.1/32", or Karing's `loopback_address`. Only one packet tunnel can run at a time.
- On cellular iOS often refuses the loopback, so mounting the DDI and re-signing need Wi-Fi.
- Tools that re-sign themselves before a free account's 7 days run out (SideStore, Poki) need the loopback for it.
