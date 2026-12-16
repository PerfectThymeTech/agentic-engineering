"""Connector-mediated checks never authenticate a local file as a cloud save."""

import hashlib
import json
import os
import subprocess
import sys
from unittest.mock import patch

from support import ProjectCase, load_tool, wb


class MediatedChecks(ProjectCase):
    def compare(self, source, download):
        return self.cli("mediated", "compare", "--source", str(source), "--download", str(download))

    def test_no_connector_evidence_stops_before_record_access(self):
        before = wb.package_files(self.root)
        code, result = self.cli("mediated", "check")
        self.assertEqual(code, wb.EXIT_FAIL)
        self.assertEqual(result["status"], "unsupported")
        self.assertFalse(result["cloudVerified"])
        for gap in ("version-bound read-back", "conditional replacement", "independent review",
                    "durable recovery", "exclusive ownership"):
            self.assertIn(gap, result["missing"])
        self.assertIn("Stop", result["next"])
        self.assertEqual(before, wb.package_files(self.root))
        with self.assertRaises(SystemExit):
            self.cli("mediated", "check", "--verified")

    def test_separate_matching_download_proves_bytes_only(self):
        source, download = self.tmp / "source", self.tmp / "download"
        for data in (b"# Example\r\n", b"\x89PNG\x00\xff" * 200000):
            with self.subTest(size=len(data)):
                source.write_bytes(data)
                download.write_bytes(data)
                code, result = self.compare(source, download)
                self.assertEqual(code, wb.EXIT_OK)
                self.assertEqual(result["status"], "bytes-match")
                self.assertEqual(result["bytes"], len(data))
                self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
                self.assertFalse(result["cloudVerified"])
                self.assertNotIn(str(self.tmp), str(result))

    def test_changed_or_truncated_bytes_fail_without_modifying_inputs(self):
        source, download = self.tmp / "source", self.tmp / "download"
        data = b"x" * 1048576 + b"\n"
        source.write_bytes(data)
        for changed in (data[:-1], data[:-1] + b"!", data + b"\x00"):
            download.write_bytes(changed)
            code, result = self.compare(source, download)
            self.assertEqual(code, wb.EXIT_FAIL)
            self.assertIn("differ", result["error"])
            self.assertEqual(download.read_bytes(), changed)
            self.assertEqual(source.read_bytes(), data)

    def test_absent_nonfile_and_same_file_are_not_downloads(self):
        source, alias = self.tmp / "private-name", self.tmp / "alias"
        source.write_bytes(b"sample")
        os.link(source, alias)
        for path in (self.tmp / "missing", self.root, source, alias):
            with self.subTest(path=path):
                code, result = self.compare(source, path)
                self.assertNotEqual(code, wb.EXIT_OK)
                self.assertIn("error", result)
                self.assertNotIn(str(self.tmp), str(result))

    def test_both_packages_route_explicit_requests_before_the_default_fallback(self):
        packager = load_tool("package_skills", "package-skills.py")
        packager.build_multi(self.tmp)
        packager.build_single(self.tmp)
        for package, reference in (("multi/arch-orchestrator", "commit-modes.md"),
                                   ("single/arch-workbench", "references/arch-orchestrator-commit-modes.md")):
            folder = self.tmp / package
            with self.subTest(package=package):
                self.assertEqual(packager.check_package(folder), [])
                skill = (folder / "SKILL.md").read_text(encoding="utf-8")
                modes = (folder / reference).read_text(encoding="utf-8")
                self.assertLess(skill.index("agent-mediated"), skill.index("**draft mode**"))
                self.assertLess(modes.index("draft-only or output-only"), modes.index("mediated check"))
                self.assertLess(modes.index("mediated check"), modes.index("| Cowork can write"))
                self.assertIn("never fall back", modes.lower())
                self.assertIn("cloudVerified", modes)
                check = subprocess.run([sys.executable, "-B", str(folder / "scripts/workbench.py"),
                                        "mediated", "check"], capture_output=True, text=True)
                self.assertEqual(check.returncode, wb.EXIT_FAIL, check.stderr)
                self.assertEqual(json.loads(check.stdout)["status"], "unsupported")


