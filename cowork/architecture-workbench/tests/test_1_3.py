"""Synthetic regression cases for Workbench 1.3."""

import json
import multiprocessing
import os
import shutil
import subprocess
import sys
from unittest.mock import patch

import golden
import test_review_fixes
from support import ProjectCase, TOOLS, disposition_card, review_and_pack, seal, wb
from test_review_fixes import PERSON, decision, question, review


def _pause_first_writer(root, work, pipe):
    record = wb.Project(root)
    save = record.save_manifest

    def paused_save(manifest):
        pipe.send("before publication")
        if not pipe.poll(30):
            raise TimeoutError("no release from test")
        if pipe.recv() == "crash":
            os._exit(23)
        save(manifest)

    with patch.object(record, "save_manifest", paused_save):
        wb.start_cycle(record, wb.Project(work), "First Tester", None, False, False, False)


class LocalWriters(ProjectCase):
    def contend(self, action):
        ctx = multiprocessing.get_context("spawn")
        parent, child = ctx.Pipe()
        work = wb.Project(self.tmp / "first")
        other = self.tmp / "second"
        first = ctx.Process(target=_pause_first_writer, args=(self.root, work.root, child))
        with parent, child:
            first.start()
            child.close()
            try:
                self.assertTrue(parent.poll(30))
                self.assertEqual(parent.recv(), "before publication")
                second = subprocess.run([sys.executable, str(TOOLS / "workbench.py"), "cycle", "start",
                                         "--record", str(self.root), "--work", str(other), "--user", "Second Tester"],
                                        capture_output=True, timeout=20)
                parent.send(action)
            finally:
                first.join(30)
                if first.is_alive():
                    first.terminate()
                    first.join()
        self.assertEqual(first.exitcode, 23 if action == "crash" else 0)
        self.assertEqual(second.returncode, wb.EXIT_LOCKED, second.stderr)
        self.assertFalse(other.exists())
        return work

    def test_only_one_start_wins_during_manifest_replacement(self):
        for _ in range(3):
            work = self.contend("publish")
            self.assertEqual(wb.lock_status(self.project)["heldBy"], "First Tester")
            self.assertTrue(wb.discard_cycle(self.project, work, "First Tester")["lockReleased"])

    def test_process_exit_before_save_releases_local_guard(self):
        before = self.project.path(wb.MANIFEST).read_bytes()
        self.contend("crash")
        self.assertEqual(self.project.path(wb.MANIFEST).read_bytes(), before)
        self.assertEqual(self.start_cycle("Recovery Tester").open_cycle(), "C001")


