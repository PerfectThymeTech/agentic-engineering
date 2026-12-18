"""Synthetic coverage for opening and continuing a shared Workbench record."""

import json
from unittest.mock import patch

from support import ProjectCase, deliver_review, wb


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


class ProvisionalBrief(ProjectCase):
    statement = "We want to shorten the time spent routing requests."

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "early" / "Architecture"
        code, result = self.cli("init", "--root", str(self.root), "--name", "Routing", "--customer", "Example",
                                "--initiative", "Discovery", "--classification", "Internal",
                                "--primary-owner", "First Operator", "--secondary-owner", "Second Operator",
                                "--no-material-yet", "--backend", "onedrive-sync", "--sharepoint-url", FOLDER)
        self.assertEqual(code, 0, result)
        code, result = self.cli("readiness", "--root", str(self.root), "--by", "First Operator",
                                "--attest", "R5=pass", "--attest", "R6=pass", "--write")
        self.assertEqual(code, 0, result)
        self.reload()
        self.work = work = self.start_cycle("First Operator")
        self.args = ["--record", str(self.root), "--work", str(work.root)]
        source = wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "Initial brief", "status": "proposed"})
        wb.record_approval(work, "CP1", "First Operator", "included as requested", [source["id"]],
                           "explicit-request", self.statement)
        work.item(source["id"]).update(status="included", includedBy={
            "by": "First Operator", "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        wb.add_item_with_rules(work, "EVD", {"sourceId": source["id"], "sourceType": "user", "sourceDate": wb.today(),
                                            "speakerOrAuthor": "First Operator", "statement": self.statement,
                                            "statementType": "preference", "topics": ["TOP-business"],
                                            "confidence": "low", "freshness": "current"})
        self.assertEqual(self.cli("assess", "--root", str(work.root), "--handoff")[0], 0)

    def prepare(self):
        code, result = self.cli("cycle", "provisional", *self.args, "--evidence", "EVD-001")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "pending")
        self.work = wb.Project(self.work.root)

    def test_sparse_commit_and_second_operator_resume_without_fake_design(self):
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
        self.prepare()
        self.assertTrue(wb.check_diagrams(self.work)["ok"])
        code, status = self.cli("cycle", "start", *self.args, "--user", "First Operator", "--resume")
        self.assertEqual(code, 0, status)
        self.assertEqual(status["phase"], "review")
        with self.assertRaisesRegex(wb.WorkbenchError, "review required"):
            wb.summarize_cycle(self.project, self.work)
        deliver_review(self.work, prepare=False)
        wb.render_handoff(self.work)
        summary = wb.summarize_cycle(self.project, self.work)
        self.assertEqual(summary["provisionalEvidence"], "EVD-001")
        with self.assertRaisesRegex(wb.WorkbenchError, "named person"):
            wb.commit_cycle(self.project, self.work, "")
        result = wb.commit_cycle(self.project, self.work, "First Operator")
        self.assertEqual(result["order"][-1], wb.MANIFEST)
        mapping = self.copy_tree("another mapping")
        code, status = self.cli("destination", "--root", str(mapping), "--sharepoint-url", FOLDER,
                                "--record-id", self.project.require_manifest()["project"]["recordId"])
        self.assertEqual(code, 0, status)
        self.assertEqual(status["currentCycle"], "C001")
        self.assertEqual(status["provisionalEvidence"], "EVD-001")
        resumed = wb.Project(self.tmp / "second")
        wb.start_cycle(wb.Project(mapping), resumed, "Second Operator", None, False, False, False)
        self.assertEqual(resumed.open_cycle(), "C002")
        self.assertIn(self.statement, resumed.path(wb.BRIEF).read_text("utf-8"))
        self.assertIn("Provisional", resumed.path(wb.CURRENT_STATUS).read_text("utf-8"))
        self.assertIn("First Operator", resumed.path(wb.BRIEF).read_text("utf-8"))
        self.assertEqual(resumed.cycle_record("C001")["commit"]["status"], "committed")
        for prefix in ("DP", "OPT", "ADR", "DIA", "COMP", "FLW"):
            self.assertFalse(resumed.items(prefix))

    def test_provisional_does_not_authorize_a_changed_snapshot(self):
        self.prepare()
        deliver_review(self.work, prepare=False)
        wb.render_handoff(self.work)
        wb.summarize_cycle(self.project, self.work)
        wb.write_text(wb.latest_meeting_pack(self.work) / "meeting-outcome.md", "Later change")
        with self.assertRaisesRegex(wb.WorkbenchError, "summary"):
            wb.commit_cycle(self.project, self.work, "First Operator")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_ineligible_or_unattributed_work_does_not_suppress_required_views(self):
        for evidence in ("EVD-999", "SRC-001"):
            self.assertNotEqual(self.cli("cycle", "provisional", *self.args, "--evidence", evidence)[0], 0)
        self.assertFalse(wb.latest_meeting_pack(self.work))
        with patch.object(wb, "select_mode", return_value={"mode": "candidate-design", "sparse": False}):
            self.assertNotEqual(self.cli("cycle", "provisional", *self.args, "--evidence", "EVD-001")[0], 0)
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
        self.prepare()
        self.work.register(wb.PREFIX_REGISTER["COMP"])["items"].append({"id": "COMP-001"})
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
