"""What a decision waits for is asked, and the decision can be read (#473)."""

from __future__ import annotations

import unittest

from support import wb
from test_final_decisions import TextCase
from test_technology_decisions import PERSON, REASON, SUCCESSOR_REASON


class MissingCase(TextCase):
    def routes(self, dp, *conditions, own="", other="", rec=0):
        """A conditional recommendation whose routes name what the test says."""
        point = self.work.item(dp)
        first, *rest = [point["options"][rec], *(o for o in point["options"] if o != point["options"][rec])]
        point["recommendation"] = {
            "option": first, "conditional": True, "conditions": list(conditions), "routes": [
                {"when": f"it fits {own}", "option": first}, {"when": f"it doesn't fit {other}", "option": rest[0]},
                {"when": "neither is possible", "option": rest[1]}]}
        wb._recommendation_section(self.work, point, True)
        self.work.save_register(wb.PREFIX_REGISTER["DP"])

    def refused(self, dp, expected, reason=REASON, option=0):
        before = self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes()
        code, result = self.decide(dp, option, reason)
        self.assertNotEqual(code, 0, result)
        self.assertIn(expected, str(result))
        self.assertEqual(self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes(), before)

    def decided(self, dp, reason=REASON, option=0):
        code, result = self.decide(dp, option, reason)
        self.assertEqual(code, 0, result)
        return result


class OnlyWhatLeadsElsewhere(MissingCase):
    """A fact keeps a decision provisional only if an answer leads to another option."""

    def test_a_condition_needs_an_answer_that_leads_to_another_option(self):
        for missing in (self.unlinked(), self.research()):
            with self.subTest(missing):
                dp = self.point()
                for own in ("", missing):
                    self.routes(dp, missing, own=own)
                    self.refused(dp, "Check before acceptance")
                self.routes(dp, missing, own=missing, other=missing)
                self.assertTrue(self.decided(dp)["provisional"])
                self.assertEqual(self.missing(dp), [missing])

    def test_an_answered_condition_needs_no_route(self):
        dp, first, second = self.point(), self.unlinked(), self.unlinked("Who maintains it?")
        self.say(first)
        self.routes(dp, first, second, other=second)
        self.decided(dp)
        self.assertEqual(self.missing(dp), [second])

    def test_a_linked_question_is_a_condition_or_a_check(self):
        dp = self.point()
        question = self.fact(dp)
        self.refused(dp, question)
        self.refused(dp, question, REASON + f" It depends on {question}.")
        result = self.decided(dp, REASON + f"\n\nCheck before acceptance: the people for it ({question}).")
        self.assertFalse(result["provisional"])
        self.assertTrue(self.text(dp).startswith("Decision: "))
        self.assertEqual((self.missing(dp), self.checks("DQ-03"), self.checks("DQ-08")), ([], [], []))
        adr = self.adr(dp)
        with self.assertRaisesRegex(wb.WorkbenchError, question):
            wb.accept_adr(self.work, adr, PERSON)
        self.say(question)
        wb.accept_adr(self.work, adr, PERSON)

    def test_a_question_linked_later_is_a_check(self):
        dp = self.point()
        self.decided(dp)
        question = self.fact(dp)
        text = self.text(dp)
        self.assertTrue(text.startswith("Decision: "))
        self.assertIn(question, self.line(text, "Check before acceptance"))
        self.assertNotIn("Missing", text)

    def test_the_reason_does_not_repeat_what_is_missing(self):
        dp, question = self.point(), self.unlinked()
        self.routes(dp, question, other=question)
        self.refused(dp, "helper writes", f"Why: few steps.\n\nThis would change it: many steps ({question}).")
        self.decided(dp)

    def test_a_follow_up_counts_like_its_condition(self):
        dp, question, narrower = self.point(), self.unlinked(), self.unlinked("How many on a busy day?")
        self.routes(dp, question, other=question)
        self.decided(dp)
        wb.link_follow_up(self.work, question, narrower)
        self.assertEqual(self.missing(dp), [narrower])
        self.decided(dp)
        self.assertTrue(wb.is_provisional(self.work, self.work.item(dp)))
        self.assertEqual(self.say(narrower)["decideAgain"], [dp])

    def test_a_stored_condition_is_never_reinterpreted(self):
        dp, question = self.point(), self.unlinked()
        self.routes(dp, question, other=question)
        self.decided(dp)
        for advice in (self.work.item(dp)["recommendation"], self.work.item(dp)["selection"]["recommendationAtSelection"]):
            advice["routes"][1]["when"] = "it doesn't fit"
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.assertEqual(self.missing(dp), [question])
        self.assertTrue(self.text(dp).startswith("Provisional: "))

    def test_an_undecided_point_waits_for_its_linked_questions(self):
        dp = self.point()
        question = self.fact(dp)
        shown = wb.shown_decision(self.work, self.work.item(dp))
        self.assertTrue(shown.startswith("Not decided yet."))
        self.assertIn(question, shown)

    def test_a_replacement_follows_the_same_rules_and_the_accepted_choice_stays(self):
        dp = self.point()
        self.decided(dp)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        accepted, question = self.text(dp), self.unlinked()
        self.routes(dp, question, rec=1)
        self.refused(dp, "Check before acceptance", SUCCESSOR_REASON, 1)
        self.routes(dp, question, other=question, rec=1)
        self.assertTrue(self.decided(dp, SUCCESSOR_REASON, 1)["provisional"])
        self.assertEqual(self.text(dp), accepted)


