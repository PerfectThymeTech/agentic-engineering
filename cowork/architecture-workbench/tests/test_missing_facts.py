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


if __name__ == "__main__":
    unittest.main()
