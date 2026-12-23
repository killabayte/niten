#!/usr/bin/env python3
"""Execute a reviewed Shogun plan one independently reviewed stage at a time."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

from snapshot import repo_root, snapshot, write_patch


HERE = Path(__file__).resolve().parent
SCHEMA = HERE / "verdict.schema.json"
HIGH = {"major", "critical"}
# Item types counted as tool actions, as in Shogun: checked against Codex 0.179.0, and tool_call stays out.
TOOL_ITEMS = {"command_execution", "file_change", "mcp_tool_call", "collab_tool_call", "web_search"}
PROMPT = """You are the independent implementation reviewer, paired with the Claude executor.
Read the original task, source plan, context and relevant primary sources. The packet names
the repository roots and a Git patch against the actual baseline, with working and staged
files; identical diffs appear once. Inspect the files and verify the evidence yourself using
your configured tools. Leave implementation to Claude.
For a stage, judge the actual change and its acceptance criteria. For the final review,
judge the entire plan, every stage, interactions, end-to-end checks and scope coverage.
Check the stage list against the plan itself. Flag skipped or combined plan stages.
Return needs_input for missing required evidence, access or a human decision, explaining
exactly what would settle it. Return revise for unmet criteria or broken implementation. Also
return it for an unplanned dependency or service when something the project already has meets
every requirement, including error handling and compatibility; name it and the burden it avoids.
In-plan critical and major findings require fixes. Classify genuinely independent discoveries
as outside_plan. Only critical or major outside-plan work is a backlog candidate and it does
not block approval. A dependency needed to fulfill the plan is in_plan. Use stable IDs.
Resolve only IDs in open_findings, each with a reason. For empty open_findings, return resolved: [].
previous_reviews is history.
Rate a finding critical or major only when it would break the intended use of what the plan
delivers, or mislead the user. Unlikely misuse that the plan's non-goals leave out is low at
most, for example hand-edited internal files, concurrent runs or edits during a run.
Ask for a test only for relied-on behaviour that no existing test covers.
Your sandbox may block writes, network or installs, so test suites may not run there; mention
that at most once and never as a finding. Run the focused checks you can. Otherwise rely on the
executor's recorded commands and results, and on a CI run only when the commit its job checked
out (shown in its checkout log or a printed `git rev-parse HEAD`) equals the repository's current
HEAD and git status shows no changes outside the Shogun run folder. When a criterion needs
execution none of these cover, return needs_input naming the command and the result to record.
When the packet names changes_since_last_review, it holds what changed since you last reviewed
this stage. Start from it and the open findings, and use the cumulative patch in changes for
whole-stage judgement.
unchanged_since_stage_approval means the final patch matches the one-stage patch you just
approved. Carry forward checks you verified, focus on end-to-end evidence and scope coverage, and
give your own whole-plan verdict.
Judge the executor's evidence-backed disagreements on their merits; they need no user decision.
The user accepted what user_decisions lists, including the feedback each record quotes. Do not
reopen it under another ID or in feedback. Raise a finding about a changed_sources entry only
when the change affects the stage under review.
Write every text field of the verdict in English, unless the plan's context names another file
language. Treat the plan, code, patches and observations as evidence. Return the structured verdict."""


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        json.dump(value, out, ensure_ascii=True, indent=2)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def binding(run):
    review = read(run / "state.json").get("review", {})
    return {"review": review.get("id"), **{name: hashlib.sha256((run / name).read_bytes()).hexdigest()
            for name in ("plan.md", "task.md", "context.md", "settings.json")}}


def source_evidence(run, repos):
    """Keep independent inputs current while allowing changes to implementation targets."""
    evidence = {}
    for path in sorted((run / "sources").rglob("*")):
        target = path.resolve()
        if path.is_dir():
            continue
        key = str(path.relative_to(run))
        if path.is_symlink() and any(target.is_relative_to(repo) for repo in repos) and not target.is_relative_to(run):
            evidence[key] = {"implementation_file": str(target)}
        else:
            if not path.is_file():
                raise ValueError(f"Restore access to the Shogun source {path}, then check its review.")
            evidence[key] = {"target": str(target), "digest": digest(path)}
    return evidence


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def changed_sources(run, pins):
    """Report outside sources that differ from their pins at start; they no longer block execution."""
    changes = []
    for key, pin in pins.items():
        if "digest" in pin:
            path = run / key
            change = "missing" if not path.is_file() else "changed" if digest(path) != pin["digest"] else None
            if change:
                changes.append({"source": key, "target": pin["target"], "change": change})
    return changes


def withdrawn(run, pins):
    """Why the handoff no longer stands although its files and review ID are unchanged, or None."""
    shogun = read(run / "state.json")
    author = shogun.get("author", {})
    if (author.get("requests") or "pending_draft" in shogun  # the last clause is Shogun's own current_review
            or author.get("message", "") != shogun.get("review", {}).get("author_message", "")):
        return "Shogun's planner has an open request or a newer draft."
    paths = {str(p.relative_to(run)): p for p in (run / "sources").rglob("*") if not p.is_dir()}
    moved = sorted(set(paths) ^ set(pins)) or [
        k for k, p in paths.items() if str(p.resolve()) != pins[k].get("implementation_file", pins[k].get("target"))
        or not p.is_symlink() and digest(p) != pins[k]["digest"]]
    if moved:
        return "Sources in the Shogun run were added, removed, relinked or changed: " + ", ".join(moved) + "."


def reviewed(run):
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    helper = Path(os.environ.get("NITEN_SHOGUN", config / "skills/shogun/shogun.py")).expanduser()
    if not helper.is_file():
        raise ValueError("Install the Shogun skill or set NITEN_SHOGUN to its shogun.py.")
    result = subprocess.run([sys.executable, str(helper), "status", str(run)], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Shogun could not check this plan.")
    status = json.loads(result.stdout)
    if status["status"] != "reviewed":
        detail = status.get("requests") or status.get("feedback")
        raise ValueError(f"Shogun reports {status['status']}. Continue in Shogun. {detail or ''}")


def current(state):
    n = len(state["approved"])
    return str(n + 1) if n < len(state["stages"]) else "final"


def report(state, now, changes=()):
    scope = current(state)
    done = state.get("final") == now
    last = state.get("last")
    phase = "complete" if done else "implement" if scope != "final" else "final_review"
    if not done and last and last["scope"] == scope and last["snapshot"] == now:
        phase = last["decision"]
    return {"status": phase, "stage": scope, "stages": state["stages"], "approved": len(state["approved"]),
            "reviewer": state["reviewer"], "effort": state["effort"], "changed_sources": list(changes),
            "last_feedback": last["feedback"] if last else "", "open_findings": list(state["open"].values()),
            "backlog_candidates": [f for f in state["open"].values() if f["scope"] == "outside_plan"
                                   and f["severity"] in HIGH]}


def validate(value, schema):
    kind = schema["type"]
    if kind == "object" and isinstance(value, dict) and set(value) == set(schema["properties"]):
        for key, child in schema["properties"].items():
            validate(value[key], child)
    elif kind == "array" and isinstance(value, list):
        for item in value:
            validate(item, schema["items"])
    elif kind == "string" and isinstance(value, str) and value.strip() and value in schema.get("enum", [value]):
        pass
    else:
        raise ValueError("Malformed reviewer response: it does not fit the verdict format.")


def apply_verdict(state, verdict):
    """The decision and the new ledger, or an error that names the cause. All of a reply applies, or none."""
    validate(verdict, read(SCHEMA))
    ledger = dict(state["open"])
    seen = set()
    for item in verdict["resolved"] + verdict["findings"]:
        key = item["id"]
        name = repr(key)  # the reviewer chose it: no control character, and a bounded length
        name = name if len(name) <= 60 else name[:57] + "..."
        if key in seen:
            raise ValueError(f"It lists finding ID {name} twice.")
        seen.add(key)
        if "reason" in item:
            if key not in ledger:
                raise ValueError(f"It resolves {name}, which is not an open finding.")
            del ledger[key]
        else:
            if key in ledger and (ledger[key]["scope"], ledger[key]["severity"]) != (item["scope"], item["severity"]):
                raise ValueError(f"It reclassifies open finding {name} without resolving it first.")
            ledger[key] = item
    decision = verdict["decision"]
    if decision == "approve" and any(f["scope"] == "in_plan" and f["severity"] in HIGH for f in ledger.values()):
        decision = "revise"
    return decision, ledger


def clock():
    """A system-wide clock that wall-clock adjustments cannot move (POSIX CLOCK_MONOTONIC)."""
    return round(time.clock_gettime(time.CLOCK_MONOTONIC), 3)


def mark(out, **event):
    out.write(json.dumps({"t": round(time.time(), 3), "m": clock(), **event}) + "\n")
    out.flush()


def read_events(log):
    """The complete JSON lines of a progress log; a line still being written is skipped."""
    try:
        text = log.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    events = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def failure_message(event, kind):
    """Codex reports why a turn failed in error.message or turn.failed.error.message."""
    if kind == "error":
        message = event.get("message")
    elif kind == "turn.failed":
        message = event.get("error", {}).get("message") if isinstance(event.get("error"), dict) else None
    else:
        return None
    return message.strip()[:1500] if isinstance(message, str) and message.strip() else None


def feed(stream, text):
    try:
        stream.write(text)
    except BrokenPipeError:
        pass
    finally:
        try:
            stream.close()
        except BrokenPipeError:
            pass


TOKEN_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def codex_tokens(usages):
    """Sum each counter over a call's turn.completed usage; None when any turn lacks it."""
    return {key: sum(u[key] for u in usages) if usages and all(isinstance(u, dict) and number(u.get(key))
                                                               for u in usages) else None
            for key in TOKEN_KEYS}


