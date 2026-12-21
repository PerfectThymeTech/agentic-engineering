"""Installed ordinary recovery against a disposable Git remote, never a live writer."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from copy import deepcopy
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
        refs = self.git("ls-remote", "--heads", "origin").splitlines()
        advertised = {ref: sha for sha, ref in (line.split() for line in refs)}
        self.evidence = {
            "version": 1, "complete": True, "advertised": advertised,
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

    def status(self, raw="", fmt="json", code=0):
        result = subprocess.run([sys.executable, "-B", self.work / CLI, "status",
                                 "--feature-dir", self.feature, "--format", fmt],
                                input=raw, cwd=self.work, env=self.env, text=True, capture_output=True, timeout=15)
        self.assertEqual(code, result.returncode, result.stderr or result.stdout)
        self.assertNotIn("sensitive-value", result.stderr + result.stdout)
        if fmt == "text":
            return result.stdout
        report = json.loads(result.stdout)
        self.assertEqual("report" if not code else "stop", report["result"])
        self.assertEqual("status", report["event"])
        self.assertIsNone(report["task"])
        self.assertNotIn("next", report)
        return report

    def test_status_without_usable_observations_is_not_zero_progress(self):
        self.evidence["action"].update(event="status", task=None)
        raw = json.dumps(self.evidence)
        for data in ("", "{", "null", '{"complete":false,' + raw[1:],
                     json.dumps(dict(self.evidence, complete=False)),
                     json.dumps(dict(self.evidence, command="touch sensitive-value"))):
            with self.subTest(data=data[:10]):
                report = self.status(data)
                self.assertEqual(self.evidence["checkpoint"]["tip"], report["local"])
                self.assertIsNone(report["confirmed"])
                self.assertIn("confirmed", report["unknown"])
                self.assertTrue(report["reason"])
        text = self.status(fmt="text")
        self.assertIn("result=report", text)
        self.assertIn("unknown", text)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_status_preserves_remote_facts_without_granting_work(self):
        action = self.evidence["action"]
        action.update(event="status", task=None)
        raw = json.dumps(self.evidence)
        self.assertIn("T001", self.status(raw, "text"))
        report = self.status(raw)
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual(action["head"]["sha"], report["head"])
        self.assertEqual(action["base"]["sha"], report["base"])
        self.assertFalse(report["unfinished"])
        self.assertEqual([], report["pending"])
        self.assertNotIn("confirmed", report["unknown"])
        self.assert_stop(self.evidence)
        self.evidence["session"]["holds"] = ["hold"]
        report = self.status(raw=json.dumps(self.evidence))
        self.assertEqual(["T001"], report["confirmed"])
        self.assertIn("holds", report["reason"])
        self.evidence["session"]["holds"] = []
        action["validation"][0]["result"] = "failure"
        self.assertEqual(["T001"], self.status(json.dumps(self.evidence))["confirmed"])
        (self.work / "second.txt").write_text("not published\n")
        report = self.status(json.dumps(self.evidence))
        self.assertTrue(report["unfinished"])
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual("?? second.txt", self.git("status", "--porcelain"))

    def test_status_rejects_mismatched_action_and_revisions(self):
        refs = self.git("ls-remote", "origin")
        self.assertIsNone(self.status(json.dumps(self.evidence))["confirmed"])
        self.evidence["action"].update(event="status", task=None)
        for path, value in (("task", "T002"), ("head.ref", "refs/heads/main"),
                            ("base.ref", "refs/heads/main~1"), ("local", "a" * 40),
                            ("head.sha", "--help"), ("base.sha", "b" * 40)):
            with self.subTest(path=path):
                data = deepcopy(self.evidence)
                target = data["action"]
                *keys, field = path.split(".")
                for key in keys:
                    target = target[key]
                target[field] = value
                self.assertIsNone(self.status(json.dumps(data))["confirmed"])
        self.assertEqual(refs, self.git("ls-remote", "origin"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_status_requires_only_a_safe_readable_ledger(self):
        original = self.feature
        self.feature = self.work / "specs/../specs/042-example"
        self.status(code=1)
        self.feature = original
        (self.feature / "tasks.md").unlink()
        self.status()
        ledger = self.feature / "gates.md"
        ledger.write_text("not a ledger\n")
        self.status(code=1)
        ledger.unlink()
        ledger.symlink_to(self.work / "first.txt")
        self.status(code=1)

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

    def assert_stop(self, evidence):
        result = self.resume(evidence)
        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual("stop", report["result"])
        self.assertTrue(report["reason"])
        self.assertIn(report["actor"], ("agent", "maintainer"))
        self.assertFalse(report["task"])
        self.assertNotIn("next", report)
        return report

    def test_missing_or_conflicting_observations_stop(self):
        head = self.evidence["checkpoint"]["tip"]
        for path, value in (
            ("version", True), ("complete", False), ("approval.source", DECISION + "9"),
            ("approval.edited", True), ("approval.author", "other"), ("approval.role", "read"),
            ("approval.transition", head), ("approval.round", 2), ("approval.reviewed", head),
            ("approval.feature", "specs/043-other"), ("session.caller.job", 99),
            ("session.caller.attempt", 2), ("session.caller.run", 42), ("session.latest_attempt", 2),
            ("session.active", self.evidence["session"]["active"] * 2), ("session.holds", ["hold"]),
            ("session.takeover", [3]), ("session.triage", [1]), ("session.scope", ["T001", "T002"]),
            ("action.event", "save"), ("action.task", "T001"), ("action.head.ref", "refs/heads/main"),
            ("action.head.repository", "other/project"), ("action.base.sha", head),
            ("action.local", "0" * 40), ("advertised.refs/heads/main", head),
            ("action.prerequisites", []), ("action.validation", []), ("action.required", []),
            ("action.validation.0.result", "failure"), ("action.validation.0.latest_attempt", 2),
            ("action.validation.0.job", 99), ("action.validation.0.origin", "other"),
            ("action.validation.0.sha", "0" * 40), ("checkpoint.tip", "0" * 40),
            ("checkpoint.transitions", []), ("checkpoint.transitions.0.task", "T002"),
            ("checkpoint.transitions.0.commit", self.evidence["approval"]["transition"]),
            ("checkpoint.transitions.0.result", "failure"), ("policy.exhausted", ["credit"]),
            ("policy.refusals", ["platform"]), ("policy.conflicts", ["base"]),
            ("policy.automatic", True), ("policy.relays", [{}] * 9),
        ):
            with self.subTest(path=path):
                evidence = deepcopy(self.evidence)
                target = evidence
                *keys, field = path.split(".")
                for key in keys:
                    target = target[int(key) if isinstance(target, list) else key]
                target[field] = value
                self.assert_stop(evidence)
        for field in self.evidence:
            with self.subTest(missing=field):
                self.assert_stop({k: v for k, v in self.evidence.items() if k != field})

    def test_unsafe_input_and_selector(self):
        for data in ("", "[]", '{"version": 2, ' + json.dumps(self.evidence)[1:],
                     json.dumps(dict(self.evidence, grant="sensitive-value"))):
            result = subprocess.run([sys.executable, "-B", self.work / CLI, "resume", "--format", "json",
                                     "--feature-dir", self.feature], cwd=self.work, env=self.env,
                                    input=data, capture_output=True, text=True, timeout=15)
            self.assertEqual(1, result.returncode)
            self.assertEqual("stop", json.loads(result.stdout)["result"])
            self.assertNotIn("sensitive-value", result.stdout + result.stderr)
        self.assertEqual(2, self.resume(self.evidence, None, "--advanced").returncode)
        self.feature = self.work.parent
        self.assert_stop(self.evidence)

    def test_timer_and_advisory_data(self):
        self.evidence["readings"] = {"context": 500, "usage": 30, "observed": 1}
        self.assertEqual(0, self.resume(self.evidence).returncode)
        self.env["SDD_SESSION_START"] = str(self.start - 10)
        self.assert_stop(self.evidence)
        for start in (int(time.time()) - 48 * 60, int(time.time()) + 60):
            self.env["SDD_SESSION_START"] = str(start)
            for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
                writer["start"] = start
            self.assert_stop(self.evidence)

    def test_subtract_confirmed_task_from_original_scope(self):
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = self.evidence["approval"]["transition"]
        session["scope"] = ["T001", "T002"]
        result = self.resume(self.evidence)
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertEqual(["T002"], json.loads(result.stdout)["scope"])
        session["scope"] = ["T002"]
        self.assert_stop(self.evidence)

    def test_dirty_or_unpublished_work_is_not_confirmation(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[ ] T002", "[X] T002"))
        self.assert_stop(self.evidence)
        self.commit("feat(example): complete second result (T002) Refs #42")
        self.assert_stop(self.evidence)
        self.evidence["action"]["local"] = self.git("rev-parse", "HEAD")
        self.assert_stop(self.evidence)

    def advance(self):
        head = self.commit("docs(example): record progress Refs #42")
        self.git("push", "origin", "HEAD")
        self.evidence["checkpoint"]["tip"] = head
        self.evidence["advertised"][f"refs/heads/{BRANCH}"] = head
        action = self.evidence["action"]
        action["head"]["sha"] = action["local"] = head
        for check in action["required"] + action["validation"]:
            check["sha"] = head

    def test_remote_history_cannot_change_approved_tasks(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("first result", "weaker check"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_duplicate_task(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text() + "- [ ] T002 Duplicate\n")
        self.advance()
        self.assert_stop(self.evidence)

    def test_unexplained_reversal(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[X]", "[ ]"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_reconcile_ledger_only_but_not_unexplained_advances(self):
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text() + "- 2026-12-21 — paused after T001\n")
        self.advance()
        self.assertEqual(0, self.resume(self.evidence).returncode)
        (self.work / "first.txt").write_text("unexpected change\n")
        self.advance()
        self.assert_stop(self.evidence)

    def test_open_question_or_convergence_limit_blocks_work(self):
        questions = self.feature / "questions.md"
        questions.write_text("---\nstatus: open\n---\n## Q1\n")
        self.advance()
        self.assert_stop(self.evidence)
        questions.write_text("---\nstatus: answered\n---\n")
        self.advance()
        self.assertEqual(0, self.resume(self.evidence).returncode)
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("gap_passes: 0", "gap_passes: 5"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_remote_ref_must_match_tracking_history(self):
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", self.evidence["approval"]["transition"])
        self.assert_stop(self.evidence)
