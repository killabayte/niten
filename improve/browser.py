#!/usr/bin/env python3
"""The Playwright of a delivery job: runs the real one and records which files each test run saw.

    python3 browser.py PROJECT BROWSER SKILL RECORDS ARGUMENT...

`replay.py` puts it at node_modules/.bin/playwright of the project, where `npx playwright` finds it. Each
`playwright test` adds a line to RECORDS/runs.jsonl: the tree ID that Niten gives the working files, their
digests, and the titles of the tests that passed or failed. The tree is null when the files changed during
the run. Reports and other output stay in RECORDS, outside the project. Nothing is installed or downloaded.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from replay import delivered


def specs(suite):
    yield from suite.get("specs", [])
    for inner in suite.get("suites", []):
        yield from specs(inner)


def outcomes(report):
    """The titles of the tests that passed and of those that failed. A skipped test is in neither list."""
    passed, failed = [], []
    for spec in specs(json.loads(report.read_text(encoding="utf-8"))) if report.is_file() else ():
        ends = {result["status"] for test in spec["tests"] for result in test["results"]}
        if ends - {"skipped"}:
            (passed if spec["ok"] and "passed" in ends else failed).append(spec["title"])
    return passed, failed


def main():
    project, browser, skill, records = map(Path, sys.argv[1:5])
    args = sys.argv[5:]
    if args[:1] != ["test"]:
        sys.exit("Only `playwright test` is available here.")
    sys.path.insert(0, str(skill / "scripts"))
    from snapshot import snapshot

    def tree():
        return snapshot([str(project)], records)[str(project)]["work"]

    report = records / "report.json"
    report.unlink(missing_ok=True)
    before, files = tree(), delivered(project)
    code = subprocess.run([str(browser / "node_modules/.bin/playwright"), *args, "--reporter=list,json",
                           f"--output={records / 'output'}"],
                          env={**os.environ, "PLAYWRIGHT_JSON_OUTPUT_NAME": str(report)}).returncode
    passed, failed = outcomes(report)
    with (records / "runs.jsonl").open("a", encoding="utf-8") as out:
        out.write(json.dumps({"at": time.time(), "tree": before if tree() == before else None, "files": files,
                              "exit": code, "passed": passed, "failed": failed}) + "\n")
    sys.exit(code)


if __name__ == "__main__":
    main()
