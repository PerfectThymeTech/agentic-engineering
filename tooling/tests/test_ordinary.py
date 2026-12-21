"""Installed ordinary recovery against a disposable Git remote, never a live writer."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tooling/speckit/extensions/agentic"
EXTENSION = Path(".specify/extensions/agentic")
CLI = EXTENSION / "scripts/python/ordinary.py"
FEATURE = Path("specs/042-example")
REPO = "example/project"
DECISION = f"https://github.com/{REPO}/pull/43#issuecomment-101"
BRANCH = "copilot/example"


class OrdinaryResumeTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.work, env=self.env, check=True,
                              text=True, capture_output=True).stdout.strip()

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def checkout(self):
        self.work.mkdir()
        self.git("init", "-q", "-b", BRANCH)
        self.git("config", "user.name", "Replay")
        self.git("config", "user.email", "replay@example.com")
        self.git("remote", "add", "origin", str(self.remote))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name) / "work"
        self.remote = Path(temp.name) / "remote.git"
        self.feature = self.work / FEATURE
        self.env = dict(PATH=os.environ["PATH"], GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.checkout()
        self.git("init", "--bare", "-q", "-b", BRANCH, str(self.remote))
        shutil.copytree(SOURCE, self.work / EXTENSION, ignore=shutil.ignore_patterns("__pycache__"))
        base = self.commit("chore(example): install extension Refs #42")
        self.git("push", "origin", "HEAD:refs/heads/main")
        self.feature.mkdir(parents=True)
        for name in ("spec.md", "plan.md"):
            (self.feature / name).write_text("Deliver both results in order.\n")
        tasks = self.feature / "tasks.md"
        tasks.write_text("## Phase 1\n- [ ] T001 First\n  Check: first result\n- [ ] T002 Second\n")
        ledger = self.feature / "gates.md"
        pending = (f"---\nfeature: {FEATURE.name}\nissue: 42\nclarify: passed\nplan: done\n"
                   "tasks: done\nanalyze: passed\napproval: pending\nawaiting: human\n"
                   "implement: pending\nconverge: pending\nconverge_gap_passes: 0\n---\n## History\n")
        ledger.write_text(pending)
        reviewed = self.commit("docs(example): request approval Refs #42")
        ledger.write_text(pending.replace("approval: pending", "approval: approved\napproved_by: reviewer")
                          .replace("human", "agent").replace("implement: pending", "implement: in-progress")
                          + f"- 2026-12-21 — approved for implementation by @reviewer: {DECISION}\n")
        approval = self.commit("docs(example): record approval Refs #42")
        self.git("push", "origin", "HEAD")
        tasks.write_text(tasks.read_text().replace("[ ] T001", "[X] T001"))
        (self.work / "first.txt").write_text("first result\n")
        head = self.commit("feat(example): deliver first result (T001) Refs #42")
        self.assertEqual("first result", self.git("show", f"{head}:first.txt"))
        # Lose both the acknowledgement and the original checkout.
        subprocess.run(["git", "push", "origin", "HEAD"], cwd=self.work, env=self.env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(self.work)
        self.checkout()
        self.git("fetch", "-q", "origin")
        self.git("checkout", "-q", "-B", BRANCH, f"origin/{BRANCH}")
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertEqual("", self.git("status", "--porcelain"))
        self.start = int(time.time()) - 60
        self.env["SDD_SESSION_START"] = str(self.start)
        writer = dict(session="session-2", run=10, attempt=1, job=20, runner=30, launch=head,
                      repository=REPO, pr=43, ref=f"refs/heads/{BRANCH}", start=self.start)
        check = dict(origin="github-actions", workflow=11, run=12, attempt=1, job=13, check=14, sha=head)
        self.evidence = {
            "version": 1, "complete": True,
            "approval": dict(repository=REPO, pr=43, feature=str(FEATURE), source=DECISION,
                             author="reviewer", role="write", edited=False, reviewed=reviewed,
                             transition=approval, round=1),
            "session": dict(caller=writer, active=[writer.copy()], latest_attempt=1,
                            workflow="dynamic/copilot-swe-agent/copilot", status="in_progress",
                            scope=["T002"], holds=[], triage=[], takeover=[]),
            "action": dict(event="resume", task="T002", head=dict(repository=REPO, ref=writer["ref"], sha=head),
                           base=dict(repository=REPO, ref="refs/heads/main", sha=base), local=head,
                           prerequisites=["T001"], required=[check],
                           validation=[dict(check, latest_attempt=1, result="success")]),
            "checkpoint": dict(tip=head, transitions=[dict(task="T001", commit=head, result="success")]),
            "policy": dict(refusals=[], exhausted=[], relays=[], automatic=False, conflicts=[]),
        }

    def resume(self, evidence, cli=None, *args):
        return subprocess.run([sys.executable, "-B", cli or self.work / CLI, "resume",
                               "--feature-dir", self.feature, "--format", "json", *args],
                              input=json.dumps(evidence), cwd=self.work, env=self.env,
                              text=True, capture_output=True, timeout=15)

    def test_resume_after_lost_acknowledgement_without_optional_telemetry(self):
        paths = [self.work / CLI]
        if (ROOT / CLI).exists():
            for module in (SOURCE / "scripts/python").glob("*.py"):
                installed = ROOT / EXTENSION / module.relative_to(SOURCE)
                self.assertEqual(module.read_bytes(), installed.read_bytes(), module.name)
            paths.append(ROOT / CLI)
        refs = self.git("ls-remote", "origin")
        for path in paths:
            with self.subTest(cli=path):
                result = self.resume(self.evidence, path)
                self.assertEqual(0, result.returncode, result.stderr or result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual("resume", report["event"])
                self.assertEqual("consistent", report["result"])
                self.assertEqual(["T001"], report["confirmed"])
                self.assertEqual(["T002"], report["scope"])
                self.assertEqual("T002", report["task"])
                self.assertNotIn("next", report)
                self.assertEqual(refs, self.git("ls-remote", "origin"))
                self.assertEqual(self.evidence["checkpoint"]["tip"], self.git("rev-parse", "HEAD"))
                self.assertEqual("", self.git("status", "--porcelain"))
