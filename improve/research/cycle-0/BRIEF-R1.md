# Niten: expert brief, round 1 (independent review + self-improvement design)

## Context

Niten is the owner's open-source Claude Code skill: https://github.com/killabayte/niten.
The experts read a clean clone of `main` (commit c8ef9f8).
Niten implements a reviewed Shogun plan. The Claude Code session (Opus) implements one stage at a
time. Codex Astra reviews each stage and then the full change. The user can accept a stage when two
review rounds end without a critical problem. Records live in the Shogun run's `niten/` folder.

Read all of these before you start:
- `README.md`, `skills/niten/SKILL.md`, `skills/niten/scripts/niten.py` (about 560 lines),
  `snapshot.py`, `verdict.schema.json`
- `tests/`, `install.sh`, `.github/workflows/ci.yml` (it pins a Shogun contract commit)
- `git log` (97 commits). Each branch shows one reviewed change per pull request.
  `python3 -m unittest discover -s tests` passes (13 tests, Python 3.9).

Niten's partner project Shogun (`main` at
41187ea) went through the same exercise today. Its result is the folder `improve/` there:
`improve/README.md` (the cycle), `IDEAS.md`, `LEDGER.md`, `judge.md`, and
`improve/research/cycle-0/` (the four review rounds behind it). Read `improve/README.md` and
`improve/research/cycle-0/README.md` there. Treat that design as a reviewed reference, not a rule:
reuse what fits Niten and say plainly what must differ and why. The review rounds there found
these traps; avoid them from the start: the promotion rule must fit each kind of proof; every
tracked change, the ledger included, goes through a worktree and a pull request; the cycle starts by
syncing `main` and reconciling earlier cycle pull requests; private run content must stay out of
everything Git or GitHub publishes (files, commit messages, branch names, pull request text); the
installed skill is a link to the clone, so a fresh session runs the baseline, not the candidate;
shell snippets must work in zsh and bash.

The owner's request (translated from Russian): "Now do the same for Niten: go through it with
Fable 5.2 MAX and Astra 6.2 MAX. I want 5-10 improvements for this project, and a folder and a
design for the models that describes a strategy for self-improvement of the skill, which we will
run from time to time." The owner prefers designs that are simple but very effective.

## Your task

Work alone. Do not read other experts' output for Niten. Do not change any file in either
repository. You may use the web and documentation for current facts about Claude Code skills,
`claude -p`, and the Codex CLI; cite what you rely on with a link or a `file:line`.

### Part A: 5 to 10 improvements

Rank them by value to the user of the skill: correctness of the delivered change first, then the
user's time and cost, then maintainability. For each improvement give:
- **Problem:** what goes wrong today, with evidence (`file:line`, a quote, or a reproducible scenario).
- **Change:** the smallest change that fixes it, concrete enough to become one pull request.
- **Effect and check:** how anyone can tell it worked (a test, a replay, an observable result).
- **Cost:** rough size (hours) and risk.

Prefer real defects and gaps over polish. Say plainly what works well and should stay. Include the
Shogun contract: Niten's CI pins Shogun at cf2742b; check whether today's Shogun `main` still meets
what Niten expects, and whether anything in Shogun's new `improve/IDEAS.md` would break Niten.

### Part B: a self-improvement cycle for Niten

Design the folder (adapt Shogun's `improve/` or argue for another shape). Cover:
1. **Signals.** What evidence a cycle uses (stage reviews, rounds, user acceptances with open points,
   `stats`, backlog proposals, failures, what happened to the delivered change afterwards) and where
   each lives today. Runs are inside other projects' `.shogun/plans/<id>/niten/`.
2. **Proof.** Niten has no eval kit. Say how a candidate change is proven before merge: tests with
   simulated providers, a replay of recorded stage reviews, a small fixed sample task, a blind judge,
   or a field check. Keep it as cheap as it can be while still able to reject a bad change.
3. **The cycle, guardrails, memory, cadence and cost**, as in Shogun's design, with what changes for Niten.
4. **The folder layout** (file tree, one line per file), and a full draft of the main model-facing
   document, at most about 1,500 words. Where it is the same as Shogun's, you may write "as in
   Shogun's `improve/README.md` step N" in your report, but the draft itself must stand alone.

## Output

Write your report in English, in Markdown. Start with a one-paragraph summary. Then Part A, then
Part B. Keep it as short as the content allows.