class MediatedOnboarding(ProjectCase):
    stage = "onboarded"

    def setUp(self):
        super().setUp()
        self.target = {"driveId": "test-drive", "folderId": "new-folder", "revision": "rev-1",
                       "private": True, "exclusive": True, "complete": True, "items": [],
                       "onboardingBy": "Test Operator"}

    def prepare(self, **overrides):
        return wb.prepare_mediated_onboarding(self.project, {**self.target, **overrides})

    def test_complete_rehearsal_inventory_is_bound_to_target_and_manifest_last(self):
        before = wb.package_files(self.root)
        result = self.prepare()
        self.assertEqual(result["status"], "rehearsal-only")
        self.assertFalse(result["cloudVerified"])
        self.assertEqual(result["recordId"], self.project.require_manifest()["project"]["recordId"])
        self.assertEqual(result["cycle"], "C000")
        self.assertEqual(result["target"], self.target)
        entries = result["entries"]
        self.assertEqual(entries[-1]["path"], wb.MANIFEST)
        self.assertEqual({e["path"] for e in entries if e["group"] == "folders"},
                         {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_dir()})
        self.assertTrue(all(e["condition"] == "absent" for e in entries))
        files = [e for e in entries if e["group"] != "folders"]
        self.assertEqual({e["path"]: e["sha256"] for e in files}, before)
        self.assertEqual(len(files), len(before))
        for entry in files:
            self.assertEqual(entry["bytes"], self.project.path(entry["path"]).stat().st_size)
        self.assertEqual(wb.package_files(self.root), before)
        request = {k: v for k, v in result.items() if k not in ("status", "cloudVerified", "binding")}
        self.assertEqual(result["binding"], wb._fingerprint(request))
        request["target"]["folderId"] = "different-folder"
        self.assertNotEqual(result["binding"], wb._fingerprint(request))
        self.assertEqual(self.target["folderId"], "new-folder")

    def test_incomplete_or_occupied_target_never_means_empty(self):
        for change in ({"items": ["existing"]}, {"items": None}, {"complete": False}, {"complete": 1},
                       {"private": False}, {"exclusive": False}, {"driveId": ""}, {"folderId": " "},
                       {"revision": None}, {"onboardingBy": "user"}):
            with self.subTest(change=change), self.assertRaises(wb.WorkbenchError):
                self.prepare(**change)

    def test_non_test_busy_or_incomplete_candidate_is_refused(self):
        original = self.project.require_manifest()
        for section, change in (("project", {"testRecord": False}), ("state", {"currentCycle": "C001"}),
                                ("state", {"readiness": "not-ready"}), ("buildId", None)):
            manifest = self.project.require_manifest()
            if change is None:
                manifest[section] = "0" * 64
            else:
                manifest[section].update(change)
            self.project.save_manifest(manifest)
            with self.subTest(section=section), self.assertRaises(wb.WorkbenchError):
                self.prepare()
            self.project.save_manifest(original)
        wb.acquire_lock(self.project, "Other Operator")
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()
        wb.release_lock(self.project, "Other Operator")
        self.project.path("11-Cycle-History/C000/cycle.json").unlink()
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()

    def test_linked_and_temporary_files_cannot_enter_the_inventory(self):
        os.link(self.project.path(wb.BRIEF), self.project.path("01-Evidence/linked.md"))
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()
        self.project.path("01-Evidence/linked.md").unlink()
        self.project.path("01-Evidence/stale.tmp-workbench").write_bytes(b"partial")
        with self.assertRaises(wb.WorkbenchError):
            self.prepare()

    def test_rejects_nonportable_and_colliding_names(self):
        for name in ("../escape.md", "C:/record.md", "/absolute.md", "a\\b.md", "a/./b.md",
                     "a//b.md", "a/b.md ", "a/name:stream.md"):
            with self.subTest(name=name), self.assertRaises(wb.WorkbenchError):
                wb.mediated_path_key(name)
        self.assertEqual(wb.mediated_path_key("a/Report.md"), wb.mediated_path_key("A/report.md"))

    def test_rejects_duplicate_listing_and_unexpected_empty_directory(self):
        children = list(self.root.iterdir())
        with patch.object(type(self.root), "iterdir", return_value=iter([children[0], children[0]])), \
                self.assertRaisesRegex(wb.WorkbenchError, "colliding"):
            self.prepare()
        (self.root / "unexpected").mkdir()
        with self.assertRaisesRegex(wb.WorkbenchError, "unexpected"):
            self.prepare()

    def test_detects_changes_while_validating_the_candidate(self):
        def change_after_lint(project):
            result = original_lint(project)
            project.path(wb.BRIEF).write_bytes(b"changed after validation")
            return result

        original_lint = wb.lint_tree
        with patch.object(wb, "lint_tree", change_after_lint), self.assertRaisesRegex(wb.WorkbenchError, "changed"):
            self.prepare()
