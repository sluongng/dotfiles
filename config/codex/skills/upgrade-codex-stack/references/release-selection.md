# Establish the Baseline and Target Releases

Record the current state before changing anything:

- installed and packaged Codex CLI versions;
- running CLI, app-server daemon, and service versions;
- current package source URLs and checksums;
- current desktop app version, installation path, distribution channel
  (first-party Linux or legacy macOS-derived), and packaged output;
- the binary and version serving each path: the interactive system CLI, shared
  app-server, desktop App Local host, SSH proxy backend, code-mode host, and
  Browser/JavaScript MCP runtime;
- shared app-server socket ownership, systemd service state, OpenAI Relay state,
  saved App SSH connections, and any active or idle loaded remote tasks;
- relevant repository commits, branches, dirty files, and upstream remotes;
- enabled/default feature flags and plugin state.

For a release-freshness audit, inspect any configured updater timer/service and
its latest terminal result, receipt, and relevant failure logs before explaining
why installed versions lag. Separate the observed scheduled-run failure from
other defects found during the audit. An enabled timer does not prove a
successful build, installation, or runtime activation. This inspection is
read-only; it does not authorize triggering or changing the scheduler.

Check both the top-level npm `alpha` dist-tag for `@openai/codex` and the
platform-specific Linux dist-tag, then verify the matching official GitHub
release includes the Linux musl package and responses API proxy. A platform
build can publish before the top-level tag moves. Validate that newer build in
isolation if its assets are complete, but record it separately from the release
eligible for the fixed installer. Do not replace the installer's ready pointer
with a candidate it would reject.

Determine the desktop app target from current official Linux release metadata and
artifacts. Use the official product/download page and signed APT or RPM repository
metadata as primary evidence. Record the release date, package version,
architecture, artifact URL, size, checksum, signing identity, supported distro
matrix, and the version of the embedded Codex CLI. Do not infer freshness from a
redirect filename or compare desktop and CLI versions as if they shared a release
line.

Prefer the newest verifiable first-party Linux package. Use the macOS appcast via
the repository's `release-info` command only when auditing the legacy fallback or
when the first-party package is missing, unverifiable, or unusable. If falling
back, state the exact reason and compare both channels' versions and release
dates.
