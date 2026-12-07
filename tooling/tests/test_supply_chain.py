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


def step_block(job, name):
    match = re.search(rf"^      - name: {re.escape(name)}\n(.*?)(?=^      - name:|\Z)", job, re.M | re.S)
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

    def test_workflow_dispatch_reviews_only_the_selected_pull_request(self):
        block = job_block("Dependency review")
        refs_step = step_block(block, "Resolve workflow-dispatch pull request refs")
        review_step = step_block(block, "Review dependency changes")
        self.assertIn("if: github.event_name == 'workflow_dispatch'", refs_step)
        self.assertIn('commits/${GITHUB_SHA}/pulls', refs_step)
        self.assertIn('select(.state == "open" and .head.sha == $sha)', refs_step)
        self.assertIn("if length == 1 then .[0] else empty end", refs_step)
        self.assertIn('if [[ -z "${pr}" ]]; then', refs_step)
        self.assertIn(
            'if [[ -z "${base_sha}" || "${base_sha}" == "null" || "${head_sha}" != "${GITHUB_SHA}" ]]; then',
            refs_step,
        )
        self.assertIn("exit 1", refs_step)
        self.assertIn("github.event_name == 'workflow_dispatch'", review_step)
        self.assertIn("base-ref: ${{ steps.dispatch-refs.outputs.base_ref }}", review_step)
        self.assertIn("head-ref: ${{ steps.dispatch-refs.outputs.head_ref }}", review_step)

    def test_review_action_is_sha_pinned(self):
        self.assertRegex(CI, r"actions/dependency-review-action@[0-9a-f]{40} # v\d")


class PowerShellLintTests(unittest.TestCase):
    def test_analyzer_scans_tooling_not_generated(self):
        job = job_block("Harness checks")
        install = step_block(job, "Install PSScriptAnalyzer")
        lint = step_block(job, "Lint PowerShell scripts")
        self.assertIn("Install-Module -Name PSScriptAnalyzer -RequiredVersion 1.24.0", install)
        self.assertIn("Import-Module PSScriptAnalyzer -RequiredVersion 1.24.0", lint)
        self.assertIn("Invoke-ScriptAnalyzer", lint)
        self.assertIn("-Path tooling", lint)
        self.assertNotIn("-Path .specify", CI)

    def test_analyzer_errors_fail_with_rule_and_location_annotations(self):
        lint = step_block(job_block("Harness checks"), "Lint PowerShell scripts")
        self.assertIn("-Severity Error,Warning", lint)
        self.assertIn("$results | Where-Object Severity -eq 'Error'", lint)
        self.assertIn("if (@($results | Where-Object Severity -eq 'Error').Count -gt 0) { exit 1 }", lint)
        self.assertIn("::$level file=$($r.ScriptPath),line=$($r.Line)::", lint)
        self.assertIn("$($r.RuleName): $($r.Message)", lint)


if __name__ == "__main__":
    unittest.main()
