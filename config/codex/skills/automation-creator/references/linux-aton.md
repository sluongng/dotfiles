# Linux Aton Backend

Use the installed `codex-automaton` CLI (`aton` is its primary binary name).
Check `--help` when a requested operation differs from these examples; there is
no `automation create` subcommand. Create a TOML definition and install it.

## Resolve current paths and identity

```bash
codex-automaton --json doctor
codex-automaton --json automation list
codex-automaton --json automation get <id>
systemctl --user list-timers 'codex-automaton@*.timer' --all --no-pager
```

`doctor` reports the effective paths. CLI `--config-home`, `--state-home`, and
`--systemd-user-dir` override environment/default roots; keep the same roots
for inspection, preview, and mutation. Defaults are:

- Definitions: `${CODEX_AUTOMATON_CONFIG_HOME:-${XDG_CONFIG_HOME:-$HOME/.config}/codex-automaton}/automations/<id>.toml`
- State: `${CODEX_AUTOMATON_STATE_HOME:-${XDG_STATE_HOME:-$HOME/.local/state}/codex-automaton}/<id>/`
- Units: `${CODEX_AUTOMATON_SYSTEMD_USER_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user}/`

Use `<state>/<id>/memory.md` for concise run memory. Aton writes `last-message.md`
when `output.last_message=true`; `last-run.json` and `attempts.jsonl` are runtime
records. Inspect their timestamps and outcomes when diagnosing run health.
Do not infer workload success from `doctor.ok`, a running daemon, or an old final
message. Do not edit Aton's lifecycle records to bypass a blocked run.

## Interactive tmux run views

Aton owns execution and scheduling; tmux only presents the run. When the user
wants to follow up interactively, reopen the exact completed run's Codex thread
instead of ending in a pager or starting a new turn. On this workstation, check
the installed `codex-automaton@.service.d/90-tmux-run-view.conf` drop-in and its
`tmux-run-view.py` helper before changing presentation.

Match the terminal event in `attempts.jsonl` by job and systemd invocation ID.
Verify the saved thread ID and working directory against the rollout metadata;
do not use a title or the job's latest thread as a substitute. Reuse an
already-open pane or resume the verified thread interactively with
`codex resume --remote unix:// --cd '<original-cwd>' --include-non-interactive '<thread-id>'`
using the shared app-server, as in the [tmux task windows skill](../../tmux-task-windows/SKILL.md).
Do not replay the job prompt, interrupt an active writer, or steal focus. If
the thread or its availability cannot be verified, keep the invocation's saved
report available for manual reading. Use a pager only when a read-only fallback
is acceptable; it does not satisfy a request for interactive follow-up.
Verify the handoff without firing the timer or changing its schedule.

For a job explicitly configured to surface only actionable results, skip the
startup window. At completion, open a window only when that invocation's fresh
final reply identifies a concrete decision, action, or review for the user and
its exact thread can be resumed. If the route is unavailable, keep the report
but do not open a pager or placeholder. On this workstation the installed
helper checks for `**Your action:** <request>` or `**Your review:** <request>`
on the final nonblank line; routine reports omit that line. Check the effective
per-job policy. Verify with a routine result that opens no window and an
actionable result that can open only the original thread.

For an authorized one-job headless change, inspect the effective service with
`systemctl --user cat 'codex-automaton@<id>.service'`. If tmux is attached by
the shared drop-in, use an instance-specific drop-in that sorts after all
drop-ins contributing to the affected lists (for example,
`99-headless-run.conf` after `90-tmux-run-view.conf`). Reset only those hook
lists, then restore every non-presentation command in
its original order, including Aton's attempt-preparation and terminal-record
hooks. Copy their arguments from the installed unit, including its effective
roots and systemd expansions. Leave the definition, timer and shared drop-in
alone. Reload user units, then check `DropInPaths` and the affected
`ExecStartPre`/`ExecStopPost` lists with `systemctl --user show`; confirm the
effective hook lists match the originals minus the tmux commands and the next
trigger is unchanged. Do not start the service to test presentation unless
asked.

## Archive threads from a specific job

