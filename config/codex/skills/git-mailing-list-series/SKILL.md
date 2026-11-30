---
name: git-mailing-list-series
description: Design, review, or reroll an upstream Git (git.git) patch series for the Git mailing list. Use for deciding whether a topic is worth submitting, choosing a base and reviewable commit boundaries, coaching commit and cover-letter writing, checking Git's C and shell-test conventions, or preparing and verifying an unsent email series. Not for general GitHub PRs or downstream merge workflows.
---

# Design Git patch series for review

Help a human contributor make it easy for upstream to decide whether a change is
worth maintaining, then verify that the submitted patches tell the same story.
The unit of review is a commit email, not the final diff. A topic can be
mechanically reviewable and still not merit a patch.

Read current upstream `Documentation/SubmittingPatches` for submission and
authorship policy; for code and test conventions, inspect the target
revision's `Documentation/CodingGuidelines` and `t/README`. For replies and
rerolls, read the current `Documentation/MyFirstContribution.adoc` and
`Documentation/ReviewingGuidelines.adoc`. Use
[mail mechanics](references/mail-mechanics.md) when preparing or reviewing email
artifacts; [review evidence](references/review-evidence.md) shows how actual
Git reviews turned these principles into decisions. Refresh current guidance
and relevant discussion when the decision depends on it.

## 1. Earn the series

- Start with the user-visible shortcoming and the smallest faithful reproducer.
  In a performance topic, use the same objects, workload, build, settings and
  measurement boundary for control and candidate. Include the cost introduced
  by discovery/setup, negative/control workloads, total output, and resource
  trade-offs. Distinguish synthetic mechanism checks, real repositories and
  actual client/server measurements. A changed internal decision isn't a win
  if the resulting pack, behavior or resources do not improve.
- Search public Git list threads, recent “What's cooking” mail, and affected
  source history for overlapping work and existing switches. Read the patch
  and replies, not just an archive summary. Compare the simplest existing
  mechanism and explain where it falls short. Link public evidence; summarize
  the reasoning rather than making a link do the work.
- Decide **hold**, **RFC/discussion**, or **patch series**. Hold an unproven
  design or a candidate that only adds cost. Use a focused RFC question when
  an unresolved design choice benefits from feedback, not as a broad request
  to review an experiment. Use a patch series once both the need and the
  trade-off are supported. Don't create a production knob, prerequisite, or
  permanent benchmark just to give the series another patch.
- Confirm the base and in-flight dependencies. New work usually starts from
  upstream `master`; use the appropriate `maint` base for released-bug fixes
  or the dedicated subsystem tree. Do not develop on top of `next` or `seen`.
  For a real dependency, state its topic, base and relationship explicitly.
  Test interactions with `next` and `seen` in disposable worktrees when
  relevant; those results are not a substitute for the standalone series.

## 2. Plan one decision per email

For each proposed commit, name the reviewer question it answers, the diff it
owns, its prerequisites, and what proves it. Don't turn each file or function
into an email.

- Prefer a single patch for a single small decision. Add a preparatory
  commit only when it makes the next change easier to review or stands on
  its own. For a pure move, make that claim easy to check (e.g.
  `git diff --color-moved`) and explain why it helps. Don't mix code movement
  and behavioral edits when it would obscure either.
- Put the behavior change and the regression test that would fail without it
  together. A separate earlier test is fine if it tests existing behavior and
  passes at that commit. Extend a weaker nearby test if it can express the new
  invariant. For optional behavior, show a trigger and a non-trigger;
  validate real outputs independently rather than asserting only internal
  traces. Keep each prefix buildable and useful for bisecting.
- Keep closely related user-facing documentation with the behavior. Separate a
  perf harness only if it gives reviewers an independently useful measurement;
  use the existing test or perf framework. Defer optional enhancements,
  unrelated cleanup, in-flight overlapping work, and knobs not earned by data.

## 3. Write for a reader outside the conversation

- **Subject:** follow the area's recent `git log --no-merges -- <paths>`. Use
  `area: imperative summary`, generally lower case after the prefix, no
  trailing period, roughly 50 characters as a soft limit. Describe the actual
  change, not a tracking label or vague improvement claim.
- **Commit body:** state what happens now in present tense and why that matters,
  identify the cause, then use imperative wording to explain the change and
  why this one is appropriate. Preserve important constraints, verified
  failure modes, rejected alternatives and tests. Keep permanent reasoning
  here; put reroll notes below `---` or in the cover. Use Git's commit reference
  format (abbreviated hash, subject, date) when referring to existing history.
- **Cover letter:** start with the problem and payoff relative to the current
  best alternative. Give scope, what is unchanged, comparison method/results,
  known limitations, and a short review map that explains the order without
  restating every subject. State the base/dependencies when relevant. In an
  RFC, welcome general feedback and highlight one or two concrete questions
  at the level of the open decision. If the design is still in question, lead
  with the design trade-off, not tuning details. If results from other
  repositories would inform it, invite matched runs and say what to report,
  including no-change results. In a reroll, make the cover understandable
  without older emails, then add the changes since the prior version and a
  range-diff. No promotional language or private context.
- **Code:** match neighboring Git code and reuse its APIs and helpers before
  adding your own. Check Git's C99 subset, tabs/roughly 80 columns,
  declarations at block start, portable size/offset types and format
  specifiers, lifetimes, error handling and both build registrations when
  applicable. In shell tests use the established POSIX idioms and test-lib
  helpers. Don't reformat adjacent code unless a meaningful prerequisite
  needs it. Explain non-obvious invariants, not the syntax.

## 4. Verify and respond

- Review the emitted per-commit diffs and prose. Check whitespace and
  build/test each meaningful prefix in a fresh tree. For a bug, prove that
  the regression test detects the old behavior without making the series
  unbisectable. Run Git's developer build and appropriate tests; check the
  full-suite and integration expectations in `SubmittingPatches`. Report
  exactly what ran and classify unrelated baseline failures, rather than
  claiming green validation or weakening the check.
- Receive the numbered patches locally with `git am` on the documented base;
  verify resulting tree, subjects, messages and authorship. Check headers,
  numbering, threading and recipients before any explicitly authorized send.
- Discuss substantive feedback inline on the version under review. Say what
  you agree with, what you tested, and what remains unresolved. Don't answer
  only by posting a new series. Allow time for other reviewers, then roll
  early fixes into their owning commits and send a full replacement. Retain
  version continuity and useful credits; don't infer an offered review
  trailer. After a topic is queued, follow the maintainer's instructions for
  replacement vs incremental fixes.
- Use current maintainer reports and refs to distinguish “needs review,”
  queued in `seen`, in `next`, and graduated. Silence, an acknowledgement and
  `seen` are not acceptance. A reviewer is a collaborator, not a target to
  persuade by omitting bad results.

## Authorship and authority

Git's current
[AI guidance](https://git-scm.com/docs/SubmittingPatches#ai)
raises provenance/DCO concerns for substantially generated material and
recommends AI for guidance, debugging and checking work the contributor can
explain. Treat an agent-generated prototype as local evidence, not a ready
contribution. Help the human design, write, understand and verify the change;
don't mask provenance or use a proposed AI trailer as permission. A human
contributor alone decides whether they can certify the DCO. Do not invent
identity, sign-off or review/approval trailers. Follow the current Git
guidance, not Linux's practice or an AI-policy RFC.

Unless separately authorized, produce only local drafts, review notes and
verification. Do not email, post, push, open a PR, invoke submission bots or
upload to local Gerrit. Keep private sources and identifiers out of potential
external material. A blocked readiness decision should still produce the
reviewable patch outline and the strongest safe evidence available.
