# Claude Code config

This directory tracks non-sensitive Claude Code configuration shared via
dotfiles. `config/codex` is the source of truth for skills and plugins; this
directory holds only Claude-specific settings, forks, and wrappers.

Deploy it with:

```sh
./automation/claude/install-claude.sh
```

The deploy script manages these paths under `~/.claude` (or `$CLAUDE_CONFIG_DIR`):

- merges the tracked `settings.json` baseline into `~/.claude/settings.json`,
  preserving keys written at runtime such as hooks and theme
- symlinks the tracked global `CLAUDE.md`, and `AGENTS.md` from `config/codex`
- symlinks skills into `skills/` (see below)
- symlinks `bin/claude-{personal,work,mixed}` into `~/.local/bin`
- registers the `sluongng-dotfiles` marketplace from `config/codex` and
  installs every plugin the baseline enables

## Instructions

Claude Code reads a project's `AGENTS.md` natively but ignores
`~/.claude/AGENTS.md`. The global `CLAUDE.md` therefore imports it with
`@AGENTS.md`, then lists the few rules that differ for Claude Code. Edit shared
guidance in `config/codex/AGENTS.md`.

## Mode

The baseline matches the Codex `approval_policy = "never"` and
`sandbox_mode = "danger-full-access"` setup: `bypassPermissions` by default, no
bypass warning, sandbox off, high effort, and telemetry off.

The empty `attribution` strings stop Claude Code from adding its
`Co-Authored-By` trailer to commits and its generated-with line to PR
descriptions.

## Skills

Every skill under `config/codex/skills` is linked into `~/.claude/skills`
except those listed in `codex-only-skills.txt`, which drive Codex-only runtime
surfaces. A directory under `skills/` here is a Claude fork. It replaces the
same-named Codex skill, or adds a Claude-only skill such as `chrome-devtools`
or `playwright`.

Edit shared skills in `config/codex/skills`; both tools pick up the change.

## Plugins

`config/codex/.claude-plugin/marketplace.json` exposes the Codex plugin
directories to Claude Code as `strict: false` plugins, so Claude reads the same
`skills/` trees without a second manifest. Desired enabled state lives in
`enabledPlugins` in `settings.json`, mirroring `[plugins.*]` in the Codex
config. When the Claude CLI is available, the installer also runs
`~/.dotfiles-private/install-claude.sh` if executable. Keep private marketplace
registration and plugin selection there, outside this checkout.

Validate after editing:

```sh
claude plugin validate config/codex
```

## MCP servers

`mcp/` holds the Google Workspace and Chrome DevTools server definitions. As in
Codex, none of them start by default. Start an account-scoped session with:

```sh
claude-personal   # gmail/calendar/drive-personal
claude-work       # gmail/calendar/drive-work
claude-mixed      # both
```

These wrappers run in `acceptEdits` mode instead of bypass mode. Read-only
Workspace tools are allowed, and every other Workspace tool (for example
`create_draft`) prompts, matching the Codex `approval_mode` settings. Claude
stores the Workspace OAuth tokens, not this directory.

For a deliberate Chrome DevTools session, run
`claude --mcp-config ~/.dotfiles/config/claude/mcp/chrome-devtools.json`.

## Machine-local state

The script leaves `~/.claude/.credentials.json`, histories, sessions,
projects/memory, and other Claude-managed runtime state as local machine state.
Machine-specific permissions belong in `~/.claude/settings.local.json`, which is
not tracked. The `local-gerrit` skill is linked from its local checkout and
stays machine-local.

Do not commit secrets or API keys.