For an explicit archive request, resolve the exact job ID and any requested
run window. Enumerate that job's terminal `attempts.jsonl` records and verify
each linked Codex thread against its rollout, as above. Do not select by title,
cwd alone, or all automation-origin threads. Archive the verified completed
threads through Codex without editing Aton records or changing timers. Leave
active threads or unverified matches alone. If asked to close matching tmux
windows, close only windows verified to belong to those runs; keep mixed or
active windows and report headless runs separately. Verify the archive and
window outcomes independently.

## Definition shape

Choose the actual name, cwd, timezone, prompt, and permissions for the job. The
following is a paused example; it is not a mandate to create this workload:

```toml
version = 1
id = "daily-repo-report"
name = "Daily repository report"
cwd = "/absolute/repository/path"
on_calendar = "*-*-* 09:00:00 Europe/Amsterdam"
persistent = true
status = "PAUSED"
prompt = """
Inspect the requested repository state and report actionable changes.
This is an Aton run. Read the job's memory.md under the effective Aton state
root first; append the outcome there before returning. Return a concise report.
"""

[codex]
bin = "codex"
# Omit model/effort to inherit the shared config, or pin the user's choice.
# Choose sandbox/approval settings appropriate to this job's authorized work.

[worktree]
enabled = false

[output]
last_message = true
json = false
```

For an isolated coding job, set `[worktree].enabled=true` and explicitly set
`branch="sluongng/automation/<id>"`; Aton's built-in `aton/<id>` default does
not match the user's branch convention. Use `$prepare-worktree` for required
local context. Use the main checkout for a read-only report when appropriate.

For clock-sensitive one-shot work, use `$timed-self-wake`: absolute date/time,
`one_shot=true`, and normally `persistent=false`. For recurring work, decide
whether catch-up after sleep/offline is wanted rather than copying a default.

## Preview and apply

```bash
systemd-analyze calendar '<OnCalendar expression>'
codex-automaton --json automation render /absolute/path/job.toml
codex-automaton --json automation install /absolute/path/job.toml --dry-run
codex-automaton --json automation install /absolute/path/job.toml
```

`ACTIVE` is enabled by install; `PAUSED` and `DISABLED` remain disabled. Use
`--no-enable` only when intentionally staging installation, and verify actual
timer state separately. Keep private task definitions outside shared repos.

Update the existing job through the CLI so generation/lifecycle safeguards and
timer state remain synchronized:

```bash
codex-automaton --json automation update <id> --on-calendar '<expression>' --dry-run
codex-automaton --json automation update <id> --on-calendar '<expression>'
codex-automaton --json automation update <id> --prompt-file /absolute/path/prompt.txt
codex-automaton --json automation update <id> --status PAUSED
codex-automaton --json automation update <id> --status ACTIVE
```

After changing a schedule or status:

```bash
codex-automaton --json automation get <id>
systemctl --user status 'codex-automaton@<id>.timer' --no-pager
systemctl --user list-timers 'codex-automaton@<id>.timer' --all --no-pager
```

Inactive timer status can return nonzero for an intentionally paused job; check
its state rather than treating that as a workload failure. For an explicitly
requested immediate run, first preview `automation run --id <id> --dry-run`,
then use `automation run --id <id>` within the job's actual authorization.
Scheduling alone does not request that immediate run.

## Stopping future runs from inside the job

When a running job is authorized to stop its own future runs, stop only its
exact instance timer and verify it is inactive before returning the final
report. Do not stop the current service. The installed Aton update/install
path can quiesce that service and kill the run before its receipt is saved;
newer source with timer-only quiescing does not prove the installed binary has
that behavior. Use a verified non-terminating self-update path if available;
otherwise use the timer-only stop:

```bash
systemctl --user stop 'codex-automaton@<id>.timer'
systemctl --user show 'codex-automaton@<id>.timer' -p ActiveState -p SubState -p NextElapseUSecRealtime
```

This leaves the stored definition unchanged: an `ACTIVE` definition with an
inactive timer means future monitoring stopped, not Aton `PAUSED`. It is not
durable deletion or disablement. Leave definition reconciliation to an
authorized action outside the running service; do not hand-edit generated
units or lifecycle records. This procedure requires the job's stopping
authority and does not override a prohibition on runtime changes.

The CLI has no delete subcommand. If deletion is explicitly requested, pause
the exact job first and verify it has no active attempt. Remove only its
installed definition and instance timer, then reload user units. Preserve run
history and any linked worktree unless deletion of those is also requested;
never remove the shared `codex-automaton@.service` template for a single job.
