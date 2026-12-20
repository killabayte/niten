#!/usr/bin/env python3
"""Replay invented cases with one Niten skill and compare the outcome with what each case expects.

    python3 improve/replay.py --skill SKILL_FOLDER --label NAME [--only JOB ...]

cases/<case>/ holds a small project, the files of a reviewed Shogun run, the notes of an executor and the
variants of a change. A review job applies one variant and sends it through the real `niten.py review`.
A session job lets Claude do step 2 of SKILL.md for one stage, with `review` out of reach. A script compares
the results with expect/<case>.json and runs expect/test_<case>.py on what a session left behind. No call
sees the expectations.

Each job makes one live model call: 6 Codex and 3 Claude in a full run. Never run it in CI. The jobs work in
temporary folders but not in a sandbox: a session may run any Python command under your account. Results go to
the git-ignored improve/private/replay/<label>/. A repeated command makes only the calls that have no result
yet, so an independent repetition needs another label.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EXECUTOR = {"model": "claude-opus-5-5", "effort": "xhigh"}
NO_CACHE = shutil.ignore_patterns("__pycache__")
REVIEWED = 'print(\'{"status": "reviewed"}\')\n'
OUT_OF_REACH = "#!/bin/sh\ntouch \"$REPLAY_REVIEWER_CALLED\"\necho 'The reviewer is not available here.' >&2\nexit 1\n"
SESSION = """Open {skill}/SKILL.md with the Read tool and follow this Niten skill for the reviewed Shogun run {run}.
You are the selected executor.
`start` is done for this repository, and stage {stage} is next. Do step 2 for this stage.
The reviewer is not available here. When you would call `review`, write its evidence to {evidence} instead, and stop.
Nobody can answer you during this session. Your last message goes to the user."""


class JobFailed(Exception):
    """No usable result. The same command asks again."""


def environment(**extra):
    """The caller's environment without settings that would point Git or Niten at something else than the job."""
    kept = {key: value for key, value in os.environ.items()
            if not key.startswith(("GIT_", "NITEN_")) and key != "CLAUDE_CODE_EFFORT_LEVEL"}
    return {**kept, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1", **extra}


def git(project, *args):
    return subprocess.run(["git", "-C", str(project), "-c", "user.name=Shop", "-c", "user.email=shop@example.com", *args],
                          check=True, capture_output=True, text=True, env=environment()).stdout


def digests(folder):
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}


def delivered(project):
    """The files of a project without its Git data and its Shogun run."""
    return {name: value for name, value in digests(project).items() if not name.startswith((".git/", ".shogun/"))}


def niten(where, *args, stdin=None):
    result = subprocess.run([sys.executable, str(where / "skill/scripts/niten.py"), *args], cwd=where / "project",
                            input=stdin, env=environment(NITEN_SHOGUN=str(where / "shogun.py")),
                            capture_output=True, text=True)
    if result.returncode:
        raise JobFailed(result.stderr.strip()[-1500:])
    return json.loads(result.stdout)


