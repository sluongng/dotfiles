# Git mailbox mechanics

Use this reference for local packaging, rereading an existing series, or a
separately authorized submission. Canonical references:
[SubmittingPatches](https://git-scm.com/docs/SubmittingPatches),
[MyFirstContribution](https://git-scm.com/docs/MyFirstContribution),
[git-format-patch](https://git-scm.com/docs/git-format-patch),
[git-range-diff](https://git-scm.com/docs/git-range-diff), and
[git-am](https://git-scm.com/docs/git-am). Use current upstream guidance for mail and authorship, even if the patch is
based on an older maintenance branch. Use target-revision conventions when
writing code and tests.

## Keep the permanent record and the email separate

| Place | Include |
| --- | --- |
| Commit message | Problem, cause, chosen fix and durable rationale; important alternatives and behavior; accurate authorship and applicable trailers. |
| Cover (`0/N`) | Why the topic is worth adopting; measured evidence and limits; non-obvious prerequisites; brief map of the review decisions. Make an RFC question explicit. |
| Between `---` and the diff | Patch-specific notes for reviewers that shouldn't enter history. For a small single-patch topic, put its cover material here rather than sending a separate cover by default. |
| Reroll cover | Current story, why the series changed, previous iteration link, useful changelog and range-diff. Call out drops, reordered patches and changes a diff may not explain. |
| Inline reply | Answer the point in context. Trim quotes to what matters; don't make a reviewer inspect a silently revised patch to learn your response. |

Soft subject length guidance is not a character-count gate. Use plain,
self-contained prose; minimize acronyms and template filler. For a performance
mail, lead with the absolute difference and workload, then relative change.
Do not say “faster” when correctness or the workload differs. Carry measurement
details that justify a design decision in the owning commit; put lengthy
diagnostic runs in the cover or linked public artifact. Don't put workflow
logs in the permanent record.

Git requires human DCO sign-off for submissions; it isn't GPG signing or a
claim someone reviewed the patch. Don't manufacture or automatically append a
sign-off to somebody else's contribution. Handle origins of borrowed work and
ask the contributor for missing certification where necessary. Preserve
chronological trailers and use Git's spellings. `Reviewed-by` is offered by
the reviewer; don't convert mail silence, an LGTM without a trailer, or
agent feedback into one. Carry an offered trailer only on the relevant
unchanged patch or with reviewer permission after material changes. Ordinary
thanks can stay in the cover. Don't assume Linux-style `Fixes:`, `Link:` or
`Assisted-by:` conventions apply to Git.

## Generate and verify offline

Once a human-owned local series exists, export to an empty directory.
Resolve `base`, `tip`, and older endpoints to exact commits first, and check
that the intended range is linear. For example:

```sh
git diff --check "$base" "$tip"
git format-patch --base="$base" --cover-letter -o "$out" "$base..$tip"
git format-patch -v2 --base="$base" --cover-letter --range-diff="$old_base..$old_tip" -o "$out_v2" "$base..$tip"
git range-diff "$old_base..$old_tip" "$base..$tip"
```

These are v1 and v2 alternatives, not instructions to emit both for a new
topic. Omit `--cover-letter` for a normal one-patch topic; `--rfc` labels a
code RFC. For heavily restructured rerolls check range-diff pairing rather
than assuming Git matched intent; when a range-diff is not useful, explain
the structural changes and use a smaller comparison if informative. Do not
copy i/N numbering, From, or Message-ID from an unrelated draft.

Edit cover and reviewer notes separately. In a disposable exact-base checkout,
apply only the numbered code patches in order—not the cover—with
`git am`. Check history and the final tree against the intended one. For
example, compare `git rev-parse HEAD^{tree}` against the original tip's tree
and inspect subjects, authors and trailers. Test per-prefix where different
behavior or dependencies emerge. If a baseline fails, reproduce on the
unchanged base and report it rather than modifying unrelated code. Keep out
unrelated workspace changes, credentials, private artifacts and local paths.

## Delivery and review, only with authority

- A GitGitGadget draft PR body can become the cover letter. Read it as a
  plain-text email, not just as rendered GitHub Markdown: use readable
  paragraphs and lists, URLs or numbered references for links, and ASCII for
  any diagram. Editing an unsent draft does not make it a reroll. Confirm
  the last version actually sent to the list before assigning a new version.
- For a multipatch topic, use shallow threads: each patch replies to its
  cover. Under Git's current contributor guide the cover for each later
  version replies to the **v1 cover** (or the original single patch), not to a
  review reply. Preserve exact Message-IDs from the public archive. Use the
  appropriate `[PATCH vN i/N]` even if the implementation changes sharply
  while replacing the same topic. A plainly distinct topic can start fresh.
- Keep one threading owner. If `git send-email` is tasked with threading,
  don't also let `git format-patch` thread the messages. If sending is
  separately authorized, review the chosen tool's preview and output;
  preserve inline diffs and tabs (no HTML or flow-wrapped copy/paste).
  `b4` and GitGitGadget are alternatives documented by Git. PR creation and
  bot submission actions are external writes, not preview steps.
- Select CCs by who works on the affected paths and prior discussion; inspect
  relevant `git log` and contributor contacts. Keep the list and involved
  CCs on replies and rerolls. Check the chosen To/CCs and emitted mail;
  don't blast all prior contributors. Route security-sensitive work
  privately according to upstream guidance, not through a public RFC.
- Don't post the instant a comment arrives. Discuss important design
  objections first; work on experiments privately if useful while review is
  ongoing. Fold fixes into the owning commits before a normal pre-`next`
  reroll. If a topic is already in integration, follow maintainer guidance
  before rewriting. Read the latest report and refs before describing a
  merge outcome.
