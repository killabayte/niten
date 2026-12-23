[![Niten implementation guide](media/niten-cover.webp)](https://killabayte.github.io/niten/)

# Niten

Niten runs a reviewed [Shogun](https://github.com/killabayte/shogun) plan in Claude Code. Claude Opus implements each stage. Codex Astra reviews each stage and the full change.

[Interactive guide](https://killabayte.github.io/niten/#walkthrough) · [Offline guide](https://github.com/killabayte/niten/archive/refs/heads/gh-pages.zip) · [Quick start](#quick-start) · [Settings](#settings) · [Skill instructions](skills/niten/SKILL.md)

## Quick start

You need Python 3.9 or later, Git and the [Shogun skill](https://github.com/killabayte/shogun#quick-start). Sign in to Claude Code and the Codex CLI 0.145 or later with access to your chosen models.

```sh
git clone https://github.com/killabayte/niten.git
cd niten
./install.sh
```

In the repository you want to change, start Claude Code.

```sh
claude --model claude-opus-5-6 --effort high
```

In the same conversation, ask Claude to **“Implement this Shogun plan with Astra.”** Otherwise, give Niten the run directory or its plan file.

```text
/niten .shogun/plans/<run>/plan.md
```

## From handoff to delivery

![Shogun supplies the bridge plan. Opus builds each joint. Astra checks each joint and the finished bridge.](docs/assets/handoff-to-delivery.webp)

1. Niten checks that Shogun reports `reviewed`. A private Git snapshot records your existing edits and staged changes.
2. Opus implements one stage. Astra checks the changes since the last approval and the test results against the stage requirements.
3. If Astra requests a fix, Opus revises the stage. On a repair round, Astra starts from what changed since her last review. The next stage starts after Astra approves the current one, or after you accept it when Niten asks.
4. Astra checks the full change against the plan, using the first snapshot of this plan version. If Opus makes a fix or brings new check results for the same files, Astra repeats the final review. The work is complete when Astra approves it, or when you accept it when Niten asks.

If a decision in the plan turns out not to work, Opus stops, tells you why and names the ways out. You choose one and take the plan back to Shogun, which must review the new version before Opus builds it.

Name all target repositories at the start. Include any submodule you plan to change. For work outside Git, supply command results or other evidence.

## Review findings

| What Astra finds | What happens next |
| --- | --- |
| An unmet requirement or a critical or major problem in the plan's scope | Opus fixes the problem. Astra checks the fix. |
| A package or service that the plan does not name, when the project already has what the stage needs | Astra names what is there, and Opus uses it instead. A duplicate that breaks nothing is only a remark. |
| A missing source, permission or decision | Both models can search their sources. If they need your help, they ask for the missing item. |
| A critical or major problem outside the plan | Niten offers a Jira ticket or a local backlog entry. You decide whether to create it. |
| A medium or low problem outside the plan | Niten skips the backlog proposal. |
| Two review rounds without a critical problem, and Astra still asks for changes | Niten asks you whether to accept the stage or keep fixing. |

## What Niten tells you

After each stage, Niten gives you a short summary in your language. When Niten asks you to decide (the last row above), it lists each of Astra's remaining concerns once, in plain lines, and asks whether to accept or keep fixing. Before it creates a ticket, it shows the problem, its impact and what would count as fixed, and waits for your yes. At the end you get a card of about ten lines with the result, the checks, where the changes are and the next step. Files, commits, pull requests and reviews are in English unless the Shogun plan names another file language.

## Resume a run

Ask Claude to **“Resume this Niten run.”** Niten keeps approvals, patches and reviews in the run's `niten/` directory. Git ignores these records.

Niten keeps your Git index and commit history intact.

While Astra reviews, you can ask Claude for her progress: elapsed time, actions taken and time since her last event. Each review keeps a `progress.jsonl` with event types and times only, never commands or text. If Codex fails, Niten shows the reason Codex gave. Its finish line also keeps the tokens Codex reported. If Astra's reply does not fit the open findings, for example because it resolves a finding that is not open, Niten applies none of it: it names the review and the finding, and keeps the reply and its usage. The attempt records no approval and changes no open findings. Claude repeats the same review, and nothing has to be implemented again. `niten.py stats RUN` sums completed reviews per stage across plan versions: calls, time, actions and tokens (`--json` for figures). A counter that was not recorded shows `n/a`.

If implementation files change during a review, Astra must review the changes again. Return to Shogun if the plan or evidence in the run changes, or if its planner has an open request. If a registered source outside your repositories changes, Niten reports it and continues. Niten keeps a separate record for each approved plan revision.

For callers, `python3 skills/niten/scripts/niten.py` accepts `start RUN --repo ROOT --stage TITLE --reviewer MODEL --effort LEVEL` (repeat repositories and stages in order), `review RUN --stage NUMBER|final` with evidence on stdin, `status RUN` and `stats RUN --json`. Each prints JSON. A failure exits with status 2 and one message on standard error. When a reply fails verdict validation, the message has at most 600 characters. Niten keeps the reply and its usage. The attempt records no approval and changes no open findings. Repeat the same review with the evidence. A `complete` reply includes the plan `version` and the final snapshot’s `result_sha256`. Compare both with Kagami before recovering a saved verdict. Check `changed_sources` separately.

## Settings

| Setting | Default | How to change it |
| --- | --- | --- |
| Implementer | Claude Opus 5.6, `high` | Start Claude Code with `--model` and `--effort`. |
| Reviewer | Codex Astra 6.3, `xhigh` | Name the model in your request or set `NITEN_REVIEW_MODEL` and `NITEN_REVIEW_EFFORT`. |
| Shogun helper | Claude Code's skills directory | Set `NITEN_SHOGUN` to the path of `shogun.py`. |
| Codex CLI | `codex` on `PATH` | Set `NITEN_CODEX` to the executable path. |
| Reviewer's sandbox | `read-only` | Set `NITEN_REVIEW_SANDBOX` to another Codex sandbox mode. |

The reviewer's Codex call runs its commands in a read-only sandbox, whatever your Codex configuration says, and turns delegation and the apps of your Codex account off. It also keeps the memories that Codex saved from your other sessions out of the review, and keeps the review out of later memory generation. The rest of your Codex configuration applies: global instructions, MCP tools and web search. MCP tools configured in Codex stay available and keep their own permissions. A service tier that your Codex configuration sets applies to the reviewer too, and `stats` does not show it.

The installer links the skill into `~/.claude/skills` or `$CLAUDE_CONFIG_DIR/skills`. To remove the link, run `./install.sh uninstall`. Before an upgrade, finish old Niten runs.

## The family

| Project | Role |
| --- | --- |
| [Shinobi](https://github.com/killabayte/shinobi) | Research and evidence |
| [Shogun](https://github.com/killabayte/shogun) | Plan: Opus writes, Codex Astra reviews |
| **Niten** | Implement: Opus builds each stage, Astra reviews it |
| [Kagami](https://github.com/killabayte/kagami) | Independent acceptance of the finished change |
| [Kurama](https://github.com/killabayte/kurama) | Runs the whole chain, with your approval of the plan |
| [Omokage](https://github.com/killabayte/omokage) | Reviewed project memory with limited context per skill |
| [Tengu](https://github.com/killabayte/tengu) | Periodic review of all of the above |

## Development

- Run `make test` for the offline suite with temporary repositories and simulated model responses. Its Shogun handoff test uses the Shogun clone next to this one, or the `shogun.py` that `NITEN_TEST_SHOGUN` names. Run `make test-family` to name the folder of clones (`FAMILY=/path`), and `make test-callers` to run Kagami’s family suite and Kurama’s suite against this checkout. None of them needs model credits.
- Read the [skill instructions](skills/niten/SKILL.md) or the [Python helper](skills/niten/scripts/niten.py).
- To see what a version of the skill decides, run `python3 improve/replay.py --skill <skill folder> --label <name>`: 9 live model calls, never run in CI. Astra reviews six variants of two invented changes, and Claude implements a stage in three sessions. A script compares the results with `improve/expect/`. The sessions work in temporary folders, not in a sandbox. A tenth job, `--only board-delivery`, delivers a whole plan with a real browser check and needs Playwright.
- To improve the skill from real runs, open Claude Code in this clone and say "run the Niten improvement cycle". The models follow [improve/README.md](improve/README.md).
- To preview the guide, run `python3 -m http.server 8000 --directory site` and open `http://localhost:8000/`. To publish the committed guide, run `make publish-site`. This updates `gh-pages`.

[MIT license](LICENSE) · Font licenses for [DM Sans](site/assets/fonts/dm-sans-LICENSE.txt) and [Instrument Serif](site/assets/fonts/instrument-serif-LICENSE.txt)
