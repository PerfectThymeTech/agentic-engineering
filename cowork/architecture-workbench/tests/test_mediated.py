"""Connector-mediated checks never authenticate a local file as a cloud save."""

import hashlib
import json
import os
import subprocess
import sys
from unittest.mock import patch

from support import TOOLS, ProjectCase, load_tool, wb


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

    def test_matching_uploads_with_the_manifest_last_are_not_a_cycle_save(self):
        folder, sent, received = (self.tmp / name for name in ("task-folder", "sent", "received"))
        for path in (folder, sent, received):
            path.mkdir()
        before = wb.package_files(self.root)
        for name in ("brief.md", "answers.json", "project-manifest.json"):
            (sent / name).write_bytes(name.encode())
            (received / name).write_bytes(name.encode())
            code, result = self.compare(sent / name, received / name)
            self.assertEqual((code, result["status"], result["cloudVerified"]), (wb.EXIT_OK, "bytes-match", False))
        code, result = self.cli("mediated", "check")
        self.assertEqual((code, result["status"], result["cloudVerified"]), (wb.EXIT_FAIL, "unsupported", False))
        self.assertNotIn("folder", str(result).lower())
        self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual(before, wb.package_files(self.root))

    def test_each_kind_of_access_has_its_own_limits_and_next_step(self):
        root = TOOLS.parent
        for path, heading in ((root / "skills/arch-orchestrator/commit-modes.md", "### Say what this access allows"),
                              (root / "docs/operating-guide.md", "## Know how you can save")):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                level = heading.split()[0]
                section = text.split(heading)[1].split(f"\n{level} ")[0]
                rows = [[cell.strip() for cell in line.strip("|").split("|")]
                        for line in section.splitlines() if line.startswith("| **")]
                self.assertEqual([row[0].split("**")[1] for row in rows],
                                 ["Attached writable task folder", "Link or cloud reference without a folder",
                                  "Read-only copy", "Cowork's own file tools"])
                self.assertTrue(all(len(row) == 4 and all(row) for row in rows))
                self.assertTrue(all("synced desktop handoff" in row[3].lower() for row in rows[1:]))
                self.assertIn("save a cycle", rows[3][2])
                rules, whole = " ".join(section.split()), " ".join(text.split())
                for part in ("task folder says nothing about the connector", "isn't a mounted folder",
                             "direct save only when its support is verified", "Uploading files is never a save",
                             "isn't an atomic replacement, an exclusive lock or one save of several files"):
                    self.assertIn(part, rules)
                for part in ("approval card's details", "can need its own", "If the name already exists, stop",
                             "separate read of the synced copy"):
                    self.assertIn(part, whole)


class Inventory(ProjectCase):
    def test_linked_and_temporary_files_cannot_enter_the_inventory(self):
        for rel, create in (("01-Evidence/linked.md", lambda path: os.link(self.project.path(wb.BRIEF), path)),
                            ("01-Evidence/stale.tmp-workbench", lambda path: path.write_bytes(b"partial"))):
            create(self.project.path(rel))
            with self.subTest(rel=rel), self.assertRaises(wb.WorkbenchError):
                wb._mediated_inventory(self.root)
            self.project.path(rel).unlink()
        self.assertEqual(set(wb._mediated_inventory(self.root)[1]), set(wb.package_files(self.root)))

    def test_rejects_nonportable_and_colliding_names(self):
        for name in ("../escape.md", "C:/record.md", "/absolute.md", "a\\b.md", "a/./b.md",
                     "a//b.md", "a/b.md ", "a/name:stream.md"):
            with self.subTest(name=name), self.assertRaises(wb.WorkbenchError):
                wb.mediated_path_key(name)
        self.assertEqual(wb.mediated_path_key("a/Report.md"), wb.mediated_path_key("A/report.md"))
        children = list(self.root.iterdir())
        with patch.object(type(self.root), "iterdir", return_value=iter([children[0], children[0]])), \
                self.assertRaisesRegex(wb.WorkbenchError, "colliding"):
            wb._mediated_inventory(self.root)
