import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import ci_recovery  # noqa: E402

ENABLED = {"AGENTIC_WORKFLOWS": "on", "SDD_AUTO_FIX_CI": "on"}


class SettingsTest(unittest.TestCase):
    def test_only_explicit_dual_opt_in_enables_recovery(self):
        self.assertIsNone(ci_recovery.parse_settings({}))
        for switch in ENABLED:
            for value in ("", "off", "true", "1", "yes", "on "):
                with self.subTest(switch=switch, value=value):
                    env = {**ENABLED, switch: value, "SDD_AUTO_CONTINUE": "on", "SDD_CI_RETRIES": "invalid"}
                    self.assertIsNone(ci_recovery.parse_settings(env))

    def test_continuation_does_not_control_recovery_or_its_defaults(self):
        for env in (ENABLED, dict(ENABLED, SDD_AUTO_CONTINUE="off", SDD_CI_RETRIES=""),
                    dict(ENABLED, SDD_AUTO_CONTINUE="on", SDD_CI_FIX_ROUNDS="")):
            with self.subTest(env=env):
                settings = ci_recovery.parse_settings(env)
                self.assertEqual((settings.retries, settings.repairs), (1, 3))

    def test_zero_retries_cannot_skip_directly_to_repairs(self):
        for retries, repairs, expected in (("0", "3", (0, 0)), ("1", "0", (1, 0)), ("1", "2", (1, 2))):
            with self.subTest(retries=retries, repairs=repairs):
                settings = ci_recovery.parse_settings(dict(ENABLED, SDD_CI_RETRIES=retries, SDD_CI_FIX_ROUNDS=repairs))
                self.assertEqual((settings.retries, settings.repairs), expected)

    def test_malformed_limits_block_instead_of_falling_back_or_echoing_input(self):
        for name, excessive in (("SDD_CI_RETRIES", "2"), ("SDD_CI_FIX_ROUNDS", "4")):
            for value in (excessive, "-1", "+1", "01", " 1", "1\n", "1.0", "unexpected-text"):
                with self.subTest(name=name, value=value):
                    with self.assertRaisesRegex(ValueError, name) as error:
                        ci_recovery.parse_settings({**ENABLED, name: value})
                    self.assertNotIn("unexpected-text", str(error.exception))


class PolicyTest(unittest.TestCase):
    def setUp(self):
        self.project = {
            "path": ".github/workflows/project.yml", "target": "merge",
            "required": {
                "Required summary": {"Integration (Windows)": ["Run integration tests"],
                                     "Integration (Linux)": ["Run integration tests"]},
                "Build": {"Build": ["Compile"]},
            },
        }
        self.example = json.dumps({"workflows": [self.project]})

    def test_documented_policy_distinguishes_contributors_from_direct_jobs(self):
        policy = ci_recovery.parse_policy(self.example)
        workflow = policy[".github/workflows/project.yml"]
        self.assertEqual(workflow.target, "merge")
        self.assertEqual(workflow.required["Build"], {"Build": ("Compile",)})
        self.assertEqual(workflow.required["Required summary"], {
            "Integration (Windows)": ("Run integration tests",),
            "Integration (Linux)": ("Run integration tests",),
        })

    def test_multiple_workflows_match_only_the_exact_file_not_display_names(self):
        path = ".github/workflows/custom backend.yaml"
        other = {"path": path, "target": "head", "required": {"Unit": {"Unit": ["Build", "Run tests"]}}}
        policy = ci_recovery.parse_policy(json.dumps({"workflows": [self.project, other]}))
        self.assertEqual(policy[path].target, "head")
        self.assertNotIn("CI", policy)
        self.assertNotIn("custom backend.yaml", policy)

    def test_invalid_document_or_duplicate_json_keys_cannot_silently_override_policy(self):
        for text in ("{", "null", "[]", "{}", '{"workflows":[]}', '{"workflows":[null]}',
                     self.example.replace('"workflows":', '"extra": true, "workflows":'),
                     self.example.replace('"workflows":', '"workflows": [], "workflows":'),
                     self.example.replace('"target":', '"target": "head", "target":'),
                     self.example.replace('"Build": ["Compile"]', '"Build": [], "Build": ["Compile"]')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                ci_recovery.parse_policy(text)

    def test_invalid_or_framework_workflow_rejects_the_whole_policy(self):
        for name in ("../checks.yml", "nested/ci.yml", "ci*.yml", "project.yml", "ci.yml@main",
                     "sdd-gates.yml", "sdd-spec-review.lock.yml", "sdd-review-triage.lock.yml",
                     "sdd-triage-sweep.yml", "assess-intake.lock.yml", "speckit-sync.yml",
                     "copilot-setup-steps.yml", "ci.yml\n", "ci.yml?x", "a\\b.yml"):
            other = dict(self.project, path=f".github/workflows/{name}", required={"Unit": {"Unit": ["Test"]}})
            with self.subTest(name=name), self.assertRaises(ValueError):
                ci_recovery.parse_policy(json.dumps({"workflows": [self.project, other]}))

    def test_require_literal_unambiguous_job_and_step_evidence(self):
        for required in (None, {}, {"Build": {}}, {"": {"Job": ["Test"]}},
                         {"Build": {"Job": []}}, {"Build": {"Job": "Test"}},
                         {"Build": {"Job": ["Test", "Test"]}}, {"Build": {"Job": [None]}},
                         {"Build": {"Job": [" test "]}}, {"Build": {"*": ["Test"]}},
                         {"Build": {"Job": ["Test\n@copilot"]}}, {"Build": {"Job": ["${{ inputs.step }}"]}},
                         {"Build": {"Build": ["Compile"], "Test": ["Run"]}},
                         {"A": {"Test": ["Run"]}, "B": {"Test": ["Run"]}},
                         {"A": {"B": ["Run"]}, "B": {"C": ["Run"]}}):
            with self.subTest(required=required), self.assertRaises(ValueError):
                ci_recovery.parse_policy(json.dumps({"workflows": [dict(self.project, required=required)]}))

    def test_wrong_event_override_target_or_path_is_not_accepted(self):
        for changes in ({"event": "push"}, {"target": "latest"}, {"target": []}, {"path": 42},
                        {"path": "project.yml"}, {"path": ".github/workflows/project.yml/../ci.yml"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                ci_recovery.parse_policy(json.dumps({"workflows": [dict(self.project, **changes)]}))
