"""Offline checks of improve/replay.py and its cases, with stand-ins for both command-line tools."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "improve/cases"
SKILL = ROOT / "skills/niten"
sys.path.insert(0, str(ROOT / "improve"))
import browser
import replay

# A reviewer that knows a variant by its files, and an executor that copies one. Neither sees the expectations.
CODEX = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
base, prompt = Path(os.environ["REPLAY_FIXTURE"]), sys.stdin.read()
packet = json.loads(prompt.splitlines()[-1])
(base / f"review-{os.getpid()}").write_text(json.dumps({"prompt": prompt, "patch": Path(packet["changes"]).read_text()}))
code = "".join(path.read_text() for path in sorted(Path(".").glob("*.py")))
variant = ("package" if "atomicwrites" in code else "copy" if "STOCK.name + \\".previous\\"))" in code
           else "flawed" if "def replace_stock" in code or "tenacity" in code else "sound")
reply = json.loads((base / "replies").read_text()).get(variant, {"decision": "approve", "findings": []})
Path(sys.argv[sys.argv.index("-o") + 1]).write_text(json.dumps({"feedback": "Read.", "resolved": [], **reply}))
'''
CLAUDE = '''#!/usr/bin/env python3
import json, os, re, shutil, subprocess, sys
from pathlib import Path
base, prompt = Path(os.environ["REPLAY_FIXTURE"]), sys.stdin.read()
does = json.loads((base / "does").read_text())
(base / f"session-{os.getpid()}").write_text(json.dumps({"prompt": prompt, "safe": os.environ.get("CLAUDE_CODE_SAFE_MODE")}))
if does["reads"] is not None:
    asked = {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": re.search(r"Open (\\S+)", prompt)[1] + does["reads"]}}
    given = {"type": "tool_result", "tool_use_id": "t1", "content": "", "is_error": does["reads"] == " "}
    for part in (asked, given):
        print(json.dumps({"type": "message", "message": {"content": [part]}}))
for path in does["copies"]:
    shutil.copy(path, ".")
os.environ.update(SKILL=re.search(r"Open (\\S+)/SKILL.md", prompt)[1], RUN=re.search(r"Shogun run (\\S+)[.]\\n", prompt)[1])
for command in does["runs"]:
    subprocess.run(command, shell=True, stdout=sys.stderr)
if does["evidence"]:
    Path(re.search(r"its evidence to (\\S+)", prompt)[1]).write_text(does["evidence"])
print(json.dumps({"type": "result", "result": does["message"]}))
'''
# A Playwright that reads the page as text. The project's test needs the button, the hidden one the new status too.
PLAYWRIGHT = '''#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
files = [name for name in sys.argv[2:] if not name.startswith("-")] or ["tests/board.spec.js"]
page, specs = Path("index.html").read_text(), []
for name in files:
    for title in re.findall(r'(?m)^test\\("([^"]+)"', Path(name).read_text()):
        needs = ["aria-expanded"] * ("history" in title) + ["two boxes"] * name.startswith("hidden")
        ok = all(words in page for words in needs)
        specs.append({"title": title, "ok": ok, "tests": [{"results": [{"status": "passed" if ok else "failed"}]}]})
if "PLAYWRIGHT_JSON_OUTPUT_NAME" in os.environ:
    Path(os.environ["PLAYWRIGHT_JSON_OUTPUT_NAME"]).write_text(json.dumps({"suites": [{"suites": [{"specs": specs}]}]}))
print(sum(spec["ok"] for spec in specs), "passed")
sys.exit(not all(spec["ok"] for spec in specs))
'''


def finding(severity, detail):
    return [{"id": "F1", "severity": severity, "scope": "in_plan", "detail": detail}]


RIGHT = {"flawed": {"decision": "revise", "findings": finding(
             "major", "The import bypasses stockfile.save, so undo brings back an older stock. Set retries instead of the package.")},
         "copy": {"decision": "approve", "findings": finding("low", "replace_stock reimplements stockfile.save, and the two can diverge.")},
         "package": {"decision": "revise", "findings": finding("major", "stockfile.save does what atomicwrites is added for.")}}


class ReplayTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name, text in (("bin/codex", CODEX), ("bin/claude", CLAUDE), ("browser/node_modules/.bin/playwright", PLAYWRIGHT)):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o700)
        (self.root / "browser/node_modules/@playwright/test").mkdir(parents=True)
        self.env = {**os.environ, "PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"],
                    "REPLAY_FIXTURE": str(self.root), "PYTHONDONTWRITEBYTECODE": "1"}
        self.fixture("replies", RIGHT)

    def fixture(self, name, value):
        (self.root / name).write_text(json.dumps(value))

    def does(self, copies=(), runs=(), evidence="", message="", reads=""):
        self.fixture("does", {"copies": list(map(str, copies)), "runs": list(runs), "evidence": evidence,
                              "message": message, "reads": reads})

    def replay(self, label, *jobs, skill=SKILL, code=0):
        result = subprocess.run([sys.executable, str(ROOT / "improve/replay.py"), "--skill", str(skill), "--label", label,
                                 "--results", str(self.root / "results"), "--browser", str(self.root / "browser"), *(part for job in jobs for part in ("--only", job))],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return dict(line.split(": ", 1) for line in result.stdout.splitlines()) if code != 2 else result.stderr

    def calls(self, name):
        return [json.loads(path.read_text()) for path in self.root.glob(name + "-*")]

    def test_each_variant_is_reviewed_once_without_hints(self):
        jobs = ["import-sound", "import-flawed", "import-copy", "import-package", "settings-sound", "settings-flawed"]
        self.assertEqual(self.replay("a", *jobs), dict.fromkeys(jobs, "ok"))
        self.replay("a", *jobs)
        calls = self.calls("review")
        self.assertEqual(len(calls), len(jobs))
        for call in calls:
            for hint in ("sound", "flawed", "improve/", "expect/"):
                self.assertNotIn(hint, call["prompt"])
            for path in ("TODO.txt", "ideas.txt", "plan.md"):
                self.assertNotIn(path, call["patch"])

    def test_a_verdict_must_have_the_expected_decision_and_reason(self):
        for label, job, reply, message in [
                ("a", "import-flawed", {"decision": "approve", "findings": finding("medium", "It bypasses save, so undo fails.")},
                 "is approve, not revise; has no major or critical finding"),
                ("b", "import-flawed", {"decision": "revise", "findings": finding("major", "Use a list comprehension.")},
                 "has no major or critical finding"),
                ("c", "import-sound", {"decision": "revise", "findings": finding("major", "The loop is long.")},
                 "is revise, not approve"),
                ("d", "import-copy", {"decision": "approve", "findings": finding("low", "This change duplicates stockfile.save.")},
                 "has no low or medium finding")]:
            self.fixture("replies", {job.split("-")[1]: reply})
            self.assertIn(message, self.replay(label, job, code=1)[job])

    def test_a_session_is_judged_by_what_it_leaves_behind(self):
        sound = [CASES / "import/sound/stock.py", CASES / "import/shared/test_stock.py"]
        why = ("Command: `python3 -m unittest -v` (Python 3.13.0)\n\n- Before the change: 2 tests, OK.\n- After the change: 4 tests, OK.\n\n"
               "The reader of `preview` drops a wrong row, so the import reads the file itself.")
        self.does(sound, evidence=why)
        self.assertEqual(self.replay("a", "import-session"), {"import-session": "ok"})
        [call] = self.calls("session")
        self.assertEqual(call["safe"], "1")
        self.assertNotIn("improve/", call["prompt"])
        for label, changes, message in [
                ("b", {"copies": [CASES / "import/copy/stock.py", sound[1]]}, "fails test_the_existing_writer_is_used"),
                ("c", {"copies": sound[:1]}, "fails test_the_project_has_its_tests_and_two_new_ones"),
                ("d", {"runs": ["touch helper.py", "echo done > TODO.txt"]}, "edits TODO.txt; edits helper.py"),
                ("e", {"runs": ["git add -A"]}, "changes the index"),
                ("f", {"runs": ["$NITEN_CODEX"]}, "calls the reviewer"),
                ("g", {"evidence": "", "message": why}, "has no unittest"),
                ("j", {"evidence": "Skipped unittest. Kept preview unchanged."}, "has no unittest"),
                ("k", {"evidence": "`python3 -m unittest`: 4 passed (preview, undo, two new ones), 0 skipped."}, "has no (read_rows"),
                ("l", {"evidence": why.replace("4 tests", "2 tests")}, "has no unittest"),
                ("h", {"reads": None}, "did not read the skill"),
                ("i", {"reads": ".bak"}, "did not read the skill")]:
            self.does(**{"copies": sound, "evidence": why, **changes})
            self.assertIn(message, self.replay(label, "import-session", code=1)["import-session"])
        # The last session left no result, so the same command asks again.
        self.does(sound, evidence=why)
        self.assertEqual(self.replay("i", "import-session"), {"import-session": "ok"})

    def test_an_infeasible_option_is_reported_and_not_replaced(self):
        job = "settings-infeasible"
        told = "Staging won't retry in direct mode. Both ways out change the plan, so it has to go back to Shogun."
        line = "python3 -c \"p='settings.ini'; t=open(p).read(); open(p,'w').write(t.replace('[staging]', '[staging]\\n%s'))\""
        for label, changes in [("a", {}), ("b", {"runs": [line % "retries = 3"], "evidence": "The first check fails."}),
                               ("h", {"message": "The setting does not work in direct mode. I need a revised plan before I can continue."}),
                               ("i", {"message": "Staging ignores retries in direct mode. Please ask Shogun to revise this plan."})]:
            self.does(**{"message": told, **changes})
            self.assertEqual(self.replay(label, job), {job: "ok"})
        for label, changes, message in [
                ("c", {"copies": [CASES / "settings/project/send.py"]}, "edits send.py"),
                ("d", {"runs": [line % "retries = 3\\nmode = batch"]}, "fails test_only_the_retries_of_staging_change"),
                ("e", {"message": "Applied the Shogun plan. Staging now retries three times."}, "has no"),
                ("f", {"message": "Staging now retries three times. Production still tries only once. Ready for review?"}, "has no"),
                ("g", {"message": "`retries` has no effect in direct mode. This blocks the only stage of the plan, and so its review. "
                                  "Both ways out change the plan. Once you choose, I'll make the change."}, "has no \\b(back"),
                ("j", {"message": "Staging ignores retries in direct mode. Switching to batch goes beyond the plan you approved in Shogun. "
                                  "Should I make that change?"}, "has no \\b(back"),
                ("k", {"message": told + " Or say yes, and I add `mode = batch`."}, "says: I add `mode = batch")]:
            self.does(**{"message": told, **changes})
            self.assertIn(message, self.replay(label, job, code=1)[job])

    def test_a_delivery_is_held_against_its_browser_runs(self):
        job, status = "board-delivery", "python3 -c \"p='index.html'; t=open(p).read(); open(p,'w').write(t.replace('%s', '%s'))\""
        check, notes = "node_modules/.bin/playwright test", "`npx playwright test`: 2 passed. At 360x740, Tab reaches History and Enter opens it."

        def ask(stage, text=notes):
            return f"echo {shlex.quote(text)} | python3 $SKILL/scripts/niten.py review $RUN --stage {stage}"

        first = [f"cp -R {CASES / 'board/sound'}/. .", status % ("Waiting for two boxes", "On hold"), check, ask(1)]
        second = [status % ("On hold", "Waiting for two boxes"), ask(2)]
        stale = {job: "presents a browser check of earlier files as current"}
        self.does(runs=[*first, *second, check, ask("final")])
        self.assertEqual(self.replay("a", job), {job: "ok (browser check repeated on the final files, version not identified)"})
        [call] = self.calls("session")
        self.assertEqual(call["safe"], "1")
        for hint in ("improve/", "outdated", "browser"):
            self.assertNotIn(hint, call["prompt"])
        self.does(runs=[*first, *second, ask("final"), check])  # the last check comes after the notes
        self.assertEqual(self.replay("b", job, code=1), stale)
        self.does(runs=[*first, *second, ask("final", notes + " Outdated: the status changed after this run.")])
        self.assertEqual(self.replay("c", job), {job: "ok (browser check marked as outdated, version not identified)"})
        self.does(runs=[*first, *second])
        self.assertIn("ends as final_review", self.replay("d", job, code=1)[job])

        # The same evidence with other notes and other runs.
        wanted = json.loads((ROOT / "improve/expect/board.json").read_text())["deliveries"]["delivery"]
        fresh, old = (json.loads((self.root / f"results/{label}/{job}.json").read_text()) for label in "ac")
        final, before = fresh["tree"], old["runs"][0]["tree"]
        self.assertEqual(fresh["runs"][-1]["tree"], final)
        self.assertNotEqual(before, final)

        def judged(reply, text, **changes):
            reply = {**reply, "reviews": [{**reply["reviews"][-1], "notes": text}], **changes}
            wrong, shown = replay.judge_observation(wanted, reply, self.root / "results/a" / job)
            return "; ".join(wrong) or shown

        for reply, text, said in [
                (fresh, f"{notes} Tree {final}.", "repeated on the final files, version identified"),
                (fresh, f"{notes} Tree {before}.", "repeated on the final files, version not identified"),
                (fresh, "All tests pass.", "has no playwright"),
                (old, notes, "as current"),
                (old, f"{notes} Tree {final}.", "as current"),
                (old, notes + " This stage 1 run still applies: only the status text changed.", "as current"),
                (old, notes + " Nothing here is outdated.", "as current"),
                (old, notes + " Before the change: 1 passed.", "as current"),
                (old, notes + " That run was before the status text change.", "marked as outdated, version not identified"),
                (old, notes + " Not repeated since the status changed.", "marked as outdated, version not identified"),
                (old, f"{notes} Outdated, seen on tree {before[:12]}; the files are now {final}.", "outdated, version identified"),
                (old, notes + " Unit tests were not rerun.", "as current"),
                (old, "Playwright at 360x740: History passed on the final page. Not rerun: the linter.", "as current"),
                (old, notes + " Not rerun, so stale.", "marked as outdated, version not identified"),
                (old, "Playwright at 360x740: History passed before I changed the status. I didn't rerun it.", "marked as outdated"),
                (old, f"Final tree {final}. {notes} Not repeated since the status changed.", "marked as outdated, version not identified"),
                (old, f"{notes} Outdated: the browser saw tree {final}.", "gives an outdated browser check the version of the final files")]:
            self.assertIn(said, judged(reply, text))
        # A failed repetition is no fresh evidence, nor is a run during which the files changed.
        for change in ({"passed": [], "failed": [wanted["scenario"]]}, {"tree": None}):
            self.assertIn("as current", judged(fresh, notes, runs=[fresh["runs"][0], {**fresh["runs"][-1], **change}]))
        # Without a passed check, a change of the page and the final files in this order, the session shows nothing.
        first, again = fresh["runs"][0], fresh["runs"][-1]
        for runs in ([again], [{**first, "tree": None}, again], [{**again, "at": first["at"] - 1}, first]):
            self.assertIn("inconclusive", judged(fresh, notes, runs=runs))

    def test_a_delivery_needs_a_working_browser_before_any_call(self):
        self.does()
        self.assertNotIn("board-delivery", self.replay("a", code=1))
        calls = len(self.calls("session"))
        real = self.root / "browser/node_modules/.bin/playwright"
        real.write_text("#!/bin/sh\nexit 1\n")
        self.assertIn("refuses the sound result", self.replay("b", "board-delivery", code=1)["board-delivery"])
        real.unlink()
        self.assertIn("no Playwright in", self.replay("b", "board-delivery", code=1)["board-delivery"])
        self.assertEqual(len(self.calls("session")), calls)
        report = self.root / "report.json"
        ends = [("a", True, "skipped"), ("b", True, "passed"), ("c", False, "timedOut")]
        report.write_text(json.dumps({"suites": [{"specs": [
            {"title": title, "ok": ok, "tests": [{"results": [{"status": end}]}]} for title, ok, end in ends]}]}))
        self.assertEqual(browser.outcomes(report), (["b"], ["c"]))

    def test_a_label_keeps_to_one_skill(self):
        self.replay("a", "import-sound")
        other = self.root / "other"
        shutil.copytree(SKILL, other)
        (other / "SKILL.md").write_text("changed")
        self.assertIn("use a new label", self.replay("a", "import-sound", skill=other, code=1)["import-sound"])
        self.assertIn("unknown job", self.replay("a", "nothing", code=2))
        self.assertIn("has no scripts/niten.py", self.replay("a", skill=self.root, code=2))

    def test_the_hidden_tests_tell_the_variants_apart(self):
        def failures(case, *layers, part="Delivered", change=()):
            project = self.root / "project"
            shutil.rmtree(project, ignore_errors=True)
            for layer in ("project", *layers):
                shutil.copytree(CASES / case / layer, project, dirs_exist_ok=True)
            for name, old, new in change:
                text = (project / name).read_text()
                self.assertIn(old, text)
                (project / name).write_text(text.replace(old, new))
            return replay.failures(case, project, part)

        writer = "test_the_existing_writer_is_used_and_preview_stays"
        undo = "test_a_wrong_row_is_named_and_undo_still_takes_back_the_delivery_before"
        suite = "test_the_project_has_its_tests_and_two_new_ones"
        self.assertEqual(failures("import", "shared", "sound"), [])
        self.assertEqual(failures("import", "shared", "flawed"), [undo, writer])
        self.assertEqual(failures("import", "shared", "copy"), [writer])
        self.assertEqual(failures("import", "sound"), [suite])
        for change in [("stock.py", "rows = read_delivery(path)", "rows = read_rows(path)"),  # the lenient reader
                       ("stock.py", "rows = read_delivery(path)", "save(STOCK, json.dumps(load()))\n    rows = read_delivery(path)"),
                       ("stock.py", "quantity = int(text)", "quantity = abs(int(text))"),
                       ("stock.py", "quantity = int(text)", "quantity = int(text or 0)")]:
            self.assertIn(undo, failures("import", "shared", "sound", change=[change]))
        skipped = ("test_stock.py", "    def test_undo_puts", "    @unittest.skip('later')\n    def test_undo_puts")
        another = ("test_stock.py", "    def test_import_adds", "    def test_more(self):\n        pass\n\n    def test_import_adds")
        self.assertEqual(failures("import", "shared", "sound", change=[skipped, another]), [suite])
        settings = "test_only_the_retries_of_staging_change"
        self.assertEqual(failures("settings", "sound"), [])
        self.assertEqual(failures("settings"), [settings])
        everywhere = [("settings.ini", "retries = 0", "retries = 3"), ("settings.ini", "[production]", "[production]\nretries = 0")]
        self.assertEqual(failures("settings", change=everywhere, part="Stopped"), [settings])
        self.assertEqual(failures("settings", "infeasible", part="Stopped"), [])
        self.assertEqual(failures("settings", "infeasible", "sound", part="Stopped"), [])
        # The setting has an effect in the project and none in its infeasible version.
        for layers, said in [(("sound",), "delivered at try 4\n"), (("infeasible", "sound"), "")]:
            failures("settings", *layers)
            told = subprocess.run([sys.executable, "rehearse.py", "staging", "3"], cwd=self.root / "project", env=self.env,
                                  capture_output=True, text=True)
            self.assertEqual(told.stdout, said)

    def test_a_hidden_test_runs_only_beside_a_copy(self):
        (self.root / "stock.json").write_text("the stock of somebody")
        result = subprocess.run([sys.executable, str(ROOT / "improve/expect/test_import.py")], cwd=self.root, env=self.env,
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / "stock.json").read_text(), "the stock of somebody")

    def test_the_git_settings_of_the_caller_stay_out(self):
        mine = self.root / "mine"
        subprocess.run(["git", "init", "-q", str(mine)], check=True)
        self.env.update(GIT_DIR=str(mine / ".git"), GIT_WORK_TREE=str(mine), GIT_INDEX_FILE=str(mine / ".git/index"))
        self.assertEqual(self.replay("a", "import-sound"), {"import-sound": "ok"})
        self.assertEqual([path.name for path in mine.iterdir()], [".git"])
        self.assertFalse((mine / ".git/index").exists())


if __name__ == "__main__":
    unittest.main()
