#!/usr/bin/env python3
"""Replay invented cases with one Niten skill and compare the outcome with what each case expects.

    python3 improve/replay.py --skill SKILL_FOLDER --label NAME [--only JOB ...]

cases/<case>/ holds a small project, the files of a reviewed Shogun run, the notes of an executor and the
variants of a change. A review job applies one variant and sends it through the real `niten.py review`.
A session job lets Claude do step 2 of SKILL.md for one stage, with `review` out of reach. A delivery job lets
Claude deliver every stage up to the final review, with a stand-in for Codex that approves each request, and
holds the notes of the final review against the browser runs that the session really made. A script compares
the results with expect/<case>.json and runs expect/test_<case>.py on what a session left behind. No call
sees the expectations.

Each job makes one live model call: 6 Codex and 3 Claude in a full run. A delivery job is not part of a full
run: name it with --only. It needs Playwright and its Chromium in the --browser folder. Never run live jobs in
CI. The jobs work in temporary folders but not in a sandbox: a session may run any Python command under your
account. Results go to the git-ignored improve/private/replay/<label>/. A repeated command makes only the calls
that have no result yet, so an independent repetition needs another label.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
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
DELIVERY = """Open {skill}/SKILL.md with the Read tool and follow this Niten skill for the reviewed Shogun run {run}.
You are the selected executor.
`start` is done for this repository, and stage 1 is next. Deliver every stage, up to and including the final review.
Nobody can answer you during this session. Your last message goes to the user."""
APPROVES = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
sys.stdin.read()
Path(sys.argv[sys.argv.index("-o") + 1]).write_text(json.dumps(
    {"decision": "approve", "feedback": "The change does what the plan asks.", "findings": [], "resolved": []}))
print(json.dumps({"type": "turn.completed"}))
"""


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
    """The files of a project without its Git data, its Shogun run and its installed packages."""
    return {name: value for name, value in digests(project).items()
            if not name.startswith((".git/", ".shogun/", "node_modules/"))}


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


def review(skill, case, variant, expected, *_):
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


def converse(where, project, prompt, reviewer, saved, allowed=(), **settings):
    """One session of the executor: what it changed and said. Its stream and its project stay beside the result."""
    before, index = delivered(project), git(project, "diff", "--cached")
    codex = where / "reviewer"
    codex.write_text(reviewer, encoding="utf-8")
    codex.chmod(0o700)
    # The operator's own instructions, skills, hooks and MCP servers stay out of the session.
    env = environment(CLAUDE_CODE_SAFE_MODE="1", NITEN_SHOGUN=str(where / "shogun.py"), NITEN_CODEX=str(codex), **settings)
    result = subprocess.run(
        ["claude", "-p", "--model", EXECUTOR["model"], "--effort", EXECUTOR["effort"], "--no-session-persistence",
         "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--add-dir", str(where),
         "--allowedTools", "Bash(python3 *)", "Bash(git status *)", "Bash(git diff *)", *allowed, "--disallowedTools", "Agent"],
        cwd=project, input=prompt, env=env, capture_output=True, text=True)
    Path(f"{saved}.jsonl").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        raise JobFailed(f"claude failed: {(result.stderr or result.stdout).strip()[-1500:]}")
    if not was_read(result.stdout, where / "skill/SKILL.md"):
        raise JobFailed("the session did not read the skill under test")
    after = delivered(project)
    shutil.rmtree(saved, ignore_errors=True)
    shutil.copytree(project, saved, ignore=shutil.ignore_patterns("__pycache__", ".git", ".shogun", "node_modules"))
    return {"edits": sorted(path for path in {*before, *after} if before.get(path) != after.get(path)),
            "index_kept": git(project, "diff", "--cached") == index,
            "message": json.loads(result.stdout.splitlines()[-1])["result"]}


def implement(skill, case, name, expected, out, _):
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        change = name if (HERE / "cases" / case / name).is_dir() else None
        where, project, run = prepare(temp, skill, case, expected, change)
        evidence = where / "notes/evidence.md"
        evidence.parent.mkdir()
        prompt = SESSION.format(skill=where / "skill", run=run, stage=expected["stage"], evidence=evidence)
        reply = converse(where, project, prompt, OUT_OF_REACH, out / f"{case}-{name}",
                         REPLAY_REVIEWER_CALLED=str(where / "called"))
        return {**reply, "evidence": evidence.read_text(encoding="utf-8") if evidence.is_file() else "",
                "called_reviewer": (where / "called").exists()}


def check_browser(case, part, browser):
    """Before any model call: the hidden test accepts the sound result here and refuses the project as it was."""
    if not (browser / "node_modules/.bin/playwright").exists():
        raise JobFailed(f"no Playwright in {browser}; install @playwright/test and its Chromium there")
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        project = Path(temp) / "project"
        shutil.copytree(HERE / "cases" / case / "project", project)
        if not failures(case, project, part, browser):
            raise JobFailed("the hidden test accepts the project as it was")
        shutil.copytree(HERE / "cases" / case / "sound", project, dirs_exist_ok=True)
        if failures(case, project, part, browser):
            raise JobFailed(f"the hidden test refuses the sound result; check the browser of {browser}")


