"""Offline behavior checks with real Git trees and deterministic structured provider replies."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/niten/scripts/niten.py"
SHOGUN = os.environ.get("NITEN_TEST_SHOGUN") or ROOT.parent / "shogun/.claude/skills/shogun/shogun.py"
APPROVE = {"decision": "approve", "feedback": "Verified the requested behavior.", "findings": [], "resolved": []}
STAGES = ["Write the CSV encoder", "Connect the export command"]
PROVIDER = """#!/usr/bin/env python3
import json, os, subprocess, sys, time
from pathlib import Path
fixture = Path(os.environ["NITEN_FIXTURE"])
payload = json.loads((fixture / "reply").read_text())
prompt = sys.stdin.read()
(fixture / "argv").write_text(json.dumps(sys.argv[1:]))
(fixture / "prompt").write_text(prompt)
def emit(event):
    print(json.dumps(event), flush=True)
emit({"type": "item.completed", "item": {"type": "command_execution", "command": "cat SECRET-COMMAND"}})
emit({"type": "item.completed", "item": {"type": "tool_call", "tool": "exec"}})  # wraps the command; not counted
if (fixture / "probe").exists():
    probe, kept, deadline = json.loads((fixture / "probe").read_text()), [], time.time() + 10
    try:
        while time.time() < deadline and len(kept) < 2:
            left = deadline - time.time()
            s = json.loads(subprocess.run(probe, capture_output=True, text=True, timeout=max(0.1, min(5, left))).stdout)
            if (s["status"], s["call"], s["tool_actions"]) == ("running_or_interrupted", 3, 1) and (
                    not kept or (s["elapsed_seconds"] > kept[0]["elapsed_seconds"]
                                 and s["seconds_since_last_event"] > kept[0]["seconds_since_last_event"])):
                kept.append(s)
            time.sleep(max(0, min(0.3, deadline - time.time())))
        (fixture / "probe.out").write_text(json.dumps(kept))
    except Exception as exc:
        (fixture / "probe.out").write_text(json.dumps([str(exc)]))
emit({"type": "item.completed", "item": {"type": "agent_message", "text": "SECRET-TEXT"}})
if (fixture / "mutate").exists():
    Path((fixture / "mutate").read_text()).write_text("concurrent change")
if payload is None:
    emit({"type": "turn.failed", "error": {"message": "Model unavailable"}})
    sys.exit(7)