class Decisions(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.dp = decision(self.work)

    def gate(self):
        return question(self.work, purpose="CP3", ref=self.dp, blocks=[self.dp])

    def proposal(self):
        gate = self.gate()
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, self.dp, "OPT-001", PERSON)
        fid = "05-Decisions/ADR-001-host.md"
        adr = wb.add_item_with_rules(self.work, "ADR", {"title": "Host", "file": fid,
                                     "decisionPoint": self.dp, "chosenOption": "OPT-001"})["id"]
        wb.write_text(self.work.path(fid), "# Host\n**Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        return self.work.item(adr)

    def test_acceptance_conditions_follow_the_current_leaf_not_the_selection(self):
        work = self.work
        adr = self.proposal()
        qid = question(work, title="Relay compliance?")
        adr["conditions"] = [qid]
        work.save_register(wb.PREFIX_REGISTER["ADR"])
        self.assertEqual(wb.unresolved(work, adr), [qid])
        self.assertEqual(wb.unresolved(work, work.item(self.dp)), [])
        self.assertFalse(wb._decision_matches(work, work.item(self.dp), adr))
        self.assertEqual(wb.next_batch(work)["blockers"], [qid])
        wb.mark_asked(work, qid)
        wb.apply_answer(work, qid, 6, "Only storage confirmed", PERSON, "partial")
        child = question(work, title="Relay processing permitted?")
        wb.link_follow_up(work, qid, child)
        self.accepts_too_early(work, adr["id"], PERSON, child)
        self.assertEqual(adr["status"], "proposed")
        self.assertEqual(wb.approvals_for(work, "CP5", adr["id"]), [])
        wb.mark_asked(work, child)
        self.assertEqual(wb.apply_answer(work, child, 2, None, PERSON)["unblocked"], [adr["id"]])
        wb.accept_adr(work, adr["id"], PERSON)
        self.assertTrue(wb.lint_tree(work)["ok"], wb.lint_tree(work)["problems"])

    def test_reverse_adr_link_blocks_acceptance_even_after_skip(self):
        adr = self.proposal()
        qid = question(self.work, blocks=[adr["id"]])
        wb.mark_asked(self.work, qid)
        wb.apply_answer(self.work, qid, None, None, PERSON)
        self.accepts_too_early(self.work, adr["id"], PERSON, qid)
        self.assertTrue(wb._bound_selection(self.work, self.work.item(self.dp)))
        self.assertNotEqual(wb.select_mode(self.work)["mode"], "decision-review")

    def test_bound_choice_requires_its_actual_answer_event(self):
        gate = self.gate()
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        self.work.item(gate)["answerEvents"][-1]["by"] = "Another Person"
        with self.assertRaisesRegex(wb.WorkbenchError, "CP3"):
            wb.select_option(self.work, self.dp, "OPT-001", PERSON)

    def test_advice_can_change_after_choice_but_not_while_card_is_pending(self):
        dp = self.work.item(self.dp)
        gate = self.gate()
        wb.mark_asked(self.work, gate)
        advice = {"conditional": False, "option": "OPT-002", "conditions": []}
        dp["recommendation"] = advice
        with self.assertRaisesRegex(wb.WorkbenchError, "CP3"):
            wb.apply_answer(self.work, gate, 2, None, PERSON)
        dp.pop("recommendation")
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, self.dp, "OPT-001", PERSON)
        dp["recommendation"] = advice
        self.assertTrue(wb._bound_selection(self.work, dp))
        self.assertEqual(dp["selection"]["option"], "OPT-001")
        dp["criteria"] = ["changed"]
        self.assertFalse(wb._bound_selection(self.work, dp))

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
        path = work.path(work.item(adr)["file"])
        wb.write_text(path, "# Hosting\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        for uid, field, changed in (("OPT-003", "name", "Replacement"), (self.dp, "criteria", ["new criteria"])):
            item = work.item(uid)
            original, item[field] = item[field], changed
            with self.assertRaises(wb.WorkbenchError):
                wb.accept_adr(work, adr, PERSON)
                self.assertIn("**Status:** accepted", path.read_text(encoding="utf-8"))
                wb.write_text(path, path.read_text(encoding="utf-8") + "\nNew decision after CP5")
                self.assertTrue(any("CP5" in msg for msg in wb.lint_tree(work)["problems"]))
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
        seal(shutil.copytree(work.root, draft))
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
        wb.add_item_with_rules(work, "COMP", {"name": "Service", "kind": "software-system",
            "status": "proposed", "drivers": [d["id"] for d in work.items("DRV")]})
        review_and_pack(work)
        self.assertEqual(wb.commit_cycle(self.project, work, PERSON)["status"], "committed")
        self.assertTrue(wb.lint_tree(self.reload())["ok"])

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

    def test_unconditional_recommendation_cannot_contradict_the_card(self):
        dp = self.work.item(self.dp)
        dp.update(file="03-Options/DP-001-hosting.md", recommendation={
            "conditional": False, "option": "OPT-002", "conditions": []})
        path = self.work.path(dp["file"])
        wb.write_text(path, "## Criteria\n## Options\n### OPT-001\n### OPT-002\n### OPT-003\n## Comparison\n"
                      "## Conditional recommendation\nRecommended: OPT-001.\n\n## What would change our mind\n")
        gate = self.gate()
        self.assertTrue(any("recommendation" in s for s in wb.lint_tree(self.work)["problems"]))
        with self.assertRaisesRegex(wb.WorkbenchError, "recommendation"):
            wb.mark_asked(self.work, gate)
        wb._recommendation_section(self.work, dp, write=True)
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 3, None, PERSON)
        wb.select_option(self.work, self.dp, "OPT-002", PERSON)
        self.assertIn("Recommended: OPT-002.", path.read_text(encoding="utf-8"))

    def test_decision_text_stays_plain_and_the_page_still_matches(self):
        hostile = f"Text {wb.HANDOFF_END} <b>x</b> [link](https://example.com/x) **bold**"
        work, dp = self.work, self.work.item(self.dp)
        dp.update(title=hostile, file="03-Options/DP-001-hosting.md", recommendation={
            "option": "OPT-001", "conditional": True, "conditions": ["Q-001"],
            "routes": [{"when": f"{hostile} {ref}", "option": ref} for ref in ("OPT-001", "OPT-003", "OPT-002")]})
        for ref in dp["options"]:
            work.item(ref).update(name=hostile, summary=hostile)
        for prefix in ("DP", "OPT"):
            work.save_register(wb.PREFIX_REGISTER[prefix])
        path = work.path(dp["file"])
        for _ in range(2):
            wb.render_handoff(work)
            text = path.read_text("utf-8")
            self.assertEqual((text.count(wb.HANDOFF_START), text.count(wb.HANDOFF_END)), (1, 1))
            for markup in ("<b>", "[link]", "**bold**", "https://example.com"):
                self.assertNotIn(markup, text)
            wb._recommendation_section(work, dp)
        wb._recommendation_section(work, dp, write=True)
        self.assertEqual(path.read_text("utf-8").count(wb.HANDOFF_END), 1)
        wb.write_text(path, "## Conditional recommendation\n" + wb.recommendation_text(work, dp) + "\n")
        wb._recommendation_section(work, dp)

    def test_resume_preserves_handoff_and_pending_gate(self):
        qid = self.gate()
        wb.mark_asked(self.work, qid)
        resumed = wb.start_cycle(self.project, self.work, PERSON, None, False, True, False)
        self.assertEqual(resumed["mode"], "candidate-design")
        self.assertEqual(resumed["pendingCard"], qid)
        self.assertEqual(resumed["phase"], "awaiting-answer")


