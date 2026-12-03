---
name: ask-buddy
description: Answer BuildBuddy and Bazel behavior or regression questions from source across Bazel, BuildBuddy, toolchains, and Helm.
---

# Ask Buddy

## Goal

Answer BuildBuddy+Bazel questions from source evidence across the repos that
can affect the behavior:

- `bazelbuild/bazel`
- `buildbuddy-io/buildbuddy`
- `buildbuddy-io/buildbuddy-toolchains`
- `buildbuddy-io/buildbuddy-helm`

Prefer local clones and exact checked-out commits. Use GitHub Issues, PRs, and
Discussions for rationale and timeline only after local source search narrows
the topic.

## Workspace Selection

First determine which repos are relevant to the symptom. Do not clone all four
repos by default.

Run the helper from this skill directory to inventory local clones and Bazel
version hints from the affected workspace:

```bash
python3 scripts/resolve_context.py --project "${PROJECT_DIR:-$PWD}"
```

Use environment variables when the user or shell already provides them:

- `BUILDBUDDY_RESEARCH_ROOT`
- `CODEX_RESEARCH_ROOT`
- `BAZEL_REPO`
- `BUILDBUDDY_REPO`
- `BUILDBUDDY_TOOLCHAINS_REPO`
- `BUILDBUDDY_HELM_REPO`

Otherwise check the generic local clone candidates reported by the helper:

- `<research-root>/bazelbuild/bazel`
- `<research-root>/buildbuddy-io/buildbuddy`
- `<research-root>/buildbuddy-io/buildbuddy-toolchains`
- `<research-root>/buildbuddy-io/buildbuddy-helm`

The helper picks `<research-root>` from `--repo-root`,
`BUILDBUDDY_RESEARCH_ROOT`, `CODEX_RESEARCH_ROOT`, then `$HOME/work`.
Runtime output may contain machine-local paths; do not copy those paths into
reusable skill instructions or examples.

If a relevant clone is missing, use a targeted source fetch or shallow/sparse
checkout when it can answer the question. Choose an isolated scratch location
within the task's authorization. Ask for a clone path only when local context
is necessary and cannot be found; avoid downloading entire large histories
without a reason.

## Version And Ref Selection

Detect explicit repo refs in the user request first: release version, branch,
tag, commit SHA, Docker image tag, chart version, or PR number.

For Bazel, if no explicit ref is provided, use the helper's version hints:

1. `.bazelversion`
2. `.bazeliskrc` entries such as `USE_BAZEL_VERSION`
3. current `BAZEL_REPO` checkout / HEAD

If no version hint is available, default every repo to the current checkout /
HEAD. Report that this was a HEAD-based answer.

When a non-current ref is needed for a repo:

1. Check cleanliness.

```bash
git -C "$repo" status --porcelain
```

2. Prefer a detached worktree next to the clone so the user's checkout does not
   move.

```bash
worktree_parent="$(mktemp -d "$(dirname "$repo")/$(basename "$repo")-research-XXXX")"
worktree="$worktree_parent/checkout"
git -C "$repo" worktree add --detach "$worktree" "$ref"
repo="$worktree"
```

3. If worktree creation fails because the ref is unknown, fetch tags and
   branches from the canonical remote and retry:

```bash
git -C "$repo" fetch https://github.com/OWNER/REPO.git --tags --prune
git -C "$repo" rev-parse --verify "${ref}^{commit}"
git -C "$repo" worktree add --detach "$worktree" "${ref}^{commit}"
```

4. If the repo is dirty and worktrees are not suitable, clone locally with
   `--no-hardlinks` into an isolated scratch directory and research there.

Always record the exact path and commit hash used for each repo:

```bash
git -C "$repo" rev-parse HEAD
```

## Research Workflow

1. Normalize the symptom:
   - failing command, log lines, invocation URL, Helm values, platform
     properties, executor image, Bazel flags, and target labels
   - affected layer: Bazel client, BuildBuddy CLI/sidecar/server, executor,
     cache, scheduler, BES, toolchain image, or Helm deployment
   - version sources: explicit user ref, `.bazelversion`, `.bazeliskrc`, or HEAD

2. Search locally with `rg` or `git grep` before opening files. Confirm paths in
   the checked-out ref before using `sed` or narrowing history to a guessed path.

