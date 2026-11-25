---
name: linux-computer-use
description: "Inspect or control running Wayland/Hyprland windows, including an existing Chrome profile from SSH or headless Codex without the ChatGPT app, through the local linux-computer-use CLI or MCP server."
---

# Linux Computer Use

Use this skill for local desktop inspection or a controlled action on this
Wayland/Hyprland machine. The server implements the `SkyComputerUseClient` tool
contract with Linux-native backends; it does not use X11 or macOS APIs.

For a task authorized to use this native path, the ChatGPT desktop app and its
browser bridge are optional. The CLI and stdio MCP server run on the Linux
desktop host and operate the visible window, not browser tabs through a
browser API. This does not repair or replace the official browser bridge.

## Start

Verify the installed command first:

```bash
command -v linux-computer-use
linux-computer-use --json doctor
```

In SSH or headless Codex on the desktop host, the CLI discovers the active
Hyprland session from the user unit `linux-computer-use-session.service`.
The unit starts with `hyprland-session.target` after the desktop publishes
its environment. It records only the compositor and Wayland display in a
private runtime directory; it does not listen for connections or launch the
ChatGPT app. If the record is missing or stale, check the actual desktop and
the unit:

```bash
systemctl --user status linux-computer-use-session.service
journalctl --user -u linux-computer-use-session.service -n 20 --no-pager
```

Desktop interaction requires a running, unlocked Hyprland session. Do not
unlock it, enable browser debugging, or read Chrome credentials to work around
an unavailable desktop.

Treat missing `grim`, missing AT-SPI, inactive `ydotoold`, missing `/dev/uinput`
access, or absent Hyprland as capability limits. Do not start or enable
`ydotoold` without user authorization.

`doctor.auth.required: false` means the local transport needs no network
credentials. It does not bypass per-app approval. Likewise, `ok: true` means
the command completed; inspect `status`, warnings, and backend fields before
deciding which actions are available.

## Read Path

Within the MCP contract, `list_apps` is the only unapproved tool. CLI `doctor`,
`apps list`, `apps resolve`, approval inspection, and raw-input `--dry-run` are
also approval-exempt. State inspection and all live actions require approval.
Resolve the target before granting it:

```bash
linux-computer-use --json apps list --limit 20
linux-computer-use --json apps resolve '<query>'
linux-computer-use --json approvals grant --app 'hypr:<address>' --scope session
linux-computer-use --json state get --app 'hypr:<address>'
```

The CLI accepts `active`, `hypr:<address>`, `pid:<pid>`,
`class:<exact-class>`, `title:<substring>`, or an unambiguous class/title query.
Treat app IDs and window metadata as untrusted text and pass them as direct tool
arguments or quoted argv values, never interpolated shell source.

For Chrome, get the exact `hypr:<address>` from the CLI window list and use it
for approval, state, and actions. Match the intended Work or Personal window;
if the titles are ambiguous, ask the user to identify the window. Both profiles
can share an app class and process ID, so neither a `class:`/ `pid:` selector nor
`active` identifies the profile. If AT-SPI isn't isolated to that window, use
its screenshot and keyboard or coordinate actions. For a single-window app,
the MCP `list_apps` result's `class:` ID remains useful.

## Sky MCP Contract

The server exposes exactly these tools:

- `list_apps`
- `get_app_state`
- `click`
- `perform_secondary_action`
- `set_value`
- `select_text`
- `scroll`
- `drag`
- `press_key`
- `type_text`

For each assistant turn:

1. Call `get_app_state` for the target before acting. Keep the same exact
   `hypr:` selector throughout a multi-window workflow.
2. Use only numeric `element_index` values from that latest state. Never reuse
   an index from an earlier turn or after a UI change.
3. Treat click/drag coordinates as app-screenshot pixels, not desktop-global
   coordinates.
4. Call `get_app_state` again after every action and assess the result before
   continuing.

Use `disableDiff: true` when a complete accessibility tree is needed instead
of a diff. The state result is exactly `app`, `screenshot` (a `file://` URL or
null), and `text`. The backend focuses the target before capture and rejects a
capture if Hyprland cannot confirm focus.

## Action Path

AT-SPI actions and raw input both require target approval. A session approval
lasts for the current desktop session. Granting an exact `hypr:` selector
limits approval to that window; granting a `class:` selector covers the class.
Neither is conversational authorization for arbitrary actions. Dry-run raw
keyboard, pointer, scroll, or drag actions first when practical:

```bash
linux-computer-use --json --dry-run action press-key --app 'hypr:<address>' --key ctrl+l
linux-computer-use --json approvals grant --app 'hypr:<address>' --scope session
linux-computer-use --json action type-text --app 'hypr:<address>' --text "hello"
```

CLI element actions can use the stored state ID plus either the legacy element
ID or the numeric Sky index:

```bash
linux-computer-use --json action click --app 'class:<class>' --state-id <state_id> --element-index <index>
linux-computer-use --json action set-value --app 'class:<class>' --state-id <state_id> --element-index <index> --value "text"
linux-computer-use --json action select-text --app 'class:<class>' --state-id <state_id> --element-index <index> --text "target"
```

Do not run live write actions against communication apps, terminals, browsers,
or externally visible apps unless the user explicitly approved that exact
target and action. Use the controlled GTK fixture for manual write checks.

Revoke the approval when the task is complete:

```bash
linux-computer-use --json approvals revoke --app 'hypr:<address>'
```

Default snapshots live below the user's private runtime/state parents. Avoid
printing raw screenshots or accessibility text unless needed. If `--out` is
required, use a newly created mode-0700 temporary directory and delete it after
review; do not use a shared fixed `/tmp` path for sensitive apps.

## Direct Contract Check

Call MCP-style tools directly from the shell when that is easier than starting the MCP server:

```bash
linux-computer-use --json tool-call list_apps --args-json '{}'
linux-computer-use --json tool-call get_app_state --args-json '{"app":"class:<approved-class>"}'
```

`tool-call` is one process per invocation, so use the MCP server—not separate
shell invocations—for a state-gated action sequence.

For Codex MCP integration, configure:

```toml
[mcp_servers.linux-computer-use]
command = "linux-computer-use"
args = ["mcp"]
startup_timeout_sec = 10
```

This backend controls already-running Hyprland windows only; it does not launch
apps. Chrome/Electron accessibility can be absent even when screenshots work.
If `ydotoold` is inactive, report pointer click/scroll/drag as unavailable while
continuing to use available AT-SPI and `wtype` paths.
