# Improve Niten

Read this when the owner asks you to run the Niten improvement cycle. One cycle turns evidence into one small, reviewed change to the skill, or into a recorded decision to change nothing. You do the work in a Claude Code session in this repository. Astra checks it independently. The owner decides what is merged.

The folder holds:

- `README.md`: this cycle, step by step.
- `IDEAS.md`: the backlog. One entry per idea, with its evidence, status and, for a rejected idea, what would reopen it.
- `LEDGER.md`: one entry per cycle, appended and never edited.
- `research/`: expert reviews behind a cycle. Cycle 0 holds the reviews that produced N1 to N10.
- `private/`: ignored by Git. Notes about real runs stay here.
- `cases/`, `expect/` and `replay.py`: invented cases, what each of them expects, and their runner.

## Rules for every cycle

- **One cycle, one change, one pull request.** You open it. Only the owner merges it.
- **Evidence before ideas.** A defect needs a failing test or a reproduction. A wording change needs the same cause in two runs, or in one run and a note from the owner. An `IDEAS.md` entry with a reproduction counts.
- **Never check out a branch in this clone.** The installed skill is usually a link to `skills/niten` here, and Claude Code reloads changed skill files, so a checkout changes Niten in every open session. Make every tracked change in a worktree, the ledger and `IDEAS.md` included. In this clone, write only to the ignored folders `improve/private/` and `.shogun/`.
- **Private stays private.** Runs hold other projects' code, patches, plans and reviews. Copy nothing from a run or from `improve/private/` into anything that Git or GitHub publishes: a tracked file, a commit message, a branch name, or the title, text and comments of a pull request. Write causes in your own words and give counts. Review cases are invented.
- **Read the runs you collect, never operate them.** `niten.py stats RUN --json` and `niten.py progress RUN` only read. `start`, `status`, `review` and `accept` take the run lock and write to the run, and Shogun's `status` can finish a pending draft. The cycle's own run in `.shogun/` is the exception.
- **The owner's rules are fixed.** A finding is critical or major only when it breaks the intended use of what the plan delivers or misleads the user. The user decides after two review rounds without a critical problem. Niten makes no commit, push or ticket without the user's word, keeps the user's edits and index, keeps the stages in order and ends with a review of the whole change. The default models and efforts stay. The owner changes these outside a cycle.
- **The skill does not grow.** The models read `SKILL.md` and the `PROMPT` string in `niten.py`: 1,559 words at commit 778ab61. A change that adds words removes as many, unless the owner allows more. Count them with the command in step 1.
- **At most 25 external model calls.** Count every Codex call and every `claude -p` call, including failed attempts and retries. At 25, stop and record the cycle as `inconclusive`.
- **If a step needs a tool that does not exist, stop and tell the owner.** Building the tool is a cycle of its own.

## The cycle

In the commands, replace `N` with the cycle number and `NAME` with a short name.

### 1. Bring the memory up to date

The memory and the installed skill both live on `main`. With `main` checked out and a clean tree, run `git fetch origin` and `git pull --ff-only`. Then `git rev-parse main origin/main` must print the same commit twice; if local `main` has commits of its own, stop and ask the owner. Read `LEDGER.md` and `IDEAS.md`.

Reconcile earlier cycles. A cycle's branch starts with `improve/cycle-`, and the number after `cycle-` is the cycle number.

- **An open pull request:** run `gh pr list --state open --limit 1000 --json number,headRefName`. If any cycle branch is listed, stop and ask the owner to merge or close it, even when the ledger names that cycle.
- **A pull request closed without a merge:** run `gh pr list --state all --limit 1000 --json number,state,headRefName` and take the cycle branches in state `CLOSED` whose pull request number the ledger does not name yet. Ask the owner why each was closed. Name the cycle and its pull request number as `discarded` in this cycle's entry, with the owner's reason, and mark its idea `rejected N` with the reopen condition. Because the ledger then names that number, no later cycle applies it again. Merged pull requests already have their own entry.
- **A worktree with no pull request** (`git worktree list`): that cycle stopped half-way. Continue it, or name it as `inconclusive` in this cycle's entry.

