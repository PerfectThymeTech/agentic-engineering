"""Synthetic regression cases for Workbench 1.3."""

import shutil
from unittest.mock import patch

import golden
from support import ProjectCase, review_and_pack, wb
from test_review_fixes import PERSON, decision, question, review


class Decisions(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.dp = decision(self.work)

    def gate(self):
        return question(self.work, purpose="CP3", ref=self.dp, blocks=[self.dp])

    def test_cp3_uses_the_displayed_option_and_freezes_the_decision(self):
        work = self.work
        qid = self.gate()
        q = work.item(qid)
        q["options"][1], q["options"][3] = q["options"][3], q["options"][1]
        for pos, row in enumerate(q["options"], 1):
            row["pos"] = pos
        wb.mark_asked(work, qid)
        self.assertIn("OPT-003", wb.render_card(work, q, "native")["options"][1]["label"])
        wb.apply_answer(work, qid, 2, None, PERSON)
        with self.assertRaises(wb.WorkbenchError):
            wb.select_option(work, self.dp, "OPT-001", PERSON)
        wb.select_option(work, self.dp, "OPT-003", PERSON)
        adr = wb.add_item_with_rules(work, "ADR", {"title": "Hosting", "file": "05-Decisions/ADR-001-host.md",
                                                  "decisionPoint": self.dp, "chosenOption": "OPT-003"})["id"]
        for uid, field, changed in (("OPT-003", "name", "Replacement"), (self.dp, "criteria", ["new criteria"])):
            item = work.item(uid)
            original, item[field] = item[field], changed
            with self.assertRaises(wb.WorkbenchError):
                wb.accept_adr(work, adr, PERSON)
            self.assertTrue(any("CP3" in msg for msg in wb.lint_tree(work)["problems"]))
            item[field] = original
        wb.accept_adr(work, adr, PERSON)

    def test_label_switch_and_change_after_display_fail_closed(self):
        qid = self.gate()
        card = self.work.item(qid)
        label = card["options"][1]["label"]
        card["options"][1]["label"] = card["options"][3]["label"]
        with self.assertRaises(wb.WorkbenchError):
            wb.render_card(self.work, card, "native")
        card["options"][1]["label"] = label
        wb.mark_asked(self.work, qid)
        self.work.item(self.dp)["criteria"] = ["changed"]
        with self.assertRaises(wb.WorkbenchError):
            wb.apply_answer(self.work, qid, 2, None, PERSON)

    def test_import_rejects_changed_criteria_even_after_new_review(self):
        work = self.work
        qid = self.gate()
        wb.mark_asked(work, qid)
        wb.apply_answer(work, qid, 2, None, PERSON)
        wb.select_option(work, self.dp, "OPT-001", PERSON)
        work.item(self.dp)["criteria"] = ["a different constraint"]
        work.save_register(wb.PREFIX_REGISTER["DP"])
        review(work)
        draft = self.tmp / "draft"
        shutil.copytree(work.root, draft)
        wb.discard_cycle(self.project, work, PERSON)
        with self.assertRaisesRegex(wb.WorkbenchError, "CP3 content changed"):
            wb.import_draft(self.project, draft, work, PERSON)
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_partial_chains_are_visible_until_follow_up_is_answered(self):
        work = self.work
        qid = question(work, blocks=[self.dp])
        wb.mark_asked(work, qid)
        wb.apply_answer(work, qid, 6, "Region only", PERSON, "partial")
        self.assertIn(qid, wb.render_backlog(work))
        self.assertIn(qid, wb.next_batch(work)["blockers"])
        child = question(work)
        wb.link_follow_up(work, qid, child)
        self.assertEqual(wb.next_batch(work)["blockers"], [child])
        wb.mark_asked(work, child)
        self.assertEqual(wb.apply_answer(work, child, 2, None, PERSON)["unblocked"], [self.dp])
        self.assertTrue(wb.answered(work, qid))
        self.assertEqual(wb.next_batch(work)["blockers"], [])
        self.assertNotIn(qid, wb.render_backlog(work))

    def test_answer_provenance_survives_correction(self):
        work = self.work
        qid = question(work, blocks=[self.dp])
        wb.mark_asked(work, qid)
        eid = wb.apply_answer(work, qid, 6, "Unrelated fact", PERSON, "new-information")["created"][0]
        wb.apply_answer(work, qid, 3, None, PERSON)
        evidence = work.item(eid)
        source = work.item(evidence["sourceId"])
        wb._source_permission(self.project, work, source, work.current_cycle())
        evidence["statement"] = "different"
        with self.assertRaises(wb.WorkbenchError):
            wb._source_permission(self.project, work, source, work.current_cycle())

    def test_queue_separates_pending_card_and_gate_without_linting_null_as_an_answer(self):
        work = self.work
        for _ in range(13):
            question(work, title="First | second\nline")
        blocker = question(work, blocks=[self.dp])
        gate = self.gate()
        wb.mark_asked(work, blocker)
        q = work.item(blocker)
        self.assertIsNone(q["answer"]["pos"])
        q["answer"] = None
        work.save_register(wb.PREFIX_REGISTER["Q"])
        self.assertTrue(wb.validate_tree(work)["ok"])
        self.assertFalse([p for p in wb.lint_tree(work)["problems"] if blocker in p])
        budget = wb.question_budget(work)
        self.assertEqual((budget["openInformation"], budget["meetingItems"], budget["liveBlockers"],
                          budget["pendingGates"]), (14, 13, [blocker], [gate]))
        self.assertIn(r"First \| second line", wb.render_backlog(work))
        self.assertIn("13 for the meeting, 1 live blocker. 1 pending gate.", budget["statement"])

    def test_replaces_skipped_gate_without_erasing_it(self):
        first = self.gate()
        wb.mark_asked(self.work, first)
        wb.apply_answer(self.work, first, None, None, PERSON)
        new = wb.reopen_gate(self.work, first)["id"]
        self.assertEqual(self.work.item(first)["answer"]["pos"], 1)
        self.assertEqual(wb.question_budget(self.work)["pendingGates"], [new])

    def test_authoritative_routes_must_cover_all_choices_and_match_narrative(self):
        dp = self.work.item(self.dp)
        dp["recommendation"] = {"option": "OPT-001", "conditional": True, "conditions": ["Q-001"],
                                "routes": [{"when": "Primary available", "option": "OPT-001"},
                                           {"when": "Secondary only", "option": "OPT-003"}]}
        with self.assertRaises(wb.WorkbenchError):
            wb.recommendation_text(self.work, dp)
        dp["recommendation"]["routes"].append({"when": "Neither available", "option": "OPT-002"})
        text = wb.recommendation_text(self.work, dp)
        self.assertIn("Neither available", text)
        self.assertIn("OPT-002", text)
        dp["file"] = "03-Options/DP-001-hosting.md"
        wb.write_text(self.work.path(dp["file"]), "## Conditional recommendation\nInconsistent\n")
        self.assertTrue(any("recommendation" in s for s in wb.lint_tree(self.work)["problems"]))

    def test_resume_preserves_handoff_and_pending_gate(self):
        qid = self.gate()
        wb.mark_asked(self.work, qid)
        resumed = wb.start_cycle(self.project, self.work, PERSON, None, False, True, False)
        self.assertEqual(resumed["mode"], "candidate-design")
        self.assertEqual(resumed["pendingCard"], qid)
        self.assertEqual(resumed["phase"], "awaiting-answer")


class Continuity(ProjectCase):
    def test_missing_manifest_in_existing_record_is_recovery_not_creation(self):
        self.project.path(wb.MANIFEST).unlink()
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        args = golden._init_args(golden.read(self.golden_name, "seed.json")["init"])
        with self.assertRaisesRegex(wb.WorkbenchError, "recover"):
            wb.init_project(self.root, args)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_observer_and_draft_only_never_mutate_the_record(self):
        before = {p: p.stat().st_mtime_ns for p in self.root.rglob("*") if p.is_file()}
        code, info = self.cli("cycle", "start", "--record", str(self.root), "--draft-only")
        self.assertEqual(code, 0)
        self.assertEqual(info["mode"], "draft-only")
        self.assertEqual(self.cli("render", "current-status", "--root", str(self.root))[0], 0)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.root.rglob("*") if p.is_file()})
        self.assertIn("unverified", wb.render_start_here(self.project))
        self.assertIn("R5", wb.render_current_status(self.project))

    def test_prepublication_failure_preserves_work_and_can_retry(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        with patch.object(wb, "render_all", side_effect=OSError("simulated interruption")), self.assertRaises(OSError):
            wb.commit_cycle(self.project, work, PERSON)
        self.assertEqual(work.require_manifest()["state"]["currentCycle"], "C000")
        self.assertEqual(work.cycle_record("C001")["approvals"], [])
        self.assertIsNone(wb.lock_status(self.project)["flag"])
        wb.start_cycle(self.project, work, PERSON, None, False, True, False)
        wb.summarize_cycle(self.project, work)
        self.assertEqual(wb.commit_cycle(self.project, work, PERSON)["status"], "committed")

    def test_second_cycle_preserves_ids_notes_and_requires_own_pack(self):
        work = self.start_cycle(PERSON)
        risk = wb._add_item(work, "RSK", {"description": "Test", "likelihood": "low", "impact": "medium",
                                         "mitigation": "Review", "owner": PERSON, "status": "open"})
        review_and_pack(work)
        wb.commit_cycle(self.project, work, PERSON)
        record = self.reload()
        old = wb.latest_meeting_pack(record)
        wb.write_text(old / "meeting-outcome.md", "Important unregistered notes")
        second = self.start_cycle(PERSON)
        self.assertIsNone(wb.latest_meeting_pack(second))
        second.register(wb.PREFIX_REGISTER["RSK"])["items"].clear()
        second.save_register(wb.PREFIX_REGISTER["RSK"])
        self.assertNotEqual(wb.next_id(second, "RSK"), risk)
        with self.assertRaisesRegex(wb.WorkbenchError, "RSK-001"):
            wb.summarize_cycle(record, second)
        second.register(wb.PREFIX_REGISTER["RSK"])["items"].append(record.item(risk))
        second.save_register(wb.PREFIX_REGISTER["RSK"])
        manifest = second.require_manifest()
        manifest["state"]["nextMeeting"]["date"] = "2026-11-20"
        second.save_manifest(manifest)
        review_and_pack(second)
        pack = wb.latest_meeting_pack(second)
        self.assertIn("C002", pack.name)
        self.assertNotEqual(pack.name, old.name)
        notes = second.path(old.relative_to(record.root)) / "meeting-outcome.md"
        wb.write_text(notes, "# Empty")
        with self.assertRaisesRegex(wb.WorkbenchError, "preserve"):
            wb.summarize_cycle(record, second)
        wb.write_text(notes, "Important unregistered notes")
        wb.summarize_cycle(record, second)
        wb.commit_cycle(record, second, PERSON)
        self.assertEqual(wb.latest_meeting_pack(record).name, pack.name)
        self.assertEqual((old / "meeting-outcome.md").read_text("utf-8"), "Important unregistered notes")

    def test_retention_includes_trace_links_and_all_prefixes(self):
        record = wb.Project(golden.build("rich-context", self.tmp / "rich"))
        work = wb.Project(self.tmp / "working")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        for rel in (wb.TRACEABILITY, wb.PREFIX_REGISTER["DRV"], wb.PREFIX_REGISTER["QAS"], wb.PREFIX_REGISTER["TOP"]):
            items = work.register(rel)["items"]
            removed = items.pop()
            work.save_register(rel)
            with self.assertRaisesRegex(wb.WorkbenchError, "preserve"):
                wb.summarize_cycle(record, work)
            items.append(removed)
            work.save_register(rel)


class ReviewDelivery(ProjectCase):
    def test_post_review_design_change_requires_affected_review_not_pack_changes(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        wb.write_text(wb.latest_meeting_pack(work) / "slide-outline.md", "Updated meeting order")
        wb.summarize_cycle(self.project, work)
        wb.write_text(work.path(wb.BRIEF), "New material design claim")
        with self.assertRaisesRegex(wb.WorkbenchError, "affected"):
            wb.summarize_cycle(self.project, work)
        self.assertEqual(wb.review_changes(work), [wb.BRIEF])
        review(work, "affected")
        summary = wb.summarize_cycle(self.project, work)
        self.assertEqual(summary["reviewIterations"], 2)
        self.assertEqual(summary["reviewIndependence"], "unverified")

    def test_missing_report_and_mismatched_handoff_are_not_a_review(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        report = work.path("08-Reviews/C001/review-report.md")
        original = report.read_bytes()
        report.unlink()
        with self.assertRaisesRegex(wb.WorkbenchError, "report"):
            wb.summarize_cycle(self.project, work)
        report.write_bytes(original)
        path = next(work.path("11-Cycle-History/C001/envelopes").glob("*-arch-review.json"))
        envelope = wb.read_json(path)
        envelope["version"] = "0.0.1"
        wb.write_json(path, envelope)
        with self.assertRaisesRegex(wb.WorkbenchError, "handoff"):
            wb.summarize_cycle(self.project, work)

    def test_current_cycle_render_does_not_survive_a_source_edit(self):
        record = wb.Project(golden.build("review-regression", self.tmp / "views"))
        diagram = record.item("DIA-002")
        image = record.path("04-Diagrams/rendered/C001/DIA-002-c4-container.svg")
        wb.write_text(image, "<svg/>")
        wb.sync_rendered(record, "C001")
        self.assertEqual(diagram["renderStatus"], "source-only")
        wb.record_render(record, "C001", diagram["id"], [image.name], wb._digest(record.path(diagram["source"])))
        wb.sync_rendered(record, "C001")
        self.assertEqual(diagram["renderStatus"], "rendered")
        source = record.path(diagram["source"])
        wb.write_text(source, source.read_text(encoding="utf-8") + "\n%% Updated design\n")
        self.assertFalse(wb.lint_tree(record)["ok"])
        wb.sync_rendered(record, "C001")
        self.assertEqual(diagram["renderStatus"], "source-only")
        self.assertTrue(image.exists())
