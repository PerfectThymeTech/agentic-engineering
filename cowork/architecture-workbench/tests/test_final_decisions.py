"""Decisions that become final when their own facts are there (#450)."""

from __future__ import annotations

import json
import unittest

import golden
from support import ProjectCase, review_and_pack, supply_views, wb
from test_technology_decisions import DecisionCase, PERSON, REASON

AUTHOR = "Kim Berg (coordinator)"


class FactCase(DecisionCase):
    """A project with one technology decision and facts from different places."""

    def statement(self, text="They configure tools. They don't write software.", **extra):
        source = next(s for s in self.work.items("SRC") if s["status"] == "included" and s["type"] != "web-public")
        return wb.add_item_with_rules(self.work, "EVD", {
            "sourceId": source["id"], "sourceType": source["type"], "sourceTitle": source["title"],
            "sourceDate": "2026-01-15", "speakerOrAuthor": AUTHOR, "statement": text, "statementType": "fact",
            "topics": ["TOP-business"], "confidence": "medium", "freshness": "current", "supersededBy": None,
            "conflictsWith": [], **extra})["id"]

    def change(self, ref, **fields):
        self.work.item(ref).update(fields)
        self.work.save_register(wb.PREFIX_REGISTER[wb.prefix_of(ref)])

    def from_file(self, question, evidence, choice=2, *flags):
        result = self.cli("question", "answer", "--root", str(self.work.root), "--id", question, "--choice",
                          str(choice), "--evidence", evidence, *flags)
        self.fresh()
        return result

    def conflict(self, first, second):
        return wb.add_item_with_rules(self.work, "CFL", {
            "topics": ["TOP-business"], "evidence": [first, second], "description": "They disagree.",
            "status": "open", "question": None, "resolution": None})["id"]

    def pages(self):
        wb.render_handoff(self.work)
        wb.render_all(self.work)
        return "\n".join(self.work.path(p).read_text("utf-8") for p in (wb.BRIEF, wb.CURRENT_STATUS, wb.BACKLOG))


