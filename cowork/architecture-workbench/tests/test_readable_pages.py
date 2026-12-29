"""A summary before the upload, and pages that never contradict each other (#469)."""

from __future__ import annotations

import unittest
from unittest import mock

from support import deliver_review, wb
from test_direct_upload import UploadCase, upload
from test_technology_decisions import DecisionCase, PERSON

TARGET = "Documents/tool-library/Architecture-drafts/C001"
LABELS = ("Your sources disagree", "Still open", "Decisions", "Required", "Next")


def points(text):
    """The labelled paragraphs of a card or summary, in their order."""
    return [(label, value) for label, colon, value in (part.partition(": ") for part in text.split("\n\n")) if colon]


class PageCase(DecisionCase):
    """An open cycle with a decision, to which each test adds what it needs."""

    def evidence(self, statement, who, date):
        source = next(s for s in self.work.items("SRC") if s["status"] == "included")
        return wb.add_item_with_rules(self.work, "EVD", {
            "sourceId": source["id"], "sourceType": source["type"], "sourceTitle": source["title"], "sourceDate": date,
            "speakerOrAuthor": who, "statement": statement, "statementType": "fact", "topics": ["TOP-business"],
            "confidence": "medium", "freshness": "current", "supersededBy": None, "conflictsWith": []})["id"]

    def conflict(self, role="Business owner"):
        pair = [self.evidence("A loan lasts 7 days.", "Library board", "2026-11-03"),
                self.evidence("Loans last 14 days.", "Henrik Solberg", "2026-12-18")]
        question = self.question("How long does a loan last?", role, variant="conflict")
        conflict = wb.add_item_with_rules(self.work, "CFL", {
            "topics": ["TOP-business"], "evidence": pair, "description": "Two loan periods.", "status": "open",
            "question": question, "resolution": None})["id"]
        self.work.item(question)["ref"] = conflict
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        return conflict, question

    def question(self, title, role="End-user representative", audience="customer", **extra):
        if extra.get("variant") == "conflict":
            extra = {}
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "It sets the reminders.",
            "audience": audience, "verifyWith": {"stakeholderRole": role, "targetMeeting": "TBD"},
            "forward": [{"label": label} for label in ("A", "B", "C")], **extra})["id"]

    def meet(self, date="2027-01-14", title="Planning meeting"):
        wb.set_meeting(self.work, date, title)
        self.fresh()

    def summary(self, *flags, ok=True):
        code, result = self.cli("question", "summary", "--root", str(self.work.root), *flags)
        self.assertEqual(code == 0, ok, result)
        return result

    def card(self, folder=TARGET):
        return self.summary("--upload-to", folder)["card"]


class ShortSummary(PageCase):
    def test_the_points_come_in_order_with_references_last(self):
        conflict, settles = self.conflict()
        open_question = self.question("How do members find out that a tool is back?")
        dp = self.point()
        self.decide(dp)
        self.meet()
        shown = points(wb.short_summary(self.work))
        self.assertEqual([label for label, _ in shown], list(LABELS))
        text = dict(shown)
        self.assertEqual(text["Your sources disagree"],
                         'Library board, 2026-11-03: "A loan lasts 7 days." / Henrik Solberg, 2026-12-18: '
                         f'"Loans last 14 days." (Business owner can settle it; {conflict})')
        self.assertIn("How do members find out that a tool is back? (End-user representative; "
                      f"{open_question})", text["Still open"])
        self.assertNotIn(settles, wb.short_summary(self.work), "a contradiction is named once")
        self.assertEqual(text["Decisions"], f"Runtime: Power Automate (not accepted yet; {dp})")
        must = next(d for d in self.work.items("DRV") if d["priority"] == "must")
        self.assertIn(f"{must['statement'].rstrip('.')} ({must['id']})", text["Required"])
        self.assertEqual(text["Next"], "Planning meeting, 2027-01-14.")

    def test_each_state_of_a_decision_is_named(self):
        dp = self.point()
        self.assertIn(f"Runtime: not decided yet ({dp})", wb.short_summary(self.work))
        self.advise(dp, conditional=True, conditions=[self.fact(dp)])
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertIn(f"Runtime: Power Automate (provisional; {dp})", wb.short_summary(self.work))

    def test_long_lists_are_cut_and_what_blocks_a_decision_comes_first(self):
        for question in self.work.items("Q"):
            question.update(status="obsolete")
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        others = [self.question(f"Which rule applies to case {n}?") for n in range(5)]
        blocker = self.fact(self.point())
        text = dict(points(wb.short_summary(self.work)))["Still open"]
        self.assertTrue(text.startswith("Who maintains it?"), text)
        self.assertTrue(text.endswith("and 1 more"), text)
        self.assertEqual([ref in text for ref in (blocker, *others)], [True] * 5 + [False])

    def test_nothing_open_is_said_in_one_line(self):
        for question in self.work.items("Q"):
            question.update(status="obsolete")
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.meet("TBD")
        text = dict(points(wb.short_summary(self.work)))
        self.assertEqual(text["Still open"], "nothing.")
        self.assertNotIn("Your sources disagree", text)
        self.assertEqual(text["Next"], "the date of the next meeting isn't known yet.")

    def test_it_depends_on_neither_the_date_nor_the_folder(self):
        self.conflict()
        before = wb.short_summary(self.work)
        with mock.patch.object(wb, "today", return_value="2031-05-05"):
            self.assertEqual(wb.short_summary(self.work), before)
        self.assertNotIn(str(self.tmp), before)
        self.assertNotIn(wb.today(), before)

    def test_it_works_without_an_open_cycle(self):
        self.assertIn("Required: ", wb.short_summary(self.project))


