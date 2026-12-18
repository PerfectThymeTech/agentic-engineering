"""Synthetic coverage for opening and continuing a shared Workbench record."""

import json
from unittest.mock import patch

from support import ProjectCase, wb


FOLDER = "https://example.sharepoint.com/sites/design/Shared%20Documents/Example/Architecture"


class Destinations(ProjectCase):
    def setUp(self):
        super().setUp()
        manifest = self.project.require_manifest()
        self.identity = manifest["project"]["recordId"]
        manifest["project"]["testRecord"] = False
        manifest["locations"].update(backend="onedrive-sync", sharepointRoot=FOLDER,
                                     localPath=r"C:\OtherOperator\Example\Design")
        manifest["onboarding"]["attestations"].update(
            {key: {"by": "First Operator", "result": "pass"} for key in ("R5", "R6")})
        self.project.save_manifest(manifest)

    def test_new_participant_reads_context_without_inheriting_writer_access(self):
        mapping = self.copy_tree("Second mapping")
        before = wb.Project(mapping).path(wb.MANIFEST).read_bytes()
        args = ["destination", "--root", str(mapping), "--record-id", self.identity,
                "--sharepoint-url", FOLDER.replace("%20", " ")]
        code, status = self.cli(*args)
        self.assertEqual(code, 0, status)
        self.assertEqual(status["access"], "read-only")
        self.assertEqual(status["recordId"], self.identity)
        self.assertEqual(status["currentCycle"], "C000")
        self.assertIn(wb.BRIEF, status["context"])
        self.assertNotIn("OtherOperator", json.dumps(status))
        self.assertEqual(self.cli(*args, "--access", "write")[1]["access"], "local-write-candidate")
        with patch.object(wb.os, "access", return_value=False):
            self.assertEqual(self.cli(*args, "--access", "write")[1]["access"], "read-only")
        self.assertEqual(wb.Project(mapping).path(wb.MANIFEST).read_bytes(), before)

    def test_foreign_or_unresolved_destination_never_initializes(self):
        missing = self.tmp / "missing"
        for path, extra in [(missing, []), (self.root.parent, []),
                            (self.root, ["--record-id", "0" * 32]),
                            (self.root, ["--sharepoint-url", FOLDER + "-other"]),
                            (self.root, ["--sharepoint-url", FOLDER + "?key=private-value"])]:
            code, result = self.cli("destination", "--root", str(path), *extra)
            self.assertNotEqual(code, 0, result)
            self.assertNotIn("private-value", str(result))
        self.assertFalse(missing.exists())
        self.assertFalse((self.root.parent / wb.MANIFEST).exists())

    def test_locked_or_unconfirmed_mapping_is_not_a_write_choice(self):
        args = ["destination", "--root", str(self.root), "--access", "write"]
        self.assertEqual(self.cli(*args)[1]["access"], "read-only")
        self.start_cycle("First Operator")
        code, result = self.cli(*args, "--sharepoint-url", FOLDER)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["access"], "read-only")
        self.assertIn("lock", result["next"].lower())

    def test_personal_or_ambiguous_url_is_not_a_shared_project(self):
        manifest = self.project.require_manifest()
        for url in ("https://example-my.sharepoint.com/personal/user/Documents/Architecture",
                    "https://example.sharepoint.com/sites/design", FOLDER + "?key=private-value",
                    FOLDER + "/%2e%2e", "https://example.sharepoint.com/:f:/s/design/ref",
                    FOLDER.replace("sharepoint.com", "sharepoint.com.example.org")):
            manifest["locations"]["sharepointRoot"] = url
            self.project.save_manifest(manifest)
            code, result = self.cli("destination", "--root", str(self.root), "--access", "write")
            self.assertNotEqual(code, 0, result)
            self.assertNotIn("private-value", str(result))

    def test_signed_link_is_not_persisted_by_onboarding(self):
        new = self.tmp / "empty"
        code, result = self.cli("init", "--root", str(new), "--name", "Test", "--customer", "Example",
                                "--initiative", "Trial", "--classification", "Internal",
                                "--primary-owner", "First Operator", "--sharepoint-url", FOLDER + "?key=private-value")
        self.assertNotEqual(code, 0, result)
        self.assertFalse(new.exists())