class Continuity(ProjectCase):
    def test_resume_legacy_work_refuses_before_reacquiring_lock(self):
        work = self.start_cycle(PERSON)
        entry = work.cycle_record("C001")
        del entry["buildId"]
        entry["skillVersions"] = {name: "1.2.0" for name in wb.SKILLS}
        work.save_cycle_record(entry)
        wb.release_lock(self.project, PERSON)
        before = self.project.path(wb.MANIFEST).read_bytes()
        with self.assertRaisesRegex(wb.WorkbenchError, "original build"):
            wb.start_cycle(self.project, work, PERSON, None, False, True, False)
        self.assertEqual(before, self.project.path(wb.MANIFEST).read_bytes())

    def test_legacy_recommendation_and_proposed_choice_are_history_not_new_approval(self):
        record = wb.Project(golden.build("rich-context", self.tmp / "history"))
        dp = record.item(decision(record))
        dp.update(status="proposed", recommendation={"conditional": True, "option": "OPT-001",
                  "conditions": ["prior constraint"], "otherwise": "OPT-003"},
                  selection={"option": "OPT-001", "by": PERSON, "cycle": "C000", "at": wb.iso(wb.now_utc())})
        record.item("OPT-001")["status"] = "selected"
        record.save_register(wb.PREFIX_REGISTER["DP"])
        entry = record.cycle_record("C000")
        entry["approvals"].append({"checkpoint": "CP3", "refs": [dp["id"], "OPT-001"], "by": PERSON,
                                   "decision": "selected OPT-001", "at": wb.iso(wb.now_utc())})
        record.save_cycle_record(entry)
        manifest = record.require_manifest()
        manifest.pop("buildId")
        manifest["skillVersions"] = {name: "1.2.0" for name in wb.SKILLS}
        record.save_manifest(manifest)
        for name in ("first", "later"):
            work = wb.Project(self.tmp / name)
            wb.start_cycle(record, work, PERSON, None, False, False, False)
            if name == "first":
                wb.add_item_with_rules(work, "COMP", {"name": "Service", "kind": "software-system",
                    "status": "proposed", "drivers": [d["id"] for d in work.items("DRV")]})
            review_and_pack(work)
            self.assertTrue(any("legacy" in w for w in wb.lint_tree(work)["warnings"]))
            wb.commit_cycle(record, work, PERSON)
            record = wb.Project(record.root)
            self.assertEqual(record.item(dp["id"])["recommendation"], dp["recommendation"])

    def test_postpublication_local_failure_never_republishes_or_reports_pending(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        write = wb._write_bytes

        def fail_local(path, data):
            if path == work.path(wb.MANIFEST):
                raise OSError("local disk unavailable")
            write(path, data)

        with patch.object(wb, "_write_bytes", fail_local):
            result = wb.commit_cycle(self.project, work, PERSON)
        self.assertEqual(result["status"], "committed")
        self.assertIn("local disk unavailable", str(result["warnings"]))
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        code, status = self.cli("cycle", "status", "--record", str(self.root), "--work", str(work.root))
        self.assertEqual((code, status["openCycle"], status["recordCycle"]), (0, None, "C001"))
        self.assertNotIn("pending", status["state"])
        self.assertTrue(wb.start_cycle(self.project, work, PERSON, None, False, True, False)["alreadyCommitted"])
        retry = wb.commit_cycle(self.project, work, PERSON, lambda *_: self.fail("unexpected record write"))
        self.assertTrue(retry["alreadyCommitted"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)

    def test_manifest_writer_raising_after_replace_is_still_committed(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        published = []

        replace = wb._durable_replace

        def writer(path, data):
            replace(path, data)
            if path == self.project.path(wb.MANIFEST) and json.loads(data)["state"]["currentCycle"] == "C001":
                published.append(path)
                raise OSError("lost completion signal")

        with patch.object(wb, "_durable_replace", writer):
            result = wb.commit_cycle(self.project, work, PERSON)
        self.assertEqual((result["status"], len(published)), ("committed", 1))
        self.assertEqual(self.project.cycle_record("C001")["commit"]["status"], "committed")
        self.assertIn("lost completion signal", str(result["warnings"]))

    def test_accepted_adr_text_cannot_be_replaced_by_later_review(self):
        record = wb.Project(golden.build("review-regression", self.tmp / "decided"))
        work = wb.Project(self.tmp / "new-work")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        adr = work.item("ADR-001")
        path = work.path(adr["file"])
        original = path.read_bytes()
        path.write_bytes(original.replace(b"Azure Container Apps", b"A different platform"))
        test_review_fixes.GoldenCycles().regression(work)
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "Follow-up")
        wb.write_text(pack / "question-sheet.md", "Q-002")
        wb.write_text(pack / "slide-outline.md", "Scope")
        with self.assertRaisesRegex(wb.WorkbenchError, "ADR-001"):
            wb.summarize_cycle(record, work)
        self.assertEqual(record.path(adr["file"]).read_bytes(), original)
    def test_missing_manifest_in_existing_record_is_recovery_not_creation(self):
        self.project.path(wb.MANIFEST).unlink()
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        args = golden._init_args(golden.read(self.golden_name, "seed.json")["init"])
        with self.assertRaisesRegex(wb.WorkbenchError, "recover"):
            wb.init_project(self.root, args)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_an_observer_never_mutates_the_record(self):
        before = {p: p.stat().st_mtime_ns for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(self.cli("render", "current-status", "--root", str(self.root))[0], 0)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.root.rglob("*") if p.is_file()})
        self.assertIn("unverified", wb.render_start_here(self.project))
        self.assertIn("- This is a local test project, not a system of record.\n", wb.render_current_status(self.project))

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
        report = second.path("08-Reviews/C001/review-report.md")
        report_bytes = report.read_bytes()
        wb.write_text(report, "All resolved.")
        with self.assertRaisesRegex(wb.WorkbenchError, "preserve prior review"):
            wb.summarize_cycle(record, second)
        report.write_bytes(report_bytes)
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


class ReviewRevisions(ProjectCase):
    def corrections(self, brief=False):
        work = self.start_cycle(PERSON)
        qid = question(work)
        component = wb.add_item_with_rules(work, "COMP", {
            "name": "Intake", "kind": "software-system", "status": "unresolved"})["id"]
        path = "04-Diagrams/src/DIA-001-context.mmd"
        requester = wb.add_item_with_rules(work, "COMP", {
            "name": "Requester", "kind": "person", "status": "confirmed"})["id"]
        wb.write_text(work.path(path), "%% DIA-001 C001\n%% component map: intake = COMP-001 · who = COMP-002\n"
                                      "flowchart TD\n  intake[Intake]:::unresolved\n"
                                      '  who[Requester]:::confirmed\n  who -- "Requests intake" --> intake\n'
                                      "  key[Legend: unresolved]\n")
        diagram = wb.add_item_with_rules(work, "DIA", {
            "id": "DIA-001", "renderStatus": "source-only",
            "type": "c4-context", "source": path, "title": "Context", "provisional": True, "cycle": "C001",
            "elements": [{"componentId": component, "status": "unresolved"},
                         {"componentId": requester, "status": "confirmed"}]})["id"]
        refs = [qid, diagram] + ([wb.BRIEF] if brief else [])
        fixes = {}
        for ref in refs:
            fid = wb.add_item_with_rules(work, "F", {
                "type": "AMBIGUOUS_REQUIREMENT", "severity": "minor", "dimension": "consistency",
                "description": f"Clarify {ref}", "evidence": [ref], "affectedArtifacts": [ref],
                "consequence": "Terminology may mislead the reader"})["id"]
            fixes[fid] = ref
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "Scope")
        wb.write_text(pack / "question-sheet.md", qid)
        wb.write_text(pack / "slide-outline.md", "Scope")
        review(work)
        work.item(qid)["title"] = "Which requests are in scope?"
        work.save_register(wb.PREFIX_REGISTER["Q"])
        source = work.path(path)
        wb.write_text(source, source.read_text("utf-8").replace("intake[Intake]", "intake[Intake: proposed]"))
        if brief:
            page = work.path(wb.BRIEF)
            wb.write_text(page, page.read_text("utf-8") + "\nIntake: receipt of a request.\n")
        review(work, "affected", [f"{fid}={ref}" for fid, ref in fixes.items()])
        self.assertEqual(wb.settle_findings(work)["autoResolved"], list(fixes))
        return work, fixes, source

    def test_reviewed_date_and_diagram_edits_keep_previous_settlements(self):
        work, fixes, source = self.corrections()
        work.item("Q-001")["verifyWith"]["targetMeeting"] = "TBD"
        work.save_register(wb.PREFIX_REGISTER["Q"])
        wb.write_text(source, source.read_text("utf-8").replace("Intake: proposed", "Intake: proposed scope"))
        with self.assertRaisesRegex(wb.WorkbenchError, "recheck"):
            review(work, "affected")
        self.assertEqual(wb.review_iterations(work), 2)
        self.assertEqual(self.cli("review", "changes", "--root", str(work.root))[1]["recheckRequired"], list(fixes))
        third = review(work, "affected", rechecked=list(fixes))
        self.assertEqual(third["iteration"], 3)
        self.assertEqual(self.cli("review", "changes", "--root", str(work.root))[1]["recheckRequired"], [])
        self.assertEqual(wb.settle_findings(work)["autoResolved"], [])
        self.assertEqual(len(wb.summarize_cycle(self.project, work)["autoResolved"]), 2)
        with self.assertRaisesRegex(wb.WorkbenchError, "already used"):
            review(work)
        draft = self.tmp / "output"
        seal(shutil.copytree(work.root, draft))
        wb.discard_cycle(self.project, work, PERSON)
        args = ("--record", str(self.root), "--draft", str(draft), "--user", PERSON)
        for action in ("preflight", "import"):
            code, result = self.cli("cycle", action, *args, "--work", str(work.root))
            self.assertEqual(code, 0, result)
            self.assertEqual(result["reviewStatus"], "verified")
        wb.write_text(source, source.read_text("utf-8").replace("proposed scope", "unreviewed scope"))
        with self.assertRaisesRegex(wb.WorkbenchError, "review limit"):
            wb.summarize_cycle(self.project, wb.Project(work.root))

    def test_glossary_only_fix_survives_a_later_reviewed_brief_edit(self):
        work, fixes, _ = self.corrections(brief=True)
        fid = next(key for key, ref in fixes.items() if ref == wb.BRIEF)
        self.assertIn(wb.BRIEF, work.item(fid)["dispositionNote"])
        page = work.path(wb.BRIEF)
        wb.write_text(page, page.read_text("utf-8").replace("## 1.", "Updated scope.\n\n## 1.", 1))
        review(work, "affected", rechecked=[fid])
        self.assertEqual(len(wb.summarize_cycle(self.project, work)["autoResolved"]), 3)
        wb.write_text(page, page.read_text("utf-8") + "Unreviewed change.")
        with self.assertRaises(wb.WorkbenchError):
            wb.summarize_cycle(self.project, work)

    def test_a_generated_refresh_after_writing_a_finding_is_no_correction(self):
        work = self.start_cycle(PERSON)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(wb.meeting_pack(work) / name, "Scope")
        wb.render_handoff(work)
        agenda = (wb.meeting_pack(work) / "agenda.md").relative_to(work.root).as_posix()
        wb.write_text(work.path(agenda), "Scope")  # Written again; the next refresh adds the generated part.
        pages = (wb.BRIEF, agenda)
        found = {page: wb.add_item_with_rules(work, "F", {
            "type": "CONFLICT", "severity": "major", "dimension": "consistency", "evidence": [page],
            "description": f"{page} promises too much.", "affectedArtifacts": [page], "consequence": "Delay"})["id"]
            for page in pages}
        before = {page: work.path(page).read_text("utf-8") for page in pages}
        review(work)
        for page, fid in found.items():
            with self.subTest(page=page):
                self.assertNotEqual(work.path(page).read_text("utf-8"), before[page])
                with self.assertRaisesRegex(wb.WorkbenchError, "verified change"):
                    review(work, "affected", [f"{fid}={page}"])

    def test_a_legacy_page_digest_needs_a_new_baseline_before_it_can_prove_a_fix(self):
        work = self.start_cycle(PERSON)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(wb.meeting_pack(work) / name, "Scope")
        wb.render_handoff(work)
        fid = wb.add_item_with_rules(work, "F", {
            "type": "CONFLICT", "severity": "major", "dimension": "consistency", "evidence": [wb.BRIEF],
            "description": "The brief promises too much.", "affectedArtifacts": [wb.BRIEF], "consequence": "Delay"
        })["id"]
        work.item(fid).pop("whenWritten")
        work.save_register(wb.FINDINGS)
        write_json = wb.write_json

        def without_digest_version(path, data):
            if path.name == "review.json":
                data = {key: value for key, value in data.items() if key != "pageDigestVersion"}
            return write_json(path, data)

        # The old brief fingerprint included blank lines and generated content.
        with (patch.object(wb, "_own_lines", lambda path: path.read_text("utf-8").split("\n")),
              patch.object(wb, "write_json", without_digest_version)):
            first = review(work)
        self.assertNotEqual(first["items"][wb.BRIEF], wb._item_digest(work, wb.BRIEF))
        fix = [f"{fid}={wb.BRIEF}"]
        with self.assertRaisesRegex(wb.WorkbenchError, "new baseline review"):
            review(work, "affected", fix)
        self.assertIn(fid, review(work, "affected")["findings"])
        with self.assertRaisesRegex(wb.WorkbenchError, "verified change"):
            review(work, "affected", fix)
        brief = work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8") + "\nRollout depends on customer approval.\n")
        review(work, "affected", fix)
        self.assertEqual(wb.settle_findings(work)["autoResolved"], [fid])

    def test_current_sheet_only_correction_is_revision_bound(self):
        work = self.start_cycle(PERSON)
        qid = question(work)
        pack = wb.meeting_pack(work)
        sheet = pack / "question-sheet.md"
        rel = sheet.relative_to(work.root).as_posix()
        for name in ("agenda.md", "slide-outline.md"):
            wb.write_text(pack / name, "Scope")
        wb.write_text(sheet, f"{qid}: Surely the portal is best?\n")
        fid = wb.add_item_with_rules(work, "F", {
            "type": "QUESTION_QUALITY", "severity": "major", "dimension": "question",
            "description": "Leading wording", "evidence": [qid], "affectedArtifacts": [rel],
            "consequence": "Anchors the response"})["id"]
        review(work)
        original = sheet.read_text("utf-8")
        untouched = work.path(wb.PREFIX_REGISTER["Q"]).read_bytes()
        with self.assertRaisesRegex(wb.WorkbenchError, "verified change"):
            review(work, "affected", [f"{fid}={rel}"])
        corrected = original.replace("Surely the portal is best?", "Which channel?")
        wb.write_text(sheet, corrected)
        with self.assertRaises(wb.WorkbenchError):
            review(work, "affected", [f"{fid}=09-Meeting-Packs/other/question-sheet.md"])
        review(work, "affected", [f"{fid}={rel}"])
        self.assertEqual(wb.settle_findings(work)["autoResolved"], [fid])
        self.assertEqual(work.path(wb.PREFIX_REGISTER["Q"]).read_bytes(), untouched)
        self.assertIn(rel, work.item(fid)["dispositionNote"])
        self.assertIsNone(work.item(fid).get("dispositionRef"))
        wb.render_handoff(work)
        wb.summarize_cycle(self.project, work)
        wb.write_text(sheet, original + "Different date\n")
        with self.assertRaisesRegex(wb.WorkbenchError, "revert"):
            review(work, "affected", rechecked=[fid])
        wb.write_text(sheet, corrected + "Different date\n")
        with self.assertRaisesRegex(wb.WorkbenchError, "recheck"):
            review(work, "affected")
        review(work, "affected", rechecked=[fid])
        self.assertEqual(len(wb.summarize_cycle(self.project, work)["autoResolved"]), 1)
        draft = self.tmp / "draft"
        seal(shutil.copytree(work.root, draft))
        wb.discard_cycle(self.project, work, PERSON)
        imported = wb.import_draft(self.project, draft, work, PERSON)
        self.assertEqual(imported["reviewStatus"], "verified")
        wb.write_text(sheet, corrected + "Unreviewed edit\n")
        with self.assertRaises(wb.WorkbenchError):
            wb.summarize_cycle(self.project, wb.Project(work.root))

    def test_reverting_the_wording_cannot_hide_behind_a_changed_date(self):
        work, fixes, _ = self.corrections()
        work.item("Q-001")["title"] = "Scope?"
        work.item("Q-001")["verifyWith"]["targetMeeting"] = "Later"
        work.save_register(wb.PREFIX_REGISTER["Q"])
        with self.assertRaisesRegex(wb.WorkbenchError, "revert"):
            review(work, "affected", rechecked=[next(iter(fixes))])
        self.assertEqual(wb.review_iterations(work), 2)

    def test_prior_report_and_settlement_cannot_be_substituted(self):
        work, fixes, _ = self.corrections()
        report = work.path("11-Cycle-History/C001/reviews/1/review-report.md")
        original = report.read_bytes()
        report.write_bytes(original + b"\nChanged report")
        with self.assertRaisesRegex(wb.WorkbenchError, "receipt"):
            wb.summarize_cycle(self.project, work)
        report.write_bytes(original)
        finding = work.item(next(iter(fixes)))
        finding["history"][-1]["reviewDigest"] = "0" * 64
        work.save_register(wb.FINDINGS)
        with self.assertRaisesRegex(wb.WorkbenchError, "settlement"):
            review(work, "affected")
        self.assertEqual(wb.review_iterations(work), 2)

    def test_changed_supporting_evidence_requires_explicit_recheck(self):
        work = self.start_cycle(PERSON)
        qid = question(work)
        fid = wb.add_item_with_rules(work, "F", {
            "type": "AMBIGUOUS_REQUIREMENT", "severity": "minor", "dimension": "question",
            "description": "Clarify scope", "evidence": ["EVD-001"], "affectedArtifacts": [qid],
            "consequence": "Scope is unclear"})["id"]
        review(work)
        work.item(qid)["title"] = "Which requests?"
        work.save_register(wb.PREFIX_REGISTER["Q"])
        review(work, "affected", [f"{fid}={qid}"])
        wb.settle_findings(work)
        work.item("EVD-001")["confidence"] = "low"
        work.save_register(wb.PREFIX_REGISTER["EVD"])
        self.assertEqual(self.cli("review", "changes", "--root", str(work.root))[1]["recheckRequired"], [fid])
        with self.assertRaisesRegex(wb.WorkbenchError, "recheck"):
            review(work, "affected")
        self.assertEqual(wb.review_iterations(work), 2)

    def test_failed_base_check_does_not_spend_round_three(self):
        work, _, _ = self.corrections()
        original = self.project.path(wb.MANIFEST).read_bytes()
        data = self.project.require_manifest()
        data["people"]["deciders"] = ["Different Decider"]
        self.project.save_manifest(data)
        with self.assertRaisesRegex(wb.WorkbenchError, "base"):
            review(work, "affected")
        self.assertEqual(wb.review_iterations(work), 2)
        self.project.path(wb.MANIFEST).write_bytes(original)
        self.assertEqual(review(work, "affected")["iteration"], 3)

    def test_broken_first_receipt_prevents_final_review_and_import(self):
        work, _, _ = self.corrections()
        path = next(work.path("11-Cycle-History/C001/envelopes").glob("01-arch-review.json"))
        envelope = wb.read_json(path)
        del envelope["reviewReceipt"]
        wb.write_json(path, envelope)
        with self.assertRaisesRegex(wb.WorkbenchError, "handoff|receipt"):
            review(work, "affected")
        self.assertEqual(wb.review_iterations(work), 2)
        with self.assertRaisesRegex(wb.WorkbenchError, "handoff|receipt"):
            wb.summarize_cycle(self.project, work)
        draft = self.tmp / "draft"
        seal(shutil.copytree(work.root, draft))
        wb.discard_cycle(self.project, work, PERSON)
        code, result = self.cli("cycle", "preflight", "--record", str(self.root), "--draft", str(draft), "--user", PERSON)
        self.assertNotEqual(code, 0)
        self.assertRegex(result["error"], "handoff|receipt")


