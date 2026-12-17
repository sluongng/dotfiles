---
name: ask-bazel
description: "Answer Bazel behavior, history, and version-specific questions from bazelbuild/bazel source, commits, and linked GitHub discussions."
---

# Ask Bazel

## Goal

Answer Bazel questions using evidence from code, history, and community context.

## Workspace Selection

Use `${BAZEL_REPO:-$HOME/work/bazelbuild/bazel}` as the primary repository.

Set `repo="${BAZEL_REPO:-$HOME/work/bazelbuild/bazel}"` before running git
commands below.

Detect whether the user gave a Bazel version/ref (tag, branch, commit SHA, release name).

When no version/ref is provided, stay on the current checkout and research directly.

When a version/ref is provided, resolve it without switching the user's
checkout:

```bash
git -C "$repo" rev-parse --verify "${ref}^{commit}"
```

If not found, fetch the needed upstream ref from GitHub and re-check. Report an
unresolved ref rather than researching a different version silently.

```bash
git -C "$repo" fetch https://github.com/bazelbuild/bazel.git "$ref"
git -C "$repo" rev-parse --verify "${ref}^{commit}"
```

For an explicitly fetched ref that has no local name, resolve `FETCH_HEAD`
immediately after the successful fetch. Use `git show <commit>:<path>`,
`git grep <pattern> <commit>`, and `git log <commit>` for read-only research.
If a checked-out tree is needed, create an isolated detached worktree or local
clone at that commit. Preserve the existing checkout and unrelated dirty work.

Always report the exact commit hash and repo path used for research.

## Research Workflow

1. Read relevant source, tests, and docs in the selected repo.
2. Use fast code search first (`rg`, `git grep`) to find symbols, flags, errors, or behavior.
   Before opening a file with `sed` or narrowing history to a path, confirm the
   path in the checked-out ref with `rg --files`, `git grep -l`, or similar when
   the exact location is not already known. Bazel moves files across packages
   often enough that guessed paths are a common source of wasted turns.
3. Investigate history with pickaxe and regex diffs:

```bash
git -C "$repo" log -p -S'needle' -- path/to/area
git -C "$repo" log -p -G'regex' -- path/to/area
```

4. Review commit messages for rationale and links to issues/PRs.
5. Use `gh` to gather community and maintainer context:

```bash
gh issue list --repo bazelbuild/bazel --search "terms" --limit 20
gh issue view <number> --repo bazelbuild/bazel --comments
gh pr list --repo bazelbuild/bazel --search "terms" --limit 20
gh pr view <number> --repo bazelbuild/bazel --comments
```

For Discussions, query GraphQL via `gh api graphql` against `bazelbuild/bazel` and search titles/bodies for the topic.

### Landing and release status

For “did it land?” or “which release contains the fix?”, do not use GitHub's
PR state as the verdict. Bazel may import a patch through Copybara and close
its PR without marking it merged. Link the upstream commit and verify the
behavior or patch on the exact ref in question; check related fixes and
backports separately. Report default-branch landing, release-branch inclusion,
and a published tag or downloadable artifact as separate facts. A dated release
tracker gives a planned milestone, not evidence that an RC has shipped.

### Regression attribution

When asked what recently broke a workflow, distinguish the introduction of an
assertion or requirement from the first failing execution and from a change in
test selection. A source pickaxe or source-level bisect establishes source
history, not a runtime regression boundary.

Recover the actual last-tested tree and receipts before choosing bisect
endpoints. For a rebased fork, that may be a historical combined fork tree,
not an upstream anchor with today's local patches replayed. Check whether the
specific target and case actually ran: `manual` tags, wildcard expansion,
workflow exclusions, and filters can make a green run omit the failing case.
Verify focused filters select the intended case rather than zero tests.

Compare baseline and candidate under matched execution conditions. An old
revision failing on today's workers establishes reproducibility there, not
historical worker behavior. If no known-good runtime endpoint exists, report
that limit; do not label the assertion's origin or a platform configuration
commit as the regression-causing change without evidence of the transition.

### Strict repository environment and Gazelle caches

For a repository-fetch failure after enabling strict repo env, check the
effective rc flags and the environment exported by the process that launches
Bazel. `--repo_env=NAME` forwards an exported value without hardcoding it;
a value printed by `go env NAME` is not necessarily exported. After editing
shell startup, verify from a fresh shell without ad hoc command-line values
and tell the user to reload or replace the shell that actually launches Bazel.

Check the pinned Gazelle version. In Gazelle 0.53.0, full host-cache mode
(`GO_REPOSITORY_USE_HOST_CACHE=1`) needs `GOPATH` or `GOMODCACHE`, plus
`GOCACHE`; module-only mode (`GO_REPOSITORY_USE_HOST_MODCACHE=1`) needs only
`GOMODCACHE`. For a personal opt-in, prefer forwarding the needed variables
by name in the home rc over weakening strict mode or changing team defaults.
Distinguish Bazel's repository contents cache (local or remote) from Go's
caches: a repository-tree hit can hide a fetch-time problem. Exercise a
repository-cache miss when testing what Gazelle needs to fetch.

## Parallelization

Spawn subagents when useful:

1. One agent for local code understanding.
2. One agent for commit-history and pickaxe analysis.
3. One agent for GitHub Issues/PRs/Discussions.

Merge findings only after verifying they agree on key facts (version, behavior, timeline).

## Response Requirements

Return concise, evidence-backed answers.

In Bazel-facing prose about generic remote-execution roles, use "RBE server"
and "worker". Preserve actual API, type, flag, and component names; "executor"
remains appropriate for a concrete component with that name.

Include:

1. Exact repo path and commit hash researched.
2. Key code references (file paths and symbols).
3. Relevant commits with short rationale from messages/diffs.
4. Relevant Issue/PR/Discussion links and what they add.
5. Explicit uncertainty when evidence is incomplete or conflicting.