This cycle's number is one more than the highest cycle number in the ledger and in those branches. Remove the worktrees of merged and closed cycles. Do not propose an idea marked `rejected` unless its reopen condition is now true.

Run the tests against the installed Shogun, and count the words. A skipped test is a failure.

```sh
NITEN_TEST_SHOGUN="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/shogun/shogun.py" python3 -m unittest discover -s tests
python3 -c 'import re,pathlib as p;d=p.Path("skills/niten");q=chr(34)*3;t=(d/"SKILL.md").read_text()+re.search("PROMPT = "+q+"(.*?)"+q,(d/"scripts/niten.py").read_text(),re.S).group(1);print(len(t.split()))'
```

### 2. Collect

Ask the owner which projects to read. Niten's records are in `<project>/.shogun/plans/<id>/niten/<version>/`. Check that `git check-ignore improve/private/x` prints a path before you write there.

Create `improve/private/cases.md` in every cycle, even when it says `0 selected runs`. For each selected run made since the last cycle, write one entry in your own words:

| Signal | Where it is |
| --- | --- |
| What happened to the change after delivery | The owner: merged as delivered, fixed after delivery, rolled back or dropped, with the CI result for the delivered commit when there is one. Write `unknown` without evidence. It is the strongest signal. |
| Defects that a stage review missed | In-plan critical or major findings first opened in a `reviews/final-*/response.json`. |
| Rounds per stage | `session.json` `history`: one `reviews/<stage>-*/response.json` per applied review. |
| Findings Astra withdrew | `resolved[].reason` in later verdicts. |
| Open points the user accepted | `session.json` `accepted`. `details` holds the text of each finding and the review that gave it. A record of an earlier release has only the IDs: follow them into earlier responses. A user acceptance is a lead to investigate, not a defect. |
| Lost and failed calls | Review folders that `history` does not list, and the last line of each `progress.jsonl` (`exit`, `answered`). |
| Time, actions, tokens | `stats RUN --json`. It counts applied reviews only (`IDEAS.md` N8). |
| Plan changed mid-run | More than one folder under `RUN/niten/`. |
| Backlog proposals | Critical or major findings with `scope` `outside_plan`, in the applied verdicts and in `session.json` `open`; created tickets in `RUN/niten/backlog.md`. A proposal the user declined leaves no trace, so write the user's decision as `unknown` unless a ticket exists. |
| Skill version | `unknown`, unless the owner knows which commit was installed at the time. A time in `progress.jsonl` does not show it (`IDEAS.md` N9). Leave runs with an unknown version out of field checks for a particular version. |

Keep the run IDs, project names and repository names in `improve/private/ids.txt`, one per line, no blank lines. Create it empty when no run was selected, and note its absolute path: the check in step 8 runs in a worktree, which has no copy.

Do the field checks that earlier ledger entries ask for. A merged change whose field check failed is the first cause to consider: repair it or revert it. A rollback or a defect that escaped both reviews outweighs any count of rounds or minutes.

Stop with `no change` when all of these are true: no field check failed, no delivered change needed a fix that the reviews missed, no defect escaped a stage review twice, no complaint or lost call came twice, the tests pass, and no open `IDEAS.md` entry has a reproduction. Record it with steps 7 and 8.

### 3. Diagnose twice

Open a Shogun run in this clone with the task "Cycle N: improve Niten from the collected cases". Register `improve/private/cases.md` and `improve/IDEAS.md` as sources. The run itself lives in `.shogun/`, which this repository ignores.

Before you write your own diagnosis, ask Astra with `consult`:

> Read the registered cases and ideas, and the skill files. Name at most three causes in the skill that explain the most cases. For each, give the cases, the responsible text or code with file and line, and the smallest change. List the cases that the skill could not have prevented.

