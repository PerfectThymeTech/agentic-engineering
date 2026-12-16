"""Offline replay of the required SDD gates check for body-only spec findings."""

import hashlib
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tooling.ci import spec_findings

ROOT = Path(__file__).resolve().parents[2]
HEAD = "4540a39" + "a" * 33
PR_URL = "https://github.com/octo/example/pull/17"
INDEX = f"{PR_URL}#issuecomment-900"
CHANGE = {"id": "F1", "severity": "MINOR", "intent": "change", "disposition": "open",
          "location": "FR-001", "rationale": "Show the missing message."}
ADVICE = dict(CHANGE, id="F2", intent="advice", disposition="advisory", rationale="Consider shorter copy.")


def review_snapshot(review_id, findings, **overrides):
    """Model the trusted collector's output, not a trust assertion in the review body."""
    target = {"repository_id": 42, "pr": 17, "branch": "feature/login", "head": HEAD}
    verdict = "changes-requested" if any(f.get("intent") == "change" for f in findings) else "conformant"
    record = {"version": 1, "verdict": verdict, "count": len(findings), "findings": findings}
    record.update(overrides)
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"))
    title = "Changes requested" if record["verdict"] == "changes-requested" else "Conformant"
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
            "sha256": hashlib.sha256(payload.encode()).hexdigest(), "verdict": record["verdict"],
            "count": record["count"], "mirrors": {},
        },
        "threads": [], "dispositions": [],
    }


