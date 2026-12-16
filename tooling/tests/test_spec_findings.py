"""Offline replay of the required SDD gates check for body-only spec findings."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEAD = "4540a39" + "a" * 33
PR_URL = "https://github.com/octo/example/pull/17"
INDEX = f"{PR_URL}#issuecomment-900"


def review_snapshot(review_id, findings):
    """Model the trusted collector's output, not a trust assertion in the review body."""
    target = {"repository_id": 42, "pr": 17, "branch": "feature/login", "head": HEAD}
    verdict = "changes-requested" if findings else "conformant"
    record = {"version": 1, "verdict": verdict, "count": len(findings), "findings": findings}
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"))
    title = "Changes requested" if findings else "Conformant"
    return {
        "target": target, "same_repo": True, "index_url": INDEX,
        "attempt": {
            "request_id": f"request-{review_id}", "workflow": ".github/workflows/sdd-spec-review.lock.yml",
            "ref": "refs/heads/main", "run_id": 1000 + review_id, "run_attempt": 1, "checkout": HEAD,
        },
        "review": {
            "id": review_id, "html_url": f"{PR_URL}#pullrequestreview-{review_id}",
            "user": {"login": "github-actions[bot]"}, "commit_id": HEAD, "state": "COMMENTED",
            "body": f"**{title}**\n\n```sdd-review-v1\n{payload}\n```",
        },
        "receipt": {
            "target": target, "request_id": f"request-{review_id}", "review_id": review_id,
            "sha256": hashlib.sha256(payload.encode()).hexdigest(), "verdict": verdict,
            "count": len(findings), "mirrors": {},
        },
        "threads": [], "dispositions": [],
    }


class SpecFindingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ledger = self.root / ".specify/extensions/agentic/scripts/python/gates.py"
        ledger.parent.mkdir(parents=True)
        ledger.write_bytes((ROOT / "tooling/speckit/extensions/agentic/scripts/python/gates.py").read_bytes())
        feature = self.root / "specs/007-login"
        for command, args in [
            ("init", []),
            ("set", ["clarify=passed", "plan=done", "tasks=done", "analyze=passed",
                     "approval=approved", "approved_by=octocat", "implement=done",
                     "converge=converged", "awaiting=none"]),
        ]:
            subprocess.run([sys.executable, ledger, command, "--feature-dir", feature, *args],
                           cwd=self.root, check=True, capture_output=True)
        (feature / "spec.md").write_text("# Login\n", encoding="utf-8")
        (feature / "plan.md").write_text("# Plan\n", encoding="utf-8")
        (feature / "tasks.md").write_text("- [X] T001 Add login\n", encoding="utf-8")
        (self.root / "paths").write_text("src/login.py\nspecs/007-login/spec.md\n", encoding="utf-8")

    def gate(self, snapshot):
        (self.root / "review.json").write_text(json.dumps(snapshot), encoding="utf-8")
        summary = self.root / "summary"
        summary.write_text("", encoding="utf-8")
        env = {
            "PATH": os.environ["PATH"], "BASE_SHA": "b" * 40, "HEAD_SHA": HEAD,
            "GITHUB_REPOSITORY": "octo/example", "GITHUB_REPOSITORY_ID": "42", "PR": "17",
            "PR_BODY": "Closes #7", "IS_DRAFT": "false", "EXEMPT": "false",
            "AGENTIC_WORKFLOWS": "on", "UNRESOLVED_THREADS": "0", "ESCALATED_THREADS": "0",
            "TRIAGE_RUNNING": "false", "CHANGED_FILES": "paths", "SPEC_REVIEW_SNAPSHOT": "review.json",
            "GITHUB_STEP_SUMMARY": str(summary),
        }
        result = subprocess.run([sys.executable, ROOT / "tooling/ci/sdd_gates.py"], cwd=self.root,
                                env=env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.stderr, "")
        return result.returncode, summary.read_text(encoding="utf-8")

    def test_same_head_body_only_changes_replace_prior_green_with_two_blockers(self):
        code, summary = self.gate(review_snapshot(80, []))
        self.assertEqual(code, 0, summary)
        self.assertIn("Passed", summary)
        self.assertIn("007-login", summary)

        findings = [
            {"id": "F1", "severity": "MAJOR", "intent": "change", "disposition": "open",
             "location": "FR-001", "rationale": "The login form omits the required error message."},
            {"id": "F2", "severity": "MAJOR", "intent": "change", "disposition": "open",
             "location": "FR-002", "rationale": "The success page omits the account name."},
        ]
        code, summary = self.gate(review_snapshot(81, findings))
        self.assertEqual(code, 1, f"Expected two body-only blockers, got:\n{summary}")
        self.assertIn("Failed", summary)
        header = summary.split("R81F", 1)[0]
        self.assertRegex(header, r"(?i)\b2 blockers\b")
        self.assertIn(HEAD[:7], header)
        for key in ("R81F1", "R81F2"):
            rows = [line for line in summary.splitlines() if key in line]
            self.assertEqual(len(rows), 1, summary)
            self.assertIn("triage", rows[0].lower())
            self.assertRegex(rows[0], r"(?i)\b(fix|apply)\b")
            self.assertIn(INDEX, rows[0])