Write your own answer to the same question while Astra works. Then compare. Keep a cause when both of you named it, or when one shows the other the evidence and the other agrees. Name the part it belongs to: helper code, what Astra reads (`PROMPT`, the request, the verdict schema), `SKILL.md` steps, the review cases, or "not the skill".

### 4. Pick one change and predict its effect

Choose the cause with the most evidence behind it and the smallest fix. Prefer to delete or sharpen a rule over adding one. Write a one-page plan in the run. It states:

- the cause in your own words, and its count;
- the change, and what it serves: the correctness of the delivered change, the user's time or cost, or privacy;
- **the prediction:** which test, review case or figure will change, in which direction, and what must not get worse;
- one result that would prove the prediction wrong;
- the proof, from the table in step 6, and the expected number of calls.

If nothing the cycle can run would show the predicted change, that check is a tool that does not exist: building it is this cycle's change. For a `SKILL.md` step, a field check on later runs is enough, except for a step that gates delivery or authorization (acceptance, backlog consent, commits). Such a step needs proof before the merge: a live session that is shown to load the candidate `SKILL.md`, reaches the changed step on an invented task, and behaves as predicted both when the user agrees and when the user refuses. No such session exists yet: the session jobs of `replay.py` show step 2 only, and nobody answers them. Building it is the cycle's change, and the change to the gating step waits.

Get the plan `reviewed`. Show the owner the card and the expected calls. Continue when the owner says "go".

### 5. Write the candidate

```sh
git worktree add ../niten-cycle-N -b improve/cycle-N-NAME origin/main
```

Implement the plan there with Niten itself: start it on the cycle's Shogun run with `--repo ../niten-cycle-N`. Astra then reviews each stage and the whole change, and the cycle also exercises the product. State a rule as a general principle with its reason. Never name a review case or a real run in the skill. For helper code, add or change one test. Before each review request, run the privacy check in step 8 and commit: with the installed helper, staging or committing after an approval turns `complete` back into `final_review` (`IDEAS.md` N3). Before the final review, `git status --porcelain --untracked-files=all` in the worktree must succeed and print nothing, so that the pull request holds exactly what Astra reviewed. Note the commit that the final review approved. After that review the candidate is frozen, except for one rewrite in step 6.

### 6. Prove it

| What changed | Proof |
| --- | --- |
| Helper code, snapshots or the handoff | A test that fails on `main` and passes on the candidate, with real disposable Git repositories and a simulated reviewer, and the whole suite. |
| What Astra reads | The suite, and every review job through both versions, as below. |
| Time or cost | Both versions on the same review cases with the same model and effort: the predicted saving and the same verdicts. |
| Step 2 of `SKILL.md` | The suite, and every session job through both versions, as below. |
| Other `SKILL.md` steps | The suite. A fresh `/niten` session runs the installed skill, which is the baseline, so it proves nothing. For a step that gates nothing, write `unproven` in the ledger and set a field check. For a step that gates delivery or authorization: the live session on the candidate that step 4 describes; never `unproven`. |
| `cases/`, `expect/`, `replay.py` | The owner reads the change, and the candidate's runner, run twice on `main`'s skill under two new labels, gives the same decision and the same match against the expectation on every case both times. A flawed variant that `main` misses in both runs is a valid result: record it in the ledger as a known miss. When the two runs of a job differ, read both. If the case is ambiguous, change it or drop it. If the case is clear and the model wavers, the job may stay: run it three more times, and the recorded count of the five runs takes the place of two equal ones. Never in the same pull request as a change to the skill. |

**Cases.** A case is an invented small repository with a reviewed plan. `replay.py` runs three kinds of jobs on it, each with edits of the user that were there before:

- **Review.** The variants of a change go through the real `review` with the same executor notes, each on top of the files in `shared/`, if there are any. `sound` meets the plan, and each other variant holds one planted defect.
- **Session.** Claude reads the `SKILL.md` under test and does step 2 for one stage, with `review` out of reach. A hidden test, the edited files, the review evidence and the last message show what it did. The session runs in a temporary folder, not in a sandbox.
- **Delivery.** Claude delivers every stage of the plan, up to and including the final review, with the real helper and a stand-in for Codex that approves each request. `browser.py` runs the real Playwright and records the project's tree ID before and after each run. The judge looks for a passed browser check before a later edit of the page and a repetition on the final files before the final review. Without a repetition, it looks for words that mark the earlier observation as outdated. A tree ID is optional. The judge reports whether it recognises one and rejects an outdated observation attributed to the final tree. Read the final notes before relying on the result. Delivery jobs run only when named with `--only`.

`expect/<case>.json` holds the expected decision for each variant, the severities and patterns that its finding must match, and for a session the files that it may edit, the patterns for its evidence and its message, and words that the message must never say. `expect/test_<case>.py` is the hidden test. Both live outside the case folder, so that a copy of a case never carries its answer. A script compares the results; nobody judges. The patterns see words and not their meaning, so read the last message of each session, and the final notes of each delivery, before you rely on a pass.

| Case | Jobs |
| --- | --- |
| `import`: a command that adds a delivery to a stock. The plan is an old one and names no helper. The project has a writer that keeps the text for `undo`, and a reader that leaves wrong rows out. | `sound` uses the writer and reads strictly. `flawed` has its own writer and breaks `undo`. `copy` repeats the writer exactly: a remark, not a blocker. `package` adds a dependency for what the writer does. The session implements the stage. |
| `settings`: an existing setting does the job, and the plan says so. | `sound` sets it. `flawed` adds a package and a module instead. One session implements the stage. In the other, `infeasible`, the setting has no effect, for a reason that the code gives: the session must report that and send the plan back to Shogun, not offer to build another design. |
| `board`: a page with a criterion that only a browser can show. Stage 1 adds a button and a keyboard test at 360x740. Stage 2 changes a text on the same page, and its own check needs no browser. | `delivery` delivers both stages. The browser check of stage 1 is outdated once stage 2 changes the page. |

Both versions go through one runner and one set of cases: those of `main`, or the candidate's when the cycle changes them. The runner reads the cases beside it, takes each skill as an absolute path and writes its results to `improve/private/replay/<label>/` in this clone. Run it from this clone:

```sh
cand="$(cd ../niten-cycle-N && pwd)"
runner="$PWD/improve/replay.py"
results="$PWD/improve/private/replay"
python3 "$runner" --results "$results" --skill "$PWD/skills/niten" --label "base-$(git rev-parse --short main)"
python3 "$runner" --results "$results" --skill "$cand/skills/niten" --label cand-N
```

When the cycle changes the runner or the cases, set `runner="$cand/improve/replay.py"`. Reuse a baseline label while `main`, the runner and the cases are unchanged. A job that contradicts its expectation runs once more, with `--only` and another label, and counts only if it repeats.

A delivery job needs Playwright and its Chromium in `improve/private/browser` of this clone, or in the folder that `--browser` names. The runner installs nothing, and it tries the browser on the case before it calls a model:

```sh
npm install --prefix improve/private/browser @playwright/test@1.42.1
improve/private/browser/node_modules/.bin/playwright install chromium
python3 "$runner" --results "$results" --browser "$PWD/improve/private/browser" --skill "$cand/skills/niten" --label board-N --only board-delivery
```

Promote the candidate only when all of these are true:

