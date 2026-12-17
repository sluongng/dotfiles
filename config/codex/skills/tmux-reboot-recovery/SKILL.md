---
name: tmux-reboot-recovery
description: Save the current tmux layout, exact Codex conversations, and Neovim edits before reboot; restore missing sessions after reboot without replaying work. Not for rebooting the machine or diagnosing post-boot services.
---

# Tmux reboot recovery

Use this for “save my sessions before reboot” and “reboot is done, resume
them.” A save request does not authorize rebooting. Restore only on request;
do not install startup hooks, start a new terminal GUI, or restart the app
server. A snapshot restores layout and durable state, not process memory,
running jobs, or unsent terminal/Codex input.

Call the helper as `python3 ~/.codex/skills/tmux-reboot-recovery/scripts/reboot_sessions.py <action>`.

## Save

Run [the helper](scripts/reboot_sessions.py) with **save**. It records the live
server's windows, pane layouts, directories, selected pane and exact Codex
UUIDs. It asks Neovim sockets owned by live tmux panes for their session and
unsaved buffers, without writing the original files. Standalone editors are
not tmux panes. Local Codex history remains authoritative; the snapshot
does not export raw conversations or copy scrollback. The private default
location is **~/.local/state/tmux-reboot/**.

When asked to keep only the latest run of a recurring automation or agenda,
identify each series by its stable task or automation identity and confirmed
run timestamp, not just its window title. Keep distinct work and mixed windows.
Pass each verified older single-Codex-pane window's exact ID to **save**, for
example `save --exclude-window '$12' --exclude-window '$19'`. Exclusions leave
live windows, focus, and conversation history untouched. An excluded active
window cannot be reselected on restore. Verify the omitted window IDs, saved
counts, and retained exact thread UUIDs in the snapshot before using it for
recovery. Without exclusions, save all windows.

Inspect the resulting counts, editor captures and any gaps. Use **plan** to
check the saved metadata against the live server; an isolated **--layout-only**
restore on a new socket can check that the saved layouts recreate without
starting Codex writers. Report a gap for an unresolved thread ID or editor,
not a successful capture. Leave all live panes and focus alone.

## Restore

1. Run **plan** after the user confirms reboot. Resolve the intended snapshot
   (default: the private **latest** pointer), verify the boot changed, and
   examine already-live routes by exact Codex identity. On this host use
   the shared **unix://** app server. Get live thread status for each missing
   UUID, including threads with no tmux pane; a saved UUID or title alone
   doesn't show that it is idle. Do not attach a second writer or replay a
   prompt. Preserve unrelated panes and current focus.
2. Run **restore**, passing **--idle UUID** for each missing thread verified
   idle or not loaded. A window with an unverified missing thread is skipped;
   other windows may be restored. The helper refuses to alter a mixed
   live/saved window it cannot reconcile. If a dated snapshot predates this
   skill, use the current helper rather than its older launcher. For an
   existing editor from a legacy snapshot, verify that the live buffer state
   matches before calling it restored.
3. Verify the expected titles resolve to the exact UUIDs, working directories,
   pane layouts and focus. Check restored Neovim text and modified flags via
   the pane's RPC socket; the helper starts it without swap so a stale swap
   prompt cannot hold up recovery. Do not delete the old swap or overwrite
   a file changed after capture; recovered conflicting text stays in a
   separate modified buffer. Report restored, reused and blocked distinctly.
   Do not reopen a task that exits after a successful resume without a
   reason to believe it still belongs in the intended session.

For new tasks requested alongside a recovery, use the separate
**tmux-task-windows** workflow after reconciling existing panes. Do not
make the new task's diagnosis part of reboot recovery.
