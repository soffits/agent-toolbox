# Input methods (fcitx5) on Plasma Wayland

The steps are the same for every fcitx5 engine (for example Rime, Mozc, Hangul).

- Read ArchWiki "Fcitx5", fcitx-im.org "Using Fcitx 5 on Wayland" and the engine's own install doc before installing.
- Have KWin start fcitx5: Settings > Keyboard > Virtual Keyboard, or from a shell `kwriteconfig6 --file kwinrc --group Wayland --key InputMethod /usr/share/applications/org.fcitx.Fcitx5.desktop`.
- Then hide the XDG autostart copy per user, so fcitx5 doesn't start twice: `~/.config/autostart/org.fcitx.Fcitx5.desktop` containing `Hidden=true`.