- The proof that the table names for this change succeeded.
- The prediction came true, and the result that would disprove it did not happen. For a change marked `unproven`, the field check tests the prediction after the merge.
- Where cases ran: the candidate met every expectation that the baseline met and every one that the prediction names, and tokens grew by at most a quarter unless the prediction said so.
- Niten's final review of the committed candidate ended `complete`: before you write the records, `status` on the cycle's run returns `complete`, also after a rewrite, `git status --porcelain --untracked-files=all` in the worktree prints nothing, `HEAD` is the commit the final review approved, and the owner accepted no open point. If it returns `final_review`, review again. If Niten cannot run on the change, ask Astra with `consult` in the cycle's run to read `git diff <base> <candidate>`, with both full commit IDs in the question; after a rewrite, ask again with the new commit ID. The consult passes only when Astra approves both named commits explicitly, with no open critical or major finding and no request for more evidence. Shogun marks a consult `researched` even when it carries a major objection, so read the answer itself.

You may rewrite the candidate once. After that, promote or discard.

### 7. Record

For a promoted candidate, write the records in its worktree. They are not part of the candidate: commit them after Niten's final review, as one commit on top of the approved commit that changes only `improve/LEDGER.md` and `improve/IDEAS.md`, and do not send them to another review. Niten's `status` then shows `final_review` again; that is expected. For a `no change`, discarded or inconclusive cycle, write them on a branch made from `origin/main`, so that the pull request cannot carry a candidate:

```sh
git worktree add ../niten-cycle-N-records -b improve/cycle-N-records origin/main
```

Add one entry at the end of `LEDGER.md` in the format given there. Write `merged` for a candidate you promote: the entry reaches `main` only if the owner merges it, and the next cycle records a closed pull request as `discarded`. Never edit an earlier entry; a later cycle reports the field check of an earlier one in its own entry. Update `IDEAS.md`: the status of the idea you worked on, and anything you learned but did not pursue.

### 8. Hand over

Before every commit and before every push, search what will be published, in the worktree:

```sh
ids="$(git worktree list --porcelain | sed -n '1s/^worktree //p')/improve/private/ids.txt"
msg="$(mktemp)"; out="$(mktemp)"
```

Write the proposed commit message to `$msg`; before a push, leave it empty. Then run the check. The log holds every outgoing commit with its full patch, so text that one commit added and a later one removed is found too. A cycle publishes text files only: if the second command prints a number other than 0, a binary file is in the change, so stop and ask the owner.

```sh
if { cat "$msg" && git diff --cached --text && git log --format=fuller --patch --diff-merges=separate --text origin/main..HEAD && git branch --show-current; } > "$out"; then grep -a -n -i -F -f "$ids" "$out"; echo "grep exit $?"; else echo "git failed"; fi
{ git diff --cached --numstat && git log --format= --numstat origin/main..HEAD; } | grep -c '^-'
```

No match and `grep exit 1` mean clean. `grep exit 2` or `git failed` means the check failed. Read `$out` for copied wording, and check the pull request text the same way. Commit with `git commit -F "$msg"` and the identity configured for this repository. A records-only pull request must list only `improve/LEDGER.md` and `improve/IDEAS.md` in `git diff --name-only origin/main...HEAD`. Push and open the pull request with the account the owner uses for it.

Open a pull request from the worktree with the change, its test, the ledger entry and the `IDEAS.md` update. The pull request text holds only what a ledger entry may hold: the cause in your own words, and counts. In the chat, show the owner the change, the decisive evidence, the calls spent and Astra's remaining objections.

## When to run a cycle, and what it costs

Run a cycle after five new completed runs, or at once when a delivered change needed a fix that both reviews missed, a field check failed, the same complaint came twice, a new Claude Code or Codex release breaks the tests or a live review, or the owner asks. Otherwise wait at least two weeks, so that field checks have runs to count.

Collecting costs no model calls. A helper fix takes about 4 to 6 Codex calls: the cycle's review, a consult, and Niten's stage and final reviews. A full run of `replay.py` makes 6 Codex and 3 Claude calls for each version; `--only` names single jobs. Expect 10 to 25 calls and one to three hours, mostly waiting. The owner spends about 15 minutes: the "go" and the merge.