class UploadCard(PageCase):
    def test_the_card_has_the_summary_the_folder_and_two_choices(self):
        self.conflict()
        card = self.card()
        title, *rest = card["question"].split("\n\n")
        self.assertEqual((title, card["header"]), ("Should Cowork upload the files of cycle C001?",) * 2)
        self.assertIn(wb.short_summary(self.work), card["question"])
        self.assertEqual(points("\n\n".join(rest))[0][0], "Your sources disagree")
        self.assertIn(("Target", TARGET), points(card["question"]))
        self.assertIn("Cowork's own prompt shows only file names", card["question"])
        self.assertIn("doesn't save anything in the project record", card["question"])
        self.assertEqual(card["options"], ["Upload", "Not now"])
        self.assertEqual(set(card["descriptions"]), {"Upload", "Not now"})

    def test_it_shows_the_state_of_now(self):
        self.assertNotIn("2027-01-14", self.card()["question"])
        self.meet()
        self.assertIn("Next: Planning meeting, 2027-01-14.", self.card()["question"])

    def test_a_round_that_ended_by_itself_gets_the_same_card(self):
        self.conflict()
        lead = self.question("Who runs it?", "Technical lead", "technical-lead")
        root = str(self.work.root)
        for argv in (("start",), ("card", "--id", lead, "--mark-asked", "--format", "native"),
                     ("answer", "--id", lead, "--by", PERSON, "--choice", "2", "--response-source", "human"),
                     ("stop", "--reason", "no-blocking-questions")):
            code, result = self.cli("question", argv[0], "--root", root, *argv[1:])
            self.assertEqual(code, 0, result)
        self.assertIsNone(self.summary()["decision"], "no Stop or Continue")
        self.fresh()
        self.assertEqual(points(self.card()["question"])[0][0], "Your sources disagree")

    def test_it_needs_an_open_cycle_and_a_folder(self):
        self.summary("--upload-to", " ", ok=False)
        self.assertNotEqual(self.cli("question", "summary", "--root", str(self.root), "--upload-to", TARGET)[0], 0)

    def test_stop_or_continue_names_the_contradiction_first_and_once(self):
        _, settles = self.conflict()
        lead = [self.question(f"Which case is number {n}?", "Technical lead", "technical-lead") for n in range(6)]
        root = str(self.work.root)
        self.cli("question", "start", "--root", root)
        for ref in lead[:5]:
            self.cli("question", "card", "--root", root, "--id", ref, "--mark-asked", "--format", "native")
            self.cli("question", "answer", "--root", root, "--id", ref, "--by", PERSON, "--choice", "2",
                     "--response-source", "human")
        decision = self.summary()["decision"]
        self.assertEqual(points(decision["question"])[0][0], "Your sources disagree")
        self.assertNotIn(settles, decision["question"])


class SameOnThePC(UploadCase):
    def reviewed_work(self, user=PERSON):
        work = wb.Project(self.tmp / "cowork")
        wb.start_cycle(wb.Project(self.copy_tree("private-base")), work, user, None, False, False, False)
        work = wb.Project(work.root)
        pair = [e["id"] for e in work.items("EVD")][:2]
        question = wb.add_item_with_rules(work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Which statement holds?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"},
            "forward": [{"label": label} for label in "ABC"]})["id"]
        wb.add_item_with_rules(work, "CFL", {"topics": ["TOP-business"], "evidence": pair, "description": "They differ.",
                                             "status": "open", "question": question, "resolution": None})
        wb.set_meeting(work, "2027-01-14", "Planning meeting")
        work = wb.Project(work.root)
        self.write_pages(work)
        deliver_review(work)
        self.shown = wb.short_summary(wb.Project(work.root))
        return work

    def test_an_import_on_another_day_shows_the_same_words(self):
        output, _ = self.handoff()
        upload(output, self.target())
        self.transfer("import", "--work", str(self.tmp / "pc"))
        with mock.patch.object(wb, "today", return_value="2031-05-05"):
            self.assertEqual(wb.short_summary(wb.Project(self.tmp / "pc")), self.shown)
        self.assertIn("Your sources disagree", self.shown)
        self.assertIn("2027-01-14", self.shown)


if __name__ == "__main__":
    unittest.main()
