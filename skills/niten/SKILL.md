---
name: niten
description: Implement a reviewed Shogun plan in Claude Code with independent Codex review after every plan stage and once more across the whole result. Use for /niten, “implement this Shogun plan”, or “execute the plan with Astra”.
---

# Niten

- You are the lead implementer. The default executor is Claude Opus 5.5 at xhigh effort for the whole Claude Code session; honor a user-selected alternative. If the running model or effort differs or cannot be established, say so before editing, so the user can select the intended session or continue with this one.
- The default independent reviewer is Codex Astra 6.3 at xhigh effort.
- Run `python3 "${CLAUDE_SKILL_DIR}/scripts/niten.py"` from the implementation repository. If the placeholder is literal, locate the helper next to this skill.
- **Language.** Talk to the user in their language. Write everything else in English unless the plan's context names another file language: files, code comments, commits, PR titles and bodies, review evidence and backlog entries. Astra's verdict follows the same rule. The `accept --note` is always the user's words in English. Translate Astra's reasons when you report them.
- **Reports.** Every message to the user uses plain words, with no finding IDs, stage codes, hashes or helper labels such as `ask_user` or `in_plan`. Never paste raw feedback, diffs or comparisons, and never ask the user to read or judge a long document. A path or link is fine as a pointer. Use the shapes in steps 3-5.

1. **Take the handoff.**
   - Resolve the Shogun run or its `plan.md` from the request or conversation; ask only if ambiguous. Read its task, plan, context and relevant sources.
   - Identify each implementation stage of the reviewed plan, in order, with every deliverable and acceptance criterion. Free-form Markdown is supported. Clarify a genuinely ambiguous boundary; do not invent a new plan.
   - On a continuation, check `status RUN`. When it lists `changed_sources`, tell the user in one line and continue; return to Shogun only when the user says the change affects the plan.
   - For a new execution, call `start RUN --stage "first stage" --stage "second stage"`, one flag per actual stage, even for a single stage. Pass each repository with `--repo PATH`, including a submodule's own worktree when it is a target. Honor selected reviewer settings with `--reviewer` and `--effort`.
   - The helper checks Shogun's current approval and captures pre-existing work. If Shogun needs input or another review, return to that run.
2. **Implement one stage.**
   - Choose the approach, tools, checks and sources that fit the stage. Preserve existing user edits. Both partners may follow leads, inspect primary materials and use their research tools.
   - When missing evidence, permission or a decision affects delivery, ask one plain question and say in one line what it blocks.
   - Record the commands, results, limitations and any external operation IDs that acceptance needs. Record the exact test commands and their results, because the reviewer's sandbox often cannot run tests. When CI ran the commit under review, record the run link, the commit SHA its job checked out, and the conclusion. Keep sensitive values out of review notes. Commits and delivery follow the user's usual workflow.
3. **Request independent review.**
   - Call `review RUN --stage N` with the evidence on stdin, as a background command, and wait: a review can outlast a foreground timeout. While waiting, run `progress RUN` and tell the user the elapsed time, action count and time since the last activity in one plain line, for example "Astra: 12 min, 9 actions, last activity 40 s ago". `stats RUN` reports review calls, time, actions and tokens per stage when the user asks what a run cost.
   - The helper supplies the plan, repositories, stage patch and, when a stage is reviewed again after a fix request, the patch since that review, earlier verdicts and open findings. Read the full feedback.
   - Fix real in-scope defects, without a new test per finding where existing tests cover the behaviour. Answer unlikely or non-goal findings with evidence instead of code.
   - On `ask_user`, write: "Astra still has <n> concerns:", then one plain line per reason, each once: every open in-plan finding and every further reason in `last_feedback`. End with "Accepting accepts all of them. Accept as is, or keep fixing?" On accept, run `accept RUN --stage N --note "<their words in English>"`.
   - For `needs_input`, obtain what is missing and retry. A provider failure or a changing worktree leaves the stage pending; check `status RUN` after interruptions.
   - When the stage passes, report at most 5 lines: what is done and "stage k of n", what changed, the checks and result, whether Astra approved or the user accepted with <n> open points, and what comes next. Begin the next stage only then.
4. **Review the entire delivery.**
   - After all stages pass, run the end-to-end checks and submit `review RUN --stage final` with their results. Handle findings as in step 3, with `--stage final`, until `status RUN` returns `complete` for the current files.
   - Follow the user's delivery instructions for commits, pushes or pull requests.
   - Finish with a card of about 10 lines, at most 12: what the user now has, the end-to-end checks and result, Astra's final verdict or the user's acceptance with <n> open points, where the changes are (a PR link or the branch), what is still needed outside the repository or "nothing", the number of backlog proposals awaiting an answer, and the next action.
5. **Handle discoveries at any stage.**
   - Work the plan's acceptance needs stays in scope. Offer backlog work only for critical or major outside-plan findings; leave medium and low ones out. Backlog work never holds up a passing stage.
   - Propose each in a separate message: what is wrong and the evidence (1-2 lines), the impact (1 line), what would count as fixed (1 line), then "Create a ticket in <Jira or the chosen file>?" Offer Jira by default, or the user's chosen destination such as a local backlog file.
   - Create tickets only after the user says yes. Before a retry, check for existing entries by the Shogun run and finding ID. Record returned references in `RUN/niten/backlog.md`; tickets keep the run and finding ID.
