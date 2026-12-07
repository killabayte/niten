NO-GO

### 1. The privacy check misses content published in intermediate commits

**Where** `git diff origin/main...HEAD` and `git log origin/main..HEAD`. [improve/README.md, step 8](../../../improve/README.md#L150)

**Problem** I checked Niten’s `0f63002..c8ef9f8` history. A source line added and later removed was absent from both outputs but present in the outgoing commit patches. On a recovered cycle branch, the same check could clear a push that publishes private run text.

**Fix** Before every push, scan and read every outgoing commit message and patch with `git log --format=fuller --patch --diff-merges=separate --binary origin/main..HEAD`. Verify that Git produced the complete output before treating a `grep` exit of 1 as clean. Before each commit, check its proposed message alongside the staged diff.

### 2. N3 would approve a partial commit as a complete delivery

**Where** “Compare the working trees in one function used at all five places.” [improve/IDEAS.md, N3](../../../improve/IDEAS.md#L24)

**Problem** Approve a two-hunk fix, then stage and commit only the first hunk. Both hunks remain in the working tree, while the commit delivers only one. N3’s proposed comparison would reuse `complete` before the reviewer could see the committed diff. There are also **six** snapshot comparisons. The sixth determines whether Astra is told the final patch is identical to the approved stage patch. [Final-review shortcut](../../../skills/niten/scripts/niten.py#L368) · [Identical-patch hint](../../../skills/niten/scripts/niten.py#L393)

**Fix** Reuse approval across a commit only after establishing that its committed delta matches the reviewed delivery and that the index contains no new change. Otherwise reopen review and show the committed-tree diff. Add the partial-commit case alongside the pre-staged-user-file case. Set the identical-patch hint from patch equivalence.

### 3. N5 leaves two ways to advance after Shogun withdraws readiness

**Where** “On resume and before each review.” [improve/IDEAS.md, N5](../../../improve/IDEAS.md#L38)

**Problem** In an in-memory check, adding an author request changed Shogun from `reviewed` to `needs_input` while Niten’s handoff binding stayed identical. A request arriving during a background review can therefore pass the post-call guard. A request arriving after `ask_user` can also pass `accept` against the same repository snapshot. Round 1 called for checks at both points. [Post-call guard](../../../skills/niten/scripts/niten.py#L415) · [Acceptance guard](../../../skills/niten/scripts/niten.py#L446)

**Fix** Check readiness, registered paths, link destinations and run-owned source digests on resume, before dispatch, immediately before applying the verdict, and before recording user acceptance. A withdrawn handoff keeps the stage pending. External target-content drift remains advisory.

### 4. Promotion can proceed without approval of the frozen candidate

**Where** “ended `complete`” and “ask Astra with `consult` … to read `git diff`.” [improve/README.md, step 6](../../../improve/README.md#L130)

**Problem** A `complete` result obtained before the candidate commit can already be stale when step 6 starts because Niten includes `HEAD` in the approved snapshot. The fallback also lacks a pass condition. I supplied Shogun’s consult handler with an explicit major objection and no requests. It returned `researched`. [Niten snapshot](../../../skills/niten/scripts/snapshot.py#L56) · [Shogun consult result](https://github.com/killabayte/shogun/blob/41187ea/.claude/skills/shogun/shogun.py#L754)

**Fix** After freezing the candidate and after any rewrite, require `status RUN` to return `complete` for that checkout, with no owner-accepted open point. Rerun final review if it reopened. For the consult fallback, require explicit approval of the named base and candidate commits, with zero unresolved critical or major findings and zero outstanding evidence requests.

### 5. The replay procedure can compare the candidate with itself

**Where** `--skill skills/niten`, `--skill ../niten-cycle-N/skills/niten`, and “every flawed variant got `revise`.” [Replay commands and promotion rule](../../../improve/README.md#L119)

**Problem** In the first tooling cycle, `main` has no `improve/replay.py`. From the candidate worktree, both displayed skill paths resolve to the candidate. A later prompt change can therefore appear under both labels. The blanket verdict rule also blocks calibration when two baseline runs consistently miss the planted defect that motivated the case.

**Fix** Use one frozen runner and case set with absolute paths to the two skill checkouts. For a tooling change, run the candidate runner twice against the baseline skill under fresh labels. A repeatable baseline miss is a valid calibration result. For a skill change, record the baseline result and require the candidate to meet every expectation.

### 6. Two collection rows claim evidence the run never recorded

**Where** “`backlog_candidates` in the records” and “times in `progress.jsonl` against `git log`.” [improve/README.md, step 2](../../../improve/README.md#L65)

**Problem** `backlog_candidates` is calculated for command output. The saved verdicts and session hold findings. A progress timestamp also cannot establish which checkout was installed when the review ran. A user who updated a week late would have that week’s outcomes attributed to the wrong skill revision, potentially triggering a repair or revert against the wrong change. [Derived backlog candidates](../../../skills/niten/scripts/niten.py#L145) · [Saved review packet](../../../skills/niten/scripts/niten.py#L381)

**Fix** Derive eligible backlog findings from applied verdicts using `outside_plan` and `critical` or `major`. Use `RUN/niten/backlog.md` for confirmed returned references and leave the owner’s decision unknown otherwise. Record the skill revision only when verified. Exclude unknown revisions from version-specific field checks.