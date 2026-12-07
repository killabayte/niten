# Niten: independent review and self-improvement design (round 1, Fable)

**Summary.** Niten's core is sound and small: private Git-tree snapshots, approvals bound to file content, a state machine that never advances on a failed call, and 13 tests that pass on Python 3.9.6 and against today's Shogun `main`. The Shogun contract holds at 41187ea, and nothing in Shogun's `improve/IDEAS.md` breaks it; four ideas there need a small matching step in Niten. I found ten improvements: nine with a reproduction or a code-level proof, one by reasoning only. The three that matter most for the delivered change are these: the reviewer judges test results that the executor typed and that nothing ties to the reviewed files; a `needs_input` round counts toward the user's "accept or keep fixing" question, so the question can come before the first fix; and a plan that is reviewed again mid-run makes the final review miss the earlier stages. For self-improvement I propose the same `improve/` folder and eight-step cycle as Shogun, with three differences that make it simpler: no blind judge, because a review verdict has an expected answer that a script can compare; the candidate's helper and reviewer prompt are run by path, so only `SKILL.md` steps stay unprovable before a merge; and the cycle implements its one change with Niten itself, so every cycle is also a real Niten run.

## Part A: ten improvements

**Basis.** I read both repositories (Niten c8ef9f8, Shogun 41187ea) and ran Niten's suite: 13 tests pass on Python 3.9.6, including the real handoff against Shogun 41187ea. Each scenario marked "reproduced" was run with the repository's own `niten.py`, a simulated `codex` and a stub Shogun in a scratch folder (path at the end). I made no model call, changed nothing in either repository and read no real run, so every statement about how often something happens is an estimate. Improvements 1 to 6 exist as a prototype on a scratch copy (84 lines added and 18 removed in `niten.py`, one line changed in `snapshot.py`); the 13 tests pass on it.

The order is: correctness of the delivered change (1 to 4), the user's time and cost (5 to 7), maintainability (8 to 10).

### 1. Let Niten run the stage's checks itself, and pin Astra's sandbox to read-only

