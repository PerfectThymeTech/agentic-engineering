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
        self.posts = []
        self.seconds = -146
        self.enterContext(patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r", "PR": "14", "DEFAULT_BRANCH": "main",
                                                 "SDD_AUTO_CONTINUE": "on", "RELAY_TOKEN": "fake",
                                                 "START_WAITER": "true", "GITHUB_EVENT_NAME": "workflow_run"}, clear=True))
        self.enterContext(patch.object(sys, "argv", ["triage_sweep.py"]))
        self.enterContext(patch.object(subprocess, "run", side_effect=self.github))
        self.enterContext(redirect_stdout(StringIO()))

    def github(self, cmd, **kwargs):
        self.assertEqual(cmd[0], "gh")
        path = next((s for s in cmd if s.startswith("repos/")), "")
        if cmd[1:4] == ["workflow", "run", "sdd-continuation-wait.yml"]:
            self.waits.append(cmd)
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
                self.comments = [{"user": {"type": "User", "login": "owner"}, "created_at": "2026-12-15T10:50:00Z",
                                  "body": f"<!-- sdd-auto-continue:relay after={i} approval=1 session={i} tasks=0 passes=0 -->"}
                                 for i in range(1, used + 1)]
                for self.seconds in (first, last):
                    self.assertEqual(triage_sweep.main(), 0)
                self.assertEqual(self.posts, [])
                self.assertEqual(len(self.waits), 1, "the last activity must arrange one follow-up")