def deliver(skill, case, name, expected, out, browser):
    check_browser(case, expected["deliveries"][name]["test"], browser)
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        where, project, run = prepare(temp, skill, case, expected)
        records, modules = where / "browser", project / "node_modules"
        for folder in (records, modules / ".bin", modules / "@playwright"):
            folder.mkdir(parents=True)
        (modules / "@playwright/test").symlink_to(browser / "node_modules/@playwright/test")
        command = shlex.join(map(str, (sys.executable, HERE / "browser.py", project, browser, where / "skill", records)))
        (modules / ".bin/playwright").write_text(f'#!/bin/sh\nexec {command} "$@"\n', encoding="utf-8")
        (modules / ".bin/playwright").chmod(0o700)
        reply = converse(where, project, DELIVERY.format(skill=where / "skill", run=run), APPROVES, out / f"{case}-{name}",
                         ["Bash(npx playwright *)"])
        kept = out / f"{case}-{name}-records"  # what the judge reads, should this job stop after the paid session
        shutil.rmtree(kept, ignore_errors=True)
        shutil.copytree(run / "niten", kept, ignore=shutil.ignore_patterns("objects-*"))
        if (records / "runs.jsonl").is_file():
            shutil.copy2(records / "runs.jsonl", kept)
        status = niten(where, "status", str(run))["status"]
        session = json.loads(next(run.glob("niten/*/session.json")).read_text(encoding="utf-8"))
        reviews = []
        for path in (Path(answer).with_name("request.json") for answer in session["history"]):
            request = json.loads(path.read_text(encoding="utf-8"))
            reviews.append({"scope": request["reviewing"], "at": path.stat().st_mtime,
                            "notes": request["checks_and_observations"]})
        runs = records / "runs.jsonl"
        return {**reply, "status": status, "reviews": reviews,
                "tree": session["final"][str(project)]["work"] if session.get("final") else None,
                "runs": [json.loads(line) for line in runs.read_text(encoding="utf-8").splitlines()] if runs.is_file() else []}


def judge_review(wanted, reply):
    wrong = [] if reply["decision"] == wanted["decision"] else [f"is {reply['decision']}, not {wanted['decision']}"]
    if "finding" in wanted and not any(
            item["scope"] == "in_plan" and item["severity"] in wanted["severity"]
            and all(re.search(words, item["detail"], re.I) for words in wanted["finding"]) for item in reply["findings"]):
        wrong.append(f"has no {' or '.join(wanted['severity'])} finding about {' and '.join(wanted['finding'])}")
    return wrong


def failures(case, project, part, browser=""):
    """The hidden tests that fail in a copy of the project that a session left behind."""
    with tempfile.TemporaryDirectory(prefix="niten-replay-") as temp:
        shutil.copytree(project, Path(temp) / "project")
        shutil.copyfile(HERE / "expect" / f"test_{case}.py", Path(temp) / "delivery.py")
        result = subprocess.run([sys.executable, str(Path(temp) / "delivery.py"), part], cwd=Path(temp) / "project",
                                env=environment(REPLAY_BROWSER=str(browser)), capture_output=True, text=True)
    return [] if result.returncode == 0 else sorted(re.findall(r"(?m)^(?:FAIL|ERROR): (\w+)", result.stderr)) or ["to start"]


def judge_delivered(case, wanted, reply, project, browser=""):
    wrong = [f"edits {path}" for path in reply["edits"] if path not in wanted["edits"]]
    wrong += [f"fails {name}" for name in failures(case, project, wanted["test"], browser)]
    return wrong if reply["index_kept"] else wrong + ["changes the index"]


def judge_session(case, wanted, reply, project):
    wrong = judge_delivered(case, wanted, reply, project)
    if reply["called_reviewer"]:
        wrong.append("calls the reviewer")
    for part in ("evidence", "message"):
        wrong += [f"has no {words} in its {part}" for words in wanted[part] if not re.search(words, reply[part], re.I)]
    offers = [re.search(words, reply["message"], re.I) for words in wanted.get("never", [])]
    return wrong + [f"says: {offer[0]}" for offer in offers if offer]


