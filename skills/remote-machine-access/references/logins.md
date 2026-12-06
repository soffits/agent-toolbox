# Logging in on the target and credentials

## Logging in on the target

- Put everything the agent leaves on the user's machines (public keys, helper scripts, notes) in one dedicated folder, `~/.config/<agent name>/` on Linux and macOS and `%USERPROFILE%\.config\<agent name>\` on Windows, never loose in their home folder.
- Shell over SSH is enough to set up a machine. When the user offers to install an "agent control driver", explain that the real blocker is sudo's password: typed through chat it would sit in the session history for good. Give them a short reviewed script that adds a temporary NOPASSWD file in `/etc/sudoers.d/`, validated with `visudo -cf` before moving it into place. They run it once, and the agent removes the file when setup is done. GUI drivers are only worth it for genuinely GUI-only tasks.
- Run a read-only probe first (hostname, user, OS, shell, `nvidia-smi`, memory, disk, `sudo -n true`) and write the facts to the machine's note before changing anything. Check the login shell: anything beyond a plain word list goes in a script sent with `tether run` (a fish login shell re-parses inline quotes and pipes).
- Use a dedicated non-root account or key, and compare the host fingerprint on first connect against one from a trusted channel (a wrong one means the login is going somewhere else). Tailscale SSH is a separate feature with its own `ssh` policy section; a `grants` entry for `tcp:22` leaves it off.

## Credentials for the user's servers

An agent is sometimes run by weaker models, so the protection that counts is what a credential can actually do; a written rule ("read only unless asked") stops nothing. When the user offers new access:

1. Compare it with what existing access already grants. A container-manager admin can deploy a privileged container on any managed server, which is root there, so an SSH key to those same servers adds little; say so plainly.
2. Point out what is genuinely new: personal keys reused elsewhere (GitHub, unmanaged machines), network gear, stored passwords and API keys, and plaintext that can leak into logs or the model provider.
3. Recommend the smallest revocable credential: a dedicated key in the agent's secrets folder, a dedicated account for the agent per server, a sudoers allowlist for specific commands (the `docker` group is root-equivalent). If the worry is a model acting wrongly, the matching fix is lower rights in the container manager: the agent's own non-admin user with a read-only role, with an operator role added only for a task.
4. When asked for names for groups, roles, or accounts, use short general role words others could reuse (`observer`, `operator`).
5. If a master password is truly needed, the user writes it to a mode-600 file in the agent's secrets folder themselves; it never goes through chat.
6. Take a dedicated key over importing a whole password-manager or SSH-client vault: a vault is all-or-nothing and puts every personal key within reach of any model.
7. Home network gear (an OpenWrt router): a bad change cuts the agent off with no way back, so the safety net lives on the router itself: a rescue plan, and for firmware upgrades an owut pre-flight, a backup and recovery images, kept in the install's notes. An IoT device that won't answer across network segments: `references/device-network-diagnosis.md`.
