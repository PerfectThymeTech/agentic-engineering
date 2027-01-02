"""Regression controls for the independent 1.2.0 review. Synthetic records only."""

import datetime as dt
import itertools
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import golden
from support import ProjectCase, _flow_label, deliver_review as review, forward, review_and_pack, supply_views, tree, wb
from test_golden_projects import FIRST_CALL_AGENDA, run_golden


PERSON = "Ada Example"


def question(work, **fields):
    return wb.add_item_with_rules(work, "Q", {
        "topic": "TOP-business", "depthLevel": "L0", "title": "Scope?", "whyItMatters": "Scope.",
        "forward": forward("Yes", "Partly", "No"),
        "verifyWith": {"stakeholderRole": "Owner", "targetMeeting": "Next"}, **fields})["id"]


def decision(work):
    options = [wb._add_item(work, "OPT", {"decisionPoint": "DP-001", "name": name,
                                         "reversibility": "easy", "status": "candidate"}) for name in "ABC"]
    return wb.add_item_with_rules(work, "DP", {"id": "DP-001", "title": "Hosting", "criteria": ["cost"],
                                                "options": options, "blockedBy": [], "earliest": None, "status": "open"})["id"]


class RecordBoundaryCase(ProjectCase):
    def draft(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        draft = self.tmp / "output" / self.root.parent.name / wb.DRAFTS_DIR / "C001"
        shutil.copytree(work.root, draft)
        wb.discard_cycle(self.project, work, PERSON)
        return wb.Project(draft)

    def transfer(self, action, draft, *flags):
        return self.cli("cycle", action, "--record", str(self.root), "--draft", str(draft.root),
                        "--user", PERSON, "--work", str(self.tmp / "pc"), *flags)


class RecordBoundary(RecordBoundaryCase):
    def test_preflight_checks_exact_draft_without_publishing_or_locking(self):
        draft = self.draft()
        before = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.tmp.rglob("*") if p.is_file()}
        code, result = self.transfer("preflight", draft)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["reviewStatus"], "verified")
        self.assertEqual(result["reviewIndependence"], "unverified")
        self.assertFalse((self.tmp / "pc").exists())
        self.assertEqual(before, {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.tmp.rglob("*") if p.is_file()})
        code, actual = self.transfer("import", draft)
        self.assertEqual(code, 0, actual)
        self.assertEqual(actual["reviewStatus"], result["reviewStatus"])
        self.assertEqual(actual["draftDigest"], result["draftDigest"])
        self.assertEqual(wb.lock_status(self.project)["heldBy"], wb.TEST_AGENT)
        self.assertEqual(wb.Project(self.tmp / "pc").open_cycle(), "C001")

    def test_manual_stage_is_not_a_verified_handoff(self):
        draft = self.draft()
        entry = draft.cycle_record("C001")
        entry["checkedByBuild"] = entry.pop("buildId")
        draft.save_cycle_record(entry)
        for action in ("preflight", "import"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0)
            self.assertIn("buildId", result["error"])
        self.assertFalse((self.tmp / "pc").exists())
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])
        code, result = self.transfer("stage", draft)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["reviewStatus"], "unverified")
        self.assertNotIn("buildId", wb.Project(self.tmp / "pc").cycle_record("C001"))

    def test_pending_evaluation_requires_pc_preflight_not_just_a_plausible_overlay(self):
        draft = self.draft()
        before = {p: p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()}
        unchecked = golden.evaluate(self.golden_name, draft.root)
        self.assertFalse(unchecked["ok"])
        self.assertEqual(golden.evaluate(self.golden_name, draft.root, "C000"), unchecked)
        self.assertIn("pc-preflight", {r["check"] for r in unchecked["results"] if not r["ok"]})
        result = golden.evaluate_draft(self.golden_name, self.root, draft.root, PERSON)
        self.assertEqual(result["cycle"], "C001")
        self.assertIn("pc-preflight", {r["check"] for r in result["results"] if r["ok"]})
        self.assertNotIn("committed", {r["check"] for r in result["results"]})
        self.assertEqual(result["commitStatus"], "pending")
        self.assertEqual(before, {p: p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()})
        handoff = next(draft.path("11-Cycle-History/C001/envelopes").glob("*-arch-review.json"))
        data = wb.read_json(handoff)
        data.pop("reviewReceipt")
        wb.write_json(handoff, data)
        failed = golden.evaluate_draft(self.golden_name, self.root, draft.root, PERSON)
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["passed"], 0)
        self.assertEqual(failed["results"][0]["check"], "pc-preflight")
        self.assertIn("receipt", failed["results"][0]["detail"])
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_preflight_rejects_overwritten_history_and_stale_base(self):
        draft = self.draft()
        old = draft.path("11-Cycle-History/C000/cycle-summary.md")
        original = old.read_bytes()
        old.write_text("Rewritten", encoding="utf-8")
        for action in ("import", "stage", "preflight"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0, action)
            self.assertIn("history", result["error"])
        old.write_bytes(original)
        manifest = self.project.require_manifest()
        manifest["people"]["deciders"] = ["Another Person"]
        self.project.save_manifest(manifest)
        for action in ("preflight", "import", "stage"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0, action)
            self.assertIn("base", result["error"])
        self.assertFalse((self.tmp / "pc").exists())

    def test_before_review_refuses_backdating_and_cp1_after_evidence(self):
        record = wb.Project(golden.build(self.golden_name, self.tmp / "new", "onboarded"))
        work = wb.Project(self.tmp / "source")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        GoldenCycles().collect(self.golden_name, work)
        draft = wb.Project(self.tmp / "draft")
        shutil.copytree(work.root, draft.root)
        wb.discard_cycle(record, work, PERSON)
        self.root = record.root
        code, result = self.transfer("preflight", draft, "--before-review")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["reviewStatus"], "outstanding")
        self.assertNotEqual(self.transfer("preflight", draft)[0], 0)
        item = draft.items("EVD")[0]
        item["createdCycle"] = "C000"
        draft.save_register(wb.PREFIX_REGISTER["EVD"])
        self.assertIn("createdCycle", self.transfer("preflight", draft, "--before-review")[1]["error"])
        item.update(createdCycle="C001", createdAt="2020-01-01T00:00:01Z")
        draft.save_register(wb.PREFIX_REGISTER["EVD"])
        entry = draft.cycle_record("C001")
        entry["startedAt"] = "2020-01-01T00:00:00Z"
        draft.save_cycle_record(entry)
        for action in ("preflight", "stage", "import"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0, action)
            self.assertIn("CP1", result["error"])
        self.assertFalse((self.tmp / "pc").exists())

    def test_unsafe_preparation_refused_before_copy(self):
        draft = self.draft()
        with patch.object(shutil, "copytree", side_effect=AssertionError("copied before validation")):
            with patch.dict(wb.os.environ, {"OneDriveCommercial": str(self.tmp / "pc")}):
                for action in ("stage", "import", "preflight"):
                    self.assertIn("sync", self.transfer(action, draft)[1]["error"])
            with patch.object(shutil, "disk_usage", return_value=shutil.disk_usage(self.tmp)._replace(free=0)):
                for action in ("stage", "import", "preflight"):
                    self.assertIn("space", self.transfer(action, draft)[1]["error"])
        self.assertFalse((self.tmp / "pc").exists())
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_sync_preparation_checks_private_staging_before_copy(self):
        target = self.tmp / "OneDrive" / "synthetic"
        args = ["prepare", self.golden_name, "--to", str(target), "--stage", "onboarded", "--work"]
        with patch("sys.stdout"), patch("sys.stderr"), self.assertRaises(SystemExit):
            run_golden.main(args + [str(target / "work")])
        self.assertFalse(target.exists())
        with patch("sys.stdout"):
            self.assertEqual(run_golden.main(args + [str(self.tmp / "private")]), 0)
        record = wb.Project(target / self.root.parent.name / "Architecture")
        self.assertEqual(record.require_manifest()["locations"]["localPath"], str(record.root.resolve()))
        self.assertIsNone(wb.lock_status(record)["heldBy"])
        self.assertFalse((self.tmp / "private").exists())

    def test_preflight_and_stage_do_not_reset_review_limit(self):
        draft = self.draft()
        entry = draft.cycle_record("C001")
        entry["reviewIterations"] = 3
        draft.save_cycle_record(entry)
        for action in ("preflight", "stage", "import"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0)
            self.assertIn("review", result["error"])
        self.assertFalse((self.tmp / "pc").exists())

    def test_changed_manifest_build_and_future_start_refused(self):
        draft = self.draft()
        manifest = draft.require_manifest()
        original = manifest["buildId"]
        manifest["buildId"] = "f" * 64
        draft.save_manifest(manifest)
        self.assertIn("manifest", self.transfer("preflight", draft)[1]["error"])
        manifest["buildId"] = original
        draft.save_manifest(manifest)
        entry = draft.cycle_record("C001")
        entry["startedAt"] = "2999-01-01T00:00:00Z"
        draft.save_cycle_record(entry)
        for action in ("preflight", "stage", "import"):
            code, result = self.transfer(action, draft)
            self.assertNotEqual(code, 0)
            self.assertIn("timestamp", result["error"])

    def test_wrong_slug_even_for_direct_path_and_single_output(self):
        draft = self.draft()
        wrong = self.tmp / "output" / "other" / wb.DRAFTS_DIR / "C001"
        wrong.parent.mkdir(parents=True)
        draft.root.rename(wrong)
        for path in (wrong, wrong.parent, self.tmp / "output"):
            with self.subTest(path=path), self.assertRaises(wb.WorkbenchError):
                wb.import_draft(self.project, path, wb.Project(self.tmp / "work"), PERSON)
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_same_slug_different_instance(self):
        draft = self.draft()
        other = wb.Project(golden.build(self.golden_name, self.tmp / "second"))
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(other, draft.root, wb.Project(self.tmp / "work"), PERSON)
        self.assertIsNone(wb.lock_status(other)["heldBy"])

    def test_draft_preflight(self):
        draft = self.draft()
        entry = draft.cycle_record("C001")
        entry["approvals"] = [{"checkpoint": "CP5", "decision": "accepted", "by": "Copilot",
                               "basis": "prior-decision", "at": wb.iso(wb.now_utc())}]
        draft.save_cycle_record(entry)
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.project, draft.root, wb.Project(self.tmp / "work"), PERSON)
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_not_ready_draft(self):
        draft = self.draft()
        manifest = self.project.require_manifest()
        manifest["state"]["readiness"] = "not-ready"
        self.project.save_manifest(manifest)
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.project, draft.root, wb.Project(self.tmp / "work"), PERSON)

    def test_legacy_identity_is_assigned_once_only_to_an_idle_record(self):
        manifest = self.project.require_manifest()
        del manifest["project"]["recordId"]
        self.project.save_manifest(manifest)
        with self.assertRaisesRegex(wb.WorkbenchError, "legacy record"):
            self.start_cycle(PERSON)
        identifiers = []
        for _ in range(2):
            code, result = self.cli("readiness", "--root", str(self.root), "--write")
            self.assertEqual(code, 0, result)
            identifiers.append(self.project.require_manifest()["project"]["recordId"])
        self.assertEqual(identifiers[0], identifiers[1])

    def test_draft_cannot_self_authorize_a_source(self):
        root = golden.build(self.golden_name, self.tmp / "onboarded", "onboarded")
        record = wb.Project(root)
        work = wb.Project(self.tmp / "source")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        GoldenCycles().collect(self.golden_name, work)
        draft = wb.Project(self.tmp / "draft")
        shutil.copytree(work.root, draft.root)
        wb.discard_cycle(record, work, PERSON)
        entry = draft.cycle_record("C001")
        entry["approvals"] = [{"checkpoint": "CP1", "by": PERSON, "at": wb.iso(wb.now_utc()), "decision": "include",
                               "basis": "prior-decision", "refs": ["SRC-001", "SRC-002"]}]
        draft.save_cycle_record(entry)
        draft.path(wb.MANIFEST).unlink()
        with self.assertRaisesRegex(wb.WorkbenchError, "prior-decision"):
            wb.import_draft(record, draft.root, wb.Project(self.tmp / "work"), PERSON)
        entry["approvals"] = []
        draft.save_cycle_record(entry)
        with self.assertRaisesRegex(wb.WorkbenchError, "CP1"):
            wb.import_draft(record, draft.root, wb.Project(self.tmp / "work"), PERSON)

    def test_cp8_rechecks_final_sheet_and_invalidates_stale_summary(self):
        work = self.start_cycle(PERSON)
        qid = question(work)
        review_and_pack(work)
        pack = wb.latest_meeting_pack(work)
        wb.write_text(pack / "question-sheet.md", "# Empty")
        with self.assertRaises(wb.WorkbenchError) as exc:
            wb.commit_cycle(self.project, work, PERSON)
        self.assertIn(qid, str(exc.exception.details))
        self.assertFalse(golden._check({"check": "meeting-pack"}, work, "C001")[0])
        wb.write_text(pack / "question-sheet.md", f"# Changed\n{qid}")
        wb.render_handoff(work)
        with self.assertRaisesRegex(wb.WorkbenchError, "summary"):
            wb.commit_cycle(self.project, work, PERSON)
        wb.summarize_cycle(self.project, work)
        wb.commit_cycle(self.project, work, PERSON)
        wb.write_text(self.root / "11-Cycle-History/C001/cycle-summary.md", "The question cap was reached.")
        self.assertFalse(wb.lint_tree(self.reload())["ok"])

    def test_placeholder_and_invalid_summary(self):
        work = self.start_cycle(PERSON)
        review(work)
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, work, "Your Name")
        wb.write_text(work.path("11-Cycle-History/C001/cycle-summary.md"), "The first-call question limit was reached.")
        for action in (wb.summarize_cycle, lambda r, w: wb.commit_cycle(r, w, PERSON)):
            with self.assertRaises(wb.WorkbenchError):
                action(self.project, work)

    def test_failed_staging_releases_lock(self):
        with patch.object(shutil, "copytree", side_effect=OSError("disk full")), self.assertRaises(OSError):
            self.start_cycle(PERSON)
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def partial(self):
        work = self.start_cycle(PERSON)
        question(work)
        review_and_pack(work)

        def fail(target, data):
            wb._write_bytes(target, data)
            if target.name == "START-HERE.md":
                raise wb.WorkbenchError("interrupted after dispatch, before read-back")

        with self.assertRaises(wb.WorkbenchError) as exc:
            wb.commit_cycle(self.project, work, PERSON, fail)
        self.assertEqual(exc.exception.code, wb.EXIT_PARTIAL)
        return work

    def test_partial_blocks_same_holder(self):
        self.partial()
        with self.assertRaises(wb.WorkbenchError):
            wb.start_cycle(self.reload(), wb.Project(self.tmp / "other"), PERSON, None, False, False, False)

    def test_partial_retry_preserves_original_delta_and_confirmation(self):
        work = self.partial()
        before = tree(work.root)
        code, result = self.cli("meeting", "--root", str(work.root), "--date", "2027-02-10")
        self.assertEqual(code, wb.EXIT_LOCKED, result)
        self.assertIn("already begun", result["error"])
        self.assertEqual(tree(work.root), before)
        wb.commit_cycle(self.reload(), wb.Project(work.root), PERSON)
        self.assertIn("Added Q-001", self.project.path("11-Cycle-History/C001/delta.md").read_text("utf-8"))
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)
        self.assertEqual(self.project.cycle_record("C001")["commit"]["status"], "committed")
        self.assertIsNone(self.project.open_cycle())

    def test_partial_rejects_changed_snapshot(self):
        work = self.partial()
        wb.write_text(work.path("11-Cycle-History/C001/delta.md"), "replaced")
        with self.assertRaisesRegex(wb.WorkbenchError, "snapshot"):
            wb.commit_cycle(self.reload(), work, PERSON)

    def test_missing_review_and_invalid_envelope_fail_even_for_manual_draft(self):
        draft = self.draft()
        work = wb.Project(self.tmp / "work")
        path = draft.path("08-Reviews/C001/review.json")
        original = wb.read_json(path)
        path.unlink()
        with self.assertRaisesRegex(wb.WorkbenchError, "review required"):
            wb.import_draft(self.project, draft.root, work, PERSON)
        wb.write_json(path, original)
        envelope = {"skill": "arch-review", "version": "1.2.0", "cycle": "C001", "status": "ok", "summary": "x",
                    "writes": [{"path": "05-Decisions/decisions.json", "op": "update"}],
                    "stateChanges": [], "routes": [], "userPrompts": [],
                    "errors": [{"code": "renderer-unavailable", "message": "No renderer"}]}
        wb.write_json(draft.path("11-Cycle-History/C001/envelopes/review.json"), envelope)
        with self.assertRaises(wb.WorkbenchError) as exc:
            wb.import_draft(self.project, draft.root, work, PERSON)
        self.assertIn("CT-10", str(exc.exception.details))
        self.assertIn("renderer-unavailable", str(exc.exception.details))
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])
        self.assertFalse(work.root.exists())

    def test_ev06_and_verbatim_quote(self):
        draft = self.draft()
        item = draft.item("EVD-001")
        item["statement"] = "Microsoft needs details from the customer."
        item["quote"] = item["statement"]
        draft.save_register(wb.PREFIX_REGISTER["EVD"])
        work = wb.Project(self.tmp / "work")
        with self.assertRaises(wb.WorkbenchError) as exc:
            wb.import_draft(self.project, draft.root, work, PERSON)
        self.assertIn("quote", str(exc.exception.details))
        item.pop("quote")
        draft.save_register(wb.PREFIX_REGISTER["EVD"])
        review(draft, "affected")
        result = wb.import_draft(self.project, draft.root, work, PERSON)
        for warnings in (result["lintWarnings"], wb.summarize_cycle(self.project, work)["warnings"]):
            self.assertTrue(any("EV-06" in w and "Microsoft" in w for w in warnings))

    def test_unprompted_answer_does_not_hide_capped_blocker(self):
        work = self.start_cycle(PERSON)
        for _ in range(8):
            qid = question(work)
            wb.mark_asked(work, qid, True)
            wb.apply_answer(work, qid, 1, None, PERSON)
        wb.apply_answer(work, question(work), 2, None, PERSON, from_request=True)
        blocker = wb.add_item_with_rules(work, "F", {"type": "MISSING_EVIDENCE", "severity": "blocking",
            "dimension": "evidence", "description": "scope", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "unknown"})["id"]
        qid = question(work, raisedBy=blocker)
        batch = wb.next_batch(work)
        self.assertEqual((batch["ask"], batch["blockers"]), ([], [qid]))
        self.assertIn("cap reached", batch["next"])
        self.assertIn(qid, [q["id"] for q in batch["forMeeting"]])
        budget = wb.question_budget(work)
        self.assertEqual((budget["liveBlockers"], budget["meetingItems"]), ([], 9))
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", blocker)
        wb.write_text(pack / "question-sheet.md", "\n".join(q["id"] for q in work.items("Q") if q["id"] != qid))
        self.assertEqual(wb.meeting_gaps(work, pack), [qid])
        self.assertTrue(golden._check({"check": "max-questions-asked", "value": 8}, work, "C001")[0])
        with self.assertRaises(wb.WorkbenchError):
            wb.stop_clarification(work, "no-blocking-questions", PERSON)
        wb.stop_clarification(work, "cap-reached", PERSON)

    def test_proposed_source_is_not_permission(self):
        work = self.start_cycle(PERSON)
        work.item("SRC-001")["status"] = "proposed"
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        item = dict(work.item("EVD-001"))
        item.pop("id")
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(work, "EVD", item)

    def test_one_pending_even_after_explain(self):
        work = self.start_cycle(PERSON)
        first, second = question(work), question(work)
        wb.mark_asked(work, first, True)
        wb.apply_answer(work, first, 5, "It decides the channel.", PERSON)
        wb.mark_asked(work, first, True)
        with self.assertRaises(wb.WorkbenchError):
            wb.mark_asked(work, second, True)
        work.item(first)["title"] = "Different question?"
        with self.assertRaises(wb.WorkbenchError):
            wb.mark_asked(work, first, True)

    def test_refuse_fixture_reuse(self):
        note = self.root / "saved.txt"
        note.write_text("preserve", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            golden.build(self.golden_name, self.tmp)
        self.assertEqual(note.read_text("utf-8"), "preserve")


class NewSource(RecordBoundaryCase):
    """A source that a person approved after a review allows three more reviews of the same cycle."""

    def setUp(self):
        super().setUp()
        start, seconds = wb.now_utc(), itertools.count()  # Times are stored in seconds.
        clock = patch.object(wb, "now_utc", side_effect=lambda: start + dt.timedelta(seconds=next(seconds)))
        clock.start()
        self.addCleanup(clock.stop)
        self.work = self.start_cycle(PERSON)
        self.answered, self.late = question(self.work), question(self.work, title="Who operates it?")
        wb.mark_asked(self.work, self.answered, person_requested=True)
        wb.apply_answer(self.work, self.answered, 2, None, PERSON)

    def reviews(self, count):
        for _ in range(count):
            result = review(self.work)
        return result["iteration"], result["limit"]

    def assert_no_further_review(self):
        with self.assertRaisesRegex(wb.WorkbenchError, "already used"):
            wb.write_review(self.work, "full", None, wb.VERSION)

    def add_source(self, kind="workspace", location="01-Evidence/sources/new.md"):
        path = self.tmp / "source.json"
        if kind == "workspace":
            wb.write_text(self.work.path(location), "# New information\n")
        wb.write_json(path, {"type": kind, "title": "New information", "location": location, "status": "proposed"})
        code, result = self.cli("add", "--root", str(self.work.root), "--prefix", "SRC", "--file", str(path))
        self.assertEqual(code, 0, result)
        self.work = wb.Project(self.work.root)
        return result

    def approve(self, ref):
        wb.record_approval(self.work, "CP1", PERSON, "include", [ref])
        self.work.item(ref).update(status="included", includedBy={"by": PERSON, "at": wb.iso(wb.now_utc()),
                                                                  "cycle": "C001"})
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])

    def counts(self):
        budget = wb.question_budget(self.work)
        return self.work.item(self.answered)["answer"], {key: budget[key] for key in budget if "sked" in key}

    def test_a_new_source_allows_three_more_reviews_of_the_same_cycle(self):
        self.reviews(3)
        self.assert_no_further_review()
        before, approvals = self.counts(), self.work.cycle_record("C001")["approvals"]
        self.approve(self.add_source()["id"])
        self.assertEqual(self.reviews(1), (4, 6))
        self.assertEqual(self.counts(), before)
        self.assertEqual(self.work.cycle_record("C001")["approvals"][:len(approvals)], approvals)
        self.reviews(2)
        self.assert_no_further_review()

    def test_the_cycle_can_be_handed_over_and_saved_after_the_fourth_review(self):
        self.reviews(3)
        self.approve(self.add_source()["id"])
        review_and_pack(self.work)
        draft = self.tmp / "output" / self.root.parent.name / wb.DRAFTS_DIR / "C001"
        shutil.copytree(self.work.root, draft)
        wb.discard_cycle(self.project, self.work, PERSON)
        code, result = self.transfer("import", wb.Project(draft))
        self.assertEqual(code, 0, result)
        work = wb.Project(self.tmp / "pc")
        self.assertEqual(wb.review_iterations(work), 4)
        wb.summarize_cycle(self.project, work)
        wb.commit_cycle(self.project, work, wb.lock_status(self.project)["heldBy"])
        self.assertEqual(wb.lint_tree(self.reload())["problems"], [])
        self.assertEqual(self.project.cycle_record("C001")["reviewIterations"], 4)

    def test_withdrawing_the_source_can_still_be_reviewed(self):
        self.reviews(3)
        ref = self.add_source()["id"]
        self.approve(ref)
        self.reviews(1)
        self.work.item(ref)["status"] = "excluded"
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])
        self.reviews(1)

    def test_nothing_else_allows_a_further_review(self):
        self.reviews(3)
        ref = self.add_source()["id"]
        source = self.work.item(ref)
        source["includedBy"] = {"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"}
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])
        for status, decision in (("proposed", None), ("excluded", "exclude"), ("included", "include")):
            with self.subTest(status=status):
                source["status"] = status
                if decision:
                    wb.record_approval(self.work, "CP1", "Vera Lang" if decision == "include" else PERSON,
                                       decision, [ref])
                    source["includedBy"]["at"] = wb.iso(wb.now_utc())
                self.work.save_register(wb.PREFIX_REGISTER["SRC"])
                self.assert_no_further_review()
        wb.apply_answer(self.work, self.late, 2, None, PERSON)
        self.assert_no_further_review()
        self.approve(self.add_source("web-public", "https://learn.microsoft.com/azure/")["id"])
        self.assert_no_further_review()

    def test_only_a_reviewed_cycle_says_what_a_new_source_repeats(self):
        self.assertNotIn("next", self.add_source())
        self.reviews(1)
        text = self.add_source()["next"]
        for part in ("C001 goes on with its answers and approvals", "review is repeated",
                     f"{wb.DRAFTS_DIR}/C001", "upload"):
            with self.subTest(part):
                self.assertIn(part, text)
        self.assertIn("before recording CP1", text)
        wb.record_approval(self.work, "CP1", PERSON, "include", [], scope=wb.OFFICIAL_DOCS)
        page = self.add_source("web-public", "https://learn.microsoft.com/azure/")
        self.assertEqual(self.work.item(page["id"])["status"], "included")
        self.assertNotIn("next", page)