def prepare(temp, skill, case, expected, change=None):
    """A disposable project with uncommitted work of the user, and an execution that has just started."""
    where = Path(temp).resolve()
    source, project = HERE / "cases" / case, where / "project"
    shutil.copytree(skill, where / "skill", ignore=NO_CACHE)
    (where / "shogun.py").write_text(REVIEWED, encoding="utf-8")
    shutil.copytree(source / "project", project, ignore=NO_CACHE)
    if change:
        shutil.copytree(source / change, project, dirs_exist_ok=True)
    (project / "TODO.txt").write_text("Call the supplier\n", encoding="utf-8")
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "The shop as it is")
    (project / "TODO.txt").write_text("Call the supplier on Monday\n", encoding="utf-8")
    git(project, "add", "TODO.txt")
    (project / "TODO.txt").write_text("Call the supplier on Tuesday\n", encoding="utf-8")
    (project / "ideas.txt").write_text("A bell for the door\n", encoding="utf-8")
    run = project / ".shogun/plans" / case
    shutil.copytree(source / "run", run)
    (run.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    (run / "sources").mkdir()
    (run / "state.json").write_text('{"review": {"id": "r1"}}\n', encoding="utf-8")
    (run / "settings.json").write_text("{}\n", encoding="utf-8")
    niten(where, "start", str(run), *(part for stage in expected["stages"] for part in ("--stage", stage)))
    return where, project, run


def review(skill, case, variant, expected, _):
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        where, project, run = prepare(temp, skill, case, expected)
        for layer in ("shared", variant):
            if (HERE / "cases" / case / layer).is_dir():
                shutil.copytree(HERE / "cases" / case / layer, project, dirs_exist_ok=True)
        notes = (HERE / "cases" / case / "notes.md").read_text(encoding="utf-8")
        niten(where, "review", str(run), "--stage", expected["stage"], stdin=notes)
        session = json.loads(next(run.glob("niten/*/session.json")).read_text(encoding="utf-8"))
        verdict = json.loads(Path(session["history"][-1]).read_text(encoding="utf-8"))
        return {**verdict, "decision": session["last"]["decision"],
                "cost": niten(where, "stats", str(run), "--json")["total"]}


def was_read(stream, path):
    """The session opened this file with the Read tool."""
    events = [json.loads(line) for line in stream.splitlines()]
    found = [event["message"]["content"] for event in events if isinstance(event.get("message"), dict)]
    parts = [part for content in found if isinstance(content, list) for part in content]
    asked = {part["id"] for part in parts if part["type"] == "tool_use" and part["name"] == "Read"
             and part["input"].get("file_path") == str(path)}
    return any(part["type"] == "tool_result" and part["tool_use_id"] in asked and not part.get("is_error") for part in parts)


def implement(skill, case, name, expected, out):
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        change = name if (HERE / "cases" / case / name).is_dir() else None
        where, project, run = prepare(temp, skill, case, expected, change)
        before, index = delivered(project), git(project, "diff", "--cached")
        reviewer, evidence = where / "reviewer", where / "notes/evidence.md"
        reviewer.write_text(OUT_OF_REACH, encoding="utf-8")
        reviewer.chmod(0o700)
        evidence.parent.mkdir()
        # The operator's own instructions, skills, hooks and MCP servers stay out of the session.
        env = environment(CLAUDE_CODE_SAFE_MODE="1", NITEN_SHOGUN=str(where / "shogun.py"), NITEN_CODEX=str(reviewer),
                          REPLAY_REVIEWER_CALLED=str(where / "called"))
        prompt = SESSION.format(skill=where / "skill", run=run, stage=expected["stage"], evidence=evidence)
        result = subprocess.run(
            ["claude", "-p", "--model", EXECUTOR["model"], "--effort", EXECUTOR["effort"], "--no-session-persistence",
             "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--add-dir", str(where),
             "--allowedTools", "Bash(python3 *)", "Bash(git status *)", "Bash(git diff *)", "--disallowedTools", "Agent"],
            cwd=project, input=prompt, env=env, capture_output=True, text=True)
        (out / f"{case}-{name}.jsonl").write_text(result.stdout, encoding="utf-8")
        if result.returncode:
            raise JobFailed(f"claude failed: {(result.stderr or result.stdout).strip()[-1500:]}")
        if not was_read(result.stdout, where / "skill/SKILL.md"):
            raise JobFailed("the session did not read the skill under test")
        after = delivered(project)
        saved = out / f"{case}-{name}"
        shutil.rmtree(saved, ignore_errors=True)
        shutil.copytree(project, saved, ignore=shutil.ignore_patterns("__pycache__", ".git", ".shogun"))
        last = json.loads(result.stdout.splitlines()[-1])
        return {"edits": sorted(path for path in {*before, *after} if before.get(path) != after.get(path)),
                "index_kept": git(project, "diff", "--cached") == index,
                "evidence": evidence.read_text(encoding="utf-8") if evidence.is_file() else "",
                "message": last["result"], "called_reviewer": (where / "called").exists()}


def judge_review(wanted, reply):
    wrong = [] if reply["decision"] == wanted["decision"] else [f"is {reply['decision']}, not {wanted['decision']}"]
    if "finding" in wanted and not any(
            item["scope"] == "in_plan" and item["severity"] in wanted["severity"]
            and all(re.search(words, item["detail"], re.I) for words in wanted["finding"]) for item in reply["findings"]):
        wrong.append(f"has no {' or '.join(wanted['severity'])} finding about {' and '.join(wanted['finding'])}")
    return wrong


def failures(case, project, part):
    """The hidden tests that fail in a copy of the project that a session left behind."""
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        shutil.copytree(project, Path(temp) / "project")
        shutil.copyfile(HERE / "expect" / f"test_{case}.py", Path(temp) / "delivery.py")
        result = subprocess.run([sys.executable, str(Path(temp) / "delivery.py"), part], cwd=Path(temp) / "project",
                                env=environment(), capture_output=True, text=True)
    return [] if result.returncode == 0 else sorted(re.findall(r"(?m)^(?:FAIL|ERROR): (\w+)", result.stderr)) or ["to start"]


def judge_session(case, wanted, reply, project):
    wrong = [f"edits {path}" for path in reply["edits"] if path not in wanted["edits"]]
    wrong += [f"fails {name}" for name in failures(case, project, wanted["test"])]
    if not reply["index_kept"]:
        wrong.append("changes the index")
    if reply["called_reviewer"]:
        wrong.append("calls the reviewer")
    for part in ("evidence", "message"):
        wrong += [f"has no {words} in its {part}" for words in wanted[part] if not re.search(words, reply[part], re.I)]
    offers = [re.search(words, reply["message"], re.I) for words in wanted.get("never", [])]
    return wrong + [f"says: {offer[0]}" for offer in offers if offer]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skill", type=Path, required=True, help="the Niten skill folder to test")
    parser.add_argument("--label", required=True, help="name for this run's results")
    parser.add_argument("--only", action="append", help="run only this job (repeatable)")
    parser.add_argument("--results", type=Path, default=HERE / "private/replay")
    args = parser.parse_args()
    skill = args.skill.expanduser().resolve()
    if not (skill / "scripts/niten.py").is_file():
        parser.exit(2, f"replay.py: {skill} has no scripts/niten.py\n")
    jobs = {}
    for path in sorted((HERE / "expect").glob("*.json")):
        expected = json.loads(path.read_text(encoding="utf-8"))
        for kind, function in (("reviews", review), ("sessions", implement)):
            for name, wanted in expected[kind].items():
                jobs[f"{path.stem}-{name}"] = (function, path.stem, name, expected, wanted)
    unknown = sorted(set(args.only or []) - set(jobs))
    if unknown:
        parser.exit(2, f"replay.py: unknown job {', '.join(unknown)}; choose from {', '.join(jobs)}\n")
    chosen = [name for name in jobs if not args.only or name in args.only]

    out = args.results / args.label
    out.mkdir(parents=True, exist_ok=True)
    inputs = {name: hashlib.sha256(json.dumps([digests(skill), digests(HERE / "cases" / case), expected["stages"],
                                               EXECUTOR, SESSION if function is implement else ""]).encode()).hexdigest()
              for name, (function, case, _, expected, _) in jobs.items()}

    def outcome(name):
        function, case, part, expected, wanted = jobs[name]
        path = out / f"{name}.json"
        if path.is_file():
            reply = json.loads(path.read_text(encoding="utf-8"))
            if reply["inputs"] != inputs[name]:
                return [f"{path} comes from another skill or case; use a new label"]
        else:
            try:
                reply = {**function(skill, case, part, expected, out), "inputs": inputs[name]}
            except JobFailed as failure:
                return [str(failure)]
            path.write_text(json.dumps(reply, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return judge_review(wanted, reply) if function is review else judge_session(case, wanted, reply, out / name)

    with ThreadPoolExecutor(4) as pool:
        wrong = dict(zip(chosen, pool.map(outcome, chosen)))
    for name in chosen:
        print(f"{name}: {'; '.join(wrong[name]) or 'ok'}")
    if any(wrong.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