class Facts(FactCase):
    def test_a_fact_counts_wherever_a_person_gave_it(self):
        dp = self.point()
        said, card, file = (self.fact(dp, f"Who maintains part {n}?") for n in "123")
        wb.apply_answer(self.work, said, 2, None, PERSON, from_request=True, response_source="human")
        wb.mark_asked(self.work, card)
        wb.apply_answer(self.work, card, 2, None, PERSON, response_source="human")
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [file])
        code, result = self.from_file(file, self.statement())
        self.assertEqual((code, result["status"], result["unblocked"]), (0, "answered", [dp]), result)
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [])

    def test_the_answer_names_its_source_and_was_not_said_in_the_conversation(self):
        dp = self.point()
        question, evidence = self.fact(dp), self.statement()
        self.assertEqual(self.from_file(question, evidence, 6)[0], 0)
        answer = self.work.item(question)["answer"]
        self.assertEqual((answer["evidence"], answer["by"], answer["text"], answer["classification"]),
                         (evidence, AUTHOR, self.work.item(evidence)["statement"], "direct"))
        event = self.work.item(question)["answerEvents"][-1]
        self.assertEqual((event["responseSource"], event["evidence"]), ("file", evidence))
        entry = next(e for e in wb.current_answers(self.work) if e["id"] == question)
        self.assertEqual((entry["source"], entry["evidence"]), ("file", evidence))
        line = next(l for l in "\n".join(wb._answer_lines(self.work)).splitlines() if evidence in l)
        for part in ("from a file", "Kim Berg", "2026-01-15"):
            self.assertIn(part, line)
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if question in p], [])
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_a_file_without_an_author_stands_for_itself(self):
        question, evidence = self.fact(self.point()), self.statement(speakerOrAuthor=None)
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        self.assertEqual(self.work.item(question)["answer"]["by"], self.work.item(evidence)["sourceTitle"])

    def test_what_does_not_count(self):
        dp = self.point()
        question = self.fact(dp)
        wb.apply_answer(self.work, question, 2, None, PERSON, from_request=True, response_source="delegated")
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [question])
        other = self.statement("Developers maintain it.")
        cases = {"inferred": self.statement(inferred=True), "outdated": self.statement(freshness="possibly-stale"),
                 "replaced": self.statement(freshness="superseded", supersededBy=other),
                 "opinion": self.statement(statementType="opinion"), "question": self.statement(statementType="question"),
                 "unknown": "EVD-999", "not evidence": question}
        disputed = self.statement("Office staff maintain it.")
        self.conflict(disputed, other)
        cases["disputed"] = disputed
        before = self.work.path(wb.PREFIX_REGISTER["Q"]).read_bytes()
        for name, evidence in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.from_file(question, evidence)[0], 0)
                self.assertEqual(self.work.path(wb.PREFIX_REGISTER["Q"]).read_bytes(), before)
        for flags in (("--by", PERSON), ("--text", "x"), ("--response-source", "human"), ("--classification", "direct")):
            with self.subTest(flags):
                self.assertNotEqual(self.from_file(question, other, 2, *flags)[0], 0)
        self.assertNotEqual(self.from_file(question, other, 5)[0], 0)
        self.assertEqual(self.work.path(wb.PREFIX_REGISTER["Q"]).read_bytes(), before)

    def test_public_documentation_never_answers_a_question(self):
        question, evidence = self.fact(self.point()), self.statement()
        source = self.work.item(evidence)["sourceId"]
        self.change(source, type="web-public")
        self.change(evidence, sourceType="web-public")
        self.assertNotEqual(self.from_file(question, evidence)[0], 0)

    def test_a_later_contradiction_makes_the_fact_missing_everywhere(self):
        dp = self.point()
        question, evidence = self.fact(dp), self.statement()
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        opened = wb.question_budget(self.work)["openInformation"]
        conflict = self.conflict(evidence, self.statement("Developers maintain it."))
        self.assertFalse(wb.answered(self.work, question))
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [question])
        self.assertNotIn(question, [e["id"] for e in wb.current_answers(self.work)])
        self.assertEqual(wb.question_budget(self.work)["openInformation"], opened + 1)
        self.assertIn(question, wb.question_budget(self.work)["liveBlockers"], "a person may be asked again")
        row = next(l for l in wb.render_backlog(self.work).splitlines() if question in l)
        self.assertIn("to verify", row)
        self.assertNotIn(f"{question} (Operations lead; answered)", self.pages())
        self.change(conflict, status="resolved", resolution={"by": PERSON, "at": wb.iso(wb.now_utc()),
                                                            "outcome": "source-a"})
        self.assertTrue(wb.answered(self.work, question))
        self.change(conflict, resolution={"by": PERSON, "at": wb.iso(wb.now_utc()), "outcome": "source-b"})
        self.assertFalse(wb.answered(self.work, question), "the other statement was right")
        self.change(conflict, status="obsolete")
        self.change(evidence, freshness="superseded")
        self.assertFalse(wb.answered(self.work, question))
        newer = self.statement("Two people maintain it.")
        self.assertEqual(self.from_file(question, newer)[0], 0)
        self.assertEqual([e["evidence"] for e in self.work.item(question)["answerEvents"]], [evidence, newer])
        self.assertTrue(wb.answered(self.work, question))

    def test_a_person_can_be_asked_again_when_the_file_is_outdated(self):
        dp = self.point()
        question, evidence = self.fact(dp), self.statement()
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        with self.assertRaises(wb.WorkbenchError):
            wb.mark_asked(self.work, question)
        self.change(evidence, freshness="possibly-stale")
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, 3, None, PERSON, response_source="human")
        self.assertEqual((wb.answered(self.work, question), wb.unresolved(self.work, self.work.item(dp))), (True, []))
        self.assertNotIn("evidence", self.work.item(question)["answer"])

    def test_an_answer_with_other_evidence_than_its_event_does_not_count(self):
        dp = self.point()
        question = self.fact(dp)
        self.assertEqual(self.from_file(question, self.statement())[0], 0)
        self.work.item(question)["answer"]["evidence"] = self.statement("Something else.")
        self.assertFalse(wb.answered(self.work, question))

    def test_a_file_uses_no_slot_and_never_answers_a_pending_card(self):
        dp = self.point()
        pending, other = self.fact(dp, "Who maintains it?"), self.fact(dp, "Who pays for it?")
        wb.mark_asked(self.work, pending)
        asked = wb.question_budget(self.work)["asked"]
        self.assertNotEqual(self.from_file(pending, self.statement())[0], 0)
        self.assertEqual(self.work.item(pending)["status"], "asked")
        wb.apply_answer(self.work, pending, 2, None, PERSON, response_source="human")
        self.assertEqual(self.from_file(other, self.statement("The office pays."))[0], 0)
        self.assertEqual(wb.question_budget(self.work)["asked"], asked)

    def test_a_file_answers_a_lead_question_in_a_technical_round(self):
        question = self.fact(self.point())
        lead = wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Who runs it?", "whyItMatters": "Test.",
            "audience": "technical-lead", "forward": [{"label": x} for x in "ABC"]})["id"]
        wb.technical_round(self.work, "start", PERSON, None)
        for item in (lead, question):
            code, result = self.from_file(item, self.statement(f"Fact for {item}."))
            self.assertEqual(code, 0, result)
        self.assertEqual(wb.question_budget(self.work)["asked"], 0)
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p or lead in p], [])

    def test_a_checkpoint_is_never_answered_from_a_file(self):
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include it?",
                                                      "whyItMatters": "Test.", "ref": self.work.items("SRC")[0]["id"]})["id"]
        self.assertNotEqual(self.from_file(gate, self.statement())[0], 0)

    def test_an_old_file_is_saved_and_an_accepted_record_survives_a_contradiction(self):
        dp = self.point()
        question, evidence = self.fact(dp), self.statement()
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        wb.accept_adr(self.work, adr, PERSON)
        supply_views(self.work)
        for view in self.work.items("DIA"):
            if view["type"] == "c4-container":
                view["adrs"] = [adr]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.assertTrue(wb.answered(self.work, question))
        conflict = self.conflict(evidence, self.statement("Developers maintain it."))
        self.change(conflict, question=wb.add_item_with_rules(self.work, "Q", {
            "variant": "conflict", "ref": conflict, "topic": "TOP-business", "depthLevel": "L0",
            "title": "Which statement is right?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"}})["id"])
        self.assertFalse(wb.answered(self.work, question))
        self.assertEqual(wb.unresolved(self.work, self.work.item(adr)), [])
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [question])
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if adr in p or dp in p], [])
        for view in self.work.items("DIA"):
            source = self.work.path(view["source"])
            wb.write_text(source, source.read_text("utf-8").replace("C001", "C002"))
            view["cycle"] = "C002"
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        self.assertEqual(self.project.item(adr)["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
