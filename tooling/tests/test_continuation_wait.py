"""Offline replay of the two final-sweep races in #164."""

import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import auto_continue  # noqa: E402
import continuation_wait  # noqa: E402
import triage_sweep  # noqa: E402


class HandoffTest(unittest.TestCase):
    def setUp(self):
        self.pr = {"number": 14, "draft": True, "state": "open",
                   "head": {"ref": "copilot/x", "sha": "a" * 40, "repo": {"full_name": "o/r"}}}
        self.run_info = {"id": 88, "event": "dynamic", "path": auto_continue.AGENT_PATH,
                         "name": "Addressing comment on PR #14", "head_sha": "b" * 40,
                         "created_at": "2026-12-15T11:00:00Z", "head_branch": "copilot/x"}
        self.ledger = ("---\nissue: 42\napproval: approved\nawaiting: agent\nimplement: in-progress\n"
                       "converge: pending\n---\n## History\n- 2026-12-15 — approved for implementation by @owner\n"
                       "- 2026-12-15 — paused after phase: session scope\n")
        self.comments = []
        self.waits = []
        self.rechecks = []
        self.posts = []
        self.seconds = -146
        self.enterContext(patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r", "PR": "14", "DEFAULT_BRANCH": "main",
                                                 "SDD_AUTO_CONTINUE": "on", "RELAY_TOKEN": "fake",
                                                 "START_WAITER": "true", "GITHUB_EVENT_NAME": "workflow_run"}, clear=True))
        self.enterContext(patch.object(sys, "argv", ["triage_sweep.py"]))
        self.enterContext(patch.object(subprocess, "run", side_effect=self.github))
        self.output = self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch.object(continuation_wait.time, "monotonic", side_effect=lambda: self.seconds))
        self.enterContext(patch.object(continuation_wait.time, "sleep", side_effect=self.advance))

    def advance(self, seconds):
        self.seconds += seconds

    def handoff(self):
        return next(arg.split("=", 1)[1] for arg in self.waits[0] if arg.startswith("handoff="))

    def wait(self):
        with patch.dict(os.environ, {"HANDOFF": self.handoff(), "GITHUB_RUN_ID": "90"}):
            return continuation_wait.main()

    def github(self, cmd, **kwargs):
        self.assertEqual(cmd[0], "gh")
        path = next((s for s in cmd if s.startswith("repos/")), "")
        if cmd[1:4] == ["workflow", "run", "sdd-continuation-wait.yml"]:
            self.waits.append(cmd)
            data = ""
        elif cmd[1:4] == ["workflow", "run", "sdd-triage-sweep.yml"]:
            self.rechecks.append(cmd)
            data = ""
        elif cmd[1:4] == ["api", "--method", "POST"]:
            self.posts.append(cmd)
            data = {}
        elif path == "repos/o/r/pulls/14":
            data = self.pr
        elif "/pulls/14/files" in path:
            data = [[{"filename": "specs/042-x/gates.md"}]]
        elif "/contents/" in path:
            self.assertTrue(path.endswith("?ref=" + self.pr["head"]["sha"]))
            data = self.ledger if "gates.md" in path else "- [X] T001 done\n- [ ] T002 next\n" if "tasks.md" in path else ""
        elif "/issues/14/comments" in path:
            data = [self.comments]
        elif "/actions/runs?branch=copilot%2Fx&event=dynamic" in path:
            data = [{"workflow_runs": [dict(self.run_info, status="in_progress" if self.seconds < 0 else "completed")]}]
        elif "/actions/workflows/sdd-continuation-wait.yml/runs" in path:
            data = [{"workflow_runs": [{"id": 90, "display_title": f"SDD continuation: PR #14 {self.handoff()}",
                                        "head_branch": "main", "event": "workflow_dispatch"}] if self.waits else []}]
        elif "/actions/workflows/" in path:
            data = [{"workflow_runs": []}]
        elif "/collaborators/owner/permission" in path:
            data = {"permission": "write"}
        elif cmd[1:] == ["api", "user"]:
            data = {"login": "owner"}
        else:
            self.fail(f"Unexpected command: {cmd}")
        return subprocess.CompletedProcess(cmd, 0, data if isinstance(data, str) else json.dumps(data), "")

    def test_last_sweeps_arrange_one_follow_up_without_project_ci_or_cron(self):
        for first, last, used, later_ci in ((-146, -117, 2, "failure"), (-36, -20, 7, "success")):
            with self.subTest(later_ci=later_ci):
                self.waits.clear()
                self.posts.clear()
                self.rechecks.clear()
                self.comments = [{"user": {"type": "User", "login": "owner"}, "created_at": "2026-12-15T10:50:00Z",
                                  "body": f"<!-- sdd-auto-continue:relay after={i} approval=1 session={i} tasks=0 passes=0 -->"}
                                 for i in range(1, used + 1)]
                for self.seconds in (first, last):
                    self.assertEqual(triage_sweep.main(), 0)
                self.assertEqual(self.posts, [])
                self.assertEqual(len(self.waits), 1, "the last activity must arrange one follow-up")
                self.assertEqual(self.wait(), 0)
                self.assertTrue(0 <= self.seconds <= 60)
                self.assertEqual(len(self.rechecks), 1)
                for cmd in self.waits + self.rechecks:
                    self.assertEqual(cmd[cmd.index("--ref") + 1], "main")
                    self.assertIn("pr=14", cmd)
                    self.assertIn("handoff=" + self.handoff(), cmd)
                with patch.dict(os.environ, {"HANDOFF": self.handoff(), "START_WAITER": "false"}):
                    self.assertEqual(triage_sweep.main(), 0)
                self.assertEqual(len(self.posts), 1)
                self.assertIn(f"after=88 approval=1 session={used + 1} ", self.posts[0][-1])

    def test_bad_or_unscoped_dispatch_cannot_expand_to_all_prs(self):
        for pr, key in (("", "a" * 64), ("0", "a" * 64), ("14", "bad")):
            with self.subTest(pr=pr), patch.dict(os.environ, {"PR": pr, "HANDOFF": key}), \
                    patch.object(sys, "argv", ["triage_sweep.py", "--resolve"]):
                self.assertNotEqual(triage_sweep.main(), 0)
                self.assertNotEqual(continuation_wait.main(), 0)
        self.seconds = 1
        with patch.dict(os.environ, {"HANDOFF": "c" * 64}):
            self.assertEqual(triage_sweep.main(), 0)
        self.assertEqual(self.posts, [])
