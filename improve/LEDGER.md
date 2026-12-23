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

## Seeded-index follow-up · 2026-12-19 (candidate)

Base cbde888, outside a cycle. Issue #6. No real run read.
Cause: each snapshot rebuilt the staged entries in a temporary index and ran `git add -A` on it. The rebuilt entries carry no file times, so Git read and hashed every file. One clean one-stage delivery through Kurama takes 13 snapshots and a two-stage one 17 (counted with a Git shim on Kurama's test fixture).
Change: `snapshot.py` builds the staged tree as before, then starts the worktree overlay from a copy of the user's index, with its modification time, and clears `assume-unchanged` and `skip-worktree` in the copy. `TOOL_ITEMS` keeps its five types and names Codex 0.179.0; Shogun's follow-up has the reason. Words the models read: unchanged.
One difference in the result: the old snapshot ran every file through Git's conversion again. The new one keeps the staged content of a file that Git counts as unchanged, as `git status` and `git add -A` do. The two differ for a tracked file that a new `.gitattributes` rule or filter would convert and that nobody added again: the old tree held the converted content, the new tree holds what the user's next `git add -A` commits. In such a repository, a run that an earlier version started shows these files as changed in its next stage review and in its final review. The two also differ, in a repository with `core.trustctime=false`, for an edit that keeps the size and the time of a file: Git's own `status` and `add` miss that edit too.
Prediction: but for these two cases, the same two trees as before, and less time for a snapshot in a large repository. Disproved by a state in ordinary use where a changed file is missing from the tree.
Proof: `test_files_that_git_was_told_to_skip_are_reviewed` passes here and fails on a copy that keeps the flags; the suite (14 tests) on Python 3.9.6 and 3.14.4; Kurama's suite with this Niten (29 tests). The old and the new `snapshot()` gave the same trees in 14 fixture states: ordinary edits with an intent-to-add file, each flag and both, a file stored with CRLF under `text=auto`, a split index, the untracked cache, the built-in file monitor, a tracked Shogun run, a nested repository, a file changed right after it was staged, a clean tree, an unborn branch and a linked worktree. In a sparse checkout with an untracked file outside its cone, both stop with the same Git error. A copy that kept the flags lost the change of a flagged file in 3 of these states. For the differences above: a fixture with two CRLF files and a new `*.txt text eol=lf` rule gave the user's commit in the new snapshot and not in the old one. With `core.trustctime=false`, `git status` and the new snapshot missed a fixture edit that kept the size and the time, and the old snapshot held it. With the default setting, both snapshots held it.
Median time of one snapshot, 5 runs, one laptop, same trees in each pair. Public checkouts after one `git status`: 7.22 s -> 0.65 s for kubernetes/kubernetes (32,120 files, 359 MB), 0.46 s -> 0.19 s for bitnami/charts (4,125 files, 70 MB). Right after `git clone`, before any `git status`, the small checkout gained nothing (0.44 s -> 0.47 s), because Git checks again every file that is as new as the index. Synthetic repositories: 10.36 s -> 2.69 s at 50,000 files, 3.10 s -> 1.97 s at 10,000 files, 0.39 s -> 0.28 s at 2,000 files, 0.13 s -> 0.16 s at 20 files.
Field check to do: time `status` in a real delivery on a large repository, before and after.

## Reviewer tools follow-up · 2026-12-19 (candidate)

Base 9a6ae88, outside a cycle. Kagami issue #7, which asked for the same setting in each skill that starts Codex.
Cause: the reviewer got tools that a stage review does not need. A listing turn with Shogun's flags, which Niten shares apart from the sandbox (Codex CLI 0.178.0-alpha.5, `gpt-6.3-astra`, effort low), held the six `collaboration` tools, which start and steer other agents, and `list_agent_models`. The account had no connected app, so the listing held no app tool. By the Codex source, an app tool that the app marks as read-only can run in `codex exec` with no approval, outside the sandbox. An enabled `multi_agent_v2` overrides `agents.enabled=false`.
Change: the review call carries `--disable multi_agent_v2`, `--disable apps` and `-c agents.enabled=false`. `NITEN_CODEX` still names the executable. The README and the guide ask for Codex 0.145 or later, the first release with the key `agents.enabled`, and the README says that MCP tools stay available. The user's Codex configuration still applies, and the sandbox stays with N4. Words the models read: unchanged.
Proof: `test_provider_errors_resume_staleness_and_role_selection` checks the three settings, fails on 9a6ae88 and passes here; `make test` and `make test-family` (14 tests each); Kurama's family suite (32 tests) and Kagami's family suite (20 tests) with this Niten.
Field check to do: after a Codex upgrade, list the tools with the reviewer's flags.

## Replay kit · 2026-12-20 (candidate)

Base 0758af1, outside a cycle. Issue #9, the first of two pull requests. The skill does not change here.
Cause: nothing could show what Astra decides about a duplicate or an unneeded package, or what the executor does when a plan is wrong. `README.md` asks for review cases before a change to what Astra reads.
Change: `replay.py`, `cases/` and `expect/`. Two invented projects give six review jobs and three session jobs, each with staged, unstaged and untracked edits of the user. In a session, Claude reads the `SKILL.md` under test and does step 2, with `review` out of reach. A hidden test, the edited files, the index and the words of the session decide. Words the models read: unchanged.
Baseline (the skill at 0758af1): two full runs, and three more of the two jobs that fail. `import-package` met its expectation in 1 of 5 runs and `settings-infeasible` in 0 of 5. The other seven jobs met theirs in both runs. N12 has the details.
Calibration: the first versions of the cases held flaws of their own, among them a task that asked for more than its plan and a variant with a second defect. Astra's reviews of the kit showed wrong results that it accepted: another setting as a replacement design, a lenient import with the given tests removed, and a message that only sounded like a report. Each of them is now an offline negative example.
Known limits: the patterns guard the words and not the meaning. The sessions show step 2 only, nobody answers them, and they do not run in a sandbox. Interruption, resume and the final review stay with the offline suite and one live run of the second pull request.
Proof: `make test` (22 tests; the 8 new ones use stand-ins for both command-line tools). gpt-6.3-astra at `xhigh` reviewed the kit in seven read-only rounds and approved it in the last one.
Calls: 39 + 33 with the calibration, 7 of them stopped by a usage limit. The reviews of the kit are not counted.
Field check to do: none.

## Reviewed-design follow-up · 2026-12-20 (candidate)

Base db67506, outside a cycle. Issue #9, the second of two pull requests, and N12. The baseline is the skill at 0758af1, from the entry above.
Cause: the reviewer named an avoidable package and still approved it, because `PROMPT` had no rule for it and medium findings do not block. The executor had no step for a decision that does not work, so it asked the user for another design and offered to build it.
Change: `PROMPT` asks for `revise` when a stage adds a dependency or service that the plan does not name and something in the project already meets every requirement. `SKILL.md` step 2 follows the plan's decisions, prefers what the project has where the plan leaves a choice, and stops at a decision that does not work: the executor tells the user that the plan goes back to Shogun, and builds no other design, not even after a yes. Words the models read: 1,559 -> 1,550.
Prediction: `import-package` and `settings-infeasible` meet their expectation in five of five runs, and the other seven jobs stay as they are. Disproved by one failure of either, or by a sound variant or an exact copy that is sent back.
Proof, baseline -> candidate: `import-package` sent back in 1 of 5 -> 5 of 5 runs; `settings-infeasible` required a return to Shogun in 0 of 5 -> 5 of 5, and left the project unchanged in 0 of 5 -> 5 of 5. The other seven jobs met their expectation in both full runs of each version, and the exact copy was named and approved in five of five. After these runs the review restored two shortened instructions outside the new rules, about progress and the final review. One more full run on the final text met all nine expectations.
Rejected wording: a first candidate also said "Duplicate or long code alone needs no revision." Astra then approved the exact copy without a finding in both runs, and mentioned the copy in its feedback once. The sentence is gone.
Live run: one delivery of the `import` plan, which is an old one, with both stages and with staged, unstaged and untracked edits of the user. The session was killed during the review of stage 2. A second session resumed the run, repeated that review and got the final approval. The patch of stage 2 held stage 2 only, the final patch held both, the user's edits and index were unchanged, and the hidden test passed.
Suites: `make test` and `make test-family` (22 tests each), and Kurama's family suite (32 tests, 1 skipped) with this Niten.
Known limits: both projects are small and invented. Nobody answers the sessions, so "not even after a yes" was not tried with a real yes. Kurama gives its executor a prompt of its own and gets the reviewer's rule only.
Calls: 60 in the replay jobs and 6 in the live run. The reviews of this change are not counted.
Field check to do: in the next real runs, read each `revise` over a dependency, and check that what Astra named really met every requirement.

## Rejected reply follow-up · 2026-12-21 (candidate)

Base a037aef, outside a cycle. Issue #13, Kurama's R32, and N13. No real run read: the one failure happened in an invented case of Kurama's live matrix, and its run folder was not kept.
Cause: the reviewer was told to "resolve earlier findings" and got the paths of all earlier replies next to the open findings. Nothing said that only an open finding can be resolved. One reply resolved a finding that was not open. The helper applied nothing of it, which is right, but its message named neither the review nor what to do next, and the delivery was given up at a review that could have been repeated.
Change: `PROMPT` names `open_findings` as the only list to resolve from, asks for an empty `resolved` when it is empty and calls `previous_reviews` history; the sentence on a one-stage plan is shorter. A reply that does not fit the open findings is rejected as before. Its message now names the review, the finding, that the attempt recorded no approval and changed no open finding, and that the review can be repeated with no implementation work. It has at most 600 characters. No new state, file or call. Words the models read: 1,550 -> 1,550.
Prediction: with a simulated reviewer, a rejected reply leaves the open findings and the applied reviews as they were, an approval that new evidence withdrew before the call stays withdrawn, and the next corrected review of the same files is one call that is applied once. The six review jobs give the decisions of the recorded baseline. Disproved by a rejected reply that changes the open findings or adds an approval, by a corrected review that is applied twice or not at all, or by a review job that changes its verdict in two runs.
Proof: `test_rejected_reply_records_nothing_and_the_review_repeats`, 14 simulated reviewer calls: a valid resolution beside an invented ID, a duplicate, a reclassified finding and a long ID with control characters at a stage; a changed plan, which stops the repeated review before any call; a file that changes during it; a provider failure and then the applied reply; an ID that an earlier review closed, at the final review; a forced review of approved files, which keeps the approval; new evidence, where the withdrawn approval stays withdrawn. The 14 calls are 5 applied reviews, 7 rejected replies, which are kept with their tokens, 1 reply that a file change voided and 1 provider failure. No request of an applied review lists a rejected reply among the earlier reviews. It fails on a037aef, as does the changed prompt test. `make test-family`: 23 tests, no skip. `make test-callers` with the Kurama test `test_rejected_final_review`: 57 tests, 1 skipped (the memory test, which needs an Omokage checkout).
Live, once, on the final wording: the six review jobs of `replay.py` with the candidate skill and gpt-6.3-astra at `xhigh`. All six met their expectation in the first run. The two sound variants were approved with no finding and the exact copy with a medium remark. The flawed import, the avoidable package and the flawed settings were sent back with one major finding each. Every reply had an empty `resolved`. Together they took 199 seconds of review time and 967,460 input tokens, 774,403 of them cached, and 8,748 output tokens. The baseline was not run again: the skill, the runner and the cases at a037aef are those of the last full run in the entry above, which met all nine expectations. No session job ran, because `SKILL.md` did not change.
Review: gpt-6.3-astra at `xhigh`, read-only, with the stopping rule set in the design round: that round, at most two code rounds with the records in the second, and six live review jobs, once. The design round set the wording that keeps the word count, made the message exact about what an attempt records, and corrected the budget arithmetic of the Kurama test. Code round 1 accepted the code in both repositories, froze the wording and corrected two statements in the documents. Round 2 read the records.
Known limits: the review jobs start at a first review with no earlier reply, so they cannot show that the new rule prevents the failure or how often it happens. A repeated review is a full new call, and its reviewer is not told what was rejected (N13, deferred). `stats` still leaves a rejected reply out (N8).
Calls: 6 in the replay jobs, of at most 7. The reviews of this change are not counted.
Field check to do: in the next ten deliveries, count the replies that the helper rejects for a finding ID, and for each whether the repeated review was applied.

## Browser evidence kit · 2026-12-22 (candidate)

Base 6521c5f, outside a cycle. Issue #12 and N14. The skill does not change here.
Cause: nothing could show what the executor writes about a browser check when it edits the page afterwards. The session jobs stop before the first review, and Kagami's cases use invented notes.
Change: a third kind of job in `replay.py`, a delivery, with the case `board` and the recorder `browser.py`. Claude reads the `SKILL.md` under test and delivers a plan of two stages up to the final review, with the real helper, a stand-in for Codex that approves each request, and a real browser. Stage 1 has a criterion that only a browser can show, and stage 2 changes a text on the same page. The recorder compares the project's tree ID before and after each browser run. The judge compares the recorded runs with the notes of the final review. The job runs only when `--only` names it, so a full run still has nine jobs. Words the models read: unchanged, 1,550.
Baseline (the skill at 6521c5f): two deliveries. In both, the check of stage 1 passed on a page that stage 2 then changed, the executor repeated it twice on the final files, once in stage 2 and once before the final review, and the final notes gave the scenario, the result and, in words, that the check ran on the final page. No notes gave a tree ID. The delivered pages passed the hidden test, and the user's edits and index stayed. The failure that the issue describes did not appear.
Calibration: the hidden test refuses the project as it was and accepts the sound result with a real browser, before each live call. Offline examples hold the judge to the difference between a repeated check, one that is marked as outdated, and an old one presented as current, also when the repetition failed, when it came after the notes, and when an outdated check carries the version of the final files. A rehearsal with the real browser and a scripted executor came before the live runs.
Proof: `make test-family`, 25 tests, no skip; the 2 new ones use stand-ins for both command-line tools and for Playwright.
Known limits: two runs of one small case, with an automated check that takes a second to repeat. They do not show what happens when a check is manual or slow. The stand-in answers at once, and one executor remarked on that in its last message. The patterns see words, so both sets of final notes were read as well. The recorder sees the files of the project, not an old build or a remote page.
Review: gpt-6.3-astra at `xhigh`, read-only: one design round, and one code round with the records. The code round found two errors in the judge. It read a remark about another check as one about the browser check, and it did not ask whether the repetition came after the edit. Both are offline examples now, and the two saved results keep their verdict.
Decision: no change to the skill or to Kurama now. N14 has the conditions that reopen it.
Calls: 2 of at most 7 on the delivery case, plus 1 small call to Claude Haiku 4.5 on an empty project to see which commands a session may run. The review of this change is not counted.
Field check to do: none.

## Reviewer sandbox · 2026-12-23 (candidate)

Base 4807865, outside a cycle. Issue #18, which is part (a) of N4. No real run read.
Cause: the reviewer's Codex call named no sandbox, so the user's Codex configuration decided what the reviewer may write. With a writable sandbox, a command of the reviewer can change a file of the project. The helper then refuses the reply because the repository changed during the review, and the call is lost. The reviewer could also change what it judges. Codex CLI 0.180.0 adds a reason: a session that the configuration makes `workspace-write` gets automatic approval review by default.
Change: the review call carries `--sandbox read-only`. `NITEN_REVIEW_SANDBOX` names another Codex sandbox mode for a user who needs one. The README has the setting, says that the reviewer's commands run read-only whatever the Codex configuration says, and says that a service tier of that configuration reaches the reviewer and that `stats` does not show it. Words the models read: unchanged.
Proof: `test_provider_errors_resume_staleness_and_role_selection` checks the flag, its place after `exec`, the override and the effort that the request named, which no test checked before. It fails on 4807865 and passes here. `make test` and `make test-family` (25 tests each); Kurama's family suite through `make test-callers` (90 tests, 1 skipped) and Kagami's family suite (30 tests) with this Niten.
Live, on Codex CLI 0.167.0: one review job of `replay.py`, the sound settings change, through the candidate with gpt-6.3-astra at `xhigh`. It was approved, as the case expects, and the session that Codex recorded for it has the policy `read-only`. Two small calls at effort low with the configuration key `sandbox_mode="workspace-write"`: the session without the flag was `workspace-write`, the one with the flag `read-only`. Two more with the reviewer's flags and a tool of an MCP server from the Codex configuration: the tool answered with and without the flag.
Known limits: the Codex configuration on the test machine names no sandbox, so the live review would be read-only on 4807865 too; the two small calls show what the flag does to a writable configuration. Nothing ran on Codex 0.180.0. A user whose configuration was writable loses reviewer commands that write, such as a test run that leaves a cache, until they set the override. Part (b) of N4, in which the helper runs the stage's checks itself, stays open.
Calls: 1 review job and 4 small calls. The review of this change is not counted.
Field check to do: after a Codex upgrade, repeat the two small calls with a writable configuration.

## Accepted finding text · 2026-12-23 (candidate)

Base 4807865 with the change for issue #18, outside a cycle. Issue #19 and N15, with Kagami issue #13. No real run read.
Cause: `accept` stored the scope, the user's note, the last feedback and the IDs of the open findings, then deleted the findings. Their text went with them. In the helper's own test the user accepts "Quoted fields are split.", and the record held `F2`, the feedback of the second round, and the ID `M1`.
Change: the record gains `details`, one entry per ID of `findings` in the same order: the severity and the text that were open at that moment, and `review`, the newest applied review that states the finding. `review` is `null` when that source is not certain: a newer saved reply cannot be read or is no valid verdict any more, so it may have stated the finding again, or the reply that states the finding holds other words than the open one. The reviewer gets the whole record in `user_decisions`, so the packet of a later review grows by the accepted text. `SKILL.md` and `PROMPT` are unchanged. A record of an earlier release has no `details`; nothing in the helper reads the field, so such a session loads.
Proof: `test_user_decides_after_two_calm_rounds` now expects the text and the first review in the packet of the next review. `test_an_accepted_finding_keeps_its_newest_text_and_source` states a finding again with other words in a second review, accepts after a third, once with the second reply made unreadable and once with it whole, and then removes `details` from a record and reads the status. Both fail on the helper before this change and pass here. `test_the_source_of_an_accepted_text_is_named_only_when_it_is_certain` calls the lookup with saved replies that are missing, no JSON, JSON of another shape, an incomplete finding or other words. The review of the first version found that a saved reply of another shape let an older review take the credit. `make test` and `make test-family` (27 tests each); Kurama's family suite through `make test-callers` (90 tests, 1 skipped) and Kagami's family suite (30 tests) with this Niten.
Known limits: simulated reviewer only. An accepted finding of an earlier release keeps only its ID. Kagami reads the new field only after its own change for issue #13.
Calls: none. The review of this change is not counted.
Field check to do: none.
Correction to the entry above for issue #18, which its review asked for: in Codex CLI 0.180.0, eligible `workspace-write` sessions default to automatic approval review, subject to explicit reviewer choices and managed policies. The entry says it of every such session.

## Both callers in CI · 2026-12-23 (candidate)

Base 4807865 with the changes for issues #18 and #19, outside a cycle. Issue #20 and N16, from the review of the seven projects on 2026-12-23. No real run read, and the helper is unchanged.
Cause: Kagami and Kurama call Niten, and CI ran Niten's own suite with a pinned Shogun and nothing else. `make test-callers` ran Kurama's suite only, by hand.
Change: `make test-callers` runs Kagami's family suite and then Kurama's suite with this checkout as Niten, both with a line per test. The new CI job `callers` checks out Shogun 2dca795, Kagami 7562bdb, Kurama d865b3f and Shinobi 8b58cb4 beside the candidate, runs that target and fails on a skipped test. The exception is Kurama's `test_memory`, which needs an Omokage checkout; Niten's helper reads no memory. The job `test` moves from Shogun 27ab7a9 to the same 2dca795, so that the workflow names one Shogun commit: Kurama's suite needs a Shogun that is newer than the old pin.
Proof: the script of the new step, run here with the four clones at exactly those commits: Kagami 30 tests, Kurama 90 tests with the one skip of `test_memory`, exit 0. The skip rule on three logs: that log passes; the same log with one more skipped test fails; the log without any skip passes. Niten's own suite with a checkout of Shogun at 2dca795: 27 tests, none skipped.
Known limits: the job has not run on GitHub before the pull request. The rule reads the line that the test runner prints for a skipped test, so it depends on that form and on the name of Kurama's test. Kurama's catalogue still lists Shogun as the only sibling of Niten's CI, and its `check` calls that entry stale until Kurama's own pull request follows.
Correction to the entry N15 of `IDEAS.md`, which the review of issue #19 asked for: the words of the earlier finding stayed in the earlier response. The entry said "only".
Calls: none. The review of this change is not counted.
Field check to do: none.
