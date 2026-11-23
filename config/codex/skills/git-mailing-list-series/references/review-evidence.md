# What the Git list actually reviewed

**Window:** 22 August–22 November 2026, UTC. **Method:** purposive sample of
15 public Git-list threads, chosen to span the window and include real reviewer
replies, rerolls, Git internals and performance topics. Read the archived
messages, not editorial summaries; mirrors are used where direct Lore access
is restricted. This is a working sample, not a census, acceptance formula, or
claim about every reviewer. Recheck live policy and status when applying it.

## Current project guidance

The policy baseline was upstream `master` at
[`f7de81456940`](https://github.com/git/git/commit/f7de81456940dd6f3274e461149bba12965de609):
[SubmittingPatches](https://github.com/git/git/blob/f7de81456940dd6f3274e461149bba12965de609/Documentation/SubmittingPatches),
[CodingGuidelines](https://github.com/git/git/blob/f7de81456940dd6f3274e461149bba12965de609/Documentation/CodingGuidelines),
[MyFirstContribution](https://github.com/git/git/blob/f7de81456940dd6f3274e461149bba12965de609/Documentation/MyFirstContribution.adoc),
[ReviewingGuidelines](https://github.com/git/git/blob/f7de81456940dd6f3274e461149bba12965de609/Documentation/ReviewingGuidelines.adoc)
and [t/README](https://github.com/git/git/blob/f7de81456940dd6f3274e461149bba12965de609/t/README).
In this snapshot the Oct 22 contributor-guide changes are already in the
history: [pure move](https://github.com/git/git/commit/1f8880fc64) and
[clarification](https://github.com/git/git/commit/bf044fdfcc). The
[Nov #07 maintainer report](https://gitlist.dev/t/66891) is a status source,
not evidence for why a reviewer liked an implementation.

## Recent review examples

| Mailing-list thread | What the actual exchange shows | What to carry forward |
| --- | --- | --- |
| [Aug 24–Oct: range-diff notes](https://lore-kernel.gnuweeb.org/all/e3b7ef75-08e6-4529-ac75-56f800d2f4a4%40app.fastmail.com/T/) | The three-commit v1 had a `rev_info` rename justified by the following design. After feedback, v2 used a parse-options callback and dropped the rename; the cover explains why it no longer belonged. The [Oct #06 report](https://gitlist.dev/e/xmqqbj8tckpu.fsf%40gitster.g) records the two-commit topic graduating. | Let a design change remove its prep work. Explain structure changes, don't preserve a patch simply because it was in v1. |
| [Aug 28–Oct 2: negative pathspecs](https://gitlist.dev/t/66233) | Junio and the author discuss why common-prefix pruning of negative pathspecs is not necessary to fix exclusion. Junio separates a possible many-negative-pattern optimization from the bug fix; the author later links the incorporating series. | Identify the invariant and stop at the intended change; performance ideas can be follow-ups. |
| [Sep 14 through rerolls: repack and late .keep files](https://gitlist.dev/t/66327) | Justin Tobler questions the receive-side approach; v2 removes that patch, describes separate work on the ODB side, and includes a range-diff identifying the removal. The remaining race is reproduced through the pack/repack CLI with a controlled event. | Do not carry adjacent work when a different layer/owner is addressing it. Force the real failure in the test. |
| [Sep 19–Oct: stash in-core merge](https://gitlist.dev/t/66355) | Phillip Wood corrects prose about which merge output is discarded. On Sep 28 he points out that a test in v3 patch 3 needs patch 5; v4 moves it alongside the change and explains other test decisions. | Review commit text for exact behavior. Build and test intermediate commits; keep the failing-on-old test with its fix. |
| [Sep 23–30: CI large fixtures](https://gitlist.dev/t/66378) | A reviewer asks for evidence behind the binary comparison choice. v2 replaces an inaccessible CI reference with a controlled runtime/RSS comparison and drops unnecessary file removal. v3 separately explains runner concurrency trade-offs; maintainer says he will mark it for `next`. | Use reproducible public evidence instead of private logs. Separate mechanism from tuning. Marking for `next` is not evidence of graduation. |
| [Sep 23–Nov 21: ls-files and the untracked cache](https://gitlist.dev/t/66377) | The cover separates a cache identity fix from reuse; rerolls explain filter exceptions, warm/noisy controls, validation changes and lifecycle issues. | State when ordinary traversal remains preferable. Establish cache behavior and measurement limits; don't infer acceptance from many revisions. |
| [Sep 29–Oct 1: reftable timezones](https://gitlist.dev/t/66419) | Separate helper conversion, helper correction and format correction make the compatibility consequence explicit. Review narrows an arithmetic expression for fidelity/readability; v2 updates coverage and range-diff. | Use prerequisites when they genuinely isolate a decision. Compat consequences belong in prose even when limited to display. |
| [Oct 2–6: stale delta base cache](https://gitlist.dev/t/66443) | A pure function move initially left the reason unclear; the author explains avoiding a forward declaration. Reviewers weigh allocator-dependent reproduction against test infrastructure and discuss why sanitizer coverage is not equivalent. v2 clarifies the message and avoids a large bespoke test helper. | Name the immediate reason for a pure move; expose test portability and sensitivity instead of defending more scaffolding by default. |
| [Oct 7: AI policy proposal](https://gitlist.dev/t/66483) | The RFC proposes explicit disclosure and an `Assisted-by` trailer; replies dispute provenance, legal confidence, and the desired policy. These proposed changes were not in the checked policy baseline. | Read current `SubmittingPatches`; a proposed trailer is not permission. The CI thread's cover mentions assistance and the author later removes the statement; neither observation establishes a general rule or a reason to conceal provenance. |
| [Oct 19–22: discuss then reroll](https://gitlist.dev/t/66595) | Patrick finds mixed relocation and rewrite hard to review. Junio splits a pure move from the substantive wording, and they discuss the distinction between exploring locally and rerolling before reviewers have responded. Both changes are in the policy baseline. | Make movement reviewable with `--color-moved`. Answer substantive review first; private experiments during discussion are not a reroll. |
| [Oct 21 onward: worktree filter and operation state](https://gitlist.dev/t/66626) | An existing `for-each-ref` format solves much of the requested workflow; discussion reframes the missing behavior. On Oct 30 Junio asks the author to continue the v-number even after a substantial redesign because automation relies on it; next version is v4. | Test existing composition, update the scope, and preserve version identity when replacing the same topic. |
| [Oct 26–Nov 4: send-pack after rebase](https://gitlist.dev/t/66667) | Junio asks why existing push negotiation isn't sufficient. The author distinguishes a narrow path without an extra round trip, and labels local pack timings rather than claiming an end-to-end transfer win. | Compare what ships today, including user-visible cost. State the exact boundary of performance evidence. The thread does not establish merge. |
| [Oct 28–29: range-diff repository argument](https://gitlist.dev/t/66698) | Review asks for the actual repository field and why using it is correct; revision changes the message. Junio also corrects threading to the previous submission rather than a review reply. | A log-message-only fix can make the patch reviewable. Thread the next version to the submission root, not a comment. |
| [Oct 31–Nov 3: streamed large blobs](https://gitlist.dev/t/66731) | Simon suggests `off_t` for accumulated packed length; v2 uses it. Junio asks for the exact width mismatch (32-bit `long` with wider `size_t`); v3 clarifies it. [Nov #05](https://gitlist.dev/e/xmqqpkw9fwc1.fsf%40gitster.g) records graduation and the commit is in the checked history. | Explain concrete portability/data effects. Don't say “32-bit platform” when the issue is a mixed-width data model. |
| [Nov 4–5: path-walk tagged-tree revisits](https://gitlist.dev/t/66774) | The patch ties a queue-set invariant to dropped objects. A small real repack/connectivity test distinguishes paths introduced by a tagged tree from a previously visited path. The reviewed fix is in the checked history. | Test end state and object integrity, not just visits, counters, or whether the new branch ran. |

## Applying this evidence

The submission rules come from Git's docs; a reviewer preference in an example
is not a blanket rule. Transfer the decision: prove existing behavior, let the
simpler alternative win, isolate genuine dependencies, verify the failure
before the fix, and answer disagreement before posting the next version. When a
trade-off is real, make it legible in the cover and commit rather than relying
on a persuasive subject. When it is unproven, hold the patch or ask a narrow
design question rather than requesting a merge.
