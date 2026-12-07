GO with changes

Six findings. Each has an exact fix; none needs a redesign. Finding 3 must be fixed before the first commit, because a push cannot be undone.

## 1. A `SKILL.md` step that gates delivery needs proof before the merge, but no such proof is defined

- **Where.** `improve/README.md` step 4: "such a step needs proof before the merge." Step 6, table row "`SKILL.md` steps": "Write `unproven` in the ledger and set a field check, unless step 4 requires proof before the merge."
- **Problem.** The two places point at each other, and neither says what the proof is. The same row says that a fresh `/niten` session "proves nothing". The only instrument that could load the candidate `SKILL.md` is in `IDEAS.md` as "a live session on the candidate with `claude --plugin-dir ../niten-cycle-N`. Not tried." A cycle that changes the acceptance wording, the backlog consent or the commit step therefore cannot meet the promote rule "The proof that the table names for this change succeeded". The model either stalls or presents a check that proves nothing.
- **Fix.** Step 4, replace the last sentence of that paragraph with:
  > For a `SKILL.md` step, a field check on later runs is enough, except for a step that gates delivery or authorization (acceptance, backlog consent, commits). Such a step needs proof before the merge: a live session that is shown to load the candidate `SKILL.md` and that reaches the changed step on an invented task. No such session has been tried yet (`IDEAS.md`, smaller ideas). Until one works, building it is the cycle's change, and the change to the gating step waits.

  Step 6, row "`SKILL.md` steps", replace the last sentence with:
  > Write `unproven` in the ledger and set a field check. For a step that gates delivery or authorization: the live session on the candidate that step 4 describes.

## 2. The cycle's commit order loses `complete`, because of N3 in the installed helper

- **Where.** `improve/README.md` step 5: "Commit after the privacy check in step 8. The candidate is now frozen". Step 6: "Niten's final review in the worktree ended `complete`". Step 7: "For a promoted candidate, write the records in its worktree."
- **Problem.** The installed helper still has the defect that `IDEAS.md` N3 describes. I ran the cycle's order against c8ef9f8: after the final review the status is `complete`; after `git add` alone, which the privacy check needs for `git diff --cached`, it is `final_review`; after the commit it stays `final_review`; after a ledger entry is written in the same worktree it is `final_review` again. So `complete` cannot be observed at any moment after step 5, and Niten's own `SKILL.md:32` tells the executor to review "until `status RUN` returns `complete` for the current files". A model that checks the promote condition with `status` pays for a second final review of identical files, and one that follows `SKILL.md:32` after every commit keeps paying until the 25-call cap. With the commit made before each review request, the same run stays `complete` and each patch has one section (also run).
- **Fix.** Step 5, replace "Commit after the privacy check in step 8. The candidate is now frozen, except for one rewrite in step 6." with:
  > Before each review request, run the privacy check in step 8 and commit: with the installed helper, staging or committing after an approval turns `complete` back into `final_review` (`IDEAS.md` N3). After Niten's final review the candidate is frozen, except for one rewrite in step 6.

  Step 6, replace "Niten's final review in the worktree ended `complete`" with "Niten's final review of the committed candidate ended `complete`".

  Step 7, add after "For a promoted candidate, write the records in its worktree.":
  > They are not part of the candidate: commit them after Niten's final review and do not send them to another review. Niten's `status` then shows `final_review` again; that is expected.

## 3. The published copy of my report states a fact about the owner's machine

- **Where.** `improve/research/cycle-0/r1-fable.md:13`: the last sentence of the problem paragraph.
- **Problem.** The local paths were replaced, but this sentence stayed. It describes the owner's machine. I wrote it for the owner, not for publication. No other private content is left in the three research files: I searched them for the user name, home and temporary paths, e-mail addresses and the employer's names.
- **Fix.** Delete that sentence.

## 4. `backlog_candidates` is not in any record

- **Where.** `improve/README.md` step 2, table: "`backlog_candidates` in the records, and created tickets in `RUN/niten/backlog.md`."
- **Problem.** `backlog_candidates` exists only in the JSON that `start`, `status`, `review` and `accept` print (`niten.py:148-149`). No file of a run holds it: not `session.json`, not `request.json`, not `response.json`. A model that only reads runs, as the rules require, finds nothing, and the one command that prints the key is `status`, which the rules forbid. My round-1 table said "in `status`", which was no better for a cycle that may not call it.
- **Fix.** Replace the row with:
  > | Backlog proposals | Critical or major findings with `scope` `outside_plan`, in the verdicts and in `session.json` `open`; created tickets in `RUN/niten/backlog.md`. A proposal the user declined leaves no trace. |

## 5. N5 misstates what Niten reports when a source changes

- **Where.** `improve/IDEAS.md` N5: "A changed or added source copy inside the Shogun run also leaves Niten `complete`, and only an outside source change is reported." And its change: "pin the bytes and registrations of the run's own source copies".
- **Problem.** At c8ef9f8 a changed source copy inside the run is reported: I changed `sources/spec.md` after `start`, and `status` listed it in `changed_sources` with `changed`, exactly like a changed outside source. An added source is the one that is not reported. Both leave the status `complete`. The bytes of every source are pinned already (`niten.py:82-96`, `:107-116`). A model that takes N5 as written will write a test that does not fail on `main`, and will build a pin that exists.
- **Fix.** Replace the quoted problem sentence with:
  > A changed source copy inside the Shogun run is listed in `changed_sources`, like a changed outside source, and an added source is not reported at all; in both cases Niten stays `complete`.

  Replace "and pin the bytes and registrations of the run's own source copies" with:
  > and treat a changed source copy, or a changed list of sources, as a withdrawn handoff. The bytes are pinned today (`niten.py:82-96`); the list of sources is not.

## 6. N4 ships the read-only sandbox long before `--check`, and calls that low risk

- **Where.** `improve/IDEAS.md` intro: "then the read-only sandbox from N4 and the round count from N8, which take minutes; ... then N10, N9, the rest of N8 and the `--check` part of N4." N4: "Low risk for (a), medium for (b)."
- **Problem.** This drops the reason I gave for doing both together. Where the Codex configuration lets Astra write today, she can run the test suite herself. Part (a) alone ends that, and from then on every review rests on the executor's typed results, which is the very problem N4 describes ("Nothing ties that text to the files under review"). Part (b) is what replaces her runs, and the order puts it last, after eight other items. For those users the delivered change gets a weaker review for the whole time between the two pull requests. By my reading of the Codex source this includes every project with a trust decision and no `sandbox_mode`; I did not confirm that with a live call.
- **Fix.** In the intro, replace the order sentence with:
  > The suggested order of work is different: N6 first, because it must land before Shogun's I2; then the round count from N8, which takes minutes; then N4, the read-only sandbox directly followed by `--check`, because the sandbox alone takes away the test runs that Astra can make herself where the Codex configuration lets her write; then N1, N2, N3, N5 and N7; then N10, N9 and the rest of N8.

  In N4, replace "Low risk for (a), medium for (b)." with:
  > Medium risk for both: (a) alone makes Astra rely on the executor's notes in every project, so merge (b) right after it.

**Checked without findings.** Every line reference in `IDEAS.md` against c8ef9f8; the five shell blocks of `improve/README.md` in bash and zsh; the word-count command (1,559 in both); `git check-ignore improve/private/x` with the folder absent (prints the path); the privacy check's exit codes; Shogun's `status` finishing a pending draft (`shogun.py:800-802`); and the worktree route of step 5 with the run in the main clone (the patch holds the worktree's files only).
