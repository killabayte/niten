# Niten: closure check, round 3 (BLOCKING only, on the fixes of round 2)

In round 2 you (`r2-astra.md`, NO-GO, 6 findings) and Fable (`r2-fable.md`, GO with changes, 6 findings) checked the merged improvement cycle. Both reports are in this folder. The lead architect applied all 12 findings to the uncommitted files in the Niten clone (branch `docs/improvement-cycle`; see `git diff` and the untracked `improve/`):

- `improve/README.md`: steps 2 (backlog and skill-version rows), 4 (proof for a gating `SKILL.md` step), 5 (commit before each review request), 6 (table rows, replay with one runner and absolute skill paths, calibration, promote rule with `status` and the consult pass condition), 7 (records committed after the final review), 8 (privacy check over the full outgoing patches and the proposed message, with a git-success guard). Rule "Read the runs you collect" now exempts the cycle's own run.
- `improve/IDEAS.md`: order of work, N3 (six comparisons, partial commit), N4 (risk), N5 (four check points, source list).
- `improve/research/cycle-0/r1-fable.md`: one sentence deleted.

Reconciliation decisions:
1. Your finding 4 and Fable's finding 2: the executor commits before each review request; promotion needs `status` on the cycle's run to return `complete` for the committed candidate before the records are written, also after a rewrite; the records are committed afterwards without another review, and `final_review` then is expected.
2. Your finding 5: the candidate must meet every expectation that the baseline met and every one the prediction names (not every expectation), so that a known miss in the cases does not block an unrelated change. A calibration that `main` misses in both runs is recorded as a known miss.

The privacy check was run in bash and zsh against a disposable repository: text added in one commit and removed in the next is found; a leaked commit message is found; a clean change gives `grep exit 1`; an empty list gives `grep exit 1`; a missing list gives `grep exit 2`; a missing `origin/main` gives `git failed`. The suite passes (13 tests, none skipped, against Shogun 41187ea). The word count is 1,559.

## Your task

Check only whether each of the 12 fixes is correct and whether a fix introduced a new BLOCKING problem: something that would make a cycle fail or loop, leak private text, promote an unreviewed change, or send the model to a wrong conclusion. Do not report style, wording or edge cases that a careful model would handle. Do not repeat round-1 or round-2 points that were fixed.

Answer in English, at most 400 words. First line: `GO` or `NO-GO`. Then, for each blocking finding: where, problem (with a reproduction if you made one), exact fix text.
