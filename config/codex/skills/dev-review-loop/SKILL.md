---
name: dev-review-loop
description: "Run independent Codex, Claude Code, and Antigravity reviews of a design before implementation or a code change before committing, when requested."
---

# Dev Review Loop

## Goal

Finish the current development task in the main thread, validate it, run
independent clean-room reviews of the full branch diff with Codex, Claude Code,
and Antigravity, fix review findings, and repeat until the required reviews
have no actionable findings. The Claude usage-limit exception below still
requires clean Codex and Antigravity reviews before committing.

## Design review

When the user asks for design review first, review before editing the code.
Give all three reviewers the same frozen proposal, named alternatives, relevant
source revisions, and constraints. Ask them to test the design's assumptions,
compatibility, failure modes, and proposed validation. Use the review launch
and findings triage below, substituting the design packet for a code diff.
Return source-verified findings and unresolved questions if the request is
review-only. If implementation is already authorized, carry the findings into
it and independently review the final code; design review does not count as
review of the implementation. Neither mode grants commit or publication
authority on its own.

For a design or diff that changes a durable state transition, a retry or
recovery path, or a resource limit, use the relevant parts of the
[TigerBeetle design and review reference](references/tigerbeetle-design-review.md).
Ask reviewers to tie findings to reachable behavior and a missing guarantee,
not to enforce another project's coding style.

## Preconditions

- Run this workflow from Codex. Claude Code and Antigravity are external
  reviewers, not orchestrators or substitutes for the Codex reviewer.
- Respect current system and developer instructions. Use subagents only when
  they are allowed and the user has requested this workflow.
- Keep all implementation work in the main thread. All reviewers are read-only.
- Check that the `claude` and `agy` CLIs are available and can authenticate.
  Antigravity uses the read-only Linux wrapper below. If a required reviewer
  cannot complete, report the blocker. Never silently omit a reviewer or call
  a failed review clean.
- Preserve unrelated user changes. Do not stage, revert, or rewrite files that
  are outside the task.
- For a code change, if the target branch is unclear, infer it from PR metadata,
  upstream tracking, or the repo default branch. Ask only if inference is risky.

## Implementation workflow

1. Establish state.

Run:

```bash
git status --short
git branch --show-current
git remote -v
```

Identify the target branch for the total diff. Prefer, in order:

- the PR base branch when a PR is active
- the branch configured as the upstream merge base
- `origin/main`, `origin/master`, or the repo default branch

Compute the merge base:

```bash
git merge-base HEAD <target-branch>
git diff --stat <merge-base>...HEAD
git diff --stat <merge-base>
```

Use the correct diff form for the current state:

- Include committed task changes since the merge base.
- Include staged and unstaged worktree changes.
- Include intended untracked files explicitly; `git diff` does not show them.
- Review the total intended change, not only the last commit.

For a stack, record the ordered layer heads and each layer's exact base. Give
all reviewers the adjacent-layer diffs and intermediate trees as well as the
final combined diff. Reverts and later reapplications can cancel out in the
combined diff while leaving a broken intermediate PR. Review each layer's
correctness and dependency/validation requirements, not only the final tree.

When reviewability is in scope, ask reviewers which decision each layer lets
them make and which prefix can land without the rest. Split out fixes or
prerequisites that have their own rationale and validation. Keep producers and
consumers together if separating them adds a review without a useful landing
point. Report any layer offered for feedback but held from merge, and name
what would unblock it.

2. Implement the task in the main thread.

Read the relevant code before editing. Make the narrowest change that completes
the user request. Follow local style and existing abstractions.

Run validation appropriate to the affected behavior and required repository
checks. Broaden testing when a failure or unresolved risk warrants it.

3. Launch independent clean-room reviews.

For each round, run the required reviewers in parallel when possible. Use the
current daily model selection for each harness:

- **Codex:** spawn one `reviewer` subagent with `fork_turns="none"` and a
  self-contained brief. Use the role's configuration from
  `config/codex/agents/reviewer.toml` in the dotfiles repo, without model or
  reasoning effort overrides.