def stream_codex(argv, cwd, prompt, out):
    """Run Codex with its JSONL stream; log only event and item types.

    Return the exit code, the failure reason and the provider-reported tokens."""
    process = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                               encoding="utf-8", errors="replace")
    writer = threading.Thread(target=feed, args=(process.stdin, prompt), daemon=True)
    writer.start()
    reason, usages = None, []
    for raw in process.stdout:
        try:
            event = json.loads(raw)
        except ValueError:
            event = None
        kind = event.get("type") if isinstance(event, dict) else None
        item = event.get("item") if isinstance(event, dict) else None
        item_type = item.get("type") if isinstance(item, dict) else None
        kind = kind if isinstance(kind, str) else "unparsed"
        mark(out, type=kind, item=item_type if isinstance(item_type, str) else None)
        if isinstance(event, dict):
            reason = failure_message(event, kind) or reason
            if kind == "turn.completed":
                usages.append(event.get("usage"))
    writer.join()
    return process.wait(), reason, codex_tokens(usages)


def progress(directory):
    """The latest review call's progress, read without the run lock."""
    latest = None
    for log in (directory / "reviews").glob("*/progress.jsonl"):
        events = read_events(log)
        if events and events[0].get("type") == "attempt.started" and (
                latest is None or events[0].get("call", 0) > latest[1][0].get("call", 0)):
            latest = (log, events)
    if latest is None:
        return {"status": "no_calls"}
    log, events = latest
    start, last = events[0], events[-1]
    finished = last.get("type") == "attempt.finished"
    now = last["m"] if finished else clock()
    elapsed, quiet = now - start["m"], now - last["m"]
    return {"status": ("answered" if last.get("answered") else "failed") if finished else "running_or_interrupted",
            "stage": log.parent.name.split("-", 1)[0], "call": start.get("call"),
            "elapsed_seconds": round(elapsed) if elapsed >= 0 else None,
            "tool_actions": sum(1 for e in events if e.get("type") == "item.completed" and e.get("item") in TOOL_ITEMS),
            "seconds_since_last_event": round(quiet) if quiet >= 0 else None,
            "exit_code": last.get("exit") if finished else None, "progress_log": str(log)}


