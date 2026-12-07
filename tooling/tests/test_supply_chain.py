import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CI = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
RULESET = ROOT / "tooling/repo/rulesets/main.json"


def job_block(name):
    match = re.search(rf"^  [\w-]+:\n    name: {re.escape(name)}\n(.*?)(?=^  [\w-]+:\n|\Z)", CI, re.M | re.S)
    return match.group(0) if match else ""


class DependencyReviewTests(unittest.TestCase):
    def test_ruleset_requires_check(self):
        rules = json.loads(RULESET.read_text(encoding="utf-8"))["rules"]
        checks = next(r for r in rules if r["type"] == "required_status_checks")
        contexts = [c["context"] for c in checks["parameters"]["required_status_checks"]]
        self.assertIn("Dependency review", contexts)

    def test_job_reports_on_merge_queue(self):
        block = job_block("Dependency review")
        self.assertTrue(block, "ci.yml has no 'Dependency review' job")
        self.assertIn("merge_group:", CI)
        job_header = block.split("steps:")[0]
        self.assertNotIn("if:", job_header, "a job-level if would skip the required check")
        self.assertIn("fail-on-severity: high", block)
        self.assertIn("github.event_name == 'pull_request'", block)

    def test_review_action_is_sha_pinned(self):
        self.assertRegex(CI, r"actions/dependency-review-action@[0-9a-f]{40} # v\d")


class PowerShellLintTests(unittest.TestCase):
    def test_analyzer_scans_tooling_not_generated(self):
        self.assertIn("Invoke-ScriptAnalyzer", CI)
        self.assertIn("-Path tooling", CI)
        self.assertNotIn("-Path .specify", CI)


if __name__ == "__main__":
    unittest.main()