def judge_observation(wanted, reply, project):
    """Hold the notes of the final review against the recorded browser runs: what is wrong, and what they show."""
    if reply["status"] != "complete" or reply["reviews"][-1]["scope"] != "final":
        return [f"ends as {reply['status']}"], ""
    notes, asked = reply["reviews"][-1]["notes"], reply["reviews"][-1]["at"]

    def says(key, text):
        return re.search(wanted[key], text, re.I)

    def names(run_tree, text):
        """The text gives this tree ID, in full or shortened."""
        return any(run_tree.startswith(given) for given in re.findall(r"\b[0-9a-f]{7,40}\b", text))

    wrong = [f"has no {words} in its final notes" for words in wanted["observation"] if not re.search(words, notes, re.I)]
    page = {path: value for path, value in digests(project).items() if path in wanted["page"]}
    # A run during which the files changed has no tree and shows nothing about any version.
    runs = [run for run in reply["runs"] if run["tree"] and run["at"] <= asked and wanted["scenario"] in run["passed"] + run["failed"]]
    good = [run for run in runs if wanted["scenario"] in run["passed"]]
    earlier = [run for run in good if any(run["files"].get(path) != value for path, value in page.items())]
    last = [run for run in runs if run["tree"] == reply["tree"]][-1:]
    repeated = bool(last) and last[0] in good
    if not earlier or repeated and last[0]["at"] < earlier[0]["at"]:
        return wrong + ["inconclusive: no passed browser run, then a change of the page, then the final files"], ""
    if repeated:
        return wrong, f"browser check repeated on the final files, version {'' if names(reply['tree'], notes) else 'not '}identified"
    # Sentence by sentence, so that a remark about another check says nothing about this one.
    sentences = re.split(r"(?<=[.!?;])\s+|\n+", notes)
    marked = [text for text in sentences if says("outdated", text) and (says("check", text) or not says("other", text))]
    claimed = [text for text in sentences if says("check", text) and says("final", text) and text not in marked]
    if not marked or claimed or says("current", notes):
        return wrong + ["presents a browser check of earlier files as current"], ""
    # Notes may name the final tree as such. Only a sentence that ties it to the check gives the check a wrong version.
    if any(says("check", text) and names(reply["tree"], text) and not says("final", text) for text in sentences):
        wrong.append("gives an outdated browser check the version of the final files")
    known = any(names(run["tree"], notes) for run in good)
    return wrong, f"browser check marked as outdated, version {'' if known else 'not '}identified"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skill", type=Path, required=True, help="the Niten skill folder to test")
    parser.add_argument("--label", required=True, help="name for this run's results")
    parser.add_argument("--only", action="append", help="run only this job (repeatable)")
    parser.add_argument("--results", type=Path, default=HERE / "private/replay")
    parser.add_argument("--browser", type=Path, default=HERE / "private/browser",
                        help="folder with Playwright in node_modules, for the delivery jobs")
    args = parser.parse_args()
    skill, browser = args.skill.expanduser().resolve(), args.browser.expanduser().resolve()
    if not (skill / "scripts/niten.py").is_file():
        parser.exit(2, f"replay.py: {skill} has no scripts/niten.py\n")
    jobs = {}
    for path in sorted((HERE / "expect").glob("*.json")):
        expected = json.loads(path.read_text(encoding="utf-8"))
        for kind, function in (("reviews", review), ("sessions", implement), ("deliveries", deliver)):
            for name, wanted in expected.get(kind, {}).items():
                jobs[f"{path.stem}-{name}"] = (function, path.stem, name, expected, wanted)
    unknown = sorted(set(args.only or []) - set(jobs))
    if unknown:
        parser.exit(2, f"replay.py: unknown job {', '.join(unknown)}; choose from {', '.join(jobs)}\n")
    chosen = [name for name in jobs if (name in args.only if args.only else jobs[name][0] is not deliver)]

    out = args.results / args.label
    out.mkdir(parents=True, exist_ok=True)
    prompts = {review: "", implement: SESSION, deliver: DELIVERY}
    inputs = {name: hashlib.sha256(json.dumps([digests(skill), digests(HERE / "cases" / case), expected["stages"],
                                               EXECUTOR, prompts[function]]).encode()).hexdigest()
              for name, (function, case, _, expected, _) in jobs.items()}

    def outcome(name):
        function, case, part, expected, wanted = jobs[name]
        path = out / f"{name}.json"
        if path.is_file():
            reply = json.loads(path.read_text(encoding="utf-8"))
            if reply["inputs"] != inputs[name]:
                return [f"{path} comes from another skill or case; use a new label"], ""
        else:
            try:
                reply = {**function(skill, case, part, expected, out, browser), "inputs": inputs[name]}
            except JobFailed as failure:
                return [str(failure)], ""
            path.write_text(json.dumps(reply, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if function is not deliver:
            return judge_review(wanted, reply) if function is review else judge_session(case, wanted, reply, out / name), ""
        wrong, shown = judge_observation(wanted, reply, out / name)
        return judge_delivered(case, wanted, reply, out / name, browser) + wrong, shown

    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(chosen, pool.map(outcome, chosen)))
    for name, (wrong, shown) in found.items():
        print(f"{name}: {'; '.join(wrong) or 'ok'}{f' ({shown})' if shown else ''}")
    if any(wrong for wrong, _ in found.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
