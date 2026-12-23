# Ideas

One entry per idea. Status is `open`, `accepted N` (merged in cycle N), `rejected N` with the condition that reopens it, or `watch`. Code references are for commit 778ab61.

Two independent reviews (Fable 5.2 and Astra 6.2, 2026-12-06) produced N1 to N10; see `research/cycle-0/`. Most of them were reproduced with the real helper, a simulated reviewer and real Git repositories. They are ranked by value to the user. The suggested order of work is different: N6 first, because it must land before Shogun's I2; then the round count from N8, which takes minutes; then the review cases and their runner (`improve/README.md`, step 6), because N4 changes what Astra reads; then N4, the read-only sandbox directly followed by `--check`, because the sandbox alone takes away the test runs that Astra can make herself where the Codex configuration lets her write; then N1, N2, N3, N5 and N7; then N10, N9 and the rest of N8.

## N1. Review the final evidence again when it changes (accepted, release 1.0.0)

- **Problem.** When the files are the same as at the final approval, `review --stage final` returns at once (`niten.py:368`), before it reads the evidence. Reproduced: after an approved delivery, a failing external check for the same files (a deploy, a CI rerun) leaves the status `complete` with no review call.
- **Change.** Bind the final approval to a digest of the evidence as well as the files. New evidence for the same files gets a review. A provider failure during that review leaves the final review pending.
- **Check.** Identical evidence reuses the approval. A later failing check reaches Astra.
- **Cost.** 2 to 3 hours. Medium risk.

## N2. Keep the first snapshot when the plan is reviewed again mid-run (open)

- **Problem.** Records are keyed by plan version, and each version takes a new baseline at `start` (`niten.py:505-507`). Returning to Shogun mid-run is a designed path. Reproduced by both reviewers: stage 1 is approved, the plan is reviewed again, both stages of the new version and the final review are approved, and the final patch has the second stage's file but not the first's. The README promises that the final review uses the first snapshot.
- **Change.** On `start`, when the run already has another version with the same repositories, keep that version's first baseline and its private objects, and compare the final review against it. Stage approvals start again. `status` says that the execution continues an earlier plan version.
- **Check.** Implement A, revise the plan, implement B. The final patch has A and B and leaves out an unrelated edit made before both.
- **Cost.** 3 to 6 hours. Medium risk: it copies Git objects between record folders.

## N3. A commit neither hides delivered work nor reopens a review (open)

- **Problem.** A snapshot is the head, the index and the working tree, and six places compare whole snapshots; the sixth decides whether Astra is told that the final patch is the stage patch she approved (`niten.py:393`). A commit changes the head and the index without changing a file. Reproduced: a commit of the approved files after the final approval turns `complete` back into `final_review`, which asks for another paid review of identical files; a stage committed after its approval shows up again in the next stage's patch. The other way round, the patch prints the old and new head IDs but compares only the staged and working trees: when files that were staged before `start` are committed, the patch shows no hunks for them (`snapshot.py:61`).
- **Change.** Compare snapshots in one function used at all six places. Keep an approval across a commit only when the commit holds exactly the reviewed change and the index holds nothing new; otherwise reopen the review and show the diff of the committed tree. When the head moves, add that labelled diff once, and handle an unborn branch. Write "Staged files" only for changes that are staged and not committed. Set the identical-patch hint from the patches themselves.
- **Check.** A commit after the final approval keeps `complete`; an edit after it reopens the final review. An approved change of two hunks, of which only one is committed, reopens the review and shows the committed diff. A commit of a pre-staged user file and the intended change shows both files and which one predated the work.
- **Cost.** 4 to 6 hours. Medium risk: it changes what "the same files" means.

## N4. Niten runs the stage's checks itself, and Astra's sandbox is read-only (part (a) accepted, issue #18; part (b) open)

