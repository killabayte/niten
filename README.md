# Niten

**Execute a Shogun plan in Claude Code, one independently reviewed stage at a time.**

[![Two swallows above indigo mountains in front of a coral sun](site/assets/niten.webp)](https://killabayte.github.io/niten/)

[Interactive field guide](https://killabayte.github.io/niten/) · [Shogun planner](https://github.com/killabayte/shogun) · [Skill instructions](skills/niten/SKILL.md) · [MIT license](LICENSE)

Shogun is the architect. Niten takes its reviewed plan into your working repository. Claude Opus implements the first stage, Codex Astra inspects the actual changes, and the pair work through any revisions before starting the next stage. A separate final review covers the whole delivery, including what happens between stages.

## Run it

You need Python 3.9+, Git, Claude Code, Codex CLI, and access to your chosen models. Install [the Shogun skill](https://github.com/killabayte/shogun#readme) for planning and sign in to both CLIs.

```sh
git clone https://github.com/killabayte/niten.git
cd niten
./install.sh
```

While [the redesign pull request](https://github.com/killabayte/niten/pull/11) is open, clone with `--branch redesign/shogun-execution` to install this version.

From your implementation repository, start Claude Code with the default executor.

```sh
claude --model claude-opus-5-5 --effort xhigh
```

After Shogun has reviewed your plan, say **“Implement this Shogun plan with Astra.”** You can also give the original run explicitly.

```text
/niten .shogun/plans/<run>/plan.md
```

## From handoff to delivery

![A bridge in three views. Shogun hands off the blueprint, Opus builds each joint while Astra checks the fit, and Astra inspects the finished span.](docs/assets/handoff-to-delivery.webp)

Opus starts the next stage when Astra approves the current one. At the final review, Astra checks how the stages work together. If a fix is needed, Opus makes the change and Astra reviews the full result again.

- **The plan sets the stages.** Niten accepts the original Shogun run or its `plan.md`. It checks Shogun's current `reviewed` status at handoff. Opus reads the plan's own structure and acceptance criteria. Ordinary Markdown works without a special heading format.
- **Each review has a concrete change to inspect.** A private Git snapshot records the starting point, including existing edits. Astra gets a patch from the previous approved stage and the executor's verification results. The final patch starts at the original baseline. The helper leaves the user's Git index and commit history intact.
- **Research follows the task.** Both roles use their configured tools and available primary sources. If a necessary dataset, environment or decision is missing, the pair identify what they need and resume the same stage when it is available.
- **A finding has a destination.** An unmet plan requirement or an in-scope major or critical issue returns to Opus. A genuinely independent critical or major discovery can become a Jira ticket or a local backlog item with your consent. Outside-plan medium and low items generate no backlog proposals.

## Continue an execution

Tell Claude **“Resume this Niten run.”** Stage approvals, patches and reviewer responses live under the Shogun run's `niten/` directory and are ignored by Git. Source files in implementation repositories can change as the plan is executed. Changes to the plan, registered external sources or evidence copied into the run require a fresh Shogun review. A new approved revision gets a separate execution record. Changes to implementation files during a review invalidate the verdict.

For work across several repositories, identify them at the handoff so each is included in the stage and final comparisons. Use the same approach for work inside a Git submodule. Supply command results or other verifiable evidence for operations outside Git.

| Role or setting | Default | How to select it |
| --- | --- | --- |
| Implementer | Claude Opus 5.5 · xhigh | Start Claude Code with your chosen `--model` and `--effort`. |
| Reviewer | Codex Astra 6.2 · xhigh | Name your choice when starting Niten, or set `NITEN_REVIEW_MODEL` and `NITEN_REVIEW_EFFORT`. |
| Shogun installation | Claude's configured skills directory | Set `NITEN_SHOGUN` to an installed `shogun.py` for a project-local installation. |
| Codex executable | `codex` on PATH | Set `NITEN_CODEX` to another executable path. |

The installer links the skill into `~/.claude/skills` or `CLAUDE_CONFIG_DIR/skills`. Upgrading removes the previous version's global Niten hooks and backs up affected settings. Prior execution logs stay where they were. Finish active legacy sessions before upgrading. Run `./install.sh uninstall` to remove the link.

## Development

Run `python3 -m unittest discover -s tests -v`. Set `NITEN_TEST_SHOGUN` to the real Shogun helper to include the cross-project handoff test. The tests use temporary repositories and scripted model replies.

The field guide is buildless HTML, CSS and JavaScript in [site/](site/). Preview with `python3 -m http.server --directory site`. Maintainers publish the reviewed site with `git subtree push --prefix=site origin gh-pages`.