class AskedInTheRound(MissingCase):
    """Somebody is asked for what a decision waits for."""

    def setUp(self):
        super().setUp()
        self.dp = self.point()

    def question(self, title="Which model is approved?", level="L3", **extra):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": level, "title": title, "whyItMatters": "Test.",
            "audience": "customer", "blocks": [self.dp],
            "verifyWith": {"stakeholderRole": "Security officer", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in ("Model A in the EU", "Model B", "None yet")], **extra})["id"]

    def lead(self, title):
        return self.question(title, "L0", audience="technical-lead", blocks=[])

    def helper(self, *args):
        result = self.cli("question", args[0], "--root", str(self.work.root), *args[1:])
        self.fresh()
        return result

    def ok(self, *args):
        code, result = self.helper(*args)
        self.assertEqual(code, 0, result)
        return result

    def rounds(self, action="start"):
        wb.technical_round(self.work, action, PERSON, None)

    def provisional(self, question):
        self.routes(self.dp, question, other=question)
        return self.decided(self.dp)

    def next(self):
        return [entry["id"] for entry in self.ok("next")["ask"]]

    def answer(self, question, choice="2"):
        self.ok("card", "--id", question, "--mark-asked")
        return self.ok("answer", "--id", question, "--choice", choice, "--by", PERSON, "--response-source", "human")

    def ready(self):
        """The check before the last review; it raises for this subject only."""
        try:
            wb._preflight(self.project, self.work, "C001", before_review=True)
        except wb.WorkbenchError as exc:
            return str(exc)
        return ""

    def test_the_missing_fact_comes_first_whoever_can_know_it(self):
        self.lead("What is the budget?")
        question = self.question(level="L4")
        self.rounds()
        self.assertNotEqual(self.next(), [question])
        self.assertEqual(self.provisional(question)["ask"], [question])
        self.assertEqual(self.next(), [question])
        self.answer(question)
        self.assertEqual(self.work.item(question)["audience"], "customer")

    def test_the_whole_way_from_the_question_to_the_saved_decision(self):
        question = self.question()
        self.rounds()
        self.provisional(question)
        self.assertEqual(self.answer(question)["decideAgain"], [self.dp])
        self.assertIn(question, [a["id"] for a in wb.round_summary(self.work, "private")["findings"]])
        self.advise(self.dp)
        result = self.decided(self.dp)
        self.assertEqual((result["provisional"], result["ask"]), (False, []))
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if question in p or "round" in p], [])
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if question in p or "round" in p], [])

    def test_a_round_that_ended_by_itself_goes_on(self):
        self.rounds()
        self.ok("stop", "--reason", "no-blocking-questions")
        question = self.question()
        self.provisional(question)
        budget = wb.question_budget(self.work)
        self.assertEqual((budget["roundState"], budget["stopReason"]), ("active", None))
        self.assertNotIn("no further question", budget["statement"])
        self.assertNotEqual(self.helper("stop", "--reason", "no-blocking-questions")[0], 0)
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p], [])
        self.assertEqual(self.next(), [question])
        self.answer(question)
        self.assertEqual(len(self.work.cycle_record("C001")["clarificationHistory"]), 1)

    def test_continue_works_after_a_full_round_that_ended_by_itself(self):
        self.rounds()
        for number in range(5):
            self.answer(self.lead(f"What about part {number}?"))
        self.ok("stop", "--reason", "no-blocking-questions")
        question = self.question()
        self.provisional(question)
        self.assertEqual(wb.question_budget(self.work)["roundState"], "decision")
        self.assertEqual(self.next(), [])
        self.rounds("continue")
        self.fresh()
        self.assertEqual(self.next(), [question])
        self.answer(question)
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p], [])

    def test_i_do_not_know_leaves_it_with_the_role_that_can(self):
        question = self.question()
        self.rounds()
        self.provisional(question)
        self.answer(question, "1")
        item = self.work.item(question)
        self.assertEqual((item["status"], item["audience"], item["verifyWith"]["stakeholderRole"]),
                         ("unknown-verify", "customer", "Security officer"))
        self.assertEqual(self.next(), [])
        self.assertIn(question, [q["id"] for q in wb._open_information(self.work) if not wb._lead_question(q)])
        self.assertRegex(wb.render_backlog(self.work), rf"(?s)Security officer\W.*\| {question} ")
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertNotIn("nobody was asked", self.ready())

    def test_an_answer_that_no_longer_counts_may_be_asked_again(self):
        question, evidence = self.question(), self.statement("Model A is approved.")
        self.rounds()
        self.provisional(question)
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        self.assertEqual(wb.question_budget(self.work)["deciding"], [])
        self.change(evidence, freshness="possibly-stale")
        self.assertEqual(self.next(), [question])

    def test_only_the_persons_stop_ends_it(self):
        question = self.question()
        self.rounds()
        self.provisional(question)
        self.assertIn(question, self.ready())
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.assertEqual((self.next(), self.decided(self.dp)["ask"]), ([], []))
        self.assertEqual([wb.question_budget(self.work)[k] for k in ("roundState", "stopReason")],
                         ["stopped", "person-stopped"])
        self.save()

    def test_a_cycle_without_a_round_is_checked_too(self):
        self.assertNotIn("nobody was asked", self.ready())
        question = self.question()
        self.provisional(question)
        self.assertIn(question, self.ready())
        self.assertEqual(self.next(), [question])
        self.answer(question, "1")
        self.assertNotIn("nobody was asked", self.ready())

    def test_what_changes_nothing_stays_on_the_meeting_sheet(self):
        question = self.question()
        self.rounds()
        self.decided(self.dp, REASON + f"\n\nCheck before acceptance: the model ({question}).")
        batch = self.ok("next")
        self.assertEqual(batch["ask"], [])
        self.assertIn(question, [e["id"] for e in batch["forMeeting"]] + [e["id"] for e in batch["filteredDeeperThanAllowed"]])
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertNotIn("nobody was asked", self.ready())


if __name__ == "__main__":
    unittest.main()