- **Claude Code:** start a fresh non-interactive `claude` process in the repo
  with its normal model and effort settings. Do not use `--continue` or
  `--resume`. Skip Claude only under the usage-limit exception below.
- **Antigravity (`agy`):** select the latest Gemini Neon (High) model available
  to the current account from `agy models`. Use the standalone Neon High model,
  not Orchestrator (Neon), another effort level, or the scout wrapper's default.
  Run a fresh review through the read-only `agy-consult` wrapper.

Read the harness configuration and live model catalog at run time rather than
pinning model versions here. Do not switch accounts, bypass permissions, or
silently fall back to another model to get a review to run.

Give every reviewer the same task, exact merge base, intended file scope, and
current total diff. Keep the reviewed tree unchanged until all finish. Do not
pass implementation rationale, suspected bugs, desired outcomes, or the other
reviewers' findings except where needed to understand the task.

Record HEAD, index/worktree diffs, and intended untracked file contents before
the round and verify they are unchanged afterward. If a reviewer changes
them, stop and inspect the unexpected changes; do not declare the round clean
or automatically discard the changes.
For a stack, freeze and verify every reviewed layer head, not just the checked-out
HEAD. Include the stack bases, heads, and per-layer scope in every review brief.

Use a shared prompt shaped like:

```text
You are reviewing a completed implementation in <repo path>.

Task:
<original user task, concise>

Target branch and exact merge base:
<target branch and merge-base commit>

Intended file scope:
<task files; identify unrelated changes to exclude>

Review the total intended diff against the target branch, including committed,
staged, unstaged, and intended untracked files. Take a code-review stance:
prioritize correctness bugs, race conditions, regressions, missing validation,
and test gaps. When a change replaces or bypasses a helper, or adds an alternate
cache/fallback path, trace which layer still enforces the prior input
transformations, caller authorization, and content verification relevant to that
path. Compare the old and new paths rather than assuming a shared API provides
the same guarantees. Flag concrete lost guarantees, distinguishing regressions
from intentional behavior changes and pre-existing issues. For each proposed
blocker, show what the diff introduces or worsens, or which task requirement
it leaves unmet.
Do not edit files, commit, publish, or delegate further. Return
findings first, ordered by severity, with file/line references and concrete
reasoning. If there are no actionable findings, say that clearly and mention
residual test risk.
```

Save a shared review packet with the brief, full diff (`git diff <merge-base>`,
scoped only when needed to exclude unrelated work), intended untracked file
contents, and any stack diffs in a private temporary directory outside the
repo and outside `/tmp`. The Antigravity wrapper masks `/tmp`; a directory
created with `mktemp -d` under the user's cache directory works for all three
reviewers. Give Codex the brief and packet path. Feed the packet to Claude:

```bash
cd <repo-path>
claude --print < <review-input-file> > <claude-review-output-file>
```

For Antigravity, copy the shared brief to a separate prompt file and tell it
to read the packet by absolute path. Do not embed the full diff in the
wrapper's prompt argument; it may exceed the OS command-line size limit.
Select the newest versioned Neon High entry from the live catalog:

```bash
agy_models=$(agy models) || exit 1
agy_model=$(printf '%s\n' "$agy_models" \
  | awk '$1 ~ /^gemini-[0-9]+(\.[0-9]+)*-neon-high$/ {print $1}' \
  | LC_ALL=C sort -V | tail -n 1)
if [ -z "$agy_model" ]; then
  printf '%s\n' 'No Gemini Neon (High) model in the agy catalog.' >&2
  exit 1
fi
python3 ~/.codex/skills/agy-consult/scripts/agy_consult.py \
  --repo <repo-path> --name dev-review-loop --model "$agy_model" \
  --no-contract --prompt-file <agy-brief-file>
```