class ReviewDelivery(ProjectCase):
    def test_legacy_advice_revision_preserves_effective_selection_and_approval(self):
        record = wb.Project(golden.build("review-regression", self.tmp / "advice"))
        work = wb.Project(self.tmp / "work")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        dp = work.item("DP-001")
        dp["recommendation"]["option"] = "OPT-001"
        work.save_register(wb.PREFIX_REGISTER["DP"])
        if dp.get("file"):
            wb._recommendation_section(work, dp, write=True)
        test_review_fixes.GoldenCycles().regression(work)
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "Reconsider recommendation")
        wb.write_text(pack / "question-sheet.md", "Q-002")
        wb.write_text(pack / "slide-outline.md", "Scope")
        wb.render_handoff(work)
        wb.summarize_cycle(record, work)
        self.assertEqual(dp["selection"], record.item("DP-001")["selection"])
        self.assertEqual(work.cycle_record("C002")["approvals"], [])
        self.assertEqual(work.item("ADR-001"), record.item("ADR-001"))
        dp["criteria"][0]["weight"] = 1
        work.save_register(wb.PREFIX_REGISTER["DP"])
        with self.assertRaisesRegex(wb.WorkbenchError, "fresh CP3"):
            wb.summarize_cycle(record, work)

    def test_pending_replacement_can_commit_without_changing_effective_decision(self):
        record = wb.Project(golden.build("review-regression", self.tmp / "accepted"))
        work = wb.Project(self.tmp / "work")
        wb.start_cycle(record, work, PERSON, None, False, False, False)
        point = work.item("DP-001")
        point["recommendation"] = {"option": "OPT-001", "conditional": False, "conditions": []}
        wb._recommendation_section(work, point, True)
        wb.touch(point, work.open_cycle())
        work.save_register(wb.PREFIX_REGISTER["DP"])
        wb.decide_technology(work, "DP-001", "OPT-001", "Azure App Service: the team can run it without containers.",
                             facts=["EVD-001"])
        path = "05-Decisions/ADR-002-replacement.md"
        new = wb.add_item_with_rules(work, "ADR", {"title": "Replacement", "file": path,
            "decisionPoint": "DP-001", "chosenOption": "OPT-001", "supersedes": "ADR-001"})["id"]
        wb.write_text(work.path(path), "# Replacement\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        dp = work.item("DP-001")
        self.assertEqual((dp["status"], dp["selection"]["option"], dp["adr"]), ("decided", "OPT-002", "ADR-001"))
        self.assertEqual(dp["pendingSelection"]["option"], "OPT-001")
        self.assertEqual(work.item("OPT-002")["status"], "selected")
        blocker = question(work, title="Replacement permitted?", blocks=[new])
        wb.mark_asked(work, blocker)
        wb.apply_answer(work, blocker, None, None, PERSON)
        test_review_fixes.GoldenCycles().regression(work)
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "Follow-up")
        wb.write_text(pack / "question-sheet.md", f"Q-002\n{blocker}")
        wb.write_text(pack / "slide-outline.md", "Scope")
        wb.render_handoff(work)
        wb.summarize_cycle(record, work)
        wb.commit_cycle(record, work, PERSON)
        record = wb.Project(record.root)
        self.assertEqual(record.item(new)["status"], "proposed")
        self.assertEqual(record.item("ADR-001")["status"], "accepted")
        later = wb.Project(self.tmp / "later")
        wb.start_cycle(record, later, PERSON, None, False, False, False)
        self.accepts_too_early(later, new, PERSON, blocker)
        later.item(blocker)["blocks"] = []
        with self.assertRaisesRegex(wb.WorkbenchError, "preserve linked prerequisites"):
            wb.accept_adr(later, new, PERSON)
        later.item(blocker)["blocks"] = [new]
        wb.apply_answer(later, blocker, 2, None, PERSON, from_request=True)
        wb.accept_adr(later, new, PERSON)
        self.assertEqual(later.item("DP-001")["selection"]["option"], "OPT-001")
        self.assertEqual(later.item("OPT-001")["status"], "selected")
        self.assertEqual(later.item("ADR-001")["status"], "superseded")
        self.assertNotIn("pendingSelection", later.item("DP-001"))
        diagram = later.item("DIA-002")
        diagram.update(adrs=[new], cycle="C003")
        source = later.path(diagram["source"])
        text = source.read_text("utf-8").replace("C002", "C003").replace("Azure Container Apps", "Azure App Service")
        wb.write_text(source, text)
        later.item("COMP-003").update(technology="Azure App Service", product="Azure App Service")
        later.save_register(wb.PREFIX_REGISTER["COMP"])
        for d in later.items("DIA"):
            if d["type"] in ("ms-solution", "security-dataflow"):
                path = later.path(d["source"])
                d["cycle"] = "C003"
                wb.write_text(path, path.read_text("utf-8").replace("C002", "C003")
                              .replace("Azure Container Apps", "Azure App Service"))
        later.save_register(wb.PREFIX_REGISTER["DIA"])
        review_and_pack(later)
        wb.commit_cycle(record, later, PERSON)

    def test_last_round_cp6_deferral_is_not_another_review(self):
        work = self.start_cycle(PERSON)
        fid = wb.add_item_with_rules(work, "F", {"type": "MISSING_EVIDENCE", "severity": "blocking",
            "dimension": "evidence", "description": "Missing detail", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        for _ in range(3):
            review(work)
        path = work.path("08-Reviews/C001/review.json")
        before = path.read_bytes()
        disposition_card(work, fid, PERSON, 4)
        wb.dispose_finding(work, fid, "deferred", PERSON, "Next session", None, "Service owner", "C002")
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", "The missing detail")
        wb.write_text(pack / "question-sheet.md", "No open questions")
        wb.write_text(pack / "slide-outline.md", "Scope")
        wb.render_handoff(work)
        summary = wb.summarize_cycle(self.project, work)
        self.assertEqual(summary["reviewIterations"], 3)
        self.assertEqual(summary["postReviewDispositions"][0]["id"], fid)
        self.assertEqual(summary["openBlockingFindings"], [])
        self.assertEqual(before, path.read_bytes())
        with self.assertRaises(wb.WorkbenchError):
            review(work)
        original = work.path(wb.BRIEF).read_bytes()
        wb.write_text(work.path(wb.BRIEF), "A material change")
        with self.assertRaisesRegex(wb.WorkbenchError, "restore"):
            wb.summarize_cycle(self.project, work)
        work.path(wb.BRIEF).write_bytes(original)
        wb.summarize_cycle(self.project, work)
        wb.commit_cycle(self.project, work, PERSON)
        self.assertEqual(self.reload().item(fid)["disposition"], "deferred")

    def test_post_review_risk_is_bound_to_named_cp6(self):
        work = self.start_cycle(PERSON)
        fid = wb.add_item_with_rules(work, "F", {"type": "MISSING_EVIDENCE", "severity": "blocking",
            "dimension": "evidence", "description": "Missing detail", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        review(work)
        disposition_card(work, fid, PERSON, 3)
        result = wb.dispose_finding(work, fid, "accepted-risk", PERSON, "Mitigation", None, None, None)
        self.assertEqual(wb.review_changes(work), [])
        work.item(result["risk"])["mitigation"] = "Unapproved change"
        work.save_register(wb.PREFIX_REGISTER["RSK"])
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            wb.review_changes(work)

    def test_post_review_design_change_requires_affected_review_not_pack_changes(self):
        work = self.start_cycle(PERSON)
        review_and_pack(work)
        slides = wb.latest_meeting_pack(work) / "slide-outline.md"
        wb.write_text(slides, slides.read_text("utf-8") + "\nUpdated meeting order")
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
