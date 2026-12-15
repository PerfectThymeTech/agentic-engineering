import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import ci_recovery  # noqa: E402

ENABLED = {"AGENTIC_WORKFLOWS": "on", "SDD_AUTO_FIX_CI": "on"}


class StateTest(unittest.TestCase):
    def setUp(self):
        self.state = ci_recovery.State(repo_id=18, number=7, comment_id=90, edits=1)
        self.settings = ci_recovery.parse_settings(ENABLED)
        self.action = ci_recovery.Action("retry", 42, "a" * 40, "b" * 40, 101, 1, (19,), 55,
                                         "2026-12-10T11:00:00Z")

    def test_signature_covers_visible_body_history_and_all_identity_fields(self):
        state = self.state.reserve(self.action, self.settings)
        text = state.render("Retry pending", b"test key")
        read = ci_recovery.read_state
        self.assertEqual(read(text, b"test key", 18, 7, 90, 2), state)
        for binding in ((99, 7, 90, 2), (18, 8, 90, 2), (18, 7, 91, 2), (18, 7, 90, 3)):
            with self.subTest(binding=binding), self.assertRaises(ci_recovery.Ineligible):
                read(text, b"test key", *binding)
        for forged in (text.replace("pending", "passed"), text + "\n" + text, text[:-4], ""):
            with self.assertRaises(ci_recovery.Ineligible):
                read(forged, b"test key", 18, 7, 90, 2)
        for wrong in (b"", b"wrong"):
            with self.assertRaises(ci_recovery.Ineligible):
                read(text, wrong, 18, 7, 90, 2)

    def test_unconfirmed_action_is_never_replayed_or_displaced(self):
        reserved = self.state.reserve(self.action, self.settings)
        with self.assertRaises(ci_recovery.Ineligible):
            reserved.reserve(replace(self.action, revision="c" * 40), self.settings)
        confirmed = reserved.confirm(101)
        with self.assertRaises(ci_recovery.Ineligible):
            confirmed.reserve(replace(self.action, attempt=2, run_id=102), self.settings)
        with self.assertRaises(ci_recovery.Ineligible):
            confirmed.confirm(102)

    def test_lifetime_limits_survive_new_heads_and_changed_settings(self):
        state = self.state
        for n in range(4):
            revision = str(n) * 40
            action = replace(self.action, head=revision, revision=revision, run_id=100 + n)
            state = state.reserve(action, self.settings).confirm(100 + n)
            if n < 3:
                repair = replace(action, kind="repair", attempt=2)
                state = state.reserve(repair, self.settings).confirm(200 + n)
                with self.assertRaises(ci_recovery.Ineligible):
                    state.reserve(replace(repair, attempt=3), self.settings)
        for action in (self.action, replace(self.action, kind="repair", attempt=2)):
            with self.assertRaises(ci_recovery.Ineligible):
                state.reserve(action, self.settings)
        manual = replace(self.action, kind="repair", attempt=2)
        first = self.state.reserve(manual, self.settings).confirm(111)
        with self.assertRaises(ci_recovery.Ineligible):
            first.reserve(replace(manual, revision="d" * 40), ci_recovery.Settings(1, 1))
        for settings, action in ((ci_recovery.Settings(0, 0), self.action),
                                 (ci_recovery.Settings(1, 0), manual),
                                 (self.settings, replace(manual, attempt=1))):
            with self.assertRaises(ci_recovery.Ineligible):
                self.state.reserve(action, settings)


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
