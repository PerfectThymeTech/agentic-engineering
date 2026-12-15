"""Synthetic regression cases for Workbench 1.3."""

from support import ProjectCase, wb
from test_review_fixes import PERSON, decision, question


class Decisions(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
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
        self.assertEqual(q["answer"]["pos"], None)
        self.assertFalse([p for p in wb.lint_tree(work)["problems"] if blocker in p])
        budget = wb.question_budget(work)
        self.assertEqual((budget["openInformation"], budget["meetingItems"], budget["liveBlockers"],
                          budget["pendingGates"]), (14, 13, [blocker], [gate]))
        self.assertIn(r"First \| second line", wb.render_backlog(work))
        self.assertIn("13", budget["statement"])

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
