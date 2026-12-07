---
name: desktop-incident-triage
description: "Diagnose Framework Desktop incidents involving CachyOS packages, Hyprland, login, window focus, Bluetooth audio, or local services from live state, and prepare hardware-support logs."
---

# Desktop Incident Triage

Use this for local desktop incidents on the Framework Desktop. Work from live
state first, then make the smallest config or service change that matches the
evidence.

## Start With Live State

Start from the user's visible symptom, then select the read-only check that
separates the most likely states. Say what result would change the next action;
do not turn the checks below into a mandatory sweep. For example, if AirPods
show as connected but cannot be selected for output, check `wpctl status`.
No matching sink points toward audio-device registration; a present sink that
isn't the default points toward output selection. Neither observation alone
proves that audio plays.

- For Hyprland: inspect `hyprctl configerrors`, `hyprctl binds`, `hyprctl clients
  -j`, active workspace, and the effective config files.
- For services: inspect `systemctl --user status`, relevant `journalctl --user`
  logs, and process state before restarting anything.
- For login or tty issues: inspect `loginctl`, SDDM journal lines,
  `getty@tty1.service`, `/etc/sddm.conf`, and current VT placement.
- For Bluetooth audio: inspect `bluetoothctl`, `wpctl status`, `pactl list
  cards short`, and whether a real PipeWire `bluez_card` or sink exists.

## CachyOS Package Warnings

When paru reports “marked out of date,” the flag describes the AUR recipe,
not necessarily the installed package. Compare the installed version, the
effective package source or updater, and the current AUR and compatible
upstream versions. If a binary is involved, verify which executable runs;
a user-local copy may shadow the packaged one.

Fix the package or its update path rather than adding `NoWarn`. Use suppression
only when the user explicitly wants it; leave unrelated exceptions alone.
Distinguish a built and smoke-tested package from an installed, verified
upgrade. A local upgrade can leave the AUR warning visible until the recipe is
updated or the flag is cleared.

## Local Preferences

- Preserve iPhone-first AirPods ownership. Do not make the desktop auto-own or
  auto-reconnect AirPods unless the user explicitly asks.
- BlueZ "connected" is not enough for audio; verify PipeWire card/sink state.
- Prefer narrow config or logging changes for healthy services. Avoid restarts
  unless the service is unhealthy or the user wants interruption.
- The desired desktop default is a login screen, not SDDM autologin.
- Non-interactive sudo may not be available. Do not assume passwordless sudo.

## Hyprland Paths

- Dotfile-managed Hyprland config lives under
  `${DOTFILES_DIR:-$HOME/.dotfiles}/config/hypr`.
- Hyprland's compositor entrypoint is `config/hypr/hyprland.lua`.
- Autostart belongs in `config/hypr/config/autostart.lua`.
- Window placement and focus rules belong in
  `config/hypr/config/windowrules.lua`.
- Existing durable placement preferences include Ghostty on ws1, Chrome on ws2,
  Slack on ws3, Discord on ws4, and Steam and games on ws6 unless the user
  changes them.
- For placement or focus rules, observe the real launch path and match the
  compositor's reported class or initial class as appropriate. After changing
  a rule, verify workspace, focus, and fullscreen state as applicable. Test
  manual launch separately from silent login autostart when both are affected;
  success for one does not establish the other's behavior.

## Hyprland Lua Control Plane

- This host uses Hyprland's Lua configuration and typed dispatcher API. Keep
  read-only `hyprctl` queries such as `clients -j`, `activewindow -j`,
  `configerrors`, and `binds`; express compositor mutations with Lua.
- Never use legacy dispatcher payloads such as `hyprctl dispatch workspace 1`,
  `focuswindow`, `closewindow`, `movetoworkspace`, or legacy `keyword`/`--batch`
  mutations. They are parsed as Lua on this host and fail with errors such as
  `')' expected`.
- For a durable change, edit the tracked Lua config and use `hl.dsp.*`,
  `hl.config`, `hl.monitor`, or another typed `hl.*` API directly. For a
  one-time action, use `hyprctl eval`, for example:
  `hyprctl eval 'return hl.dispatch(hl.dsp.focus({ workspace = 1 }))'` or
  `hyprctl eval 'return hl.dispatch(hl.dsp.focus({ window = "class:^(com.mitchellh.ghostty)$" }))'`.
- Resolve unfamiliar actions from the installed-version API stub at
  `/usr/share/hypr/stubs/hl.meta.lua` and the working examples under
  `/usr/share/hypr/hyprland.lua`; do not translate an old Hyprland command from
  memory. Validate persistent edits with `luac -p`, `Hyprland --verify-config`,
  and `hyprctl configerrors` before invoking the changed action.
- Before finishing Hyprland work, scan the relevant config and desktop scripts
  for `hyprctl dispatch`, `hyprctl keyword`, and `hyprctl --batch`. Treat every
  relevant hit as requiring review and convert legacy payloads to typed Lua.

## Tools

- Use `$screenshot` or `$linux-computer-use` when visual state matters.
- Use the official Chrome plugin for tab-level browser state when it is
  available. Use `$linux-computer-use` for Chrome window placement, focus, or
  extension-connection incidents that require desktop-level evidence.

## Support Log Privacy Review

- Preserve the original report and prepare a separate, clearly labelled filtered
  copy. Follow the user's requested section boundaries: if they want only
  `journalctl` filtered, leave the opening diagnostics and `dmesg` unchanged and
  state that their device/network identifiers remain. Do not infer that those
  sections should remain unredacted on another request.
- For storage-support journals, retain relevant kernel and SMART evidence while
  excluding unrelated application/service logs, such as Codex automation, Steam,
  and VPN services. Check retained kernel lines too: removing a Tailscale service
  section does not remove its interface names or addresses from kernel records.
- Scan the resulting copy for credentials and private identifiers/context within
  the agreed scope; do not print sensitive matches. Verify untouched sections
  against the original and report filtering limits, not a guarantee of no secrets.
  Preparing a support attachment does not authorize sending or uploading it.

## Output

Explain what failed, the live evidence, what changed if anything, validation,
and any follow-up that should become a durable desktop-health note.

If a physical input check remains, distinguish software readback from verified
hardware behavior. Give the user the device, a specific safe key or button
(label and location on the current layout, when available), and exactly what
should happen. For a remappable shortcut, check the active keymap and layer
before naming the sequence; a vendor default does not verify the binding.
For a Stream Deck task key, use the live mapping to name the expected tmux
destination if you can verify it. If the mapping is unknown, say so instead of
guessing which key to test or treating a failed guess as a hardware symptom.