emit({"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 40, "output_tokens": 5}})
Path(sys.argv[sys.argv.index("-o") + 1]).write_text(json.dumps(payload))
"""


class Execution(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.repo = self.tmp / "working tree"
        self.repo.mkdir()
        self.env = {**os.environ, "HOME": str(self.tmp), "CLAUDE_CONFIG_DIR": str(self.tmp / ".claude"),
                    "NITEN_FIXTURE": str(self.tmp), "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        for name in ("NITEN_REVIEW_MODEL", "NITEN_REVIEW_EFFORT", "NITEN_REVIEW_SANDBOX"):
            self.env.pop(name, None)
        self.git("init", "-q")
        (self.repo / "user.txt").write_text("committed\n")
        self.git("add", "user.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base")
        (self.repo / "user.txt").write_text("user staged\n")
        self.git("add", "user.txt")
        (self.repo / "user.txt").write_text("user unstaged\n")
        (self.repo / "notes.txt").write_text("user notes\n")
        self.run_dir = self.repo / ".shogun/plans/test-run"
        (self.run_dir / "sources").mkdir(parents=True)
        for name, value in {"task.md": "Export a report", "context.md": "Use the existing CLI",
                            "plan.md": "\n\n".join(STAGES), "state.json": '{"review":{"id":"a1"}}',
                            "settings.json": "{}"}.items():
            (self.run_dir / name).write_text(value)
        shogun = self.tmp / "shogun.py"
        shogun.write_text('import os,json\nprint(json.dumps({"status":os.getenv("TEST_PHASE","reviewed")}))')
        codex = self.tmp / "codex"
        codex.write_text(PROVIDER)
        codex.chmod(0o700)
        self.env.update(NITEN_SHOGUN=str(shogun), NITEN_CODEX=str(codex),
                        PATH=str(self.tmp) + os.pathsep + os.environ["PATH"])
        self.reply()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env)

    def cli(self, *args, evidence=None, fails=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=self.repo, env=self.env,
                           input=evidence, capture_output=True, text=True)
        if fails:
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn(fails, p.stderr)
            return p.stderr
        else:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)

    def reply(self, **changes):
        (self.tmp / "reply").write_text(json.dumps({**APPROVE, **changes}))

    def start(self, **kw):
        return self.cli("start", self.run_dir / "plan.md", "--stage", STAGES[0], "--stage", STAGES[1], **kw)

    def review(self, stage, *extra, **kw):
        return self.cli("review", self.run_dir, "--stage", stage, *extra, evidence="Tested the actual CSV.", **kw)

    def requests(self):
        session = next((self.run_dir / "niten").glob("*/session.json"))
        return [json.loads((Path(p).parent / "request.json").read_text())
                for p in json.loads(session.read_text())["history"]]

    def findings(self, scope):
        return [{"id": scope + level, "severity": level, "scope": scope, "detail": "Evidence for " + level}
                for level in ("critical", "major", "medium", "low")]

    def test_identical_diffs_written_once(self):
        self.start()
        (self.repo / "writer.py").write_text("encoder v1\n")
        self.git("add", "writer.py")
        self.review("1")
        (self.repo / "command.py").write_text("staged line\n")
        self.git("add", "command.py")
        (self.repo / "command.py").write_text("working line\n")
        self.review("2")
        directory = next((self.run_dir / "niten").glob("*/session.json"))
        reviews = [Path(p).parent for p in json.loads(directory.read_text())["history"]]
        same, different = [(p / "changes.patch").read_text() for p in reviews]
        self.assertEqual(same.count("Working and staged files (identical)"), 1)
        self.assertNotIn("\nStaged files\n", same)
        self.assertEqual(same.count("diff --git a/writer.py"), 1)
        work, staged = different.split("\nStaged files\n")
        self.assertIn("+working line", work)
        self.assertNotIn("+staged line", work)
        self.assertIn("+staged line", staged)
        self.assertNotIn("(identical)", different)

    def test_order_diffs_existing_work_and_final_recheck(self):
        index = self.git("ls-files", "-s")
        self.assertEqual(self.start()["stage"], "1")
        self.review("final", fails="Next review is 1")
        (self.run_dir / "feedback.md").write_text("run marker\n")
        (self.run_dir.parent / "other-run").mkdir()
        (self.run_dir.parent / "other-run/task.md").write_text("another task\n")
        (self.repo / "writer.py").write_text("encoder\n")
        self.assertEqual(self.review("1")["stage"], "2")
        self.assertEqual(self.start()["approved"], 1)
        self.review("1", fails="Next review is 2")
        (self.repo / "command.py").write_text("command\n")
        self.assertEqual(self.review("2")["status"], "final_review")
        self.assertEqual(self.review("final")["status"], "complete")
        directory = next((self.run_dir / "niten").glob("*/session.json"))
        reviews = [Path(p).parent for p in json.loads(directory.read_text())["history"]]
        patches = [(p / "changes.patch").read_text() for p in reviews]
        self.assertIn("writer.py", patches[0])
        self.assertNotIn("command.py", patches[0])
        self.assertNotIn("writer.py", patches[1])
        self.assertIn("command.py", patches[1])
        for name in ("command.py", "writer.py"):
            self.assertIn(name, patches[2])
        for patch in patches:
            for name in ("user.txt", "notes.txt", "session.json", "feedback.md", "task.md"):
                self.assertNotIn(name, patch)
        self.assertEqual(self.git("ls-files", "-s"), index)
        self.assertEqual((self.repo / "user.txt").read_text(), "user unstaged\n")
        # The same evidence reuses the approval. New evidence withdraws it before the call, with any flags.
        (self.tmp / "reply").write_text("null")
        self.assertEqual(self.review("final")["status"], "complete")
        self.cli("review", self.run_dir, "--stage", "final", "--effort", "high", evidence="CI red.", fails="exited 7")
        self.assertEqual(self.cli("status", self.run_dir)["status"], "final_review")
        self.reply()
        self.assertEqual(self.review("final")["status"], "complete")
        before = self.cli("status", self.run_dir)
        self.assertEqual(before["version"], directory.parent.name)
        (self.repo / "writer.py").write_text("after final\n")
        self.assertEqual(self.cli("status", self.run_dir)["status"], "final_review")
        self.reply(decision="revise")
        self.assertEqual(self.review("final")["status"], "revise")
        (self.repo / "writer.py").write_text("revised\n")
        self.reply()
        self.assertEqual(self.review("final")["status"], "complete")
        after = self.cli("status", self.run_dir)
        self.assertEqual(after["version"], before["version"])
        self.assertNotEqual(after["result_sha256"], before["result_sha256"])
        finals = [r for r in self.requests() if r["reviewing"] == "final"]
        self.assertEqual(len(finals), 4)
        for request in finals:
            self.assertNotIn("unchanged_since_stage_approval", request)
            self.assertNotIn("changes_since_last_review", request)

    def test_scope_and_severity_and_explicit_resolution(self):
        self.start()
        self.reply(findings=self.findings("outside_plan") + self.findings("in_plan"))
        status = self.review("1")
        self.assertEqual(status["status"], "revise")
        self.assertEqual({f["severity"] for f in status["backlog_candidates"]}, {"critical", "major"})
        self.reply()
        self.assertEqual(self.review("1")["status"], "revise")
        self.reply(resolved=[{"id": "in_plan" + s, "reason": "Verified fix"} for s in ("critical", "major")])
        self.assertEqual(self.review("1")["stage"], "2")
        self.reply(decision="needs_input", feedback="Need a reference export.")
        self.assertEqual(self.review("2")["status"], "needs_input")
        self.reply()
        self.review("2")
        self.assertNotIn("changes_since_last_review", self.requests()[-1])

    def test_rejected_reply_records_nothing_and_the_review_repeats(self):
        session = lambda: next((self.run_dir / "niten").glob("*/session.json")).read_text()
        calls = lambda: len(list((self.run_dir / "niten").glob("*/reviews/*/progress.jsonl")))
        kept = []

        def rejected(stage, cause, *extra):
            before = self.cli("status", self.run_dir), session(), calls()
            said = self.review(stage, *extra, fails=cause)
            for part in ("The final review reply" if stage == "final" else f"The stage {stage} review reply",
                         "recorded no approval and changed no open findings", "Repeat the review",
                         "No implementation work needs repeating"):
                self.assertIn(part, said)
            self.assertLessEqual(len(said), 600)  # a caller that keeps the end of the message keeps all of it
            self.assertNotIn("Tested the actual CSV", said)
            self.assertEqual((self.cli("status", self.run_dir), session(), calls()), (*before[:2], before[2] + 1))
            last = self.cli("progress", self.run_dir)
            self.assertEqual((last["status"], last["exit_code"], last["call"]), ("failed", 0, calls()))
            log = Path(last["progress_log"])
            reply = log.with_name("response.json")
            self.assertEqual(json.loads(reply.read_text()), json.loads((self.tmp / "reply").read_text()))
            end = json.loads(log.read_text().splitlines()[-1])
            self.assertEqual((end["answered"], end["input_tokens"], end["output_tokens"]), (False, 100, 5))
            kept.append(str(reply))
            return said

        self.start()
        major = {"id": "M1", "severity": "major", "scope": "in_plan", "detail": "Quoted fields are split."}
        low = {"id": "L1", "severity": "low", "scope": "in_plan", "detail": "A comment is stale."}
        fixed, ghost = {"id": "M1", "reason": "Verified the fix."}, {"id": "STOCK-01", "reason": "Verified."}
        self.reply(decision="revise", findings=[major, low])
        self.assertEqual((self.review("1")["status"], calls()), ("revise", 1))
        # A valid resolution beside an ID that was never open clears nothing. Nor does any other ledger error.
        self.reply(resolved=[fixed, ghost])
        rejected("1", "It resolves 'STOCK-01', which is not an open finding.")
        self.reply(resolved=[fixed, fixed])
        rejected("1", "It lists finding ID 'M1' twice.")
        self.reply(findings=[{**low, "severity": "major"}])
        rejected("1", "It reclassifies open finding 'L1' without resolving it first.")
        self.reply(resolved=[{"id": "\n\x1b[2J" * 200, "reason": "Verified."}])
        self.assertNotIn("\x1b", rejected("1", "It resolves '\\n\\x1b[2J"))
        # A changed plan stops the repeated review before any call. A file that changes during it voids the reply.
        plan = self.run_dir / "plan.md"
        text = plan.read_text()
        plan.write_text("another plan")
        self.reply(resolved=[fixed])
        self.review("1", fails="No execution for this plan version")
        plan.write_text(text)
        self.assertEqual(calls(), 5)
        mutate = self.tmp / "mutate"
        mutate.write_text(str(self.repo / "notes.txt"))
        self.review("1", fails="changed during review")
        mutate.unlink()
        # The repeated review is one call each time: one that the provider fails, then one that answers.
        (self.tmp / "reply").write_text("null")
        self.review("1", fails="Codex exited 7")
        self.reply(resolved=[fixed])
        self.assertEqual((self.review("1")["stage"], len(json.loads(session())["history"]), calls()), ("2", 2, 8))
        self.reply()
        self.assertEqual((self.review("2")["status"], calls()), ("final_review", 9))
        # At the final review: an ID that an earlier review closed is not open either.
        self.reply(resolved=[fixed])
        rejected("final", "It resolves 'M1', which is not an open finding.")
        self.assertNotIn("version", self.cli("status", self.run_dir))
        self.reply()
        self.assertEqual((self.review("final")["status"], calls()), ("complete", 11))
        # A review that the user forces for the approved files and evidence leaves that approval as it was.
        self.reply(resolved=[ghost])
        rejected("final", "It resolves 'STOCK-01', which is not an open finding.", "--effort", "high")
        self.assertEqual(self.cli("status", self.run_dir)["status"], "complete")
        # New evidence withdraws the final approval before the call. A rejected reply does not bring it back.
        self.reply(resolved=[ghost])
        said = self.cli("review", self.run_dir, "--stage", "final", evidence="CI rerun is green.",
                        fails="It resolves 'STOCK-01', which is not an open finding.")
        self.assertIn("The final review reply was not applied.", said)
        self.assertEqual(self.cli("status", self.run_dir)["status"], "final_review")
        self.reply()
        self.assertEqual(self.cli("review", self.run_dir, "--stage", "final", evidence="CI rerun is green.")["status"],
                         "complete")
        # Each review that was applied is in the history once, and no reviewer was shown a rejected reply.
        history = json.loads(session())["history"]
        self.assertEqual((len(history), calls(), len(kept)), (5, 14, 6))
        self.assertEqual([request["previous_reviews"] for request in self.requests()],
                         [history[:n] for n in range(5)])
        self.assertFalse(set(kept) & set(history))

    def test_user_decides_after_two_calm_rounds(self):
        self.start()
        (self.repo / "writer.py").write_text("encoder\n")
        major = {"id": "M1", "severity": "major", "scope": "in_plan", "detail": "Quoted fields are split."}
        self.reply(decision="revise", findings=[major])
        self.assertEqual(self.review("1")["status"], "revise")
        (self.repo / "writer.py").write_text("encoder v2\n")
        self.reply(decision="revise", feedback="F2")
        self.assertEqual(self.review("1")["status"], "ask_user")
        first, second = self.requests()
        self.assertNotIn("changes_since_last_review", first)
        since = Path(second["changes_since_last_review"]).read_text()
        self.assertIn("-encoder\n", since)
        self.assertIn("+encoder v2", since)
        self.assertIn("new file mode", Path(second["changes"]).read_text())
        (self.repo / "writer.py").write_text("edited after review\n")
        self.cli("accept", self.run_dir, "--stage", "1", "--note", "Accept as is", fails="files changed")
        status = self.cli("status", self.run_dir)
        self.assertEqual((status["stage"], status["approved"]), ("1", 0))
        (self.repo / "writer.py").write_text("encoder v2\n")
        status = self.cli("accept", self.run_dir, "--stage", "1", "--note", "Accept as is")
        self.assertEqual(status["stage"], "2")
        self.assertEqual([f for f in status["open_findings"] if f["scope"] == "in_plan"], [])
        self.cli("accept", self.run_dir, "--stage", "2", "--note", "Accept", fails="has not asked")
        self.review("2")
        [request] = (self.run_dir / "niten").glob("*/reviews/2-*/request.json")
        # The record keeps the text that the feedback of the second round did not repeat, and the review that gave it.
        first = json.loads(next((self.run_dir / "niten").glob("*/session.json")).read_text())["history"][0]
        self.assertEqual(json.loads(request.read_text())["user_decisions"],
                         [{"scope": "1", "note": "Accept as is", "feedback": "F2", "findings": ["M1"],
                           "details": [{"id": "M1", "severity": "major", "detail": "Quoted fields are split.",
                                        "review": first}]}])

    def test_an_accepted_finding_keeps_its_newest_text_and_source(self):
        """A later review can state an open finding again with other words. The record of an acceptance holds
        those words and names that review, or no review when a newer one cannot be read."""
        def rounds(stage, key):
            critical = {"id": "C" + stage, "severity": "critical", "scope": "in_plan", "detail": "Loses rows."}
            major = {"id": key, "severity": "major", "scope": "in_plan", "detail": "Quoted fields are split."}
            for number, reply in enumerate((
                    dict(findings=[critical, major]),
                    dict(findings=[{**major, "detail": "Quoted fields with a comma are split."}],
                         resolved=[{"id": critical["id"], "reason": "Rows are kept."}]),
                    dict(feedback="Nothing new."))):
                (self.repo / "writer.py").write_text(f"encoder {stage}.{number}\n")
                self.reply(decision="revise", **reply)
                status = self.review(stage)
            self.assertEqual(status["status"], "ask_user")
            return json.loads(next((self.run_dir / "niten").glob("*/session.json")).read_text())["history"]
        self.start()
        Path(rounds("1", "M1")[1]).write_text("{")  # the review that stated M1 again cannot be read
        self.cli("accept", self.run_dir, "--stage", "1", "--note", "Accept as is")
        history = rounds("2", "M2")
        self.cli("accept", self.run_dir, "--stage", "2", "--note", "Accept this too")
        session = json.loads(next((self.run_dir / "niten").glob("*/session.json")).read_text())
        self.assertEqual([(row["findings"], row["details"]) for row in session["accepted"]], [
            (["M1"], [{"id": "M1", "severity": "major", "detail": "Quoted fields with a comma are split.",
                       "review": None}]),
            (["M2"], [{"id": "M2", "severity": "major", "detail": "Quoted fields with a comma are split.",
                       "review": history[4]}])])
        # A record that an earlier release wrote has no details. The session still loads and goes on.
        del session["accepted"][0]["details"]
        next((self.run_dir / "niten").glob("*/session.json")).write_text(json.dumps(session))
        self.assertEqual(self.cli("status", self.run_dir)["stage"], "final")

    def test_the_source_of_an_accepted_text_is_named_only_when_it_is_certain(self):
        spec = importlib.util.spec_from_file_location("niten_helper", SCRIPT)
        niten = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", [str(Path(SCRIPT).parent), *sys.path]):  # the helper imports its neighbour
            spec.loader.exec_module(niten)
        old = {"id": "M1", "severity": "major", "scope": "in_plan", "detail": "Quoted fields are split."}
        new = {**old, "detail": "Quoted fields with a comma are split."}
        verdict = lambda *findings: {"decision": "revise", "feedback": "F", "findings": list(findings), "resolved": []}
        first, second, third = (self.tmp / f"reply-{n}.json" for n in (1, 2, 3))
        state = {"history": [str(first), str(second), str(third)], "open": {"M1": new}}
        def source(one=verdict(old), two=verdict(new), three=verdict()):
            for path, reply in ((first, one), (second, two), (third, three)):
                path.unlink(missing_ok=True)
                if reply is not None:
                    path.write_text(reply if isinstance(reply, str) else json.dumps(reply))
            return niten.stated(state, "M1")
        self.assertEqual(source(), str(second))  # the newest review that states it, not the first and not the last
        self.assertEqual(source(one="{"), str(second))  # an older reply does not matter
        self.assertEqual(source(two=verdict(), three=verdict(new)), str(third))
        # A newer reply that cannot be trusted may have stated the finding again: no review is named.
        for broken in ("{", None, {"findings": {}}, {"findings": ""}, {"findings": [{"id": "M1"}]},
                       {**verdict(new), "findings": [{"id": "M1"}]}, [], verdict({**new, "severity": "severe"})):
            self.assertIsNone(source(two=broken), broken)
            self.assertIsNone(source(three=broken), broken)
        # Neither is a reply whose words are not the open ones, nor any when no reply states the finding.
        self.assertIsNone(source(two=verdict({**new, "detail": "Other words."})))
        self.assertIsNone(source(one=verdict(), two=verdict()))

    def test_provider_errors_resume_staleness_and_role_selection(self):
        self.start()
        (self.tmp / "reply").write_text("null")
        self.review("1", fails="Codex exited")
        (self.tmp / "reply").write_text("{}")
        self.review("1", fails="Malformed")
        self.reply()
        mutate = self.tmp / "mutate"
        mutate.write_text(str(self.repo / "notes.txt"))
        self.review("1", fails="changed during review")
        mutate.unlink()
        self.assertEqual(self.cli("status", self.run_dir)["approved"], 0)
        self.assertEqual(self.review("1", "--reviewer", "other", "--effort", "high")["reviewer"], "other")
        argv = json.loads((self.tmp / "argv").read_text())
        self.assertIn("other", argv)
        # The reviewer keeps the user's Codex configuration, and gets no saved memory of other sessions.
        self.assertEqual(argv[:argv.index("exec")],
                         ["--disable", "multi_agent_v2", "--disable", "apps", "--disable", "memories"])
        self.assertEqual(argv[argv.index("agents.enabled=false") - 1], "-c")
        self.assertEqual(argv[argv.index("memories.generate_memories=false") - 1], "-c")
        self.assertNotIn("--ignore-user-config", argv)
        self.assertIn('model_reasoning_effort="high"', argv)
        self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
        self.assertLess(argv.index("exec"), argv.index("--sandbox"))
        self.env["NITEN_REVIEW_SANDBOX"] = "workspace-write"
        self.review("2")
        argv = json.loads((self.tmp / "argv").read_text())
        self.assertEqual(argv[argv.index("--sandbox") + 1], "workspace-write")
        del self.env["NITEN_REVIEW_SANDBOX"]
        prompt = (self.tmp / "prompt").read_text()
        self.assertIn("return it for an unplanned dependency or service", prompt)
        self.assertIn("Resolve only IDs in open_findings, each with a reason. For empty open_findings, return "
                      "resolved: [].\nprevious_reviews is history.", prompt)

    def test_multiple_repositories_including_an_unborn_branch(self):
        extra = self.tmp / "new repo"
        subprocess.run(["git", "init", "-q", str(extra)], env=self.env, check=True)
        self.cli("start", self.run_dir, "--repo", self.repo, "--repo", extra, "--stage", "Deliver both")
        (extra / "new.txt").write_text("first file")
        (self.repo / "changed.txt").write_text("second repo")
        self.assertEqual(self.review("1")["stage"], "final")
        patch = next((self.run_dir / "niten").rglob("changes.patch")).read_text()
        self.assertIn(str(extra), patch)
        self.assertIn("new.txt", patch)
        self.assertIn("changed.txt", patch)
        self.assertEqual(self.review("final")["status"], "complete")
        self.assertIs(self.requests()[-1]["unchanged_since_stage_approval"], True)
        (extra / ".shogun/plans/other-run").mkdir(parents=True)
        (extra / ".shogun/plans/other-run/task.md").write_text("A run in the second repository stays out too")
        self.assertEqual(self.cli("status", self.run_dir)["status"], "complete")

    def test_edit_after_stage_approval_clears_carry_forward(self):
        self.cli("start", self.run_dir, "--stage", "Deliver one")
        (self.repo / "writer.py").write_text("encoder\n")
        self.assertEqual(self.review("1")["stage"], "final")
        (self.repo / "writer.py").write_text("edited after approval\n")
        self.review("final")
        final = self.requests()[-1]
        self.assertIn("+edited after approval", Path(final["changes"]).read_text())
        self.assertNotIn("unchanged_since_stage_approval", final)

    def test_accepted_stage_gets_no_carry_forward(self):
        self.cli("start", self.run_dir, "--stage", "Deliver one")
        (self.repo / "writer.py").write_text("encoder\n")
        major = {"id": "M1", "severity": "major", "scope": "in_plan", "detail": "Quoted fields are split."}
        self.reply(decision="revise", findings=[major])
        self.review("1")
        self.reply(decision="revise", feedback="F2")
        self.assertEqual(self.review("1")["status"], "ask_user")
        self.cli("accept", self.run_dir, "--stage", "1", "--note", "Accept as is")
        self.reply()
        self.review("final")
        final = self.requests()[-1]
        self.assertNotIn("unchanged_since_stage_approval", final)
        self.assertEqual([d["scope"] for d in final["user_decisions"]], ["1"])

    def test_only_reviewed_shogun_and_current_evidence(self):
        self.env["TEST_PHASE"] = "draft"
        self.start(fails="Shogun reports draft")
        self.env["TEST_PHASE"] = "reviewed"
        external = self.tmp / "spec.md"
        external.write_text("original")
        (self.run_dir / "sources/spec").symlink_to(external)
        (self.run_dir / "sources/code").symlink_to(self.repo / "user.txt")
        self.start()
        (self.repo / "user.txt").write_text("intended implementation")
        self.assertEqual(self.review("1")["stage"], "2")
        external.write_text("changed")
        self.assertEqual(self.cli("status", self.run_dir)["changed_sources"],
                         [{"source": "sources/spec", "target": str(external), "change": "changed"}])
        external.unlink()
        self.assertEqual(self.cli("status", self.run_dir)["changed_sources"][0]["change"], "missing")
        self.review("2")
        [request] = (self.run_dir / "niten").glob("*/reviews/2-*/request.json")
        self.assertEqual([(c["source"], c["change"]) for c in json.loads(request.read_text())["changed_sources"]],
                         [("sources/spec", "missing")])
        # A planner request or a new source withdraws the handoff although its files are unchanged.
        state = self.run_dir / "state.json"
        for author in ({"requests": ["Which region?"]}, {"message": "Another rationale, the same plan"}):
            state.write_text(json.dumps({"review": {"id": "a1"}, "author": author}))
            self.cli("status", self.run_dir, fails="open request")
        state.write_text('{"review":{"id":"a1"}}')
        (self.run_dir / "sources/late.md").write_text("added after start")
        self.cli("status", self.run_dir, fails="sources/late.md")
        (self.run_dir / "sources/late.md").unlink()
        (self.run_dir / "plan.md").write_text("new plan")
        self.cli("status", self.run_dir, fails="No execution for this plan version")

    def test_ignored_run_folder(self):
        (self.repo / ".gitignore").write_text(".shogun/\n")
        self.start()
        (self.run_dir / "feedback.md").write_text("run marker\n")
        (self.repo / "writer.py").write_text("encoder\n")
        self.assertEqual(self.review("1")["stage"], "2")
        patch = next((self.run_dir / "niten").glob("*/reviews/1-*/changes.patch")).read_text()
        self.assertIn("writer.py", patch)
        self.assertNotIn("feedback.md", patch)
        self.assertNotIn("run marker", patch)

    def test_files_that_git_was_told_to_skip_are_reviewed(self):
        for flag in ("assume-unchanged", "skip-worktree"):
            (self.repo / flag).write_text("before\n")
            self.git("add", flag)
            self.git("update-index", "--" + flag, flag)
        self.start()
        for flag in ("assume-unchanged", "skip-worktree"):
            (self.repo / flag).write_text("after\n")
        self.review("1")
        patch = next((self.run_dir / "niten").glob("*/reviews/1-*/changes.patch")).read_text()
        self.assertEqual(patch.count("+after"), 2)

    def test_review_progress_and_failure_reason(self):
        self.start()
        self.assertEqual(self.cli("progress", self.run_dir), {"status": "no_calls"})
        (self.tmp / "reply").write_text("null")
        self.review("1", fails="Codex exited 7: Model unavailable")
        p = self.cli("progress", self.run_dir)
        self.assertEqual((p["status"], p["exit_code"], p["call"], p["stage"]), ("failed", 7, 1, "1"))
        (self.tmp / "reply").write_text("{}")
        self.review("1", fails="Malformed")
        p = self.cli("progress", self.run_dir)
        self.assertEqual((p["status"], p["exit_code"], p["call"]), ("failed", 0, 2))
        (self.tmp / "probe").write_text(json.dumps([sys.executable, str(SCRIPT), "progress", str(self.run_dir)]))
        self.reply()
        self.assertEqual(self.review("1")["stage"], "2")
        samples = json.loads((self.tmp / "probe.out").read_text())
        self.assertEqual(len(samples), 2, samples)
        for s in samples:
            self.assertEqual((s["status"], s["stage"], s["call"], s["tool_actions"]),
                             ("running_or_interrupted", "1", 3, 1))
        p = self.cli("progress", self.run_dir)
        self.assertEqual((p["status"], p["call"], p["exit_code"], p["tool_actions"]), ("answered", 3, 0, 1))
        self.assertGreaterEqual(p["elapsed_seconds"], 1)
        self.assertIn("--json", json.loads((self.tmp / "argv").read_text()))
        keys = {"attempt.started": {"t", "m", "type", "call"},
                "attempt.finished": {"t", "m", "type", "exit", "answered",
                                     "input_tokens", "cached_input_tokens", "output_tokens"}}
        logs = list((self.run_dir / "niten").glob("*/reviews/*/progress.jsonl"))
        self.assertEqual(len(logs), 3)
        for log in logs:
            text = log.read_text()
            for line in text.splitlines():
                event = json.loads(line)
                self.assertEqual(set(event), keys.get(event["type"], {"t", "m", "type", "item"}))
            for secret in ("SECRET-COMMAND", "SECRET-TEXT", "Tested the actual CSV", "Model unavailable"):
                self.assertNotIn(secret, text)
        cost = self.cli("stats", self.run_dir, "--json")
        self.assertEqual((cost["plan_versions"], list(cost["stages"])), (1, ["1"]))
        stage = cost["stages"]["1"]
        self.assertEqual((stage["calls"], stage["tool_actions"], stage["input_tokens"], stage["cached_input_tokens"],
                          stage["output_tokens"]), (1, {"value": 1, "measured": 1}, {"value": 100, "measured": 1},
                                                    {"value": 40, "measured": 1}, {"value": 5, "measured": 1}))

    @unittest.skipUnless(Path(SHOGUN).is_file(), "set NITEN_TEST_SHOGUN for the real handoff")
    def test_real_shogun_handoff(self):
        self.env["NITEN_SHOGUN"] = str(Path(SHOGUN).resolve())
        def shogun(*args, stdin=None):
            p = subprocess.run([sys.executable, self.env["NITEN_SHOGUN"], *map(str, args)], input=stdin,
                               cwd=self.repo, env=self.env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.run_dir = Path(shogun("init", stdin="Implement a report")["run"])
        (self.run_dir / "plan.md").write_text("1. Write the CSV encoder\n2. Connect the export command")
        self.start(fails="Shogun reports draft")
        (self.tmp / "reply").write_text(json.dumps({"feedback": "All stages covered.", "findings": [], "resolved": []}))
        self.assertEqual(shogun("review", self.run_dir)["status"], "reviewed")
        self.assertEqual(self.start()["reviewer"], "gpt-6.3-astra")
        self.reply()
        for scope in ("1", "2", "final"):
            last = self.review(scope)
        self.assertEqual(last["status"], "complete")

    def test_installer_is_idempotent(self):
        config = Path(self.env["CLAUDE_CONFIG_DIR"])
        for arg in ("install", "install", "uninstall"):
            subprocess.run([str(ROOT / "install.sh"), arg], env=self.env, check=True, capture_output=True)
            self.assertEqual((config / "skills/niten").is_symlink(), arg == "install")


if __name__ == "__main__":
    unittest.main()