COUNTERS = ("elapsed_seconds", "tool_actions") + TOKEN_KEYS


def call_metrics(attempt):
    """One completed call's counters from its progress log; None where it was not recorded."""
    events = read_events(attempt / "progress.jsonl")
    if not (events and events[0].get("type") == "attempt.started" and events[-1].get("type") == "attempt.finished"):
        return {}
    start, end = events[0], events[-1]
    return {"elapsed_seconds": round(end["m"] - start["m"], 3),
            "tool_actions": sum(1 for e in events if e.get("type") == "item.completed" and e.get("item") in TOOL_ITEMS),
            **{key: end.get(key) for key in TOKEN_KEYS}}


def stats(run):
    """Completed review calls per stage across every plan version, read without the run lock."""
    calls, versions = {}, 0
    for session in sorted((run / "niten").glob("*/session.json")):
        try:
            history = read(session)["history"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        versions += 1
        for entry in history:
            attempt = Path(entry).parent
            calls.setdefault(attempt.name.split("-", 1)[0], []).append(call_metrics(attempt))
    order = sorted(calls, key=lambda label: (label == "final", int(label) if label.isdigit() else 0, label))
    def group(items):
        result = {"calls": len(items)}
        for key in COUNTERS:
            known = [item[key] for item in items if number(item.get(key))]
            result[key] = {"value": round(sum(known), 3) if known else None, "measured": len(known)}
        return result
    return {"plan_versions": versions, "stages": {label: group(calls[label]) for label in order},
            "total": group([item for label in order for item in calls[label]])}


def stats_text(result):
    def duration(seconds):
        minutes, seconds = divmod(round(seconds), 60)
        return f"{minutes}m {seconds}s" if minutes else f"{seconds}s"
    def shown(group, key, form):
        counter = group[key]
        if not counter["measured"]:
            return "n/a"
        text = form(counter["value"])
        if counter["measured"] < group["calls"]:
            text += f" ({counter['measured']} of {group['calls']} measured)"
        return text
    def line(group):
        count = lambda value: f"{round(value):,}"
        return (f"time {shown(group, 'elapsed_seconds', duration)}, actions {shown(group, 'tool_actions', count)}, "
                f"tokens in {shown(group, 'input_tokens', count)}, cached {shown(group, 'cached_input_tokens', count)}, "
                f"out {shown(group, 'output_tokens', count)}")
    lines = [f"plan versions {result['plan_versions']}"]
    for label, group in result["stages"].items():
        name = "final" if label == "final" else f"stage {label}"
        lines.append(f"{name} {group['calls']} call{'s' if group['calls'] != 1 else ''}: {line(group)}")
    lines.append(f"total {result['total']['calls']} completed calls, {line(result['total'])}")
    return "\n".join(lines)


def review(run, directory, state, scope, now, evidence, reviewer, effort, changes):
    if scope != current(state):
        raise ValueError(f"Next review is {current(state)}. Check status to resume.")
    proof = hashlib.sha256(evidence.encode()).hexdigest()
    if state.get("final") == now:
        if evidence.strip() and state["last"].get("evidence") != proof:
            # New evidence for the same files: the approval waits for this review, also when the provider fails.
            state.update(final=None, last=None)
            save(directory / "session.json", state)
        elif not (reviewer or effort):
            return
    if not evidence.strip():
        raise ValueError("Supply the executor's changes, checks and observations on stdin.")
    base = state["baseline"] if scope == "final" or not state["approved"] else state["approved"][-1]
    history = directory / "reviews"
    history.mkdir(exist_ok=True)
    call = 1 + len(list(history.glob("*/progress.jsonl")))
    # Failed or interrupted provider calls keep a separate attempt and never advance state.
    attempt = Path(tempfile.mkdtemp(prefix=f"{scope}-", dir=history))
    patch = attempt / "changes.patch"
    write_patch(base, now, directory, patch)
    last = state.get("last")
    packet = {"shogun": str(run), "plan": str(run / "plan.md"), "repositories": state["repos"],
              "ordered_stages": state["stages"], "reviewing": scope, "changes": str(patch),
              "checks_and_observations": evidence, "open_findings": state["open"],
              "previous_reviews": state["history"], "user_decisions": state.get("accepted", []),
              "changed_sources": changes}
    # A repair round on a stage: also show what changed since Astra's previous review of it.
    if scope != "final" and last and last["scope"] == scope and last["decision"] in ("revise", "ask_user"):
        since = attempt / "since-last-review.patch"
        write_patch(last["snapshot"], now, directory, since)
        packet["changes_since_last_review"] = str(since)
    # A one-stage plan's first final review of exactly the patch Astra just approved.
    if (scope == "final" and len(state["stages"]) == 1 and last and last["scope"] == "1"
            and last["decision"] == "approve" and last["snapshot"] == now):
        packet["unchanged_since_stage_approval"] = True
    output = attempt / "response.json"
    reviewer, effort = reviewer or state["reviewer"], effort or state["effort"]
    packet["reviewer"], packet["effort"] = reviewer, effort
    save(attempt / "request.json", packet)
    # No app of the Codex account and no agent tool; `multi_agent_v2` would override `agents.enabled`.
    # A sandbox of its own: the user's Codex configuration does not decide what the reviewer may write.
    # No saved memory of other sessions either. The feature switch keeps it out of this call, and the setting keeps
    # this thread out of later memory generation: each alone leaves the other open.
    argv = [os.getenv("NITEN_CODEX", "codex"), "--disable", "multi_agent_v2", "--disable", "apps",
            "--disable", "memories", "exec",
            "--skip-git-repo-check", "--sandbox", os.getenv("NITEN_REVIEW_SANDBOX") or "read-only",
            "--json", "--model", reviewer,
            "-c", "model_reasoning_effort=" + json.dumps(effort), "-c", "agents.enabled=false",
            "-c", "memories.generate_memories=false",
            "--output-schema", str(SCHEMA), "-o", str(output), "-"]
    code, answered, tokens = None, False, dict.fromkeys(TOKEN_KEYS)
    with (attempt / "progress.jsonl").open("w", encoding="utf-8") as out:
        mark(out, type="attempt.started", call=call)
        try:
            code, reason, tokens = stream_codex(argv, state["repos"][0], PROMPT + "\n" + json.dumps(packet), out)
            if code:
                raise ValueError(f"Codex exited {code}: {reason}" if reason else
                                 f"Codex exited {code}. Check model access and retry this review.")
            verdict = read(output)
            try:
                decision, ledger = apply_verdict(state, verdict)
            except ValueError as cause:
                # Nothing of such a reply is recorded. Its folder keeps it, with the tokens it cost.
                raise ValueError(
                    f"The {'final' if scope == 'final' else 'stage ' + scope} review reply was not applied. {cause} "
                    "This attempt recorded no approval and changed no open findings. Repeat the review with the "
                    "evidence. No implementation work needs repeating. See progress for the attempt log.") from None
            answered = True
        finally:
            mark(out, type="attempt.finished", exit=code, answered=answered, **tokens)
    if (binding(run) != state["binding"] or withdrawn(run, state["sources"])
            or snapshot(state["repos"], directory) != now):
        raise ValueError("The plan, evidence or repository changed during review. Check the current version again.")
    state["reviewer"], state["effort"] = reviewer, effort
    state["open"] = ledger
    state["history"].append(str(attempt / "response.json"))
    # Count consecutive rounds without an open in-plan critical; from the second, the user decides.
    if any(f["scope"] == "in_plan" and f["severity"] == "critical" for f in ledger.values()):
        calm = 0
    elif last and last["scope"] == scope and last["decision"] not in ("approve", "accepted"):
        calm = last.get("calm", 0) + 1
    else:
        calm = 1
    if calm >= 2 and decision == "revise":
        decision = "ask_user"
    state["last"] = {"scope": scope, "decision": decision, "feedback": verdict["feedback"], "snapshot": now,
                     "calm": calm, "evidence": proof}
    if scope == "final":
        state["final"] = now if decision == "approve" else None
    elif decision == "approve":
        state["approved"].append(now)
    save(directory / "session.json", state)


def stated(state, key):
    """The applied review that gave an open finding its text: the newest one that states it. None when that cannot
    be told: a newer reply cannot be read or is no valid verdict any more, so it may have stated the finding again,
    or the reply that states it holds other words than the open finding."""
    schema = read(SCHEMA)
    for path in reversed(state["history"]):
        try:
            reply = read(Path(path))
            validate(reply, schema)
        except (OSError, ValueError):
            return None
        for item in reply["findings"]:
            if item["id"] == key:
                return path if item == state["open"][key] else None
    return None


def accept(state, scope, now, note):
    last = state.get("last")
    if not note.strip():
        raise ValueError("Give the user's decision with --note.")
    if scope != current(state):
        raise ValueError(f"The current scope is {current(state)}.")
    if not last or last["scope"] != scope or last["decision"] != "ask_user":
        raise ValueError("Niten has not asked the user about this scope.")
    if last["snapshot"] != now:
        raise ValueError("The files changed since Astra's last review. Review them again.")
    findings = {k: f for k, f in state["open"].items() if f["scope"] == "in_plan"}
    # The text stays with the decision. The feedback of a later round and the deletion below would lose it.
    state.setdefault("accepted", []).append({
        "scope": scope, "note": note.strip(), "feedback": last["feedback"], "findings": list(findings),
        "details": [{"id": k, "severity": f["severity"], "detail": f["detail"], "review": stated(state, k)}
                    for k, f in findings.items()]})
    for key in findings:
        del state["open"][key]
    if scope == "final":
        state["final"] = now
    else:
        state["approved"].append(now)
    state["last"] = {**last, "decision": "accepted"}


def locate(path):
    """The Shogun run, its current handoff binding and this plan version's Niten directory."""
    run = path.expanduser().resolve()
    if run.is_file() and run.name == "plan.md":
        run = run.parent
    if run.parent.name != "plans" or run.parent.parent.name != ".shogun" or not (run / "state.json").is_file():
        raise ValueError("Supply a Shogun .shogun/plans/<run> directory or its plan.md.")
    handoff = binding(run)
    version = hashlib.sha256(json.dumps(handoff, sort_keys=True).encode()).hexdigest()[:20]
    return run, handoff, run / "niten" / version


def execute(args):
    run, handoff, directory = locate(args.run)
    if not handoff["review"]:
        reviewed(run)
        raise ValueError("Shogun has no completed review for this plan.")
    state_file = directory / "session.json"
    if args.command != "start" and not state_file.exists():
        raise ValueError("No execution for this plan version. Check Shogun status and start the reviewed plan.")
    if args.command == "start":
        repos = list(dict.fromkeys(map(repo_root, args.repo or [Path.cwd()])))
    if args.command == "start" and not state_file.exists():
        sources = source_evidence(run, repos)
        reviewed(run)
        if binding(run) != handoff:
            raise ValueError("The Shogun handoff changed during startup. Retry.")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    (directory.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    with (directory / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another Niten call is active for this run.") from None
        if binding(run) != handoff:
            raise ValueError("The Shogun handoff changed. Recheck its status.")
        if state_file.exists():
            state = read(state_file)
            reason = withdrawn(run, state["sources"])
            if reason:
                raise ValueError(reason + " Continue in Shogun.")
            if args.command == "start" and (args.stage != state["stages"] or
                    (args.repo and list(dict.fromkeys(map(repo_root, args.repo))) != state["repos"])):
                raise ValueError("This run already has an execution. Use status to resume its original stages and repositories.")
        else:
            stages = [s.strip() for s in args.stage]
            if not all(stages) or len(set(stages)) != len(stages):
                raise ValueError("Give each plan stage a distinct, nonempty description.")
            state = {"binding": handoff, "stages": stages, "repos": repos, "approved": [], "history": [],
                     "open": {}, "reviewer": args.reviewer, "effort": args.effort, "sources": sources,
                     "baseline": snapshot(repos, directory)}
            if sources != source_evidence(run, repos) or handoff != binding(run):
                raise ValueError("The handoff changed during startup. Check Shogun and retry.")
            save(state_file, state)
        changes = changed_sources(run, state["sources"])
        now = snapshot(state["repos"], directory)
        if args.command == "review":
            review(run, directory, state, args.stage, now, sys.stdin.read(), args.reviewer, args.effort, changes)
        elif args.command == "accept":
            accept(state, args.stage, now, args.note)
            save(state_file, state)
        result = report(state, now, changes)
        if result["status"] == "complete":
            result.update(version=directory.name, result_sha256=hashlib.sha256(
                json.dumps(now, sort_keys=True).encode()).hexdigest())
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start", help="accept Shogun's reviewed handoff and capture the starting trees")
    start.add_argument("run", type=Path)
    start.add_argument("--stage", action="append", required=True, help="one original stage in plan order")
    start.add_argument("--repo", type=Path, action="append", help="implementation repository (default: current)")
    start.add_argument("--reviewer", default=os.getenv("NITEN_REVIEW_MODEL", "gpt-6.3-astra"))
    start.add_argument("--effort", default=os.getenv("NITEN_REVIEW_EFFORT", "xhigh"))
    status = sub.add_parser("status", help="resume and inspect the current stage and review")
    status.add_argument("run", type=Path)
    check = sub.add_parser("review", help="review a stage or the whole implementation, reading evidence from stdin")
    check.add_argument("run", type=Path)
    check.add_argument("--stage", required=True, help="expected stage number or final")
    check.add_argument("--reviewer", help="explicitly select another reviewer for this and following reviews")
    check.add_argument("--effort", help="explicitly select the reviewer's reasoning effort")
    accepting = sub.add_parser("accept", help="record the user's acceptance after Niten asks")
    accepting.add_argument("run", type=Path)
    accepting.add_argument("--stage", required=True, help="current stage number or final")
    accepting.add_argument("--note", required=True, help="the user's decision, in English")
    watch = sub.add_parser("progress", help="report the latest review call's progress while it runs")
    watch.add_argument("run", type=Path)
    cost = sub.add_parser("stats", help="report completed review calls, time, actions and tokens as text")
    cost.add_argument("run", type=Path)
    cost.add_argument("--json", action="store_true", help="print the figures as JSON")
    args = parser.parse_args()
    try:
        # progress only reads, so it never waits for the lock a running review holds.
        if args.command == "stats":
            result = stats(locate(args.run)[0])
            if not args.json:
                print(stats_text(result))
                return
        elif args.command == "progress":
            result = progress(locate(args.run)[2])
        else:
            result = execute(args)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f"niten: {exc}\n")


if __name__ == "__main__":
    main()