The shared review brief replaces the wrapper's scout prompt, not its
containment. Read `response.md` and check `result.json` and `stderr.log` in
the wrapper's reported artifact directory. Do not retry outside the wrapper
if containment fails.

Keep output files outside the repo. Let each review finish and check its
result; wait on yielded processes rather than treating them as failed or
complete. To avoid spending Antigravity's time budget rediscovering the
change, tell it to read the frozen packet first and point it to the small set
of source or validation files needed to check the material risks. If it times
out, inspect the artifacts and retry with more focused entry points if that
addresses the failure. Keep the same required model and full review scope;
don't rerun the same broad search or count partial findings as a verdict.
If a focused run hits its time limit and the artifacts show no other blocker,
consider one longer, bounded retry using the wrapper's `--timeout` with the
same frozen review packet and model. Change only that invocation, not the
default.
Authentication errors, tool denials that prevent review, and
incomplete output are blockers, not clean reviews, except for the Claude
usage-limit exception below. A read-only review never authorizes edits or
external writes.

**Claude usage-limit exception**

If Claude explicitly reports a usage or quota limit that prevents completing
the review, tell the user and proceed without Claude for the rest of the task.
Record the error and reset time if reported; mark the review as skipped or
incomplete due to the limit, not clean. Do not wait for the reset, repeatedly
retry, or switch accounts or models unless the user requests it.

Codex and Antigravity must still complete clean reviews of the final tree.
Triage findings from earlier completed Claude reviews as below and resolve
those that must be fixed in the current change.
After fixes, repeat both remaining reviews; reuse a clean result only if the
verified tree is unchanged. Once those requirements and normal validation are
satisfied, proceed with any already-authorized commit and handoff without
requiring another Claude review or additional user confirmation.

This exception does not cover authentication failures, tool denials, crashes,
unexplained incomplete output, or a failed Codex or Antigravity review.

4. Triage review findings.

After all required reviews finish:

- Combine and deduplicate their findings, retaining reviewer attribution.
- Validate each finding against the candidate and its base (the preceding
  layer for a stack). When attribution is unclear, run the same focused check
  on both if practical.
- Fix findings within the authorized scope in the main thread. Report inherited
  issues separately as follow-ups unless the change makes them worse or newly
  reachable, or leaves an explicit task requirement unmet. Do not treat
  reproducing a problem on the candidate as proof that the diff introduced it.
- If a finding is invalid, document the reason briefly.
- Rerun relevant formatting and tests after fixes.
- Do not let reviewers patch the code.

Repeat all required clean-room reviews after every fix round. Continue until
they report no actionable findings on the same final tree, with any disputed
findings explicitly resolved below.

If the same disputed finding repeats, resolve it explicitly with source
evidence. If progress is blocked by missing requirements or an untestable
environment, report the blocker instead of committing.

5. Final validation.

Before committing, run:

```bash
git status --short
git diff --stat
git diff --check
```

Reuse passing validation on the final code state. Rerun affected checks after
changes or when an unresolved concern warrants it; an unchanged tree does not
need another full run merely because review finished. Separate smoke checks
from representative validation in the final report.

6. Commit with draft-commit-message if authorized.

If committing is not part of the task's existing authorization, leave the
validated diff uncommitted and report its location. Otherwise, load and follow
`$draft-commit-message`.

Stage only intended task files:

```bash
git add <intended files>
git diff --cached --stat
git diff --cached
```

Draft the commit message from the staged diff and task context. Validate the
message with the skill's validator when available.

Create a new commit unless the user explicitly requested an amend or the active
task context clearly says to amend the current patch.

Use one of:

```bash
git commit -F <message-file>
git commit --amend -F <message-file>
```

After committing, verify:

```bash
git status --short
git log -1 --oneline
```

## Final Response

Report:

- what changed
- review-loop result and number of review rounds, with each harness's outcome
  and model when available; distinguish a Claude review skipped or incomplete
  because of a usage limit
- validation commands and outcomes
- final commit hash and subject, if committed
- any residual risk or skipped validation
