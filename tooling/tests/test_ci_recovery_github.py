import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import auto_continue  # noqa: E402
import ci_recovery as recovery  # noqa: E402
import ci_recovery_github as github  # noqa: E402
import triage_sweep  # noqa: E402

REPO = "org/project"
HEAD = "a" * 40
BRANCH = "copilot/feature"
START = "2026-12-10T10:00:00Z"
LATER = "2026-12-10T11:00:00Z"
GATES = """---
feature: 042-example
issue: 42
awaiting: agent
clarify: passed
plan: done
tasks: done
analyze: passed
approval: approved
approved_by: owner
implement: done
converge: converged
---
"""


def connection(nodes):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": False, "endCursor": None}}


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        repo = {"full_name": REPO, "id": 18}
        self.pr = {
            "number": 7, "state": "open", "draft": False, "labels": [], "changed_files": 2,
            "created_at": "2026-12-10T09:00:00Z", "body": "Closes #42", "requested_reviewers": [],
            "head": {"repo": repo.copy(), "ref": BRANCH, "sha": HEAD},
            "base": {"repo": repo.copy(), "ref": "main", "sha": "b" * 40},
        }
        self.files = [{"filename": f"specs/042-example/{name}.md", "status": "added"} for name in ("gates", "tasks")]
        self.blobs = {
            "gates": {"text": GATES, "isTruncated": False},
            "tasks": {"text": "- [X] T001 first\n- [x] T002 second\n", "isTruncated": False},
            "questions": {"text": "---\nstatus: answered\n---\n", "isTruncated": False},
            "pullRequest": {"headRefOid": HEAD, "closingIssuesReferences": {
                "nodes": [{"number": 42, "repository": {"nameWithOwner": REPO}}], "totalCount": 1}},
        }
        self.agent = {
            "id": 55, "event": "dynamic", "path": auto_continue.AGENT_PATH, "head_branch": BRANCH,
            "head_sha": "c" * 40, "head_repository": repo.copy(), "pull_requests": [{"number": 7}],
            "created_at": START, "status": "completed",
        }
        self.agents = [self.agent]
        self.triage = []
        self.comments = []
        self.timeline = []
        self.threads = []
        self.thread_pages = []
        self.other_prs = []
        self.gh = Mock(side_effect=self.respond)
        self.api = github.GitHub(REPO, self.gh, triage_sweep)

    def respond(self, args, *, timeout):
        self.assertGreater(timeout, 0)
        self.assertLessEqual(timeout, 20)
        self.assertEqual(args[0], "api")
        if args[1] == "graphql":
            query = next(arg for arg in args if arg.startswith("query="))
            if "closingIssuesReferences" in query:
                self.assertIn(f"gates={HEAD}:specs/042-example/gates.md", args)
                data = {"repository": self.blobs}
            elif "reviewThreads" in query:
                threads = self.thread_pages.pop(0) if self.thread_pages else connection(self.threads)
                data = {"repository": {"pullRequest": {"reviewThreads": threads}}}
            else:
                self.fail("Unexpected GraphQL operation")
            return json.dumps({"data": data})
        path = next(arg for arg in args if arg.startswith("repos/")).removeprefix(f"repos/{REPO}/")
        if path == "pulls/7":
            return json.dumps(self.pr)
        if path == "collaborators/owner/permission":
            return json.dumps({"permission": "write"})
        self.assertIn("--paginate", args)
        self.assertIn("--slurp", args)
        if path.startswith("actions/"):
            runs = self.triage if triage_sweep.TRIAGE_WORKFLOW in path else self.agents
            return json.dumps([{"workflow_runs": runs, "total_count": len(runs)}])
        items = {"pulls/7/files": self.files, "issues/7/timeline": self.timeline,
                 "issues/7/comments": self.comments, "pulls": [self.pr, *self.other_prs]}[path.split("?")[0]]
        return json.dumps([items])

    def test_current_approved_feature_does_not_require_session_start_sha_to_equal_head(self):
        snapshot = self.api.snapshot(7)
        self.assertEqual((snapshot.head, snapshot.issue, snapshot.agent_id), (HEAD, 42, 55))
        self.agent["pull_requests"] = []
        self.assertEqual(self.api.snapshot(7), snapshot)
        self.other_prs.append({"number": 9})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_stale_or_ambiguous_ownership_blocks_work(self):
        for changes in ({"head_branch": "copilot/other"}, {"event": "push"}, {"path": "dynamic/other"},
                        {"pull_requests": [{"number": 8}]}, {"head_repository": {"full_name": "else/repo"}},
                        {"status": "queued"}, {"status": "in_progress"}, {"id": None}, {"created_at": "unknown"},
                        {"created_at": "2026-12-09T10:00:00Z", "pull_requests": []}):
            self.agents = [dict(self.agent, **changes)]
            with self.subTest(changes=changes), self.assertRaises(recovery.Ineligible):
                self.api.snapshot(7)
        self.agents = [dict(self.agent, status="in_progress", id=48), self.agent]
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_refresh_rechecks_permission_and_independent_linked_issue(self):
        self.api.snapshot(7)
        self.gh.side_effect = lambda args, timeout: (
            '{"permission":"read"}' if args[1].endswith("/permission") else self.respond(args, timeout=timeout))
        with self.assertRaisesRegex(recovery.Ineligible, "approver"):
            self.api.snapshot(7)
        self.gh.side_effect = self.respond
        self.blobs["pullRequest"]["closingIssuesReferences"]["nodes"][0]["number"] = 99
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_no_read_after_deadline(self):
        with self.assertRaisesRegex(recovery.Ineligible, "deadline"):
            github.GitHub(REPO, self.gh, triage_sweep, timeout=0).snapshot(7)
        self.gh.assert_not_called()

    def test_only_ready_same_repo_pr_without_review_or_human_gate(self):
        pr = self.pr
        for changes in ({"state": "closed"}, {"draft": True}, {"number": 8}, {"body": "Closes #43"},
                        {"head": dict(pr["head"], repo={"full_name": "fork/project"})},
                        {"head": dict(pr["head"], ref="feature")}, {"base": None},
                        {"requested_reviewers": [{"login": "copilot-pull-request-reviewer[bot]"}]},
                        *({"labels": [{"name": label}]} for label in
                          ("sdd:review-triage", "sdd:re-triage", "sdd:needs-input", "sdd:re-review"))):
            self.pr = dict(pr, **changes)
            with self.subTest(changes=changes), self.assertRaises(recovery.Ineligible):
                self.api.snapshot(7)

    def test_approval_and_completion_must_be_unambiguous(self):
        for before, after in (("issue: 42", "issue: 43"), ("clarify: passed", "clarify: pending"),
                              ("analyze: passed", "analyze: pending"), ("approval: approved", "approval: pending"),
                              ("awaiting: agent", "awaiting: human"), ("implement: done", "implement: in-progress"),
                              ("converge: converged", "converge: in-progress"),
                              ("approved_by: owner", "approval: pending\napproval: approved\napproved_by: owner")):
            self.blobs["gates"]["text"] = GATES.replace(before, after)
            with self.subTest(after=after), self.assertRaises(recovery.Ineligible):
                self.api.snapshot(7)
        self.blobs["gates"]["text"] = GATES
        for tasks in ("", "- [ ] T001 open", "- [X] T001 done\n- [ ] T002 paused"):
            self.blobs["tasks"]["text"] = tasks
            with self.subTest(tasks=tasks), self.assertRaises(recovery.Ineligible):
                self.api.snapshot(7)
        self.blobs["tasks"]["text"] = "- [X] T001 done"
        for text in ("---\nstatus: open\n---\n", "broken"):
            self.blobs["questions"]["text"] = text
            with self.subTest(text=text), self.assertRaises(recovery.Ineligible):
                self.api.snapshot(7)

    def test_missing_files_stale_head_and_truncated_responses_fail_closed(self):
        self.pr["changed_files"] = 3
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.files.append({"filename": "specs/043-other/spec.md", "status": "modified"})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.files[-1]["filename"] = "README.md"
        self.blobs["pullRequest"]["headRefOid"] = "d" * 40
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.blobs["pullRequest"]["headRefOid"] = HEAD
        self.blobs["tasks"]["isTruncated"] = True
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_competing_work_including_manual_request_before_session_start(self):
        self.comments.append({"user": {"type": "User", "login": "owner"}, "created_at": LATER,
                              "body": "@copilot fix the failing test"})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.comments.clear()
        self.timeline.append({"event": "copilot_work_started", "created_at": LATER})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.timeline.clear()
        self.timeline.append({"event": "review_requested", "requested_reviewer": {"login": "Copilot"},
                              "created_at": LATER})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)
        self.timeline.clear()
        self.triage.append({"status": "queued", "display_title": "Review triage: PR #7"})
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_later_pages_with_an_open_thread_or_active_session_are_not_skipped(self):
        self.thread_pages = [{"nodes": [], "pageInfo": {"hasNextPage": True, "endCursor": "page2"}},
                             connection([{"id": "t", "isResolved": False, "comments": connection([])}])]
        with self.assertRaisesRegex(recovery.Ineligible, "review"):
            self.api.snapshot(7)
        self.assertFalse(self.thread_pages)
        self.gh.side_effect = lambda args, timeout: (
            json.dumps([{"total_count": 2, "workflow_runs": [self.agent]},
                        {"total_count": 2, "workflow_runs": [dict(self.agent, id=66, status="queued")]}])
            if any("/actions/runs?" in a for a in args) else self.respond(args, timeout=timeout))
        with self.assertRaises(recovery.Ineligible):
            self.api.snapshot(7)

    def test_malformed_or_incomplete_transport_is_not_an_empty_success(self):
        for reply in ("", "[]", "[{}]", '{"errors":[{}]}', '[{"workflow_runs":[],"total_count":1}]'):
            self.gh.side_effect = None
            self.gh.return_value = reply
            with self.subTest(reply=reply), self.assertRaises(recovery.Ineligible):
                self.api.pages("actions/runs?event=dynamic", "workflow_runs")
        self.gh.side_effect = subprocess.TimeoutExpired("gh", 20)
        with self.assertRaisesRegex(recovery.Ineligible, "unavailable"):
            self.api.snapshot(7)
