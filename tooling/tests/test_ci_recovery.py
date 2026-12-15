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