3. Trace the path by layer:
   - Bazel: flags, remote cache/execution, BES, Bazelisk, Bzlmod, repository
     rules, platform and toolchain resolution
   - BuildBuddy: frontend gates, CLI/sidecar behavior, API handlers, cache,
     scheduler, executor, bytestream, remote asset/downloader, invocation UI
   - BuildBuddy toolchains: Dockerfiles, image contents, SDK archives, platform
     properties, language/toolchain setup
   - BuildBuddy Helm: values, templates, chart defaults, config maps, secrets,
     service wiring, Redis or executor deployment settings

4. Investigate history with pickaxe or regex diffs when behavior changed:

```bash
git -C "$repo" log -p -S'needle' -- path/to/area
git -C "$repo" log -p -G'regex' -- path/to/area
```

5. Use `gh` for community and maintainer context once search terms are clear:

```bash
gh issue list --repo OWNER/REPO --search "terms" --limit 20
gh issue view NUMBER --repo OWNER/REPO --comments
gh pr list --repo OWNER/REPO --state all --search "terms" --limit 20
gh pr view NUMBER --repo OWNER/REPO --comments
```

For GitHub Discussions, use `gh api graphql` and search titles/bodies for the
topic.

## Bounded Support Preparation

Match evidence depth to the requested question. When the user asks for the
latest repository configuration, fetch the relevant ref without moving their
checkout and answer what it configures; do not automatically expand to live
deployment, logs, or metrics. Label configuration evidence separately from
runtime verification and retain material runtime uncertainty. Live checks
remain appropriate when the task calls for observed deployed behavior.

For a requested chart-default YAML example, start from the selected chart's
rendered configuration and add only the requested settings. Keep optional
deployment additions separate rather than turning the snippet into a full
custom configuration. Distinguish application YAML from Helm values and
container arguments; state when a requested setting is only an overridable
default rather than an enforced policy.

When the task asks for a support answer or local handoff and runtime evidence
is missing or inaccessible, prepare a source-backed conditional answer rather
than forcing a root cause or making a speculative implementation change.

- Separate implemented support, checked-in desired configuration, advertised
  capabilities, and observed deployed behavior. Configuration or executor
  metadata may describe intent rather than installed resources; trace how it
  is produced before treating it as an inventory. Passing PR checks do not
  establish rollout or availability on the affected hosts.
- Turn the remaining uncertainty into the smallest decisive evidence request
  or validation gate. For a cache regression, a fast/slow invocation pair and
  one matched action may distinguish key drift, missing outputs, cache bypass,
  and execution time. For a toolchain candidate, identify the affected host's
  installed components and the actual failing action to rerun. Adapt the request
  to the question; do not require every diagnostic field by default.
- When two explanations fit the symptom, say what each predicts would differ
  in a matched healthy case, then look for the earliest boundary where those
  predictions disagree. A coverage or trace difference narrows the search; it
  does not explain the failure by itself. Use a source branch, request identity,
  or change in one condition to test the mechanism. If no comparable case is
  available, name the mismatched condition or missing observation rather than
  presenting the contrast as causal.
- Reuse an existing implementation candidate when it addresses the question.
  Before preparing a regression follow-up, check the relevant introducing
  commits and PR history across open (including draft), closed-unmerged, and
  merged states. Distinguish an active candidate, an unmerged attempt, a merged
  predecessor, and the remaining regression. State what applicable work
  plausibly changes and what still needs verification; do not duplicate another
  owner's fix merely because delivery is unverified.
- For a requested local packet, save the concise answer or UNSENT reply,
  exact source revisions, decisive references, relevant validation results,
  and remaining evidence or decision gates. Validate claims at the layer the
  available evidence reaches; offline checks are not hosted reproduction.
  Keep completed local preparation distinct from unresolved external outcomes.

## Parallelization

Spawn subagents when independent repo slices can materially advance the work:

- one agent for Bazel source/history
- one agent for BuildBuddy source/history
- one agent for toolchains or Helm chart wiring
- one agent for GitHub Issues/PRs/Discussions

Pass each subagent the repo path, checked-out commit, and narrow symptom. Merge
findings only after verifying that versions, commits, and layer boundaries agree.

## Output

Return concise, evidence-backed answers. Include:

1. repo paths and exact commit hashes researched
2. Bazel version source: explicit ref, `.bazelversion`, `.bazeliskrc`, or HEAD
3. key source references and symbols
4. relevant commits and the rationale visible in messages or diffs
5. relevant Issue/PR/Discussion links and what they add
6. clear layer attribution for the root cause or uncertainty
7. next checks or validation commands when source evidence is not enough

Redact API keys, invocation tokens, private URLs, and customer identifiers before
sharing output.