class ReviewPolicyTest(unittest.TestCase):
    def test_only_ready_owned_non_exempt_automation_targets_need_a_snapshot(self):
        for enabled, draft, exempt, owned in itertools.product((False, True), repeat=4):
            actual = spec_findings.in_scope(enabled=enabled, draft=draft, exempt=exempt, owned=owned)
            self.assertEqual(actual, (enabled, draft, exempt, owned) == (True, False, False, True))

    def test_requirement_can_replace_location_and_body_limit_includes_the_verdict(self):
        item = dict(ADVICE, requirement="FR-005")
        del item["location"]
        body = review_snapshot(80, [item])["review"]["body"].ljust(65_000)
        self.assertEqual(spec_findings.parse_record(body)["findings"], [item])
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings.parse_record(body + " ")

    def test_inconsistent_records_require_correction(self):
        for findings, overrides in [
            ([], {"verdict": "changes-requested"}), ([CHANGE], {"verdict": "conformant"}),
            ([ADVICE], {"verdict": "changes-requested"}), ([], {"version": True}),
            ([], {"count": False}), ([], {"count": 1}), ([ADVICE, ADVICE], {}),
            *[([dict(ADVICE, **fields)], {}) for fields in (
                {"severity": "BLOCKING"}, {"severity": "MAJOR"}, {"severity": "unknown"},
                {"disposition": "open"}, {"intent": "ignore"}, {"rationale": "  "},
                {"location": None}, {"id": "F0"}, {"id": "F1\n::warning::bad"},
                {"location": 5, "requirement": "FR-005"}, {"unexpected": "field"},
            )],
        ]:
            with self.subTest(findings=findings, overrides=overrides):
                body = review_snapshot(81, findings, **overrides)["review"]["body"]
                with self.assertRaises(spec_findings.InvalidReview):
                    spec_findings.parse_record(body)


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

    def gate(self, snapshot, **env_overrides):
        raw = snapshot if isinstance(snapshot, str) else json.dumps(snapshot)
        (self.root / "review.json").write_text(raw, encoding="utf-8")
        summary = self.root / "summary"
        summary.write_text("", encoding="utf-8")
        env = {
            "PATH": os.environ["PATH"], "BASE_SHA": "b" * 40, "HEAD_SHA": HEAD,
            "GITHUB_REPOSITORY": "octo/example", "GITHUB_REPOSITORY_ID": "42", "PR": "17",
            "PR_BODY": "Closes #7", "IS_DRAFT": "false", "EXEMPT": "false",
            "AGENTIC_WORKFLOWS": "on", "UNRESOLVED_THREADS": "0", "ESCALATED_THREADS": "0",
            "TRIAGE_RUNNING": "false", "CHANGED_FILES": "paths", "SPEC_REVIEW_SNAPSHOT": "review.json",
            "GITHUB_STEP_SUMMARY": str(summary),
            **env_overrides,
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

    def test_excluded_targets_keep_their_existing_checks(self):
        snapshot = review_snapshot(81, [CHANGE])
        for env in ({"IS_DRAFT": "true"}, {"EXEMPT": "true"}, {"AGENTIC_WORKFLOWS": "off"}):
            with self.subTest(env=env):
                code, summary = self.gate(snapshot, **env)
                self.assertEqual(code, 0, summary)
                self.assertNotIn("R81F1", summary)
        self.assertEqual(self.gate({"same_repo": False})[0], 0)
        self.assertEqual(self.gate({"same_repo": False}, UNRESOLVED_THREADS="1")[0], 1)
        self.assertEqual(self.gate(snapshot, EXEMPT="true", TRIAGE_RUNNING="true")[0], 1)
        (self.root / "paths").write_text("docs/process.md\n", encoding="utf-8")
        self.assertEqual(self.gate(snapshot)[0], 0)

    def test_ready_assessment_needs_its_own_clean_review(self):
        feature = ".specify/assessments/007-login"
        ledger = self.root / ".specify/extensions/agentic/scripts/python/gates.py"
        for command, args in [
            ("init", ["--kind", "assess"]),
            ("set", ["intake=done", "research=done", "define=done", "shape=done", "decide=done",
                     "verdict=go", "approval=approved", "approved_by=octocat", "awaiting=none"]),
        ]:
            subprocess.run([sys.executable, ledger, command, "--feature-dir", feature, *args],
                           cwd=self.root, check=True, capture_output=True)
        (self.root / feature / "decision.md").write_text("- **Verdict**: go\n", encoding="utf-8")
        (self.root / "paths").write_text(f"{feature}/decision.md\n", encoding="utf-8")
        code, summary = self.gate(review_snapshot(80, []), PR_BODY="Refs #7")
        self.assertEqual(code, 0, summary)
        code, summary = self.gate(review_snapshot(81, [CHANGE]), PR_BODY="Refs #7")
        self.assertEqual(code, 1, summary)
        self.assertIn("R81F1", summary)

    def test_minor_advice_is_visible_but_every_change_blocks(self):
        code, summary = self.gate(review_snapshot(80, [ADVICE]))
        self.assertEqual(code, 0, summary)
        self.assertIn("0 blockers", summary)
        self.assertIn("Consider shorter copy", summary)
        for severity in ("MINOR", "BLOCKING"):
            with self.subTest(severity=severity):
                code, summary = self.gate(review_snapshot(81, [ADVICE, dict(CHANGE, severity=severity)]))
                self.assertEqual(code, 1, summary)
                self.assertIn("1 blocker", summary)
                self.assertLess(summary.index("R81F1"), summary.index("R81F2"))
                self.assertIn("Consider shorter copy", summary)

    def test_missing_truncated_or_ambiguous_evidence_is_not_an_empty_review(self):
        clean = review_snapshot(80, [])
        body = clean["review"]["body"]
        for invalid in (body[:-3], body + "\n" + body, body.replace("\n\n", " "),
                        body.replace("Conformant", "Changes requested"),
                        body.replace('"count":0', '"count":1,"count":0'), body.replace('"findings":[]', '"other":[]')):
            with self.subTest(body=invalid):
                snapshot = dict(clean, review=dict(clean["review"], body=invalid))
                code, summary = self.gate(snapshot)
                self.assertEqual(code, 1, summary)
                self.assertIn("sdd:re-review", summary)
        for raw in ("{", "[]", '{"same_repo":true,"same_repo":false}', '{"same_repo":"false"}', "{}"):
            with self.subTest(raw=raw):
                self.assertEqual(self.gate(raw)[0], 1)
        self.assertEqual(self.gate(clean, SPEC_REVIEW_SNAPSHOT="missing.json")[0], 1)
        code, summary = self.gate(review_snapshot(81, [], verdict="changes-requested"))
        self.assertEqual(code, 1, summary)
        self.assertIn("sdd:re-review", summary)
        self.assertIn(HEAD, summary)

    def test_clean_review_is_bound_to_the_full_target(self):
        clean = review_snapshot(80, [])
        for env in ({"GITHUB_REPOSITORY_ID": "43"}, {"PR": "18"}, {"GITHUB_HEAD_REF": "different"},
                    {"HEAD_SHA": HEAD[:-1] + "b"}, {"HEAD_SHA": HEAD[:7]}):
            with self.subTest(env=env):
                code, summary = self.gate(clean, **env)
                self.assertEqual(code, 1, summary)
                self.assertIn("sdd:re-review", summary)

    def test_hostile_text_and_index_do_not_become_commands_or_links(self):
        snapshot = review_snapshot(81, [dict(CHANGE, location="`@all`\n::error::bad",
                                             rationale="[go](https://bad.invalid) <b>bad</b>")])
        snapshot["index_url"] = INDEX + ")\n::warning::bad"
        code, summary = self.gate(snapshot)
        self.assertEqual(code, 1, summary)
        self.assertIn("R81F1", summary)
        self.assertIn("sdd:re-triage", summary)
        for text in ("@all", "::error::", "::warning::", "[go](", "<b>"):
            self.assertNotIn(text, summary)
