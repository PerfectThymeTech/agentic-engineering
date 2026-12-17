import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import readiness  # noqa: E402


class PolicyTest(unittest.TestCase):
    SHA = "a" * 40

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / ".github/sdd-readiness.json"
        self.path.parent.mkdir()

    def read(self):
        return readiness.read_policy(self.root, checkout_sha=self.SHA, default_sha=self.SHA)

    def test_shipped_policy_is_automatic_at_the_trusted_revision(self):
        policy = readiness.read_policy(ROOT, checkout_sha=self.SHA, default_sha=self.SHA)
        self.assertEqual(policy.revision, self.SHA)
        self.assertEqual(policy.mode, "auto")
        self.assertTrue(policy.automatic)

    def test_manual_policy_forbids_automation(self):
        self.path.write_text('{"mode": "manual"}', encoding="utf-8")
        policy = self.read()
        self.assertEqual(policy.mode, "manual")
        self.assertFalse(policy.automatic)

    def test_rejects_stale_or_unknown_revision(self):
        self.path.write_text('{"mode":"auto"}', encoding="utf-8")
        for checkout, current in ((self.SHA, "b" * 40), ("", ""), ("main", "main"), (None, None)):
            with self.subTest(checkout=checkout), self.assertRaises(ValueError):
                readiness.read_policy(self.root, checkout_sha=checkout, default_sha=current)

    def test_missing_unreadable_or_redirected_policy_does_not_use_a_default(self):
        with self.assertRaises(ValueError):
            self.read()
        self.path.write_bytes(b"\xff")
        with self.assertRaises(ValueError):
            self.read()
        self.path.unlink()
        self.path.symlink_to(ROOT / ".github/sdd-readiness.json")
        with self.assertRaises(ValueError):
            self.read()
        self.path.unlink()
        self.path.parent.rmdir()
        self.path.parent.symlink_to(ROOT / ".github", target_is_directory=True)
        with self.assertRaises(ValueError):
            self.read()

    def test_rejects_malformed_unknown_or_ambiguous_policy(self):
        for text in ("", "{", "null", "[]", '"auto"', "{}", '{"mode":true}', '{"mode":["auto"]}',
                     '{"mode":"AUTO"}', '{"mode":"unknown"}', '{"mode":"auto","hold":false}',
                     '{"mode":"manual","mode":"auto"}', '{"mode":"auto"} trailing'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.path.write_text(text, encoding="utf-8")
                self.read()

    def test_hold_and_tracking_labels_are_registered_separately(self):
        labels = (ROOT / "tooling/repo/labels.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(readiness.HOLD_LABEL, "sdd:hold-ready")
        self.assertEqual(readiness.TRACKING_LABEL, "sdd:ready-tracked")
        for name in (readiness.HOLD_LABEL, readiness.TRACKING_LABEL):
            rows = [row for row in labels if row.startswith(name + "|")]
            self.assertEqual(len(rows), 1, name)
            self.assertRegex(rows[0], r"^[^|]+\|[0-9A-Fa-f]{6}\|[^|]{1,100}$")