class DecisionBoundary(ProjectCase):
    golden_name = "rich-context"

    def start_design(self):
        work = self.start_cycle(PERSON)
        code, result = self.cli("assess", "--root", str(work.root), "--handoff")
        self.assertEqual(code, 0, result)
        return work

    def test_one_sided_skip_blocks_selection(self):
        work = self.start_design()
        dp = decision(work)
        gap = question(work, blocks=[dp])
        wb.mark_asked(work, gap)
        wb.apply_answer(work, gap, None, None, PERSON)
        self.assertNotEqual(wb.select_mode(work)["mode"], "decision-review")
        with self.assertRaises(wb.WorkbenchError):
            wb.select_option(work, dp, "OPT-001", PERSON)

    def test_cp3_card_and_mismatched_cp5(self):
        work = self.start_design()
        dp = decision(work)
        gate = question(work, purpose="CP3", ref=dp, blocks=[dp])
        wb.mark_asked(work, gate)
        wb.apply_answer(work, gate, 2, None, PERSON)
        wb.select_option(work, dp, "OPT-001", PERSON)
        self.assertEqual(wb.question_budget(work)["asked"], 0)
        adr = wb.add_item_with_rules(work, "ADR", {"title": "Hosting", "file": "05-Decisions/ADR-001-host.md",
                                                    "decisionPoint": dp, "chosenOption": "OPT-002"})["id"]
        with self.assertRaises(wb.WorkbenchError):
            wb.accept_adr(work, adr, PERSON)
        work.item(adr)["chosenOption"] = "OPT-001"
        wb.write_text(work.path(work.item(adr)["file"]), "# Hosting\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        wb.accept_adr(work, adr, PERSON)
        self.assertEqual(work.item(dp)["status"], "decided")

    def test_stale_depth_cannot_produce_target(self):
        for item in self.project.items("EVD")[4:]:
            item["freshness"] = "possibly-stale"
        self.assertEqual(wb.select_mode(self.project)["mode"], "discovery")

    def test_skipped_cp3_is_not_a_selection(self):
        work = self.start_design()
        dp = decision(work)
        gate = question(work, purpose="CP3", ref=dp, blocks=[dp])
        wb.mark_asked(work, gate)
        wb.apply_answer(work, gate, None, None, PERSON)
        with self.assertRaises(wb.WorkbenchError):
            wb.select_option(work, dp, "OPT-001", PERSON)
        self.assertIsNone(work.item(dp).get("selection"))
        self.assertNotIn(gate, wb.render_backlog(work))


class ReviewBoundary(ProjectCase):
    golden_name = "review-regression"

    def test_follow_up_requires_original_findings_before_discovery_repairs(self):
        work = self.start_cycle(PERSON)
        work.item("Q-002")["verifyWith"] = {"stakeholderRole": "Operations", "targetMeeting": "Design review"}
        work.save_register(wb.PREFIX_REGISTER["Q"])
        with self.assertRaisesRegex(wb.WorkbenchError, "baseline.*QQ-01:Q-002"):
            review(work, prepare=False)
        work.item("Q-002")["verifyWith"]["targetMeeting"] = None
        work.save_register(wb.PREFIX_REGISTER["Q"])
        with self.assertRaisesRegex(wb.WorkbenchError, "baseline.*QQ-01:Q-002"):
            review(work, prepare=False)
        self.assertEqual(wb.review_iterations(work), 0)

    def test_transfer_rechecks_first_round_against_actual_base(self):
        code, start = self.cli("cycle", "start", "--draft-only", "--record", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("QQ-01:Q-002", start["baselineChecks"])
        work = self.start_cycle(PERSON)
        with patch.object(wb, "_baseline_checks", return_value={}):
            work.item("Q-002")["verifyWith"] = {"stakeholderRole": "Operations", "targetMeeting": "Review"}
            work.save_register(wb.PREFIX_REGISTER["Q"])
            review(work)
        draft = self.tmp / "draft"
        shutil.copytree(work.root, draft)
        wb.discard_cycle(self.project, work, PERSON)
        for action in ("preflight", "import", "stage"):
            with self.subTest(action=action):
                code, result = self.cli("cycle", action, "--record", str(self.root), "--draft", str(draft),
                                       "--work", str(work.root), "--user", PERSON)
                self.assertNotEqual(code, 0)
                self.assertIn("QQ-01:Q-002", result["error"])
                self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_judgement_check_is_not_automatic(self):
        work = self.start_cycle(PERSON)
        fid = wb.add_item_with_rules(work, "F", {
            "checkId": "CS-01", "type": "AMBIGUOUS_REQUIREMENT", "severity": "major", "dimension": "coverage",
            "description": "Missing owner", "evidence": ["Q-002"], "affectedArtifacts": ["Q-002"],
            "consequence": "Unknown"})["id"]
        self.assertNotIn(fid, review(work)["noLongerDetected"])
        with self.assertRaises(wb.WorkbenchError):
            wb.write_review(work, "affected", None, wb.VERSION, [f"{fid}=Q-002"])

    def test_current_deterministic_hits_cannot_be_overridden(self):
        work = self.start_cycle(PERSON)
        first = review(work)
        self.assertEqual(first["outcome"], "return-to-stage")
        with self.assertRaises(wb.WorkbenchError):
            wb.write_review(work, "affected", None, wb.VERSION, first["findings"])
        first["noLongerDetected"] = first["findings"]
        wb.write_json(work.path("08-Reviews/C002/review.json"), first)
        with self.assertRaisesRegex(wb.WorkbenchError, "still detected"):
            wb.settle_findings(work)
        with self.assertRaises(wb.WorkbenchError):
            wb.summarize_cycle(self.project, work)

    def test_reasoned_new_candidate_exclusion_is_not_resolution(self):
        work = self.start_cycle(PERSON)
        found = wb.deterministic_checks(work)
        with self.assertRaises(wb.WorkbenchError):
            wb.record_checks(work, found, ["QQ-01:Q-002="])
        result = wb.record_checks(work, found, ["QQ-01:Q-002=Test designation in meeting notes"])
        self.assertEqual(len(result["created"]), 2)
        snapshot = wb.write_review(work, "full", None, wb.VERSION)
        self.assertIn("QQ-01:Q-002", snapshot["exclusions"])
        self.assertEqual(snapshot["noLongerDetected"], [])

    def test_summary_and_negative_control(self):
        work = self.start_cycle(PERSON)
        first = review(work)
        summary = wb.summarize_cycle(self.project, work)
        self.assertEqual(summary["reviewOutcome"], first["outcome"])
        self.assertEqual(summary["routes"], first["routes"])
        self.assertFalse(golden._check({"check": "settled-by-re-review"}, work, work.current_cycle())[0])

    def test_committed_unfixed_run_fails_golden_evaluation(self):
        work = self.start_cycle(PERSON)
        for _ in range(3):
            review(work)
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "# Agenda")
        wb.write_text(pack / "question-sheet.md", "Q-002")
        wb.write_text(pack / "slide-outline.md", "# Follow-up")
        wb.render_handoff(work)
        summary = wb.summarize_cycle(self.project, work)
        self.assertEqual(len(summary["carriedConsequences"]), 3)
        self.assertTrue(all(f["consequence"] for f in summary["carriedConsequences"]))
        wb.commit_cycle(self.project, work, PERSON)
        result = golden.evaluate(self.golden_name, self.root)
        self.assertEqual([r["check"] for r in result["results"] if not r["ok"]], ["settled-by-re-review"])

    def test_mismatched_decision_cannot_advance_maturity_or_pass_import(self):
        work = self.start_cycle(PERSON)
        review(work)
        work.item("ADR-001")["chosenOption"] = "OPT-001"
        work.save_register(wb.PREFIX_REGISTER["ADR"])
        self.assertEqual(wb.compute_maturity(work)["maturity"], "M2")
        draft = self.tmp / "manual-draft"
        shutil.copytree(work.root, draft)
        wb.discard_cycle(self.project, work, PERSON)
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.project, draft, work, PERSON)
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])


