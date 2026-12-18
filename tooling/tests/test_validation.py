"""Offline Git and Actions fixtures for validation tiers."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tooling/ci/validation.py"
LATENCY = "tooling/repo/actions_latency.py"
PR_REF = "refs/pull/7/merge"


class SuiteRunnerTest(unittest.TestCase):
    def full(self, root):
        return subprocess.run([sys.executable, "-I", "-B", RUNNER, "full"], cwd=root,
                              capture_output=True, text=True, timeout=60)

    def test_full_runs_both_shipped_suites(self):
        result = self.full(ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        for suite in ("latency", "duration"):
            self.assertRegex(result.stdout, rf"(?m)^{suite}: [1-9]\d* tests passed$")

    def test_full_requires_completion_of_each_suite_without_a_mapping(self):
        passing = "import unittest\nclass Tests(unittest.TestCase):\n    def test_one(self): pass\n"
        cases = {
            "failure": passing.replace("pass", "self.fail()"),
            "skipped": passing.replace("pass", "self.skipTest('not run')"),
            "empty": "",
            "load error": "raise ImportError('unavailable')",
            "partial": passing + "    def test_two(self): pass\n"
                       "    def run(self, result):\n        super().run(result)\n        result.stop()\n",
            "early success": passing.replace("pass", "raise SystemExit(0)"),
            "interrupted": "import os\nos.write(1, b'1\\n')\nos._exit(0)\n",
        }
        for name, source in cases.items():
            with self.subTest(name=name), TemporaryDirectory() as root:
                tests = Path(root, "tooling/tests")
                tests.mkdir(parents=True)
                (tests / "test_actions_latency.py").write_text(passing, encoding="utf-8")
                (tests / "test_sdlc_duration.py").write_text(source, encoding="utf-8")
                result = self.full(root)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("latency: 1 tests passed", result.stdout)
                self.assertIn("duration", result.stderr)
                self.assertNotIn("duration:", result.stdout)


def pr_run(run_id, action, base, head, candidate):
    pr = {
        "number": 7, "draft": action == "opened", "merge_commit_sha": candidate,
        "base": {"ref": "main", "sha": base}, "head": {"ref": "topic", "sha": head},
    }
    return {
        "run_id": run_id, "run_attempt": 1, "sha": candidate, "ref": PR_REF,
        "event_name": "pull_request", "event": {"action": action, "number": 7, "pull_request": pr},
    }


class ValidationFixture(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def tree(self, run):
        return self.git("rev-parse", run["sha"] + "^{tree}")

    def setUp(self):
        self.repo = Path(self.enterContext(TemporaryDirectory()))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")
        latency = self.repo / LATENCY
        latency.parent.mkdir(parents=True)
        latency.write_bytes((ROOT / LATENCY).read_bytes())
        self.git("add", LATENCY)
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("checkout", "-qb", "topic")
        with latency.open("a", encoding="utf-8") as source:
            source.write("\n# Isolated draft change\n")
        self.git("commit", "-qam", "edit latency")
        self.head = self.git("rev-parse", "HEAD")

        self.git("checkout", "-q", "--detach", self.base)
        (self.repo / "other.txt").write_text("unrelated base change\n", encoding="utf-8")
        self.git("add", "other.txt")
        self.git("commit", "-qm", "advance base")
        new_base = self.git("rev-parse", "HEAD")
        self.updated = pr_run(103, "synchronize", new_base, self.head, self.merge_topic(new_base))

        candidate = self.merge_topic(self.base)
        self.git("update-ref", PR_REF, candidate)
        self.draft = pr_run(101, "opened", self.base, self.head, candidate)
        self.ready = pr_run(102, "ready_for_review", self.base, self.head, candidate)

        # A squash queue build can share the candidate's tree but not its commit.
        queued = self.git("commit-tree", "HEAD^{tree}", "-p", self.base, "-m", "queue entry")
        ref = f"refs/heads/gh-readonly-queue/main/pr-7-{self.head}"
        self.git("update-ref", ref, queued)
        group = {"head_ref": ref, "head_sha": queued, "base_ref": "refs/heads/main", "base_sha": self.base}
        self.queue = {
            "run_id": 104, "run_attempt": 1, "sha": queued, "ref": ref,
            "event_name": "merge_group", "event": {"action": "checks_requested", "merge_group": group},
        }

    def merge_topic(self, base):
        self.git("checkout", "-q", "--detach", base)
        self.git("merge", "-q", "--no-ff", "-m", "test merge", "topic")
        return self.git("rev-parse", "HEAD")


class ValidationFixtureTest(ValidationFixture):
    def test_draft_and_ready_test_the_same_isolated_merge(self):
        self.assertEqual(self.git("diff", "--name-status", f"{self.base}...{self.head}"), f"M\t{LATENCY}")
        self.assertEqual(self.git("show", "-s", "--format=%P", "HEAD"), f"{self.base} {self.head}")
        self.assertEqual(self.draft["event"]["action"], "opened")
        self.assertTrue(self.draft["event"]["pull_request"]["draft"])
        self.assertEqual(self.ready["event"]["action"], "ready_for_review")
        self.assertFalse(self.ready["event"]["pull_request"]["draft"])
        self.assertNotEqual(self.draft["run_id"], self.ready["run_id"])
        self.assertEqual(self.tree(self.draft), self.tree(self.ready))
        for run in (self.draft, self.ready):
            pr = run["event"]["pull_request"]
            self.assertEqual((pr["base"]["sha"], pr["head"]["sha"]), (self.base, self.head))
            self.assertEqual(self.git("rev-parse", run["ref"]), run["sha"])
            self.assertEqual(run["sha"], self.git("rev-parse", "HEAD"))
            self.assertEqual(self.git("diff", "--name-status", self.base, run["sha"]), f"M\t{LATENCY}")

    def test_new_base_invalidates_the_old_candidate_even_with_the_same_head(self):
        old, new = self.ready["sha"], self.updated["sha"]
        pr = self.updated["event"]["pull_request"]
        self.assertEqual(pr["head"]["sha"], self.head)
        self.assertNotEqual(self.git("rev-parse", f"{old}^1"), pr["base"]["sha"])
        self.assertEqual(self.git("show", "-s", "--format=%P", new), f'{pr["base"]["sha"]} {self.head}')
        self.assertNotEqual(self.tree(self.ready), self.tree(self.updated))

    def test_queue_checks_its_own_commit_even_for_an_identical_tree(self):
        group = self.queue["event"]["merge_group"]
        self.assertEqual(self.queue["event"]["action"], "checks_requested")
        self.assertEqual(group["base_sha"], self.base)
        self.assertEqual(self.queue["sha"], group["head_sha"])
        self.assertEqual(self.git("rev-parse", group["head_ref"]), group["head_sha"])
        self.assertEqual(self.git("rev-parse", f'{group["head_sha"]}^1'), self.base)
        self.assertNotIn(group["head_sha"], (self.head, self.ready["sha"]))
        self.assertEqual(self.tree(self.ready), self.tree(self.queue))