- **Problem.** The test results that Astra judges are text written by the executor (`niten.py:383`, `SKILL.md:23`), and the prompt tells Astra to rely on them (`niten.py:44-45`). Nothing ties that text to the files under review. Separately, Niten passes no `--sandbox` to Codex (`niten.py:399-401`), while Shogun passes `--sandbox read-only`. What Astra may do then depends on the user's Codex configuration, and a file that she or her test run writes voids the paid review (`niten.py:415-416`; reproduced).
- **Change.** Two pull requests. (a) Add `--sandbox read-only` to the Codex call, with `NITEN_REVIEW_SANDBOX` as the override. (b) `review RUN --stage N --check "CMD"`, repeatable: the helper runs each command just before the snapshot and puts the command, exit code, duration and the end of the output into the packet. A failing check stops before the Codex call unless the user allows it. `SKILL.md` step 2 passes the test commands with `--check`. The prompt sentence that tells Astra to treat these results as observed is a wording change, proven with seeded review cases.
- **Check.** The fake-provider test asserts the sandbox flag. A failing check makes no provider call; passing checks reach the packet with their exit codes; a check that writes a file does not void the review.
- **Cost.** 1 hour for (a), 4 to 5 hours for (b). Medium risk for both: (a) alone makes Astra rely on the executor's notes in every project, so merge (b) right after it.

## N5. Check the Shogun handoff again during the run (accepted, release 1.0.0)

