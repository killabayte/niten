# Niten: expert brief, round 2 (check of the merged result, BLOCKING only)

Context: `BRIEF-R1.md` in this folder. In round 1, two independent experts wrote `r1-fable.md` and
`r1-astra.md` (both in this folder). The lead architect merged them into uncommitted changes in the
Niten clone on branch `docs/improvement-cycle` (`git status`, `git diff`, and the new files):

- `improve/README.md`: the cycle a model follows (model-facing, read first).
- `improve/IDEAS.md`: the backlog. N1 to N10 are the merged improvements the owner asked for.
- `improve/LEDGER.md`: the ledger format and a cycle-0 entry.
- `improve/research/cycle-0/`: the round-1 brief and reports (local paths replaced).
- `.claude/skills/improve-niten/SKILL.md`, `.gitignore` (adds `.shogun/` and `improve/private/`),
  and one line in `README.md`.

Main merge decisions:
1. The cycle follows the final, four-times-reviewed Shogun design (Shogun clone, `improve/README.md`)
   for sync, reconciliation, worktrees, privacy, records and hand-over.
2. Proof follows Fable: tests for helper code; seeded review cases with expected verdicts compared by a
   script (`cases/`, `expect/`, `replay.py`, built by the first cycle that needs them); no blind judge.
   The cycle implements its change with Niten itself in the worktree.
3. From Astra: `SKILL.md` steps that gate delivery or authorization need proof before the merge;
   a time or cost proof row; the outcome after delivery as the strongest signal.
4. A cap of 25 external calls per cycle (Fable 30, Astra 10).
5. Merged items: N2 = Astra 2 + Fable 3; N3 = Astra 3 + Fable 6; N4 = Fable 1 + Astra 6;
   N5 = Astra 4 + Astra 5; N6 = Astra 8 + Fable 5; N8 = Fable 2 + Fable 7 + Astra 9.
   Astra 7 (record what the user accepted) and Fable 10 (drop the severity examples) became smaller ideas.

## Your task

Check the merged result against the Niten code, the Shogun code it depends on, and your round-1
report. Report only BLOCKING findings: something that would make a cycle fail or loop, leak private
run content into the public repository, damage the installed skill, give a model a wrong fact about
the code (a wrong line, command, flag or behaviour), contradict itself, or drop an important point of
yours without reason. Do not report style or polish, and do not report edge cases that need more than
one unlikely event to happen. At most 6 findings. Do not change any file.

For each finding: **Where** (file and a short quote), **Problem**, **Fix** (exact replacement text
where possible). Start with one line: `GO`, `GO with changes` or `NO-GO`.
