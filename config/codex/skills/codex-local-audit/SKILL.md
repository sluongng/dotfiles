---
name: codex-local-audit
description: "Audit local Codex thread counts, token usage, session evidence, automation recency, and live Desktop or app-server process state."
---

# Codex Local Audit

Use this skill for machine-local Codex audits where exact local state matters:
recent thread counts, token usage, session titles, automation run recency,
tool-failure evidence, or Codex process health.

## Source Priority

1. Use `~/.codex/state_5.sqlite` as the primary source for thread ids, titles,
   cwd, timestamps, and token totals.
2. Use `~/.codex/sessions/**/*.jsonl` for user prompts, assistant summaries,
   tool calls, tool failures, and current-session exclusion.
3. Resolve the automation's actual scheduler before checking definitions or
   run history. On Linux inspect Aton/systemd; inspect Codex App records as a
   separate backend when relevant. Old App records do not prove current ownership.
4. Use live process evidence when asked whether Codex Desktop, app-server,
   remote-control, or automation launchers are running.

Do not infer exact counts from session filenames alone. Report plainly when the
data set is too small to fill a requested top-N list.

## Setup

```bash
AUDIT_CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
DB="$AUDIT_CODEX_HOME/state_5.sqlite"
SESSIONS="$AUDIT_CODEX_HOME/sessions"
APP_AUTOMATIONS="$AUDIT_CODEX_HOME/automations"
```

Use the active thread ID supplied by the runtime when available. Otherwise
identify it from matching session metadata and current task evidence; the newest
filename alone does not prove which thread is active. Leave `current_id` empty
and report that exclusion is unavailable if it cannot be established reliably.

Set `current_id` to that verified ID before using the ranking example.

## Select the evidence needed

Read [references/audit-queries.md](references/audit-queries.md) for thread/token
rankings, session message or tool-failure extraction, and automation/job queries.
Run only the queries relevant to the request. Check the installed database schema
before relying on version-specific fields.

Keep audit operations read-only. Use SQLite's `-readonly` mode and scheduler
inspection commands; do not trigger runs, repair lifecycle files, or change
definitions, timers, or services merely to establish their health.

Distinguish root threads from descendants and inherited transcript context when
reporting counts or token usage. `tokens_used` can include inherited cumulative
usage; do not sum it across related threads as incremental work or billed cost.

For runtime health, inspect the relevant live process tree, user service, and
socket state. Identify Desktop, app-server, remote-control, and automation
launchers separately. A running remote-control or app-server process alone does
not prove Desktop is attached or that scheduled jobs execute successfully; pair
process evidence with recent task or job outcomes. Do not assume macOS process
names or `caffeinate` on Linux.

If a direct app-server probe does not answer, check the socket and transport
framing before treating it as a dead service. See
[Direct protocol probes](../upgrade-codex-stack/references/remote-access.md#direct-protocol-probes)
for why a JSONL probe fails against the WebSocket-based socket, including via
the SSH proxy. An audit alone does not authorize submitting a test turn.

### TUI feature availability

A true flag in `codex features list` does not prove that a UI action is
available. Identify the binary and effective settings of the TUI launch in
question, including profile, overlays, and launch options. Check the
target-version action's other prerequisites: for example, inline transcript
settings can hide the TUI workspace shortcut even when its feature flag is on.
When auditing local overrides, compare the same binary with isolated defaults
and inspect non-flag settings that affect the requested behavior.

When practical, reproduce the exact key sequence and expected outcome in a
fresh disposable pane with matching settings, not in the user's active pane.
Report separately what is default-on, what is configured, and what actually
worked. For changes, identify whether a fresh TUI, a fresh thread, or a service
reload is needed based on where the setting is read; do not infer a service
restart from a client or thread setting.

### Live voice sessions

Identify the affected thread and pane before interpreting status. Anchor a
reported voice test to when the user spoke: a muted footer seen afterward
cannot establish whether the mic was muted during the test. Separate local mic
capture (such as a moving level meter), a connected voice transport, and a
recognized speech turn with a transcript or reply. Verify each from evidence
for that test; if turn-level evidence is unavailable, report that gap rather
than blaming the mic. Diagnose without toggling the mic or restarting the
user's active session; when recovery is requested, prefer the smallest
voice-only action supported by the affected client.

### Browser access

For browser-access failures, distinguish the Chrome extension/native host,
the intended profile's bridge endpoint, and the app-provided authorization
channel for this session. A failed default or legacy endpoint, or “browser
access host is unavailable,” does not prove Chrome is closed or every profile
is disconnected. Check current supported runtime/profile discovery before
asking the user to reconnect or reinstall; keep personal and work profiles
separate. Do not expose authorization values or bypass the app's access checks.
An app or extension starting is not verified recovery: confirm access from the
affected session, or a fresh app-created session when appropriate, with a
read-only profile/tab check.

If the user wants to control an existing Chrome tab from headless Codex CLI
without the App or DevTools MCP, check the existing `codex-tab` route before
proposing another browser or automation service. Installation and a live tab
grant are separate: follow the skill for the intended profile and exact shared
tab. Do not substitute desktop input for browser-native page work unless the
user requests it; that does not preclude explicitly requested browser setup.

## Reporting

Include:

- the exact time window and data source used
- counts and recorded token metrics with their accounting limitations
- whether the active audit thread was excluded
- recent automation health signals when relevant
- any gaps, such as no recent automation-created threads or missing session
  files

Keep runtime/auth/history/log/memory/SQLite state local. Do not move it into
dotfiles or shared plugin files.