- **Problem.** The proof that the checks pass is prose written by the party under review. `review` takes the executor's text from stdin as `checks_and_observations` (`niten.py:383`, `:514`). `SKILL.md:23` gives the reason: "the reviewer's sandbox often cannot run tests". The prompt then tells Astra to "rely on the executor's recorded commands and results" (`niten.py:44-45`). Nothing ties that text to the files under review: a test run made before the last edit, a mistyped result and a skipped suite all read the same. Separately, Niten passes no `--sandbox` (`niten.py:399-401`), while Shogun pins `--sandbox read-only` (`shogun.py:554`). Codex then decides from the user's configuration: with no `sandbox_mode` and a project that has a trust decision, it resolves to workspace-write, otherwise to read-only ([config_toml.rs#L912-L921](https://github.com/openai/codex/blob/main/codex-rs/config/src/config_toml.rs#L912-L921), [exec/src/lib.rs#L390-L394](https://github.com/openai/codex/blob/main/codex-rs/exec/src/lib.rs#L390-L394); the [documentation](https://learn.chatgpt.com/docs/non-interactive-mode) says only "By default, `codex exec` runs in a read-only sandbox"). I read this in the source and did not confirm it with a live call. So what the reviewer can do differs by machine and project, and where she can write, any file that she or her test run leaves in the repository voids the review after it was paid for (`niten.py:415-416`; reproduced with a provider that writes one file during the review).
- **Change.** One pull request for the helper: (1) `review RUN --stage N --check "CMD"`, repeatable. The helper runs each command in the first repository just before it takes the snapshot, and puts the command, exit code, duration and the last 4,000 characters of output into the packet as `checks_run_by_niten`. A failing or hanging check ends the call before Codex starts, unless `--despite-failed-checks` is given. (2) Add `--sandbox read-only` to the Codex call, with `NITEN_REVIEW_SANDBOX` as the override. (3) `SKILL.md:23`: replace the sentence "Record the exact test commands and their results, because..." with "Pass the stage's test commands to `review` with `--check`." The matching prompt sentence ("`checks_run_by_niten` holds commands the helper ran on exactly these files: treat them as observed; the executor's notes are claims") changes what Astra reads, so it goes through a cycle with seeded cases (Part B).
- **Effect and check.** Astra judges results that the helper observed on the reviewed files. A red suite costs no review call. A review behaves the same on every machine and cannot change the working tree. Prototype (about 30 lines): a failing check gives exit 2 and zero provider calls; a hanging check stops at the time limit; passing checks reach the packet with exit code and output; a check that writes a file does not void the review, the file is part of the reviewed patch; the reviewer's arguments hold `--sandbox read-only`; the 13 tests pass. These five become tests.
- **Cost.** 4 to 5 hours. Medium risk: in projects where Astra could write, she could also run the suite herself; `--check` replaces that with runs the helper observed, and the override keeps the old behaviour for a user who wants it.

### 2. Count only change requests toward the user's decision

- **Problem.** The counter that hands the decision to the user counts every round without an open critical finding, a `needs_input` round included (`niten.py:420-428`). Reproduced: round 1 returns `needs_input` ("Record the test command and its result."); round 2 is Astra's first real review and returns `revise` with one major finding; status is `ask_user`. The user is asked "Accept as is, or keep fixing?" before the executor has tried one fix. `README.md:50` promises the question after "Two review rounds without a critical problem, and Astra still asks for changes". A `needs_input` round judges nothing.
- **Change.** Count a round only when its decision is not `needs_input` (two lines at `niten.py:423-426`).
- **Effect and check.** A test: `needs_input, revise, revise` gives `needs_input, revise, ask_user`. Today it gives `needs_input, ask_user`. The prototype passes it, and `test_user_decides_after_two_calm_rounds` still passes.
- **Cost.** Half an hour. Low risk.

### 3. Keep the first snapshot when the plan is reviewed again mid-run

- **Problem.** Niten keys its records by plan version: a hash of Shogun's review ID and of `plan.md`, `task.md`, `context.md` and `settings.json` (`niten.py:76-79`, `:467-469`). Each version takes a new baseline when it starts (`niten.py:505-507`). Returning to Shogun in the middle of an execution is a designed path (`SKILL.md:17`, `:19`), and Shogun records every clarification in `context.md` and reviews the plan again (Shogun `SKILL.md:39`, `:46`). The new version's baseline then already holds the earlier stages' work, so the final review, which must "judge the entire plan, every stage" (`niten.py:29-30`), gets a patch without it. Reproduced: stage 1 approved; the plan is reviewed again; `status` says "No execution for this plan version"; after a new `start`, both stages and the final review are approved; status is `complete`, and the final patch holds the second stage's file but not the first's. `README.md:38` says the final review uses "the first snapshot".
- **Change.** On `start`, when the run already has another version with the same repositories, copy that version's private object stores and keep its first baseline as `origin`. The final review compares against `origin`. `status` reports `continues_earlier_plan_version`.
- **Effect and check.** A test: the reproduction above, expecting both files in the final patch. The prototype passes it. Stage reviews still start from the new version's baseline; the final review is the net.
- **Cost.** 3 hours. Low to medium risk: it copies Git objects between record folders.

### 4. Take the stage list from the plan's headings, and allow correcting it before the first review

- **Problem.** The executor types the stage list from its own reading of the plan (`SKILL.md:16`, `:18`; `--stage` is required, `niten.py:526`). The list is frozen at the first `start`: a second `start` with another list fails with "This run already has an execution. Use status to resume its original stages and repositories.", even before any review (`niten.py:498-500`; reproduced). Astra is told to "Flag skipped or combined plan stages" (`niten.py:31`), but nobody can fix that finding, because the list cannot change. Since 2026-12-04 Shogun's plan standard requires each stage "under a `## Stage N: <title>` heading with a distinct title" (`plan-standard.md:13`, commit 7c2d116, newer than the commit CI pins), so the helper can read the list itself.
- **Change.** `start` reads the `## Stage N: <title>` headings when they are numbered 1 to n, and uses them when `--stage` is absent. A `--stage` list of another length is refused unless `--own-stages` is given. A second `start` may replace the list while no review is recorded. `SKILL.md:18` gets shorter to match.
- **Effect and check.** Tests, all passed by the prototype: the headings are used; a `## Later` heading is not a stage; a combined list is refused; the list can be corrected before the first review; a plan without the headings still needs `--stage`.
- **Cost.** 2 hours. Low risk: plans without the headings work as today.

### 5. Keep every Shogun run of the project out of the snapshot

- **Problem.** The snapshot leaves out only the current run's folder (`snapshot.py:41`). Shogun creates no ignore file in a host project (Shogun `IDEAS.md` I2), so other runs under `.shogun/plans/` count as working files. Reproduced: (a) a second run created after `start` appears in the stage patch with its task, context and plan text, so another task's private text goes to the reviewer as part of the stage; (b) a change in another run while a review runs, for example a second Shogun session in the same project, voids the paid review with exit 2 and "The plan, evidence or repository changed during review" (`niten.py:415-416`); (c) when Shogun's I2 adds `.shogun/plans/.gitignore`, runs that existed at `start` appear as deleted files in executions in flight.
- **Change.** Leave out the run's parent folder, `.shogun/plans/`, instead of the run (`snapshot.py:41`, one line).
- **Effect and check.** A test: a sibling run that is created and changed during an execution appears in no patch and voids no review. The prototype passes it.
- **Cost.** 1 hour. Low risk. Merge it before Shogun's I2.

### 6. A commit must not reopen or void a review

- **Problem.** A snapshot is `{head, index, work}` (`snapshot.py:56-57`), and five places compare whole snapshots (`niten.py:140`, `:143`, `:368`, `:415`, `:446`). A commit or a `git add` changes `head` or `index` without changing a file. Reproduced: (a) the final review approves and status is `complete`; the user commits the approved files, as `SKILL.md:33` invites; status is `final_review` again, and `SKILL.md:32` then requires a second paid final review of identical files; (b) stage 1, committed after its approval, appears again in stage 2's patch under "Staged files". By the same comparison, not run: a commit while Astra works voids her review (`niten.py:415`), and `accept` fails after a commit (`niten.py:446`).
- **Change.** Compare the `work` trees only, in one function used at the five places. In `write_patch`, write the "Staged files" section only when something is staged that is not committed.
- **Effect and check.** Tests: a commit after the final approval leaves `complete`; an edit after it reopens the final review. The prototype of the comparison passes both. The `write_patch` part is not prototyped.
- **Cost.** 2 hours. Low to medium risk: it changes what "the same files" means.

### 7. Keep a review the user paid for, and count every call

- **Problem.** A completed Codex answer is dropped when the files changed during the review (`niten.py:415-416`), or when the verdict cannot be applied: an unknown resolved ID, a duplicate ID, a severity changed in place (`niten.py:173`, `:177`, `:181`). `response.json` stays in its folder, but `history` does not list it, the executor never sees the feedback, and `stats` reads only `history` (`niten.py:320-328`). Reproduced: after a voided review `stats` shows 0 calls and no tokens, while `progress.jsonl` holds them; after two verdicts that could not be applied, `stats` shows 1 call for 3 review folders; a mistyped ID in `resolved` ("M-1" for "M1") costs a whole review. Shogun lists the same problem as I7.
- **Change.** (1) `stats` counts every finished attempt folder and prints "not used: n calls". (2) When the files changed during the review, return status `stale_review` with the verdict's feedback and findings as advice; the ledger and the round counter stay as they were.
- **Effect and check.** Tests: after a voided review, `stats` shows the call and its tokens, `status` shows `stale_review` with the feedback, and the stage is still pending.
- **Cost.** 2 to 3 hours. Low risk.

### 8. Make each run a record a cycle can use

- **Problem.** The improvement cycle needs three facts that no run holds. Which skill text produced a review: `session.json` has no version and no time (`niten.py:505-507`). Which files were reviewed: `request.json` holds no snapshot (`niten.py:381-385`), and the snapshot of a rejected round lives only in `last` until the next round overwrites it (`niten.py:429`), so a recorded review cannot be replayed. What happened to the change after delivery: nothing asks. Declined backlog proposals leave no trace either (`SKILL.md:38`).
- **Change.** Helper: write `record.json` beside each `request.json`, with `skill` (12 hex digits of a SHA-256 over the skill's files), a UTC time, the Codex version, and the `base` and `now` snapshots. `SKILL.md` step 4: when the user returns to a delivered run, ask once how it went and write `RUN/niten/delivery.md` with `Outcome: merged as delivered | fixed after delivery | dropped` and one line on what had to be fixed. Shogun's I6 plans the same question for `feedback.md`: the two skills should ask once and write in one place.
- **Effect and check.** A test: the record has the four fields, and a `git diff` of its two `work` trees reproduces `changes.patch`. Cycle step 2 loses its two "ask the owner" rows.
- **Cost.** 3 hours, as two pull requests. Low risk.

### 9. Test the Shogun that users install, and Python 3.9

- **Problem.** CI checks the handoff against Shogun cf2742b (`ci.yml:20`). Users install Shogun `main`, today 42 commits ahead. The one contract test is skipped without a failure when no Shogun is found (`tests/test_niten.py:351`), so a suite of 12 tests is green. It covers `init`, a draft, `review` and `start`, but no registered source and no `needs_input` reply (`tests/test_niten.py:352-368`). CI runs Python 3.12 only (`ci.yml:15`); the README promises 3.9 (`README.md:11`), which is what macOS ships, and `Path.is_relative_to` (`niten.py:90`, `snapshot.py:41`) needs exactly 3.9.
- **Change.** Pin 41187ea. Run the job on Python 3.9 and 3.12. Add a second job against Shogun `main` that does not block a merge and also runs weekly. Fail in CI when the handoff test is skipped. Extend that test with one `init --source` and one `needs_input`.
- **Effect and check.** The CI page shows the jobs. A Shogun change that breaks the handoff shows up within a week, not at a user's desk.
- **Cost.** 1 to 2 hours. No risk for users.

### 10. Drop the tool-specific examples from the severity rule

- **Problem.** The rule that caps severity ends with examples: "Unlikely misuse that the plan's non-goals leave out is low at most, for example hand-edited internal files, concurrent runs or edits during a run." (`niten.py:38-40`). The examples come from the skill's own development. In a user's project, concurrent runs can be the intended use (a worker, a sync job), and the examples sit in the sentence that decides whether a finding must be fixed. Shogun's rule has no examples (`shogun.py:79-80`). This is reasoning: I read no real run, and no case shows a wrong rating yet.
- **Change.** Delete the examples (12 words).
- **Effect and check.** A seeded case whose plan delivers a concurrent worker. Under both versions, the flawed twin (a race) must get `revise` with an in-plan major or critical finding, and the sound twin, which invites a remark about hand-edited files, must be approved. If the baseline already passes both, record the idea as not needed.
- **Cost.** Half an hour and about 4 review calls, once the cases exist. Medium risk, because it is wording. It is the natural first real cycle.

**Suggested order.** 2, 5 and 6 first (small, proven by tests), then 1, 4, 3, 7, 9, 8, then the seeded cases, then 10 and the prompt sentence of 1.

### The Shogun contract

Today's Shogun `main` (41187ea) meets everything Niten expects. Evidence: all 13 tests pass with `NITEN_TEST_SHOGUN` set to that commit's helper, `test_real_shogun_handoff` included. I also drove the real helper in a scratch project with a simulated `codex`: `init --source` with one file outside and one inside the repository, then Niten's `start` against Shogun's `draft`, `needs_input` and `reviewed` states. Niten handled each as designed.

| Niten expects | Niten | Shogun 41187ea |
| --- | --- | --- |
| A run at `.shogun/plans/<id>/` with `state.json` | `niten.py:465` | holds (`shogun.py:194-205`) |
| `plan.md`, `task.md`, `context.md`, `settings.json`, and `review.id` in `state.json` | `niten.py:76-79` | holds (`shogun.py:203-204`, `:864`) |
| `shogun.py status RUN` prints JSON with `status` (`reviewed` when ready) and `requests` or `feedback` | `niten.py:124-130` | holds (`shogun.py:707-726`) |
| The helper at `<config>/skills/shogun/shogun.py` | `niten.py:120-121` | holds |
| `sources/` holds files or links | `niten.py:85-95` | holds (`shogun.py:165-170`) |

Nothing in Shogun's `improve/IDEAS.md` breaks Niten. I1, I4, I5, I7, I9 and I10 do not touch the five points: I9 adds a status key that Niten ignores, and I7 turns a stale review into `draft`, which Niten already answers with "Continue in Shogun". Four ideas need a matching step:

- **I2** (`.shogun/plans/.gitignore`). New executions are fine: Niten reads the run from disk and already handles an ignored run folder (`tests/test_niten.py:298`). In executions in flight, sibling runs appear as deleted files (reproduced). Improvement 5 removes this; merge it first.
- **I3** (a `## Later` section). An executor may list it as a stage, and Astra is told to flag skipped stages. Improvement 4 reads only `## Stage N:` headings. I3's rule that one check per stage fails before the stage and passes after it fits `--check` in improvement 1.
- **I6** (`Outcome:` in `feedback.md`). That file is outside Niten's plan version, so no execution loses its records. Written to `context.md` instead, it would orphan every running execution (improvement 3). Its `~/.shogun/runs.log` would give Niten's cycle the list of runs. The outcome question overlaps improvement 8.
- **I8** (a consult request blocks readiness). `status` can turn from `reviewed` to `needs_input`. Niten asks Shogun only at the first `start` of a plan version (`niten.py:482-484`), so a running execution does not notice. Not a break; worth a note in `IDEAS.md`.

One shared watch: `TOOL_ITEMS` is copied from Shogun and pinned to Codex 0.167.0 (`niten.py:21-22`). Codex `main` still uses these item types ([exec_events.rs](https://github.com/openai/codex/blob/main/codex-rs/exec/src/exec_events.rs#L107-L133)).

### What works well and should stay

- Snapshots are private Git trees, built with a temporary index and a private object store (`snapshot.py:21-25`, `:44-55`). The user's index, history and files are never touched, and untracked files are included.
- Approvals are bound to content: an edit after the final approval reopens the final review, and an edit after a stage approval goes into the next review and clears the carry-forward flag (`tests/test_niten.py:137`, `:250`).
- State fails closed: a failed, malformed or stale answer never advances a stage (`niten.py:402-416`), every state write is atomic (`niten.py:67-73`), and one lock guards each execution (`niten.py:489-493`).
- The progress log holds event types and counters, never content (`niten.py:253-277`), and `progress` and `stats` read without the lock (`niten.py:548-555`).
- The user's decision is recorded in their words and passed to later reviews, so Astra does not reopen it (`niten.py:449-450`, `:56-57`).
- Review packets are economical: identical diffs once (`snapshot.py:70-71`), the patch since the last review on a repair round (`niten.py:387-390`), the carry-forward flag for one-stage plans (`niten.py:392-394`).
- The severity rule and "no new test per finding" (`niten.py:38-42`) keep rounds short. Keep the rule; drop only its examples.
- `SKILL.md` is 38 lines, with fixed report shapes in plain words.
- 640 lines of helper code without dependencies, tests on real Git with a simulated provider, and one test against the real Shogun.

### Smaller ideas

- Repair a verdict that cannot be applied in the same Codex session (`codex exec resume` accepts `--output-schema` and `-o`). Reproduced need: Astra approves a fix without listing the finding under `resolved`, and the user is asked to accept a concern whose feedback reads "The fix is correct. Approved."
- `progress` reports `running_or_interrupted` (`niten.py:295`). A probe of the run lock would tell the two apart.
- Every `status`, `review` and `accept` hashes the whole tree, `review` twice. Measured: 0.85 s for 5,000 files (78 MB), 7 s for 40,000 files (625 MB). Seed the temporary index from the real one.
- Pre-approve the helper with `allowed-tools` in the frontmatter ([skills documentation](https://code.claude.com/docs/en/skills)), so that helper calls do not prompt.
- Record declined backlog proposals, so that a cycle can count proposals that were noise.
- A plain message when `codex` is not installed.
- Review repair rounds at `high`. Measure with the seeded cases first.
- Later, a live session on the candidate: `claude --plugin-dir ../niten-cycle-N` should load it as `/niten-cycle-N:niten`, because the repository root already has the plugin layout and the manifest is optional ([reference](https://code.claude.com/docs/en/plugins/manifest-reference)). Not tried. [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) needs a manifest.
- Watch: `--bare` may become the default for `claude -p` ([headless documentation](https://code.claude.com/docs/en/headless)).
- Drop the hook migration from `install.sh` when the previous release is out of use.

## Part B: a self-improvement cycle for Niten

Shogun's design fits Niten in its shape: the same folder, the same eight steps, the same rules about worktrees, privacy and the ledger. What differs is the proof, and a few facts about where Niten keeps things. Each difference is named below with its reason.

### 1. Signals

Runs are in `<project>/.shogun/plans/<id>/niten/<version>/`. No index lists them, so the owner names the projects (Shogun's I6 would add `~/.shogun/runs.log`).

| Signal | Where it is today | Gap |
| --- | --- | --- |
| Rounds per stage, verdicts, findings | `session.json` `history`, then `reviews/<stage>-*/response.json`; the packet in `request.json`; the patch in `changes.patch` | none |
| Open points the user accepted | `session.json` `accepted`: the scope, the user's note, Astra's feedback, the finding IDs (`niten.py:449-450`) | none |
| Defects that escaped a stage review | In-plan critical or major findings first opened in a `final-*` review | found by reading |
| Findings Astra withdrew | `resolved[].reason` in later verdicts | none |
| Lost, failed and voided calls | Review folders that `history` does not list; the last line of `progress.jsonl` (`exit`, `answered`) | `stats` does not count them (improvement 7) |
| Time, actions, tokens | `niten.py stats RUN --json` | applied calls only |
| Plan changed mid-run | More than one folder under `RUN/niten/` (`plan_versions` in `stats`) | none |
| Backlog proposals | `backlog_candidates` in `status`; created tickets in `RUN/niten/backlog.md` (`SKILL.md:38`) | declined ones leave no trace |
| What happened to the delivered change | Nowhere | ask the owner, until improvement 8 |
| Skill version behind a review | Nowhere; times in `progress.jsonl` against `git log` | until improvement 8 |
| Whether the executor followed `SKILL.md` | The Claude Code session, outside the run | the owner's note stands in |

The strongest signal is the outcome: a change that needed a fix after two reviews approved it. It is also the one signal no file holds today.

### 2. Proof

Niten's product is a verdict and a state machine, not prose. That allows cheaper proof than Shogun's blind comparison of plans. Four instruments, cheapest first:

1. **Offline tests** (exist). They prove helper code. A change to helper code needs a test that fails on `main` and passes on the candidate.
2. **Seeded review cases** (to build, about 6 hours and 12 calls to calibrate). A case is an invented small repository with a reviewed plan, in two variants: `sound` meets the plan, `flawed` holds one planted defect. Both carry the same executor notes, so the verdict must come from the code. `replay.py` builds each variant in a temporary repository with a stub Shogun, as the tests do, and sends it through one version's `niten.py review` with the real reviewer. `expect/<case>.json` holds the expected decision and, for the flawed variant, the scope, the lowest severity and a pattern that the finding must match. A script compares; nobody judges. Start with three cases: a criterion the code breaks while the notes say that the tests pass; a race in a plan that delivers a concurrent worker, whose sound twin invites a remark about hand-edited files; a stage whose deliverable is missing. One case costs two calls for each version.
3. **Niten's own review of the candidate.** The cycle implements its change in a worktree with the installed Niten, so Astra reviews the stage and the full change. I checked that this works: with the run in the main clone and `--repo` set to a linked worktree, the patch holds the worktree's files only, and Astra's working folder is the worktree.
4. **A field check.** For `SKILL.md` steps nothing runs before the merge: a `/niten` session uses the installed skill, which is the baseline. Such a change is recorded as `unproven` with a figure to check on later runs, and a failed check is the next cycle's first cause.

Can this reject a bad change? A prompt edit that makes Astra approve everything fails every flawed variant. One that makes her nitpick fails a sound variant. A helper regression fails a test. A harmful `SKILL.md` step is caught only after the merge, by its field check; that is the honest limit, and it is the same in Shogun.

Not in the first version, with reasons:

- **A blind judge.** A verdict has an expected answer. There is no `judge.md`.
- **A replay of recorded reviews.** Today a run does not record which files a review saw (improvement 8). After that, a replay is a private way to diagnose, never a published proof, because it sends another project's code to the reviewer again.
- **A live sample task.** An executor session takes 30 to 60 minutes, varies from run to run, and runs the installed skill. The `--plugin-dir` route in "Smaller ideas" may change that; it is not tried.

### 3. The cycle, guardrails, memory, cadence and cost

The same as Shogun's `improve/README.md`: one change and one pull request per cycle; evidence before ideas; every tracked change in a worktree; step 1 syncs `main` and reconciles earlier pull requests; two independent diagnoses; a written prediction with a result that would disprove it; one rewrite; a records-only branch for a cycle without a candidate; the privacy check before every commit and push; at most 30 model calls; `LEDGER.md` and `IDEAS.md` as the memory.

What changes for Niten:

| Shogun | Niten | Why |
| --- | --- | --- |
| Blind comparison of plans, judged by Astra | Seeded cases with expected verdicts, compared by a script | A verdict is structured; a plan is prose. |
| The eval kit exists | The kit is built by the first cycle that changes what Astra reads | Helper fixes need only tests, and most of Part A is helper code. |
| Astra reads the diff through `consult` | Niten's final review in the worktree, with `consult` as the fallback | The cycle then also exercises the product. |
| The installed link makes every fresh session run the baseline | Only `SKILL.md` steps are affected | The helper and the prompt are run by path. |
| Runs hold tasks, plans and sources | Runs also hold other projects' code and patches | The privacy rule names them, and repository names go into `ids.txt`. |
| `stats` is the safe read | `stats` and `progress` are; `status` is not | `status` takes the lock and writes a snapshot into the run. |
| A rating in `feedback.md` | No rating; the outcome comes from the owner | Nothing asks for it yet (improvement 8). |
| `make test` | The suite with `NITEN_TEST_SHOGUN` set; a skipped test is a failure | The contract test skips when no Shogun is found. |
| `.gitignore` already has `.shogun/` and `improve/private/` | Add both in the first pull request | Niten's `.gitignore` has neither. |
| 2,312 words | 1,559 words (`SKILL.md` 1,038, `PROMPT` 521) at c8ef9f8 | Counted with the command in step 1. |
| Fixed: the core test | Fixed: the severity rule, the user's decision after two calm rounds, no commit, push or ticket without the user's word, the default models and efforts | These are the owner's rules. |

One more reason for the worktree rule: Claude Code watches skill folders and reloads changed files ([skills documentation](https://code.claude.com/docs/en/skills)), so a checkout in the clone changes Niten in every open session, mid-run.

Cadence: after five new completed runs, or at once on one of the triggers in the draft; otherwise wait two weeks. Cost: 4 to 6 Codex calls for a helper fix, 10 to 25 with cases, one to three hours of waiting, about 15 minutes of the owner's time.

### 4. The folder

```text
improve/
  README.md            the cycle, step by step: the model-facing document below
  IDEAS.md             the backlog: Part A as N1 to N10, the smaller ideas, the watches; status and reopen condition
  LEDGER.md            one entry per cycle, appended and never edited; the entry format is at its top
  cases/               invented review cases: <name>/{task.md, context.md, plan.md, evidence.md, base/, sound/, flawed/}
  expect/              <name>.json: the expected verdict for each variant, apart from the case so that a copy of a case never carries its answer
  replay.py            runs every case through one version's `niten.py review`
  research/cycle-0/    the expert reviews behind this folder
  private/             ignored by Git: cases.md, ids.txt, results/
.claude/skills/improve-niten/SKILL.md   "Read `improve/README.md` in this repository and follow it. $ARGUMENTS"
.gitignore             add `.shogun/` and `improve/private/`
tests/test_replay.py   an offline test of `replay.py` with a simulated provider
```

The first pull request adds `README.md`, `IDEAS.md`, `LEDGER.md` with a cycle 0 entry, `research/cycle-0/`, the project skill and the two `.gitignore` lines. `cases/`, `expect/`, `replay.py` and its test come with the first cycle that needs them.

The ledger entry, adapted from Shogun's:

```markdown
## Cycle N, YYYY-MM-DD: <the change in a few words> (merged | discarded | inconclusive | no change)
Evidence: skill <commit>; <n> runs read, <n> completed; <n> stages, <n> approved at the first review, <n> accepted with open points; <n> defects first found by a final review; ideas used: <IDs>.
Earlier cycles: cycle <n> (#<pull request>) merged | discarded (<the owner's reason>) | inconclusive; field check: <figure> was <x>, is now <y>.
Cause: <your words>, seen in <n> runs.
Change: <files, one sentence>. Words the models read: <before> -> <after>.
Prediction: <test, case or figure; direction; what must not get worse; what would disprove it>.
Proof: <test name; replay labels and verdicts; Niten's final review>.
Result: <prediction true or false; decision>.
Calls: <n> Codex.
Field check to do: after <n> runs on the new version, expect <figure> to be <y>.
```

### Draft of `improve/README.md`

It stands alone. It has 1,511 words of prose, 1,621 with the commands. Every command block passes `bash -n` and `zsh -n`; the word-count command prints 1,559 in both shells; the privacy check returns 1 when clean, 0 on a match and 2 when the list cannot be read, with the system `grep` in both shells.

````markdown
# Improve Niten

Read this when the owner asks you to run the Niten improvement cycle. One cycle turns evidence into one small, reviewed change to the skill, or into a recorded decision to change nothing. Astra checks the work. Only the owner merges.

`IDEAS.md` is the backlog. `LEDGER.md` records every cycle and is never edited. `cases/`, `expect/` and `replay.py` are invented review cases, their expected verdicts and their runner. Git ignores `private/`.

## Rules

- **One cycle, one change, one pull request.**
- **Evidence first.** A defect needs a failing test or a reproduction. A wording change needs the same cause in two runs, or one run and the owner's note.
- **Never check out a branch in this clone.** The installed skill is a link to `skills/niten` here, and Claude Code reloads changed skill files: a checkout changes Niten in every open session. Make every tracked change in a worktree, the ledger and `IDEAS.md` included. Here, write only to `improve/private/` and `.shogun/`.
- **Private stays private.** Runs hold other projects' code, patches, plans and reviews. Copy nothing from a run or from `improve/private/` into a tracked file, commit message, branch name or pull request text. Use your own words and counts. Cases are invented.
- **Read runs, never operate them.** `niten.py stats RUN --json` and `progress RUN` only read. `start`, `status`, `review` and `accept` lock the run and write to it.
- **The owner's rules are fixed:** a finding is critical or major only when it breaks the intended use or misleads the user; the user decides after two calm rounds; no commit, push or ticket without the user's word; the default models and efforts.
- **The skill does not grow.** The models read `SKILL.md` and `PROMPT` in `niten.py`: 1,559 words at commit c8ef9f8. Added words replace as many, unless the owner allows more.
- **At most 30 model calls,** failed ones included. At 30, record `inconclusive`.

## The cycle

In the commands, replace `N` with the cycle number and `NAME` with a short name.

### 1. Sync and reconcile

With `main` checked out and a clean tree:

```sh
git fetch origin && git pull --ff-only && git rev-parse main origin/main
gh pr list --state all --limit 1000 --json number,state,headRefName
git worktree list
```

The two commits must be equal; if not, ask the owner. Cycle branches start with `improve/cycle-N-`. An open cycle pull request comes first: ask the owner to merge or close it, and stop. A closed, unmerged one that the ledger does not name: ask why, name it `discarded` in this cycle's entry, and mark its idea `rejected N` with a reopen condition. A cycle worktree without a pull request: continue it, or name it `inconclusive`. Remove finished worktrees. This cycle's number is one above the highest in the ledger and the branches. Read `LEDGER.md` and `IDEAS.md`.

Run the tests against the installed Shogun, and count the words. A skipped test is a failure.

```sh
NITEN_TEST_SHOGUN="$HOME/.claude/skills/shogun/shogun.py" python3 -m unittest discover -s tests
python3 -c 'import re,pathlib as p;d=p.Path("skills/niten");q=chr(34)*3;t=(d/"SKILL.md").read_text()+re.search("PROMPT = "+q+"(.*?)"+q,(d/"scripts/niten.py").read_text(),re.S).group(1);print(len(t.split()))'
```

### 2. Collect

Ask the owner which projects to read. Records are in `<project>/.shogun/plans/<id>/niten/<version>/`. Write `improve/private/cases.md` every cycle, even with `0 runs`: one entry per new run.

| Signal | Where |
| --- | --- |
| Rounds per stage | `session.json` `history`: one `reviews/<stage>-*/response.json` per completed review |
| Defects that escaped a stage | In-plan critical or major findings first opened in a `final-*` review |
| Findings Astra withdrew | `resolved[].reason` in later verdicts |
| Open points the user accepted | `session.json` `accepted` |
| Lost calls | Review folders missing from `history`; `progress.jsonl` ends with `exit` and `answered` |
| Time, actions, tokens | `stats RUN --json` |
| What happened to the change | The owner: merged as delivered, fixed after delivery, or dropped |
| Skill version | Times in `progress.jsonl` against `git log` |

Put run IDs, project names and repository names in `improve/private/ids.txt`, one per line, no blank lines; create it empty when no run was read. Do the field checks that earlier ledger entries ask for. A merged change whose check failed comes first: repair or revert it.

Stop with `no change` when all hold: no field check failed, no change was fixed after delivery, no defect escaped a stage twice, no complaint or lost call came twice, the tests pass, and no open idea has a reproduction. Record that with steps 7 and 8.

### 3. Diagnose twice

Open a Shogun run in this clone: "Cycle N: improve Niten from the collected cases". Register `improve/private/cases.md` and `improve/IDEAS.md` as sources. Ask Astra with `consult`:

> Name at most three causes in the skill that explain the most cases, each with its cases, the responsible text or code (file and line) and the smallest change. List the cases the skill could not have prevented.

Write your own answer before you read hers. Keep a cause that both named, or that one proved to the other. Name its part: helper code, what Astra reads (`PROMPT`, the request, the verdict schema), `SKILL.md` steps, the cases, or not the skill.

### 4. Pick one change and predict

Take the cause with the most evidence and the smallest fix. Prefer deleting or sharpening a rule to adding one. Write a one-page plan in the run: the cause and its count, the change, the prediction (which test, case or figure moves, which way, and what must not get worse), one result that would disprove it, the proof from step 6, and the expected calls. For a `SKILL.md` step, a field check on later runs is a valid prediction. For anything else that no test, case or figure can show, building that check is this cycle's change. Get the plan `reviewed`, show the owner the card, and wait for "go".

### 5. Write the candidate

```sh
git worktree add ../niten-cycle-N -b improve/cycle-N-NAME origin/main
```

Implement the plan there with Niten itself: `start RUN --repo ../niten-cycle-N`. State a rule as a principle with its reason; never name a case or a real run in the skill.

### 6. Prove it

| What changed | Proof |
| --- | --- |
| Helper code | A test that fails on `main` and passes on the candidate, and the whole suite. |
| What Astra reads | The suite, and every case through both versions, as below. Until `replay.py` exists, building it is the cycle. |
| `SKILL.md` steps | The suite. A `/niten` session runs the installed skill, not the candidate, so it proves nothing. Write `unproven` and set a field check. |
| `cases/`, `expect/`, `replay.py` | The owner reads the change, and two runs of `main` agree on every case. Never together with a change to the skill. |

```sh
python3 improve/replay.py --skill skills/niten --label "base-$(git rev-parse --short main)"
python3 improve/replay.py --skill ../niten-cycle-N/skills/niten --label cand-N
```

`replay.py` builds each case in a temporary repository, sends its sound and its flawed variant through that version's `niten.py review` with the real reviewer, and prints the expected and actual verdict, time and tokens. Reuse a baseline label while `main` and the cases are unchanged. A variant that contradicts its expectation runs once more and counts only if it repeats.

Promote only when all hold:

- The proof that the table names for this change succeeded.
- The prediction came true, and the result that would disprove it did not happen. For `unproven`, the field check tests it after the merge.
- Where cases ran: every flawed variant got `revise` with the expected finding, every sound variant was approved, and tokens grew by at most a quarter unless the plan said so.
- Niten's final review in the worktree ended `complete`, and the owner accepted no open point. If Niten cannot run, ask Astra with `consult` to read the diff between the base and the candidate, with both full commit IDs in the question.

You may rewrite the candidate once. Then promote or discard.

### 7. Record

Add one entry at the end of `LEDGER.md`, in its format, and update `IDEAS.md`. For a promoted candidate, do it in its worktree and write `merged`: the entry reaches `main` only if the owner merges. Otherwise use a branch that cannot carry the candidate:

```sh
git worktree add ../niten-cycle-N-records -b improve/cycle-N-records origin/main
```

### 8. Hand over

Before every commit and every push, search what will be published. In the worktree:

```sh
ids="$(git worktree list --porcelain | sed -n '1s/^worktree //p')/improve/private/ids.txt"
{ git diff --cached; git diff origin/main...HEAD; git log origin/main..HEAD; git branch --show-current; } | grep -n -i -F -f "$ids"
```

No output and exit code 1 mean clean. Exit code 2 means the list could not be read: the check failed. Read the same text for copied wording, and check the pull request text the same way. A records-only pull request must list only `improve/LEDGER.md` and `improve/IDEAS.md` in `git diff --name-only origin/main...HEAD`. Open the pull request; its text holds only what a ledger entry may hold. Show the owner the change, the decisive evidence, the calls spent and Astra's remaining objections.

## When to run a cycle, and what it costs

Run a cycle after five new completed runs, or at once when a delivered change needed a fix that both reviews missed, a field check failed, the same complaint came twice, a new Claude Code or Codex release breaks the tests or a live review, or the owner asks. Otherwise wait two weeks.

A helper fix takes 4 to 6 Codex calls. A change to what Astra reads adds two calls per case and version. Expect 10 to 25 calls, one to three hours of waiting, and 15 minutes of the owner's time.
````

**Reproductions.** They ran in a scratch folder that was not kept: `lab.py` is the harness, `exp1.py` to `exp9.py` are the scenarios, `patch_proto.py` and `patch_proto2.py` build the prototype in `proto/`, and `draft-README.md` is the draft above. Set `LAB_NITEN` to the prototype's `niten.py` to run a scenario against it. The folder is scratch space and may be cleaned up.
