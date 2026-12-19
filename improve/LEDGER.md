# Ledger

One entry per cycle, including `no change`, `inconclusive` and discarded candidates. Append at the end. Never edit an earlier entry. Write counts and causes in your own words; never copy text, IDs or names from a real run.

```markdown
## Cycle N, YYYY-MM-DD: <the change in a few words> (merged | discarded | inconclusive | no change)
Evidence: skill <commit>; <n> runs read, <n> completed; <n> stages, <n> approved at the first review, <n> accepted with open points; <n> defects first found by a final review; <n> changes fixed after delivery; ideas used: <IDs>.
Earlier cycles: cycle <n> (#<pull request>) merged | discarded (<the owner's reason>) | inconclusive; field check: <figure> was <x>, is now <y>.
Cause: <your words>, seen in <n> runs.
Change: <files, one sentence>. Words the models read: <before> -> <after>.
Prediction: <test, review case or figure; direction; what must not get worse; what would disprove it>.
Proof: <test name; replay labels and verdicts; Niten's final review>.
Result: <prediction true or false; decision>.
Calls: <Codex> + <claude -p>.
Field check to do: after <n> runs on the new version, expect <figure> to be <y>.
```

## Cycle 0, 2026-12-06: expert review and this folder (no change)
Evidence: skill 778ab61; no real runs read; the suite passed (13 tests).
Earlier cycles: none.
Cause: two independent reviews of the helper, the prompt, the tests and the Shogun contract (Fable 5.2 and Astra 6.2, maximum effort), then their check of this folder.
Change: added `improve/` and the `improve-niten` project skill; no change to the Niten skill. Words the models read: 1,559.
Prediction: none.
Proof: none.
Result: ideas N1 to N10 recorded in `IDEAS.md`; the review rounds are in `research/cycle-0/`.
Calls: 0 + 0 inside Niten; the reviews ran outside it.
Field check to do: none.

## Kurama follow-up · 2026-12-18 (candidate)

N11 on b346afa. Expose both result identifiers with no new command or model turn. Check the same plan before and after a final repair in `test_order_diffs_existing_work_and_final_recheck` and compare against Kagami in Kurama’s family suite. No live calls.

## Release 1.0.0 · 2026-12-19 (merged)

Earlier entry: the Kurama follow-up (N11) merged as #1.
Cause: the pre-release review by Fable 5.2 and Astra 6.3 reproduced N1, N5 and N6 with the real helper, a simulated reviewer and real Git repositories.
Change: a final review with new evidence for the same files reaches Astra, and the approval waits for it (N1); an execution stops on a planner request, a pending or newer draft, or a changed source list in the Shogun run (N5); the snapshot leaves out every Shogun run, at any depth and in every repository, and no patch shows a run that an older baseline holds (N6); `install.sh` no longer migrates the October hooks; the README, Makefile, cover and guide follow the family layout. Words the models read: unchanged.
Proof: the suite (13 tests); the cases are checked inside `test_order_diffs_existing_work_and_final_recheck`, `test_only_reviewed_shogun_and_current_evidence` and `test_multiple_repositories_including_an_unborn_branch`. Two more review rounds by Astra 6.3 found six gaps in the first version of N1, N5 and N6; this entry describes the corrected one. The patch filter and an approval made by the previous release were checked by hand.
Field check to do: none.
