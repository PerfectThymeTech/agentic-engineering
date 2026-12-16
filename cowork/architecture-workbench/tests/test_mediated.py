"""Connector-mediated checks never authenticate a local file as a cloud save."""

import hashlib
import os

from support import ProjectCase, wb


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