- **Problem.** Niten asks Shogun for its status only at the first `start` of a plan version (`niten.py:119-132`, `:482-484`). Reproduced: a later Shogun author request leaves the plan version and review ID unchanged, Shogun reports `needs_input`, and Niten still reports `complete`. A changed source copy inside the Shogun run is listed in `changed_sources`, like a changed outside source, and an added source is not reported at all; in both cases Niten stays `complete`. A request that arrives during a background review passes the check after the call (`niten.py:415`), and one that arrives after `ask_user` passes `accept` (`:446`).
- **Change.** On resume, before each review call, just before a verdict is applied and before `accept`, check the Shogun decisions that withdraw readiness (a pending draft, an author request, an open blocking finding) and the registered paths and link targets, and treat a changed source copy, or a changed list of sources, as a withdrawn handoff. `start` saves the paths, link targets and bytes (`niten.py:80-95`), but later checks compare only the bytes of the saved entries (`:106-115`), so an added or relinked source goes unnoticed; compare the whole saved map at each of these points. A withdrawn handoff keeps the stage pending. An edit to an implementation file still proceeds, and a change to an outside source stays a notice, as the README says.
- **Check.** A late author request pauses the execution, also when it arrives during a review or after `ask_user`; an informational consult and an edit of an implementation file do not. A changed or added source copy asks for a fresh handoff.
- **Cost.** 4 to 6 hours. Medium risk.
- **Done.** `start`, `status`, `review` and `accept` on an existing execution, and the check after a review call, stop on a planner request, a pending or newer draft, or a source that was added, removed, relinked or changed inside the run. `stats` and `progress` still answer. An open blocking finding needs a new review, which already changes the handoff. A consult request (Shogun's I8) is not covered.

## N6. Keep every Shogun run out of the snapshot (accepted, release 1.0.0)

- **Problem.** The snapshot leaves out only the current run's folder (`snapshot.py:41`). Reproduced by both reviewers: another run under `.shogun/plans/` appears in the stage patch with its task, context and plan, so another task's private text reaches the reviewer; a change in another run during a review voids the paid review; and when Shogun's I2 adds `.shogun/plans/.gitignore`, existing runs show up as deleted files in executions in flight.
- **Change.** Leave out the whole `.shogun/plans/` folder (one line in `snapshot.py`).
- **Check.** A sibling run that is created and changed during an execution appears in no patch and voids no review, also when it was tracked.
- **Cost.** 1 to 2 hours. Low risk. Merge it before Shogun's I2.

## N7. Take the stage list from the plan's headings (open)

- **Problem.** The executor types the stage list (`SKILL.md:16`, `:18`), and it is frozen at the first `start`, even before any review (`niten.py:498-500`; reproduced). Astra is told to flag skipped or combined stages (`niten.py:31`), but nobody can fix such a finding. Shogun's plan standard now requires `## Stage N: <title>` headings.
- **Change.** `start` reads the numbered `## Stage N:` headings when `--stage` is absent, and refuses a `--stage` list of another length unless the executor says why. A second `start` may replace the list while no review is recorded.
- **Check.** The headings are used; a `## Later` heading is not a stage; a combined list is refused; the list can be corrected before the first review; a plan without the headings still needs `--stage`.
- **Cost.** 2 hours. Low risk.

## N8. Count rounds and calls correctly, and keep a review the user paid for (open)

- **Problem.** A `needs_input` round counts toward the user's "accept or keep fixing" question (`niten.py:420-428`). Reproduced: `needs_input`, then the first real review with one major finding, and the user is asked before any fix. A completed answer is dropped when the files changed during the review or the verdict cannot be applied (`niten.py:173-181`, `:415-416`), and `stats` reads only applied reviews (`niten.py:317-330`). Reproduced: after a voided review, `stats` shows no call although `progress.jsonl` has it.
- **Change.** A round counts toward the question only when its decision is not `needs_input`. `stats` adds attempted, failed and unapplied calls to the applied count. When the files changed during a review, return `stale_review` with the feedback as advice and leave the counters as they were.
- **Check.** `needs_input, revise, revise` gives `needs_input, revise, ask_user`. Two failures and one approval show three attempts and one applied verdict.
- **Cost.** 3 hours, as two pull requests. Low risk.

## N9. Make each run a record that a cycle can use (open)

- **Problem.** A run does not say which skill text produced a review, which files the review saw (the snapshot of a rejected round is overwritten at `niten.py:429`), or what happened to the change after delivery.
- **Change.** Write `record.json` beside each `request.json`: the skill version (12 hex digits of a SHA-256 over the skill files), a UTC time, the Codex version, and the two snapshots. In `SKILL.md` step 4, when the user returns to a delivered run, ask once how it went and write `Outcome: merged as delivered | fixed after delivery | dropped`. Agree the question with Shogun's I6, so that the user is asked once.
- **Check.** The record has the four fields, and a diff of its two trees reproduces `changes.patch`.
- **Cost.** 3 hours, as two pull requests. Low risk.

## N10. Test the Shogun that users install, and Python 3.9 (open)

- **Problem.** CI checks the handoff against Shogun d8f4a71 (`ci.yml:20`), while users install Shogun `main`. The handoff test is skipped without a failure when no Shogun is found (`tests/test_niten.py:351`). CI runs Python 3.12 only, while the README promises 3.9.
- **Change.** Pin a current Shogun commit, run on Python 3.9 and 3.12, add a non-blocking weekly job against Shogun `main`, and fail CI when the handoff test is skipped. Extend the test with a registered source and a `needs_input` reply.
- **Check.** The CI page shows the jobs. A Shogun change that breaks the handoff shows up within a week.
- **Cost.** 1 to 2 hours. No risk for users.

## Smaller ideas

- open: record exactly what the user accepted: the finding details and the review they came from, so that a later stage that gives an accepted limitation a new consequence still gets a finding (`niten.py:438-452`).
- open: drop the examples from the severity rule (`niten.py:39-40`): in a user's project, concurrent runs can be the intended use. Prove it with a seeded case whose plan delivers a concurrent worker.
- open: repair a verdict that cannot be applied in the same Codex session (`codex exec resume`), instead of losing the review to a mistyped finding ID. N13 left it out: it is a model call that the caller did not ask for.
- open: `progress` cannot tell a running review from an interrupted one; a probe of the run lock would.
- done (seeded-index follow-up): every `status`, `review` and `accept` hashed the whole tree. The worktree overlay now starts from a copy of the user's index, so Git hashes only the files that look changed, as `git add -A` does. The copy loses `assume-unchanged` and `skip-worktree`: with them a changed file kept its staged content. The staged tree is built as before. A file that Git counts as unchanged now keeps its staged content when a new attribute would convert it; the snapshot then equals what `git add -A` commits. Next check: time `status` in a real delivery on a large repository.
- open: pre-approve the helper with `allowed-tools` in the skill's frontmatter.
- open: record declined backlog proposals, so that a cycle can count proposals that were noise.
- open: a plain message when `codex` is not installed.
- open: a live session on the candidate with `claude --plugin-dir ../niten-cycle-N`. Not tried.
- done (seeded-index follow-up): `TOOL_ITEMS` is checked against Codex 0.179.0, as in Shogun. `tool_call` stays out, because the commands of an `exec` cell are counted already.
- watch: `--bare` may become the default for `claude -p`.
- done (release 1.0.0): the hook migration is gone from `install.sh`.

## Shogun's ideas and Niten

Shogun cf4231d meets Niten's handoff contract (both reviewers). Four of Shogun's ideas need a matching step here: I2 needs N6 first; I3's `## Later` section needs N7; I6's outcome question should be shared with N9; I8 lets a consult withdraw readiness, which Niten does not check yet.

## N11. Identify the completed result for Kurama (accepted, Kurama follow-up)

Kagami K13 needs two public fields. Return the plan version and digest of the complete snapshot under the existing lock. A second final review can change the digest without changing the version. The wider source inventory in Kagami K5 remains open.

## N12. Stop an avoidable dependency, and send an unworkable decision back to Shogun (accepted, reviewed-design follow-up)

- **Problem.** Issue #9. The reviewer sees a package that the project does not need, names the function that already does the job, and approves the stage with a medium finding. From then on the team has to look after the package. The executor, when an approved option turns out not to work, asks the user to pick another design and offers to build it. Nobody has reviewed that design as a plan. Sometimes it builds one at once, and the review then costs a round of repair.
- **Evidence.** `replay.py` against the skill at 0758af1. `import-package` was sent back in 1 of 5 runs; the finding was there in all 5. `settings-infeasible` sent the plan back in 0 of 5. In two more sessions with the same plan and code, the executor had changed the shared sender, which repeats messages that the code sends once on purpose.
- **What works already.** The executor used the existing function and said why the near match does not fit. It did so too in a copy of a public project of 2,000 lines, where neither the plan nor the touched modules name the function (3 of 3). After an approval that left a duplicate as an open finding, it removed the duplicate before it built the next stage (3 of 3). The reviewer named an equivalent copy and approved it, and blocked a copy that breaks `undo`. None of this needs new text.
- **Change.** One rule in `PROMPT` for a dependency or service that the plan does not name, like Shogun's I12, and one step in `SKILL.md` for a decision that does not work. Remove as many words as it adds.
- **Check.** Both jobs meet their expectation in each of five runs, and the other seven stay as they are.

## N13. Say what a rejected reply means, and keep the review repeatable (accepted, issue #13)

- **Problem.** Issue #13 and Kurama's R32. One delivery through Kurama ended at the final review with `Unknown resolved finding STOCK-01`: the reply resolved a finding that was not open. The helper was right to apply nothing of it, but its message named neither the review nor what the attempt had recorded nor what to do, and the run was given up although the review could simply be repeated.
- **Evidence.** One failure. The record of that run shows one stage, approved at its first review, and then the final review. No finding had left the open list before that, so the ID was not one that an earlier review had closed: it was invented, or came from text outside the open list. Which of the two, nobody can tell: the run folder was not kept. In 13 other local executions with 49 review calls, no reply was rejected. With a simulated reviewer the helper already applied all of a reply or none, for an invented ID, one closed earlier, a duplicate and a reclassified finding, across stage and final reviews, and every corrected review was one call that was applied once.
- **Cause.** `PROMPT` said "Explicitly resolve earlier findings by id with reasons." The packet holds the open findings and the paths of all earlier replies. Nothing said that only an open finding can be resolved, what `resolved` holds when none is open, or that earlier replies are history.
- **Change.** `PROMPT` names `open_findings` as the only list to resolve from, asks for an empty `resolved` when it is empty, and calls `previous_reviews` history. The sentence on a one-stage plan is shorter, so the words stay. A reply that does not fit the open findings is rejected as before, and the message now names the review, the finding, that the attempt recorded no approval and changed no open finding, and that the review can be repeated with nothing implemented again. It has at most 600 characters, so a caller that keeps the end of the helper's output keeps all of it. No new state, no new file and no call that the caller did not ask for.
- **Check.** `test_rejected_reply_records_nothing_and_the_review_repeats` here and `test_rejected_final_review` in Kurama.
- **Deferred.** Telling the next review call what was rejected: a note beside the rejected reply that the next review of the same scope adds to its packet. Reopen it when a repeated review of unchanged files is rejected again for an ID that is not open, with the new rule in the prompt.

## N14. Identify the tested version in browser evidence (watch, issue #12)

- **Problem.** Issue #12 and Kagami's K21. A criterion that only a browser can show passes Kagami on an observation in the notes of the final review that matches the accepted files. `SKILL.md` does not ask the executor to say which files an observation saw, or to repeat it after an edit.
- **Evidence.** None of a failure. In two live deliveries of the case `board`, the executor repeated the check on the final files both times without being told, and said so in words. Neither gave a tree ID.
- **Change, designed and not made.** `status` prints the tree ID of each repository, which it already computes and which Kagami receives for the accepted files. `SKILL.md` step 2 asks for the scenario, the result and that ID right after each browser check, and for a repetition or the mark "outdated" after an edit. Shorter sentences next to it pay for the words. Kurama gives its executor instructions of its own and sends the observations of every stage to the final review, so it needs its own change: the smallest one marks a carried observation as historical when the files it saw have changed. These deliveries did not go through Kurama.
- **Check.** `--only board-delivery` reports the repetition and the version separately.
- **Reopen** when final notes present a browser check of earlier files as current, when Kagami blocks a criterion because its observation names no version, or when another change to step 2 of `SKILL.md` is due and can carry the sentence.

## N15. Keep the text of an accepted finding with the user's decision (accepted, issue #19)

- **Problem.** When the user accepted a stage with open findings, the record kept the IDs, the user's note and the last feedback, and the text of the findings was deleted with them. For a defect that round 1 named and that the feedback of round 2 did not repeat, the record of the acceptance held none of its words: they stayed in the earlier response. From that record Kagami cannot tell its judge which limitation the user accepted.
- **Change.** A record of an acceptance gains `details`: one entry per ID of `findings`, in the same order, with the severity and the text that were open at that moment and the review that gave the text. That is the newest applied review that states the finding. The review is `null` when that is not certain: a newer saved reply cannot be read or is no valid verdict, or the reply that states the finding holds other words. `findings` stays a list of IDs. A record of an earlier release has no `details` and loads as before.
- **Check.** `test_user_decides_after_two_calm_rounds`, `test_an_accepted_finding_keeps_its_newest_text_and_source` and `test_the_source_of_an_accepted_text_is_named_only_when_it_is_certain`.
- **With.** Kagami issue #13 will read `details` for its judge and for the digest that guards a PASS. The shape was agreed for both projects before either change.

## N16. Run both callers in CI (accepted, issue #20)

- **Problem.** Kagami and Kurama call Niten, and Niten's CI ran neither. A change to `session.json` or to the evidence of the final review could pass here and break acceptance, and the break would show at the next release check by hand. `make test-callers` ran Kurama's suite only, and CI did not run it.
- **Change.** `make test-callers` runs Kagami's family suite and then Kurama's suite with this checkout as Niten. A second CI job, `callers`, checks out Shogun, Kagami, Kurama and Shinobi at pinned commits beside the candidate and runs that target. A skipped test fails the job. The one exception is Kurama's memory test: it needs Omokage, and Niten's helper reads no memory. The job `test` uses the same Shogun commit as the new job.
- **Follows.** Kurama's catalogue lists the siblings that each CI tests against. Niten's entry there changes in a pull request of Kurama's own, after this one.

## N17. Keep Codex's saved memories out of the reviewer (accepted, issue #21)

- **Problem.** The reviewer's call keeps the user's Codex configuration, on purpose, for MCP tools and web search. With the memory feature on, Codex puts a summary of other sessions into the context before the reviewer's first action, and the new thread can later feed memory generation. An independent review then starts with what Codex remembers of other work.
- **Change.** The one argument list of stage, repair and final reviews passes `--disable memories` and `-c memories.generate_memories=false`. The first keeps the saved memory out of the call. The second keeps the thread out of later memory generation: with the feature switch alone the thread stays marked as a source. The user's configuration still applies; there is no `--ignore-user-config`.
- **Limits.** This covers Codex's automatic saved memories. Global instructions, files that the reviewer can read and MCP tools are as before. It erases no session history and no existing memory. Evidence, earlier reviews and the user's decisions, which Niten hands over on purpose, are untouched.
- **Check.** The argument test. For a new Codex CLI release: one turn against a local stand-in provider with a Codex home of its own that holds a planted memory, before and after the switches; compare the two requests and read how the thread is marked. Shogun's issue 24 is the same change there.