class HandoffViews(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.dp = decision(self.work)
        dp = self.work.item(self.dp)
        dp.update(criteria=[{"name": "Fit", "weight": 3}, {"name": "Cost", "weight": 2}],
                  recommendation={"option": "OPT-002", "conditional": False, "conditions": []})
        for oid, fit, cost in zip(dp["options"], [1, 3, 2], [3, 3, 2]):
            self.work.item(oid)["scores"] = {"Fit": fit, "Cost": cost}
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.pack = wb.meeting_pack(self.work)
        self.summary = self.work.path("11-Cycle-History/C001/cycle-summary.md")
        self.agenda = self.pack / "agenda.md"
        self.agenda.write_bytes(b"# Agenda\r\n\r\nManual note: retain this line.\r\n")
        wb.write_text(self.pack / "question-sheet.md", "# Questions\n")
        wb.write_text(self.pack / "slide-outline.md", "# Slides\n")
        wb.write_text(self.summary, "# Notes\nSpecific guidance for the next operator.\n")

    def test_refresh_updates_linked_decisions_and_preserves_manual_content(self):
        before = self.agenda.read_bytes()
        landing = self.work.path(wb.START_HERE).read_bytes()
        wb.render_handoff(self.work)
        page = self.work.path(self.work.item(self.dp)["file"])
        self.assertIn("Awaiting CP3", page.read_text("utf-8"))
        gate = question(self.work, purpose="CP3", ref=self.dp, blocks=[self.dp])
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, self.dp, "OPT-001", PERSON)
        gap = question(self.work, title="Is relay permitted?")
        rel = "05-Decisions/ADR-001-runtime.md"
        wb.add_item_with_rules(self.work, "ADR", {"title": "Runtime", "file": rel, "decisionPoint": self.dp,
                               "chosenOption": "OPT-001", "conditions": [gap]})
        wb.write_text(self.work.path(rel), "# Runtime\n**Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        self.assertFalse(wb.check_handoff(self.work)["ok"])
        wb.render_handoff(self.work)
        self.assertEqual(wb.render_handoff(self.work)["written"], [])
        self.assertTrue(wb.check_handoff(self.work)["ok"], wb.check_handoff(self.work))
        self.assertIn(before, self.agenda.read_bytes())
        self.assertEqual(self.work.path(wb.START_HERE).read_bytes(), landing)
        summary = self.summary.read_text("utf-8")
        self.assertLess(summary.index("## Blocking findings"), summary.index("## Decisions\n"))
        self.assertLess(summary.index("## Decisions\n"), summary.index("## Views"))
        self.assertIn("Specific guidance", summary)
        self.assertIn("OPT-001", summary)
        self.assertIn("OPT-002", page.read_text("utf-8"), "the advice stands on the page of the decision")
        self.assertIn("ADR-001-runtime.md", page.read_text("utf-8"))
        self.assertNotIn("Awaiting CP3", page.read_text("utf-8"))
        correct = page.read_bytes()
        page.write_bytes(correct + b"\nPending CP3\n")
        self.assertFalse(wb.check_handoff(self.work)["ok"])
        wb.render_handoff(self.work)
        self.assertTrue(page.read_bytes().endswith(b"Pending CP3\n"), "never erase an authored conflict")
        page.write_bytes(correct)
        for path in (self.summary, self.work.path(wb.BRIEF), self.agenda, self.pack / "question-sheet.md",
                     self.work.path(rel), page):
            self.assertIn(gap, path.read_text("utf-8"), str(path))
        wb.mark_asked(self.work, gap)
        wb.apply_answer(self.work, gap, 2, None, PERSON)
        wb.render_handoff(self.work)
        self.assertNotIn(gap, (self.pack / "question-sheet.md").read_text("utf-8"))
        self.assertIn("0 open questions", self.summary.read_text("utf-8"))

    def test_managed_output_detects_authored_contradictions_and_missing_links(self):
        wb.render_handoff(self.work)
        qid = question(self.work)
        wb.render_handoff(self.work)
        self.assertIn(qid, self.work.path(wb.BACKLOG).read_text("utf-8"))
        wb.write_text(self.work.path(wb.BACKLOG), "Empty\n")
        self.assertFalse(wb.check_handoff(self.work)["ok"])
        wb.render_handoff(self.work)
        for claim in ("Facilitator: Microsoft employee", "Confirmation records are retained for ten years.",
                      "Independent review verified.", "999 must drivers", "[Missing](missing.md)",
                      "ADR-001 cannot be accepted until Q-999 is answered."):
            with self.subTest(claim=claim):
                before = self.agenda.read_bytes()
                self.agenda.write_bytes(before + b"\n" + claim.encode())
                self.assertFalse(wb.check_handoff(self.work)["ok"])
                self.agenda.write_bytes(before)
        self.agenda.write_bytes(self.agenda.read_bytes() + b"\nUnverified: confirmation records retained for ten years.\n")
        self.assertTrue(wb.check_handoff(self.work)["ok"])

    def test_scores_ties_and_sensitivity_are_checked_not_inferred(self):
        wb.render_handoff(self.work)
        page = self.work.path(self.work.item(self.dp)["file"])
        self.assertIn("9 | 15 | 10", page.read_text("utf-8"))
        self.work.item("OPT-001")["scores"]["Fit"] = 3
        self.work.save_register(wb.PREFIX_REGISTER["OPT"])
        with self.assertRaisesRegex(wb.WorkbenchError, "tie"):
            wb.render_handoff(self.work)
        self.work.item(self.dp)["recommendation"]["option"] = None
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        wb.render_handoff(self.work)
        self.assertIn("Tie", page.read_text("utf-8"))
        self.assertIn("No recommendation", page.read_text("utf-8"))
        self.assertNotIn("Recommended: OPT-002.", page.read_text("utf-8"))
        self.assertTrue(wb.check_handoff(self.work)["ok"])
        page.write_bytes(page.read_bytes().replace(b"15 | 15 | 10", b"15 | 19 | 10"))
        self.assertFalse(wb.check_handoff(self.work)["ok"])


class ViewCoverage(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        GoldenCycles().design(self.work)
        GoldenCycles().diagrams(self.work, True)

    def test_a_type_label_cannot_substitute_for_source_or_coverage(self):
        check = {"check": "diagram-types", "value": ["ms-solution", "security-dataflow", "sequence"]}
        self.assertTrue(golden._check(check, self.work, "C001")[0])
        diagrams = self.work.items("DIA")
        for diagram in diagrams:
            path = self.work.path(diagram["source"])
            original = path.read_bytes()
            path.unlink()
            with self.subTest(missing=diagram["type"]):
                self.assertFalse(golden._check(check, self.work, "C001")[0])
                with self.assertRaisesRegex(wb.WorkbenchError, "source"):
                    wb.sync_rendered(self.work, "C001")
            path.write_bytes(original)
        solution = next(d for d in diagrams if d["type"] == "ms-solution")
        solution["source"] = next(d["source"] for d in diagrams if d["type"] == "c4-context")
        self.assertFalse(golden._check(check, self.work, "C001")[0])

    def test_corrupt_edges_labels_and_approval_path_do_not_pass(self):
        files = {d["type"]: self.work.path(d["source"]) for d in self.work.items("DIA")}
        self.assertTrue(wb.check_diagrams(self.work)["ok"], wb.check_diagrams(self.work))
        labels = files["sequence"].read_text("utf-8")
        wb.write_text(files["sequence"], re.sub(r"FLW-001:\d+ |\| HTTPS \| user-delegated( \|)?", "", labels) + "%% FLW-001\n")
        self.assertTrue(wb.check_diagrams(self.work)["ok"], "the short text and the approval are enough (#678)")
        wb.write_text(files["sequence"], labels)
        for kind, old, new in (("c4-container", '-- "Request confirmation" -->', "-->"),
                               ("c4-container", '"Forward confirmation" --> n3', '"Forward confirmation" --> n4'),
                               ("c4-context", ":::proposed", ":::confirmed"),
                               ("sequence", "n1->>n2:", "n2->>n1:"),
                               ("sequence", "FLW-001:2", "FLW-001:4"),
                               ("sequence", "Forward confirmation", "Drop confirmation"),
                               ("security-dataflow", 'target="n2"', 'target="n3"'),
                               ("security-dataflow", "Trust boundary", "Group"),
                               ("security-dataflow", "dashed=1", "dashed=0"),
                               ("ms-solution", 'parent="lane0"', 'parent="lane4"'),
                               ("ms-solution", " approval", ""),
                               ("ms-solution", "1.3", "1.4"),
                               ("ms-solution", "1.3", "Forward confirmation"),
                               ("ms-solution", "startArrow=block;", ""),
                               ("ms-solution", 'id="n2"', 'id="n1"')):
            with self.subTest(kind=kind, change=new):
                path = files[kind]
                original = path.read_text("utf-8")
                self.assertIn(old, original)
                wb.write_text(path, original.replace(old, new))
                self.assertFalse(wb.check_diagrams(self.work)["ok"])
                wb.write_text(path, original)
        steps = self.work.items("FLW")[0]["steps"]
        steps[1]["humanApproval"] = False
        self.assertTrue(any("required human approval" in p for p in wb.check_diagrams(self.work)["problems"]))
        steps[1]["humanApproval"] = True
        steps[2]["from"] = steps[1]["from"]
        self.assertTrue(any("approval" in p for p in wb.check_diagrams(self.work)["problems"]))

    def test_an_arrow_of_a_drawio_view_carries_only_numbers(self):
        """One arrow for both directions; the texts are in the sequence. Long labels of earlier projects only warn."""
        diagram = next(d for d in self.work.items("DIA") if d["type"] == "security-dataflow")
        path, flow = self.work.path(diagram["source"]), self.work.items("FLW")[0]
        original = path.read_text("utf-8")
        self.assertIn('value="1.1 · 1.2 approval"', original)
        self.assertNotIn("Forward confirmation", original)
        page = ET.fromstring(original)
        root = page.find(".//root")
        for edge in root.findall("mxCell[@edge]"):
            root.remove(edge)
        shapes = {self.work.items("COMP")[i]["id"]: f"n{i - 1}" for i in range(2, 6)}
        for step in flow["steps"]:
            ET.SubElement(root, "mxCell", id=f"old-{step['n']}", parent="1", edge="1", source=shapes[step["from"]],
                          target=shapes[step["to"]], value=_flow_label(flow, step), style="endArrow=block;")
        for text, warned in ((original, False), (ET.tostring(page, encoding="unicode"), True),
                             (original.replace("1.1 · 1.2", "1.1&amp;nbsp;· &lt;b&gt;1.2&lt;/b&gt;"), False)):
            with self.subTest(warned=warned):
                wb.write_text(path, text)
                result = wb.check_diagrams(self.work)
                self.assertTrue(result["ok"], result)
                self.assertEqual(warned, any("step numbers only" in warning for warning in result["warnings"]))
        for step in flow["steps"][2:]:
            step["sync"] = False
        wb.write_text(path, original)
        self.assertIn("arrow 1.3: dashed only if", str(wb.check_diagrams(self.work)["problems"]))

    def test_at_least_one_security_view_crosses_a_trust_boundary(self):
        """#682: a flow that stays inside a boundary can have its own view beside another one."""
        diagram = next(d for d in self.work.items("DIA") if d["type"] == "security-dataflow")
        path = self.work.path(diagram["source"])
        crossing = path.read_text("utf-8")
        page = ET.fromstring(crossing)
        outer, inner = [cell.get("id") for cell in page.iter("mxCell") if "Trust boundary" in cell.get("value", "")]
        for cell in page.iter("mxCell"):
            if cell.get("parent") == inner:
                cell.set("parent", outer)
        wb.write_text(path, ET.tostring(page, encoding="unicode"))
        missing = "both sides of a flow"
        self.assertIn(missing, str(wb.check_diagrams(self.work)["problems"]))
        other = {**diagram, "id": "DIA-099", "source": "04-Diagrams/src/DIA-099-security.drawio"}
        self.work.register(wb.PREFIX_REGISTER["DIA"])["items"].append(other)
        for source, refused in ((path.read_text("utf-8"), True), (crossing, False)):
            wb.write_text(self.work.path(other["source"]), source.replace(diagram["id"], other["id"]))
            self.assertEqual(missing in str(wb.check_diagrams(self.work)["problems"]), refused)

    def test_more_than_two_flows_in_a_view_warn(self):
        diagram = next(d for d in self.work.items("DIA") if d["type"] == "security-dataflow")
        path, flow = self.work.path(diagram["source"]), self.work.items("FLW")[0]
        page = ET.fromstring(path.read_text("utf-8"))
        edges = [(cell, cell.get("value")) for cell in page.iter("mxCell") if cell.get("edge")]
        for number in (2, 3):
            self.work.register(wb.PREFIX_REGISTER["FLW"])["items"].append({**flow, "id": f"FLW-00{number}"})
            diagram["flows"].append(f"FLW-00{number}")
            for edge, label in edges:
                edge.set("value", " · ".join(re.sub(r"\b1\.", f"{n}.", label) for n in range(1, number + 1)))
            wb.write_text(path, ET.tostring(page, encoding="unicode"))
            result = wb.check_diagrams(self.work)
            self.assertFalse([p for p in result["problems"] if diagram["id"] in p], result)
            self.assertEqual("of its 3 flows" in str(result["warnings"]), number == 3)

    def test_a_building_block_follows_its_decisions(self):
        """#692"""
        part = next(c for c in self.work.items("COMP") if c["name"] == "Processing API")
        name = "proposed Processing API (#E2F0D9)"
        container = next(d for d in self.work.items("DIA") if d["type"] == "c4-container")
        solution = next(d for d in self.work.items("DIA") if d["type"] == "ms-solution")
        for diagram in self.work.items("DIA"):
            path = self.work.path(diagram["source"])
            text = path.read_text("utf-8").replace(part["name"], name)
            if diagram == solution:
                text = re.sub(rf'(value="[^"]*\[{part["id"]}\] proposed"[^>]*style=")',
                              r'\1fillColor=#E2F0D9;strokeColor=#548235;', text)
            wb.write_text(path, text)
        part["name"] = name
        records = self.work.register(wb.PREFIX_REGISTER["ADR"])["items"]
        records += [{"id": "ADR-098", "status": "accepted", "components": [part["id"]]},
                    {"id": "ADR-099", "status": "proposed", "components": [part["id"]]}]
        row = f"| {name} ({part['id']}) | {{}} | – |\n"
        brief = self.work.path(wb.BRIEF)
        before = brief.read_text("utf-8") if brief.is_file() else ""
        wb.write_text(brief, before + row.format("proposed"))
        self.assertEqual(wb._confirm_parts(self.work), [], "one of its decisions isn't accepted yet")
        records.pop()
        self.assertEqual(wb._confirm_parts(self.work), [part["id"]])
        self.assertEqual(part["status"], "confirmed")
        self.assertIn(row.format("confirmed"), brief.read_text("utf-8"))
        result = wb.check_diagrams(self.work)
        self.assertTrue(result["ok"], result)
        nodes = self.work.path(container["source"]).read_text("utf-8")
        self.assertRegex(nodes, rf"{re.escape(name)}.*:::confirmed")
        self.assertRegex(nodes, r"Service channel.*:::proposed")
        page = ET.parse(self.work.path(solution["source"]))
        cell = next(c for c in page.iter("mxCell") if f'[{part["id"]}]' in c.get("value", ""))
        self.assertEqual(cell.get("value"), f'{name} [{part["id"]}] confirmed')
        self.assertIn("fillColor=#DDEBF7;strokeColor=#1F4E78;", cell.get("style"))

    def test_sequence_note_cannot_split_into_an_invalid_mermaid_statement(self):
        diagram = next(d for d in self.work.items("DIA") if d["type"] == "sequence")
        path = self.work.path(diagram["source"])
        original = path.read_text("utf-8") + "\n%% Comments; not commands\n"
        for separator in (";", "#59;"):
            with self.subTest(separator=separator):
                wb.write_text(path, original + f"    Note right of n1: Permission unknown{separator} ask first\n")
                result = wb.check_diagrams(self.work)
                self.assertEqual(result["ok"], separator == "#59;", result)

    def test_render_claims_require_current_bytes_and_known_deployment_needs_a_view(self):
        work = self.work
        result = wb.check_diagrams(work)
        self.assertEqual(len(result["warnings"]), 5)
        self.assertNotIn("deployment", result["required"])
        diagram = work.items("DIA")[0]
        diagram["renderStatus"] = "rendered"
        self.assertFalse(wb.check_diagrams(work)["ok"])
        diagram["renderStatus"] = "source-only"
        work.item("COMP-001")["deployment"] = "Known environment"
        with patch.object(wb, "compute_maturity", return_value={"maturity": "M3"}):
            self.assertIn("M3: missing deployment source", wb.check_diagrams(work)["problems"])
        work.item("COMP-001").pop("deployment")
        with patch.object(wb, "compute_maturity", return_value={"maturity": "M4"}):
            self.assertIn("M4: missing deployment source", wb.check_diagrams(work)["problems"])

    def test_missing_security_view_fails_final_transfer_even_with_matching_review(self):
        work = self.work
        diagrams = work.register(wb.PREFIX_REGISTER["DIA"])["items"]
        missing = next(d for d in diagrams if d["type"] == "security-dataflow")
        diagrams.remove(missing)
        work.path(missing["source"]).unlink()
        work.save_register(wb.PREFIX_REGISTER["DIA"])
        pack = wb.meeting_pack(work)
        for name in ("agenda.md", "question-sheet.md", "slide-outline.md"):
            wb.write_text(pack / name, "Follow-up")
        wb.render_handoff(work)
        review(work, prepare=False)
        wb.render_handoff(work)
        self.assertFalse(wb.review_changes(work))
        with self.assertRaisesRegex(wb.WorkbenchError, "diagram coverage") as caught:
            wb.summarize_cycle(self.project, work)
        self.assertIn("security-dataflow", str(caught.exception.details))


class GoldenCycles(unittest.TestCase):
    """Exercise real helper handoffs; the human choices and skill output are synthetic."""

    def collect(self, name, work):
        seed = golden.read(name, "seed.json")["stages"]["seeded"]
        refs = [s["id"] for s in work.items("SRC")]
        wb.record_approval(work, "CP1", PERSON, "included as requested", refs,
                           "explicit-request", "Use the supplied documents.")
        for source in work.items("SRC"):
            source.update(status="included", includedBy={"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        for prefix, items in seed["items"].items():
            if prefix == "TRACE":
                work.register(wb.TRACEABILITY)["items"].extend(items)
                work.save_register(wb.TRACEABILITY)
            else:
                for item in items:
                    wb.add_item_with_rules(work, prefix, item)
        for entry in seed.get("depth", []):
            wb.set_depth(work, entry["topic"], entry.get("level"), entry.get("applies"), entry["basis"], None)
        with patch("sys.stdout"):
            self.assertEqual(wb.main(["assess", "--root", str(work.root), "--handoff"]), 0)

    def design(self, work):
        for number, title in enumerate(("Hosting", "Identity"), 1):
            dp = f"DP-{number:03}"
            options = [wb.add_item_with_rules(work, "OPT", {"decisionPoint": dp, "name": f"{title} {label}",
                        "reversibility": "easy", "status": "candidate"})["id"] for label in "ABC"]
            wb.add_item_with_rules(work, "DP", {"id": dp, "title": title, "criteria": ["cost"],
                                   "options": options, "blockedBy": [], "earliest": None, "status": "open"})
            card = question(work, purpose="CP3", ref=dp, blocks=[dp], forward=forward(*options))
            wb.mark_asked(work, card)
            wb.apply_answer(work, card, 3, None, PERSON)
            wb.select_option(work, dp, options[1], PERSON)
            path = f"05-Decisions/ADR-{number:03}-{title.lower()}.md"
            wb.add_item_with_rules(work, "ADR", {"title": title, "file": path, "decisionPoint": dp,
                                                  "chosenOption": options[1]})
            wb.write_text(work.path(path), f"# {title}\n**Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        self.assertEqual(wb.select_mode(work)["mode"], "decision-review")
        self.assertEqual(wb.question_budget(work)["checkpointPrompts"], 2)

    def diagrams(self, work, rich):
        supply_views(work)
        self.assertEqual(len(wb.sync_rendered(work, "C001")["warnings"]), 5 if rich else 1)

    def regression(self, work):
        first = review(work, prepare=False)
        self.assertEqual([r["to"] for r in first["routes"]], ["arch-clarify", "arch-options", "arch-visualize"])
        self.assertFalse(golden._check({"check": "settled-by-re-review"}, work, "C002")[0])
        work.item("Q-002")["verifyWith"] = {"stakeholderRole": "Operations", "targetMeeting": "Design review"}
        work.save_register(wb.PREFIX_REGISTER["Q"])
        work.item("COMP-005")["drivers"].append("DRV-004")
        work.item("COMP-003").update(technology="Azure Container Apps", product="Azure Container Apps")
        work.save_register(wb.PREFIX_REGISTER["COMP"])
        diagram = work.item("DIA-002")
        diagram.update(adrs=["ADR-001"], cycle="C002")
        work.save_register(wb.PREFIX_REGISTER["DIA"])
        source = work.path(diagram["source"])
        text = source.read_text("utf-8").replace("C001", "C002").replace("Azure App Service", "Azure Container Apps")
        wb.write_text(source, "\n".join(line for line in text.splitlines() if not line.startswith(("%% Seeded", "%% but"))))
        for d in work.items("DIA"):
            if d["type"] in ("ms-solution", "security-dataflow"):
                path = work.path(d["source"])
                wb.write_text(path, path.read_text("utf-8").replace("Azure App Service", "Azure Container Apps"))
        wb.write_text(work.path("04-Diagrams/rendered/C001/DIA-002-c4-container.svg"), "<svg/>")
        diagram["rendered"] = ["04-Diagrams/rendered/C001/DIA-002-c4-container.svg"]
        wb.sync_rendered(work, "C002")
        self.assertEqual(diagram["renderStatus"], "source-only")
        self.assertEqual(len(diagram["rendered"]), 1)
        self.assertEqual(review(work)["iteration"], 2)
        self.assertEqual(len(wb.settle_findings(work)["autoResolved"]), 3)

    def run_scenario(self, name, tmp):
        regression = name == "review-regression"
        stage = "seeded" if regression else "onboarded"
        record = wb.Project(golden.build(name, tmp / name, stage))
        work = wb.Project(tmp / name / "working")
        cycle = wb.start_cycle(record, work, PERSON, name, False, False, False)["cycle"]
        if not regression:
            self.collect(name, work)
        if name == "rich-context":
            self.design(work)
            self.diagrams(work, True)
        elif name == "sparse-first-call":
            for topic in ("business", "scope", "data", "users", "integration"):
                question(work, topic=f"TOP-{topic}")
            wb.technical_round(work, "start", PERSON, None, wb._round_scope(work, ["AI platform"], []))
            self.diagrams(work, False)
        elif name == "conflicting-sources":
            qid = wb.add_item_with_rules(work, "Q", {"variant": "conflict", "ref": "CFL-001", "topic": "TOP-data",
                "depthLevel": "L0", "title": "Where?", "whyItMatters": "Residency",
                "verifyWith": {"stakeholderRole": "DPO", "targetMeeting": "Design review"}})["id"]
            work.item("CFL-001")["question"] = qid
            work.save_register(wb.PREFIX_REGISTER["CFL"])
            self.assertFalse(wb.next_batch(work)["ask"])
        else:
            self.regression(work)
        wb.stop_clarification(work, "no-blocking-questions" if name == "rich-context" else "person-stopped", PERSON)
        pack = wb.meeting_pack(work)
        agenda = FIRST_CALL_AGENDA if name == "sparse-first-call" else "\n".join(
            i["id"] for i in work.items("CFL") + work.items("DP"))
        wb.write_text(pack / "agenda.md", agenda)
        wb.write_text(pack / "question-sheet.md", "\n".join(q["id"] for q in work.items("Q") if not wb.checkpoint_card(q)))
        wb.write_text(pack / "slide-outline.md", "# Decision and next steps\n")
        wb.write_text(work.path(f"11-Cycle-History/{cycle}/cycle-summary.md"), "**Status:** drafted, pending: not committed\n")
        if not regression:
            review(work)
        wb.render_handoff(work)
        draft = tmp / name / "output" / record.root.parent.name / wb.DRAFTS_DIR / cycle
        shutil.copytree(work.root, draft, ignore=shutil.ignore_patterns(wb.WORK_MARKER))
        wb.discard_cycle(record, work, PERSON)
        pending = golden.evaluate_draft(name, record.root, tmp / name / "output", PERSON)
        self.assertTrue(pending["ok"], [r for r in pending["results"] if not r["ok"]])
        self.assertEqual(pending["commitStatus"], "pending")
        self.assertEqual(pending["total"], len(golden.read(name, "expected.json")["afterCycle"]))
        self.assertIsNone(wb.lock_status(record)["heldBy"])
        work = wb.Project(tmp / name / "pc")
        imported = wb.import_draft(record, tmp / name / "output", work, PERSON)
        self.assertEqual(pending["draftDigest"], imported["draftDigest"])
        summary = wb.summarize_cycle(record, work)
        self.assertEqual(summary["questions"]["asked"], 0)
        committed = wb.commit_cycle(record, work, PERSON)
        self.assertEqual(committed["order"][-1], wb.MANIFEST)
        self.assertEqual(record.cycle_record(cycle)["reviewOutcome"], summary["reviewOutcome"])
        self.assertNotIn("pending", record.path(f"11-Cycle-History/{cycle}/cycle-summary.md").read_text("utf-8"))
        result = golden.evaluate(name, record.root)
        self.assertTrue(result["ok"], [r for r in result["results"] if not r["ok"]])

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in golden.SCENARIOS:
                with self.subTest(scenario=name):
                    try:
                        self.run_scenario(name, Path(tmp))
                    except wb.WorkbenchError as exc:
                        self.fail(f"{exc}: {exc.details}")
