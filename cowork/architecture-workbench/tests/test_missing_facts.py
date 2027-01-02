"""What a decision waits for is asked, and the decision can be read (#473)."""

from __future__ import annotations

import unittest
from unittest.mock import patch

import golden
from support import ProjectCase, deliver_review, disposition_card, supply_views, wb
from test_final_decisions import TextCase
from test_technology_decisions import ExampleCase, PERSON, REASON, SUCCESSOR_REASON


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

    def test_a_word_condition_needs_an_alternate_route_and_a_verifier(self):
        dp, fact = self.point(), "whether the service can wait 90 days"
        condition = f"{fact} (Service owner can know it)"
        self.routes(dp, condition, own=fact, other="who maintains the service")
        self.refused(dp, "leads to no other option")
        self.routes(dp, fact, other=fact)
        self.refused(dp, "who can verify the fact")
        self.routes(dp, condition, other=fact.upper())
        self.refused(dp, "helper writes", f"Why: it depends on {fact}.")
        result = self.decided(dp)
        self.assertTrue(result["provisional"])
        alternative = self.work.item(self.work.item(dp)["options"][1])["name"]
        self.assertIn(f"{condition} {alternative} wins if:", self.line(result["text"], "Missing"))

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
        self.accepts_too_early(self.work, adr, PERSON, question)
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

    def test_a_question_handed_to_somebody_else_is_not_asked_again(self):
        asked = self.question(audience="technical-lead")
        self.rounds()
        self.provisional(asked)
        self.answer(asked, "1")
        other = self.question("Which model may we use?")
        wb.link_follow_up(self.work, asked, other)
        self.assertEqual(self.missing(self.dp), [other])
        self.assertEqual(self.next(), [])
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertNotIn("nobody was asked", self.ready())

    def test_the_missing_part_of_an_answer_is_asked(self):
        asked = self.question()
        self.rounds()
        self.provisional(asked)
        self.ok("card", "--id", asked, "--mark-asked")
        self.ok("answer", "--id", asked, "--choice", "6", "--text", "Model A, region open", "--classification", "partial",
                "--by", PERSON, "--response-source", "human")
        rest = self.question("For which region is it approved?")
        self.ok("follow-up", "--id", asked, "--follow-up", rest)
        self.assertEqual(self.next(), [rest])

    def test_something_said_in_the_request_is_not_the_question(self):
        question = self.question()
        self.rounds()
        wb.apply_answer(self.work, question, 6, "The supervisor meets in March.", PERSON, "new-information",
                        from_request=True, response_source="human")
        self.assertEqual(self.work.item(question)["status"], "open")
        self.assertEqual(self.provisional(question)["ask"], [question])
        self.assertEqual(self.next(), [question])

    def test_an_open_question_asked_in_an_earlier_cycle_is_asked_again_if_it_decides(self):
        question = self.unlinked("Which model is approved?")
        self.ok("card", "--id", question, "--mark-asked", "--person-requested")
        self.ok("answer", "--id", question, "--choice", "6", "--text", "The supervisor meets in March.",
                "--classification", "new-information", "--by", PERSON, "--response-source", "human")
        self.assertEqual(self.work.item(question)["status"], "open")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.save()

        self.work = wb.Project(self.tmp / "next-cycle")
        wb.start_cycle(self.project, self.work, PERSON, "test", False, False, False)
        self.rounds()
        self.assertEqual(self.work.item(question)["askedInCycle"], "C001")
        self.assertEqual(self.provisional(question)["ask"], [question])
        self.assertEqual(self.next(), [question])
        self.answer(question)
        self.assertEqual(self.work.item(question)["askedInCycle"], "C002")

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
        self.assertRegex(self.ready(), rf"{question}.*question start")
        self.assertEqual(self.next(), [], "questions for a role are asked in rounds")
        self.rounds()
        self.assertEqual(self.next(), [question])
        self.answer(question, "1")
        self.assertNotIn("nobody was asked", self.ready())

    def test_a_cycle_that_can_not_start_a_round_any_more_still_asks(self):
        first = self.unlinked()
        self.work.item(first)["blocks"] = [self.dp]
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.answer(first)
        self.assertNotEqual(self.helper("start", "--decision", "none")[0], 0)
        for audience in ("customer", "technical-lead"):
            with self.subTest(audience):
                question = self.question(f"Which model is approved, says the {audience}?", audience=audience)
                self.assertEqual(self.provisional(question)["ask"], [question])
                self.assertIn(question, self.ready())
                self.assertEqual(self.next(), [question])
                self.answer(question)
                self.assertNotIn("nobody was asked", self.ready())
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p or "live reason" in p], [])

    def test_a_no_round_card_for_a_lapsed_deciding_fact_needs_no_blocking_link(self):
        self.answer(self.fact(self.dp, "What is the starting budget?"))
        question, evidence = self.question(blocks=[], audience="technical-lead"), self.statement("Model A is approved.")
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        self.assertEqual(self.decide(self.dp, 0, REASON, "--fact", question)[0], 0)
        self.change(evidence, freshness="possibly-stale")

        self.assertIn(question, self.ready())
        batch = self.ok("next")
        self.assertEqual([entry["id"] for entry in batch["ask"]], [question])
        self.assertNotIn(question, [entry["id"] for entry in batch["forMeeting"]])
        self.assertNotEqual(self.helper("stop", "--reason", "no-blocking-questions")[0], 0)
        self.ok("card", "--id", question, "--mark-asked")
        self.assertEqual(self.work.item(question)["askedBecause"], batch["ask"][0]["blockingReason"])
        self.ok("answer", "--id", question, "--choice", "2", "--by", PERSON, "--response-source", "human")
        self.assertFalse(self.decided(self.dp)["provisional"])
        self.assertTrue(wb.live_reason_valid(self.work, self.work.item(question)))
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p or "live reason" in p], [])

    def test_what_changes_nothing_stays_on_the_meeting_sheet(self):
        question = self.question()
        self.rounds()
        self.decided(self.dp, REASON + f"\n\nCheck before acceptance: the model ({question}).")
        batch = self.ok("next")
        self.assertEqual(batch["ask"], [])
        self.assertIn(question, [e["id"] for e in batch["forMeeting"]] + [e["id"] for e in batch["filteredDeeperThanAllowed"]])
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertNotIn("nobody was asked", self.ready())


class ReadableDecision(MissingCase):
    """One short fact per line, and nothing twice."""

    def answered(self, title, text):
        question = self.unlinked(title)
        wb.apply_answer(self.work, question, 6, text, PERSON, classification="direct", from_request=True,
                        response_source="human")
        return question

    def lines(self, dp, part, **which):
        block = next(b for b in self.text(dp, **which).split("\n\n") if b.startswith(part + ":"))
        return block.split("\n")[1:]

    def test_each_fact_is_one_line_and_an_answer_stands_for_its_question(self):
        dp = self.point()
        long = self.answered("Should it decide, or only prepare the case?", "It only prepares the case; a clerk decides.")
        short, statement = self.answered("How many claims a month?", "About 800"), self.statement("The steps are open.")
        code, _ = self.decide(dp, 0, REASON, "--fact", long, "--fact", short, "--fact", statement)
        self.assertEqual(code, 0)
        expected = [f"- It only prepares the case; a clerk decides. ({long})",
                    f"- How many claims a month? About 800 ({short})", f"- The steps are open. ({statement})"]
        self.assertEqual(self.lines(dp, "Deciding facts"), expected)
        stored = [dict(fact) for fact in self.work.item(dp)["selection"]["facts"]]
        self.assertTrue(stored[0]["text"].startswith("Should it decide"), "the stored wording keeps the question")
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertEqual(self.lines(dp, "Deciding facts"), expected)
        self.change(long, title="Who decides about a claim?")
        self.assertTrue(self.lines(dp, "Deciding facts")[0].startswith("- Should it decide"))
        self.assertEqual(self.work.item(dp)["selection"]["facts"], stored)

    def test_what_is_missing_names_who_can_know_it_and_what_wins_otherwise(self):
        dp, question, product = self.point(), self.unlinked("Which model is approved?"), self.research()
        self.routes(dp, question, product, other=f"the approved model ({question}, {product})")
        self.decided(dp)
        first, second = self.lines(dp, "Missing")
        self.assertEqual(first, f"- Which model is approved? (Operations lead can know it; {question}) "
                                "Azure Logic Apps wins if: it doesn't fit the approved model.")
        self.assertIn("Whether 90 days of waiting are possible", second)
        self.assertTrue(second.endswith("Azure Logic Apps wins if: it doesn't fit the approved model."), second)

    def test_a_follow_up_shows_the_route_of_its_condition(self):
        dp, question, narrower = self.point(), self.unlinked(), self.unlinked("How many on a busy day?")
        self.routes(dp, question, other=question)
        self.decided(dp)
        wb.link_follow_up(self.work, question, narrower)
        self.assertIn("How many on a busy day?", self.lines(dp, "Missing")[0])
        self.assertIn("Azure Logic Apps wins if", self.lines(dp, "Missing")[0])

    def test_a_check_stands_there_once(self):
        dp = self.point()
        named, linked = self.fact(dp), None
        self.decided(dp, REASON + f"\n\nCheck before acceptance: who maintains it ({named}).")
        linked = self.fact(dp, "Who pays for it?")
        self.assertEqual(self.lines(dp, "Check before acceptance"), [
            f"- who maintains it ({named}).", f"- Who pays for it? (Operations lead can know it; {linked})"])
        self.assertNotRegex(self.text(dp), r"\.;|\.\.")

    def test_a_check_that_is_done_goes_away(self):
        dp = self.point()
        question = self.fact(dp)
        self.decided(dp, REASON + f"\n\nCheck before acceptance:\n- who maintains it ({question})\n- the price")
        self.assertEqual(self.lines(dp, "Check before acceptance"), [f"- who maintains it ({question})", "- the price"])
        self.say(question)
        self.assertEqual(self.lines(dp, "Check before acceptance"), ["- the price"])
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertNotIn("Check before acceptance", self.text(dp))

    def test_only_a_check_on_a_line_of_its_own_goes_away(self):
        dp, first, second = self.point(), self.unlinked("Who maintains it?"), self.unlinked("Who has access?")
        one, two = f"backup, restore and retention ({first})", f"the licence, who maintains it ({first})"
        both = f"who maintains it ({first}) and who has access ({second})"
        for words, answers, left in (
                (f"- {one}\n- the licence", (first,), ["- the licence"]),
                (f"- {both}", (first,), [f"- {both}"]), (f"- {both}", (first, second), []),
                (one, (first,), [f"- {one}"]), (two, (first,), [f"- {two}"]),
                (f"- who maintains it ({first})\n\nAlso the licence.", (first,), [f"- who maintains it ({first}) Also the licence."])):
            with self.subTest(words=words, answers=answers):
                for question in (first, second):
                    self.work.item(question).update(status="open", answer=None, answerEvents=[])
                self.work.save_register(wb.PREFIX_REGISTER["Q"])
                self.decided(dp, REASON + f"\n\nCheck before acceptance:\n{words}")
                for question in answers:
                    self.say(question)
                self.assertEqual(self.lines(dp, "Check before acceptance") if left else self.text(dp).count("Check before"),
                                 left or 0)

    def test_a_check_in_running_text_stays_one_entry(self):
        dp = self.point()
        self.decided(dp, REASON + "\n\nCheck before acceptance: the price\nof the service.")
        self.assertEqual(self.lines(dp, "Check before acceptance"), ["- the price of the service."])

    def test_an_outdated_part_of_an_answer_is_no_deciding_fact(self):
        dp, question, rest = self.point(), self.unlinked(), self.unlinked("How many on a busy day?")
        wb.apply_answer(self.work, question, 6, "About 2000 in the peak month", PERSON, "partial", from_request=True,
                        response_source="human")
        wb.link_follow_up(self.work, question, rest)
        evidence = self.statement("Many.")
        self.assertEqual(self.from_file(rest, evidence, 4)[0], 0)
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", question)[0], 0)
        self.change(evidence, freshness="possibly-stale")
        self.assertEqual(self.missing(dp), [rest])
        self.assertNotIn("Deciding facts", self.text(dp))

    def test_replaced_research_still_names_what_wins_otherwise(self):
        dp, first = self.point(), self.research()
        latest = self.research(statement="Whether 60 days are possible")
        self.change(first, freshness="superseded", supersededBy=latest)
        self.routes(dp, first, other=latest)
        self.decided(dp)
        self.assertIn("Azure Logic Apps wins if", self.lines(dp, "Missing")[0])

    def test_the_page_of_the_decision_shows_the_same_lists(self):
        dp, question = self.point(), self.unlinked("Which *model* is [approved]?")
        statement = self.statement("The steps are <open> and use a|b.")
        self.routes(dp, question, other=question)
        code, result = self.decide(dp, 0, REASON, "--fact", statement)
        self.assertEqual(code, 0, result)
        code, printed = self.cli("option", "text", "--root", str(self.work.root), "--dp", dp)
        self.assertEqual((code, printed.strip()), (0, result["text"]))
        page = "\n".join(wb._choice_lines(self.work, self.work.item(dp), wb.BRIEF))
        fact = f"- {wb._plain(f'The steps are <open> and use a|b. ({statement})')}"
        self.assertIn(f"  - Deciding facts:\n    {fact}\n", page)
        self.assertIn("- Which &#42;model&#42; is &#91;approved&#93;?", page)

    def test_an_objection_names_the_technology_and_a_reason_only_once(self):
        dp = self.point()
        self.decided(dp)
        words = ("--objection", "It feels too big for us.", "--objection-by", PERSON)
        reason = REASON.replace("few fixed steps", "still few steps")
        self.assertEqual(self.decide(dp, 0, reason, *words)[0], 0)
        line = wb._objection_line(self.work, self.work.item(dp))
        self.assertTrue(line.endswith("It feels too big for us. Outcome: Power Automate."), line)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        kept = "Why: the steps are the same."
        self.assertEqual(self.decide(dp, 0, kept, *words)[0], 0)
        self.assertTrue(wb._objection_line(self.work, self.work.item(dp)).endswith(f"Power Automate. {kept}"))

    def test_an_objection_does_not_contradict_a_later_decision(self):
        dp = self.point()
        self.decided(dp)
        self.assertEqual(self.decide(dp, 0, "Why: still few steps.\n\nThis would change it: more.", "--objection",
                                     "Too big.", "--objection-by", PERSON)[0], 0)
        point = self.work.item(dp)
        point["criteria"][1]["weight"] = 9
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.advise(dp, rec=2)
        self.decided(dp, SUCCESSOR_REASON, 2)
        line = wb._objection_line(self.work, self.work.item(dp))
        self.assertTrue(line.endswith("Outcome then: Power Automate, decided again since."), line)


class StateOnThePages(MissingCase):
    """No page says that nothing is decided when something is, and each decision has one line."""

    DIRECTIONS = (
        "Provisional, no decision yet. The notes leave seven technology choices open.\n\nWhy: a few steps.\n\n"
        "Missing:\n\n- who maintains it",
        "**Provisional, no decision yet: Azure Functions**\nMissing: who maintains it.",
        "Provisional, no decision yet: Azure Functions (a plan with network isolation)\n\nWhy: few steps.\n\nMissing: who maintains it.\n\n"
        "You can object at any time.")

    def write(self, text):
        path = self.work.path(wb.BRIEF)
        heading, _, rest = path.read_text("utf-8").partition("## 4. Solution strategy\n")
        following = rest[rest.index("\n## 5."):]
        wb.write_text(path, f"{heading}## 4. Solution strategy\n\n{text}\n{following}")

    def section(self):
        text = self.work.path(wb.BRIEF).read_text("utf-8")
        return text.partition("## 4. Solution strategy\n")[2].partition("\n## 5.")[0]

    @staticmethod
    def bounded(direction):
        return f"{wb.DIRECTION_START}\n{direction}\n{wb.DIRECTION_END}"

    def test_a_direction_goes_away_with_the_first_choice(self):
        mine = "Provisional: Copilot Studio in 2025.\n\nThe team likes short lists.\n\nWhy: we decided this last year."
        for direction in self.DIRECTIONS:
            with self.subTest(direction):
                bounded = self.bounded(direction)
                self.assertEqual(wb._without_direction(f"{bounded}\n\n{mine}\n").strip(), mine)
                self.assertEqual(wb._without_direction(f"Before.\n\n{bounded}").strip(), "Before.")
        self.write(f"{self.bounded(self.DIRECTIONS[0])}\n\n{mine}")
        dp = self.point()
        wb.render_handoff(self.work)
        self.assertIn("no decision yet", self.section(), "nothing is chosen yet")
        self.decided(dp)
        for _ in range(3):
            wb.render_handoff(self.work)
        section = self.section()
        self.assertNotIn("no decision yet", section)
        self.assertEqual(section.partition("**Written earlier**")[2].strip(), mine)

    def test_what_a_person_wrote_near_a_direction_stays(self):
        headline = "Provisional, no decision yet: Azure Functions"
        why = "Why: the works council must approve this."
        notes = "Missing:\n\n- Kim Berg's note\n\n    indented block"
        dp = self.point()
        for direction in (headline, self.bounded(f"{headline}\n\nWhy: few steps.\n\nMissing:\n\n- who maintains it")):
            with self.subTest(direction):
                self.write(f"{direction}\n{why}\n\n{notes}")
                self.decided(dp)
                self.assertEqual(self.section().partition(wb.EARLIER)[2].strip(), f"{why}\n\n{notes}")

    def test_a_chosen_rule_leaves_the_direction(self):
        self.write(self.DIRECTIONS[1])
        rule = self.point(("Keep it", "Delete it", "Archive it"), title="Retention")
        self.work.item(rule)["selection"] = {"option": self.work.item(rule)["options"][0], "by": PERSON,
                                             "at": wb.iso(wb.now_utc()), "question": "Q-001"}
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        wb.render_handoff(self.work)
        self.assertIn("no decision yet", self.section())

    def test_a_section_with_only_a_direction_has_nothing_earlier(self):
        self.write(self.bounded(self.DIRECTIONS[1]))
        self.decided(self.point())
        self.assertNotIn("Written earlier", self.section())

    def test_final_and_provisional_decisions_have_the_same_state_on_every_page(self):
        final, provisional, question = self.point(title="Runtime"), self.point(title="Platform"), self.unlinked()
        self.routes(provisional, question, other=question)
        self.write("\n\n".join([
            self.bounded("**Provisional, no decision yet: Azure Functions**\n\nMissing: who maintains it.\n\n"
                         "Provisional, no decision yet: Azure SQL Database\n\nWhy: it is relational.\n\nMissing:\n\n"
                         "- how long bookings are kept\n- whether a foundation exists (Q-004)\n\nYou can object at any time."),
            "The team likes short lists."]))
        waiting = self.point(title="Trigger")
        for dp in (final, provisional, waiting):
            self.decided(dp)
        wb.accept_adr(self.work, self.adr(final), PERSON)
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        for _ in range(2):
            wb.render_handoff(self.work)
            wb.render_all(self.work)
        folder = pack.relative_to(self.work.root).as_posix()
        waits = "how long bookings are kept; whether a foundation exists (Q-004)"
        for rel in (wb.BRIEF, wb.CURRENT_STATUS, f"{folder}/agenda.md", f"{folder}/slide-outline.md",
                    "11-Cycle-History/C001/cycle-summary.md"):
            with self.subTest(rel):
                text = self.work.path(rel).read_text("utf-8").partition(wb.HANDOFF_END)[0]
                if rel == wb.BRIEF:
                    self.assertIn(f"- In force, with the reasons in section 4: [{final} Runtime]", text)
                for name, state in ((final, "in force"), (provisional, "provisional"), (waiting, "not accepted yet")):
                    line = next(line for line in text.splitlines()
                                if name in line and ("Power Automate" in line or "- In force" in line))
                    self.assertIn(state, line.casefold())
                    self.assertNotIn("Decided:", line)
                line, = [line for line in text.splitlines() if "Azure SQL Database" in line]
                self.assertIn(f"rovisional, no decision yet; waits for {waits}", line)
                self.assertNotIn("Azure Functions:", text)
        status = self.work.path(wb.CURRENT_STATUS).read_text("utf-8")
        self.assertRegex(status, rf"\[{provisional} Platform\]\(\.\./03-Options/[^)]+\): "
                                 rf"Power Automate \(provisional\); waits for .*{question}\)")
        written = self.section().partition(wb.EARLIER)[2]
        self.assertIn("Azure SQL Database", written)
        self.assertNotIn("Azure Functions", written, "a decision point covers it")
        self.assertIn("The team likes short lists.", written)

    def test_the_brief_keeps_no_copy_of_the_cycle_the_maturity_or_the_date(self):
        path = self.work.path(wb.BRIEF)
        path.write_text("# Brief\n\n**Status:** draft · **Cycle:** C001 · **Maturity:** M0 · **Updated:** 2026-11-30\n\n"
                        "The pilot is **Updated:** 2026-11-30 · by hand.\n", encoding="utf-8")
        wb.render_handoff(self.work)
        text = path.read_text("utf-8")
        self.assertIn("**Status:** draft\n", text)
        self.assertIn("The pilot is **Updated:** 2026-11-30 · by hand.", text)
        self.assertNotIn("**Maturity:**", text)

    def test_the_status_page_names_each_decision(self):
        waiting, provisional, accepted, rule = self.point(title="Trigger"), self.point(title="Platform"), self.point(), \
            self.point(("Keep it", "Delete it", "Archive it"), title="Retention")
        question = self.unlinked()
        self.routes(provisional, question, other=question)
        self.decided(provisional)
        self.decided(accepted)
        wb.accept_adr(self.work, self.adr(accepted), PERSON)
        self.advise(accepted, rec=1)
        self.decided(accepted, SUCCESSOR_REASON, 1)
        wb.accept_adr(self.work, self.adr(accepted, 1), PERSON)
        wb.render_handoff(self.work)
        wb.render_all(self.work)
        page = self.work.path(wb.CURRENT_STATUS).read_text("utf-8")

        def link(ref, title):
            return f"[{ref} {title}](../{self.work.item(ref)['file']})"

        self.assertEqual(page.split("## Decisions\n\n")[1].split("\n\n")[0].splitlines(), [
            f"- {link(waiting, 'Trigger')}: not decided yet", f"- {link(provisional, 'Platform')}: Power Automate (provisional); "
            f"waits for How many steps? (Operations lead can know it; {question})",
            f"- {link(accepted, 'Runtime')}: Azure Logic Apps (in force)", f"- {link(rule, 'Retention')}: waits for a person's choice"])
        self.assertNotIn("superseded", page)
        start = self.work.path(wb.START_HERE).read_text("utf-8")
        self.assertIn("decision records", start)
        self.assertNotIn("accepted ADR", start)

    def test_the_status_page_names_what_is_not_accepted_or_decided_yet(self):
        missing = {"id": None, "line": "How long it's kept", "short": "how long it's kept: Records manager, nobody was asked"}
        with patch.object(wb, "_undecided", return_value=[
                {"technology": "Data store", "decision": False, "missing": [missing]},
                {"technology": "Runtime", "decision": True, "missing": [missing]}]):
            page = wb.render_current_status(self.work)
        self.assertIn("## What is open\n\nSome technologies below do not have a decision yet.", page)
        self.assertNotIn("Nothing waits for a decision", page)
        self.assertIn("- Data store: not decided yet; how long it's kept: Records manager, nobody was asked\n", page)
        self.assertEqual(page.count("nobody was asked"), 1, "a decision names its own facts")
        self.decided(self.point())
        page = wb.render_current_status(self.work)
        self.assertIn("Not every decision below is accepted yet.", page)
        self.assertNotIn("Nothing waits for a decision", page)

    def test_a_record_without_a_decision_point_is_named_with_its_state(self):
        adr = self.adr(self.point())
        self.work.item(adr)["decisionPoint"] = None
        self.work.register(wb.PREFIX_REGISTER["DP"])["decisionPoints"] = []
        page = wb.render_current_status(self.work)
        self.assertIn(f"- Runtime: not accepted yet ({adr})", page)

    def test_a_contradiction_follows_its_question_after_a_partial_answer(self):
        first, second = self.statement("Keep it for 7 days."), self.statement("Keep it for 14 days.")
        conflict = self.conflict(first, second)
        question = wb.add_item_with_rules(self.work, "Q", {
            "variant": "conflict", "ref": conflict, "topic": "TOP-business", "depthLevel": "L0",
            "title": "How long is it kept?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"}})["id"]
        wb.apply_answer(self.work, question, 6, "14 days for some", PERSON, classification="partial", from_request=True,
                        response_source="human")
        rest = self.unlinked("How long are the others kept?")
        self.change(rest, verifyWith={"stakeholderRole": "Records manager", "targetMeeting": "TBD"})
        wb.link_follow_up(self.work, question, rest)
        for explicit in (False, True):
            with self.subTest(explicit=explicit):
                if explicit:
                    self.change(conflict, question=question)
                shown = wb._open_conflicts(self.work)[0]
                self.assertEqual((shown["questions"], shown["owner"]), ([rest], "Records manager"))
                summary = wb.open_points(self.work)
                self.assertNotIn("How long are the others kept?", summary)
                self.assertIn("Records manager can settle it", summary)


class AnsweredChecks(MissingCase):
    """A check goes away with its answer, and the reviewer reads what nobody can match for sure (#550)."""

    def setUp(self):
        super().setUp()
        self.licence, self.app = self.statement("Flows need a licence."), self.statement("The app must be allowed.")
        self.dp = self.point()
        self.decided(self.dp, REASON + f"\n\nCheck before acceptance:\n- The licence covers flows ({self.licence})\n"
                                       f"- The app is allowed ({self.app})\n- Keys are rotated (RSK-001)")
        self.work.item(self.dp)["selection"]["at"] = "2026-01-16T08:00:00Z"
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.record = self.adr(self.dp)

    def asked(self, *evidence, linked=True, title="Does the licence cover flows?"):
        question = self.unlinked(title)
        self.change(question, currentEvidence=list(evidence), blocks=[self.record] if linked else [])
        return question

    def written(self):
        """The decision page and the agenda name each check; the brief only counts them."""
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        wb.render_handoff(self.work)
        return [self.work.path(rel).read_text("utf-8") for rel in (
            self.work.item(self.dp)["file"], (pack / "agenda.md").relative_to(self.work.root).as_posix())]

    def test_an_answered_check_leaves_every_page(self):
        question = self.asked(self.licence, self.app)
        text = self.text(self.dp)
        self.assertIn(question, text)
        self.assertNotIn("The licence covers flows", text, "the open question already asks it")
        self.say(question)
        for page in self.written():
            self.assertNotIn("The licence covers flows", page)
            self.assertNotIn("The app is allowed", page)
            self.assertIn("Keys are rotated (RSK-001)", page)
        brief = self.work.path(wb.BRIEF).read_text("utf-8")
        self.assertIn("1 check before acceptance", brief)
        self.assertNotIn("The licence covers flows", brief)

    def test_a_partial_answer_leaves_only_the_rest(self):
        question, rest = self.asked(self.licence, self.app), self.asked(title="Is the app allowed?")
        wb.apply_answer(self.work, question, 6, "The licence covers them", PERSON, classification="partial", from_request=True,
                        response_source="human")
        wb.link_follow_up(self.work, question, rest)
        text = self.text(self.dp)
        self.assertNotIn("The licence covers flows", text)
        self.assertIn(f"Is the app allowed? (Operations lead can know it; {rest})", text)

    def test_an_answer_that_nobody_can_match_for_sure_stays(self):
        self.say(self.asked(self.licence, linked=False))
        earlier = self.asked(self.app)
        self.say(earlier)
        self.work.item(earlier)["answer"]["at"] = self.work.item(earlier)["answerEvents"][-1]["at"] = "2026-01-15T08:00:00Z"
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        text = self.text(self.dp)
        self.assertIn("The licence covers flows", text, "the question belongs to no decision")
        self.assertIn("The app is allowed", text, "the decision knew this answer")

    def test_only_the_checks_of_the_replacement_are_shown(self):
        wb.accept_adr(self.work, self.record, PERSON)
        self.advise(self.dp, rec=1)
        check = f"The replacement can use the licence ({self.licence})"
        self.decided(self.dp, SUCCESSOR_REASON + f"\n\nCheck before acceptance:\n- {check}", 1)
        point = self.work.item(self.dp)
        self.assertEqual(point["status"], "decided")
        point["pendingSelection"]["at"] = "2026-01-17T08:00:00Z"
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.say(self.asked(self.licence, linked=False))
        text = wb.shown_decision(self.work, self.work.item(self.dp))
        self.assertIn(check, text)
        in_force, proposed = text.split("Proposed replacement")
        self.assertIn(f"Still to check:\n- The licence covers flows ({self.licence})", in_force)
        self.assertNotIn("The licence covers flows", proposed)

    def test_a_check_of_the_record_appears_once_with_the_decision(self):
        path = self.work.path(self.work.item(self.record)["file"])
        text = path.read_text("utf-8")
        wb.write_text(path, text + f"\n- Check before acceptance: a test with two people\n  at once (RSK-002).\n"
                                   f"- Check before acceptance: The app is allowed ({self.app})\n- Depends on nothing\n")
        shown = self.text(self.dp)
        self.assertIn("- a test with two people at once (RSK-002).\n", shown + "\n")
        self.assertEqual(shown.count("The app is allowed"), 1)
        self.assertNotIn("Depends on nothing", shown)

    def test_a_question_named_in_a_record_check_is_not_listed_again(self):
        covered = self.asked(title="Does the manual test pass?")
        uncovered = self.asked(title="Who runs the test?")
        path = self.work.path(self.work.item(self.record)["file"])
        check = f"Run a manual test ({covered})"
        wb.write_text(path, path.read_text("utf-8") + f"\n- Check before acceptance: {check}\n")
        page, agenda = self.written()
        self.assertIn(check, page)
        self.assertNotIn("Does the manual test pass? (Operations lead can know it;", page)
        self.assertIn(f"Who runs the test? (Operations lead can know it; {uncovered})", page)
        self.assertIn(f"Waits for {covered} (Operations lead), {uncovered} (Operations lead)", agenda)

    def test_a_settled_contradiction_quotes_the_statement(self):
        question = wb.add_item_with_rules(self.work, "Q", {
            "variant": "conflict", "ref": self.conflict(self.licence, self.app), "topic": "TOP-business", "depthLevel": "L0",
            "title": "Which statement is right?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"}})["id"]
        self.say(question, 3)
        dp = self.point()
        code, result = self.decide(dp, 0, REASON, "--fact", question)
        self.assertEqual(code, 0, result)
        self.assertIn(f"- The app must be allowed. (Kim Berg (coordinator), 2026-01-15, {self.app}) ({question})", result["text"])
        self.dp, fact = dp, self.work.item(dp)["selection"]["facts"][0]
        # Builds before #614 stored the label of the card. That record stays readable and its decision stays firm.
        for stored in (fact["text"], "Which statement is right? Source B is correct"):
            fact["text"] = stored
            self.work.save_register(wb.PREFIX_REGISTER["DP"])
            self.assertFalse(wb.is_provisional(self.work, self.work.item(dp)))
            pages = [*self.written(), wb.render_current_status(self.work, live=False), wb.render_context_summary(self.work)]
            for page in pages:
                self.assertNotIn("Source B is correct", page)
            self.assertIn("The app must be allowed. (Kim Berg", pages[0])
            self.assertIn("The app must be allowed. (Kim Berg", pages[-1])

    def record_with(self, *lines):
        path = self.work.path(self.work.item(self.record)["file"])
        text = path.read_text("utf-8").replace("## Conditions and open items", "\n".join(("## Conditions and open items", *lines)))
        wb.write_text(path, text)
        return path

    def test_a_check_in_the_middle_of_a_line_is_named_at_the_acceptance_and_kept(self):
        self.decided(self.dp, REASON)
        question, check = self.asked(), "how records past their period are deleted"
        self.say(question)
        path = self.record_with(f"- {question} answered: the licence covers flows. Check before acceptance: {check}.")
        for page in self.written():
            self.assertIn(check, page)
        self.assertIn(f"ADR-only checks: {check}", path.read_text("utf-8"))
        code, result = self.cli("adr", "accept", "--root", str(self.work.root), "--id", self.record, "--by", PERSON)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["openChecks"], [f"{check}."])
        self.fresh()
        accepted = path.read_bytes()
        self.assertIn(f"ADR-only checks: {check}", accepted.decode("utf-8"))
        self.written()
        self.assertEqual(path.read_bytes(), accepted, "an accepted record never changes")

    def test_no_accepted_record_says_that_it_is_not_accepted(self):
        harmless = "- The decision assumes that late files are not accepted."
        checkpoint = "- Acceptance is handled at CP5."
        risks = ("- Risk: if the decision is not accepted before 1 March, the licence offer expires.",
                 "- The offer expires if the budget is approved late\n  and the decision is not accepted.",
                 "- The decision is not accepted if the board delays approval.",
                 "- The decision is not accepted\n  unless the board meets its deadline.",
                 "- The earlier record ADR-099 is not accepted.", "- The first record was not accepted by the board.")
        wrong = "- This is her statement, not yet the recorded acceptance (CP5)."
        path = self.record_with(harmless, checkpoint, *risks, "<!-- Only a named decider accepts (CP5). -->", wrong)
        before = path.read_bytes()
        with self.assertRaisesRegex(wb.WorkbenchError, "isn't accepted yet.*not yet the recorded acceptance"):
            wb.accept_adr(self.work, self.record, PERSON)
        for line in (f"{self.record} isn't accepted yet.", "If it fits, sign. The decision is not yet accepted.",
                     "The decision is not yet accepted. If time allows, call the board.",
                     "The decision isn't accepted until a named person confirms it."):
            self.assertEqual(wb._state_lines(f"# Title\n{line}\n", self.record), [(2, line)])
        self.assertEqual((path.read_bytes(), self.work.item(self.record)["status"]), (before, "proposed"))
        wb.write_text(path, path.read_text("utf-8").replace(wrong + "\n", ""))
        wb.accept_adr(self.work, self.record, PERSON)
        accepted = path.read_text("utf-8")
        for line in (harmless, *risks):
            self.assertIn(line, accepted)
        self.assertIn(checkpoint, accepted)

    def test_after_an_answer_the_old_state_is_gone_or_shown_to_the_reviewer(self):
        question = self.asked(self.licence, title="How many people approve?")
        path = self.record_with(f"- Depends on {question} (open)")
        wb.write_text(self.work.path("04-Views/approval.mmd"),
                      f"flowchart LR\n  A[Form] -->|one or two people, {question} open| B[Flow]\n")
        self.assertIn(question, self.written()[0])
        self.assertNotIn("04-Views/approval.mmd:2", wb.reading(self.work)["read"])
        self.say(question)
        for page in self.written():
            self.assertNotIn(f"Waits for {question}", page)
            self.assertNotIn("How many people approve? (Operations lead can know it", page)
        self.assertIn("ADR-only checks: ", path.read_text("utf-8"))
        self.assertNotIn(f"ADR-only checks: {question}", path.read_text("utf-8"))
        read = wb.reading(self.work)["read"]
        self.assertIn("one or two people", read["04-Views/approval.mmd:2"])
        self.assertTrue([text for text in read.values() if f"Depends on {question} (open)" in text])

    def test_an_earlier_option_page_with_its_own_recommendation_still_works(self):
        self.written()
        path = self.work.path(self.work.item(self.dp)["file"])
        text = path.read_text("utf-8")
        self.assertNotIn("## Conditional recommendation", text)
        wb.write_text(path, text + "\n## Conditional recommendation\n\n## What would change our mind\nOther load.\n")
        wb._recommendation_section(self.work, self.work.item(self.dp), True)
        self.assertIn("## What would change our mind\nOther load.", path.read_text("utf-8"))
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if self.dp in p], [])

    def test_the_agenda_has_no_counts_and_no_state_of_the_review(self):
        agenda = self.written()[1]
        for words in ("mandatory requirement", "Reviewer independence"):
            self.assertNotIn(words, agenda)


class ReadWhatStillCounts(MissingCase):
    """Before each save, every text that still counts is read against what this cycle brought (#684)."""

    def setUp(self):
        super().setUp()
        self.must = wb.add_item_with_rules(self.work, "DRV", {
            "type": "constraint", "statement": "Photos of the packages are never stored anywhere.", "priority": "must",
            "evidence": ["EVD-001"]})["id"]

    def read(self, **results):
        return wb.reading(self.work, results or None)

    def all_right(self, *but):
        return self.read(right=[key for key in self.read()["read"] if key not in but])

    def test_nothing_new_means_nothing_to_read(self):
        with patch.object(wb.Project, "current_cycle", return_value="C099"):
            self.assertEqual(self.read(), {"new": [], "read": {}, "correct": {}})

    def test_short_authored_text_needs_a_result(self):
        wb.write_text(self.work.path(wb.BRIEF), "# Brief\n\nUnknown\n")
        wb.write_text(wb.meeting_pack(self.work) / "agenda.md", "# Agenda\n\nTBD\n")
        self.statement("Photos may be stored for a week.")
        short = {key: text for key, text in self.read()["read"].items() if text in {"TBD", "Unknown"}}
        self.assertCountEqual(short.values(), ["Unknown", "TBD"])
        self.all_right(*short)
        with self.assertRaisesRegex(wb.WorkbenchError, "read every text") as refused:
            wb.write_review(self.work, scope="full", trigger="test", version="2.0.0")
        self.assertCountEqual(refused.exception.details, short)

    def test_a_generated_option_page_addendum_is_read_alongside_the_register(self):
        dp = self.work.item(self.point())
        wb.render_handoff(self.work)
        rel = dp["file"]
        path = self.work.path(rel)
        text = path.read_text("utf-8")
        self.assertIn(wb.OPTION_PAGE, text)
        wb.write_text(path, text + "\n## What would change our mind\nOther load.\n")
        self.statement("The load may double.")
        read = self.read()["read"]
        self.assertEqual([text for key, text in read.items() if key.startswith(f"{rel}:")], ["Other load."])
        self.assertTrue(set(dp["options"]) <= read.keys())

    def test_an_outdated_text_stops_the_review_until_it_is_corrected(self):
        fact = self.statement("Photos may be stored for a week.")
        self.assertIn(f"{fact}: Photos may be stored for a week.", self.read()["new"])
        self.assertIn(self.must, self.read()["read"])
        with self.assertRaisesRegex(wb.WorkbenchError, "read every text") as refused:
            wb.write_review(self.work, scope="full", trigger="test", version="2.0.0")
        self.assertIn(self.must, refused.exception.details)
        self.all_right(self.must)
        result = self.read(changed={self.must: f"{fact}: a week is allowed"})
        self.assertEqual((result["read"], list(result["correct"])), ({}, [self.must]))
        with self.assertRaisesRegex(wb.WorkbenchError, "correct what"):
            wb.write_review(self.work, scope="full", trigger="test", version="2.0.0")
        self.change(self.must, statement="Photos of the packages are deleted after one week.")
        result = self.read()
        self.assertEqual((list(result["read"]), result["correct"]), ([self.must], {}), "the corrected text is read, too")
        self.assertEqual(self.read(right=[self.must]), {"new": [], "read": {}, "correct": {}})
        later = self.statement("Photos may be stored for a day only.")
        result = self.read()
        self.assertEqual(result["new"], [f"{later}: Photos may be stored for a day only."])
        self.assertIn(self.must, result["read"], "a later fact can overtake a text that was right")

    def test_identical_texts_have_independent_results(self):
        text = self.work.item(self.must)["statement"]
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, f"# Brief\n\n{text}\n")
        fact = self.statement("Photos may be stored for a week.")
        duplicates = [key for key, value in self.read()["read"].items() if value == text]
        read = self.all_right(*duplicates)["read"]
        self.assertEqual(list(read.values()), [text, text])
        line = next(key for key in read if key != self.must)
        result = self.read(right=[self.must], changed={line: f"{fact}: a week is allowed"})
        self.assertEqual((result["read"], list(result["correct"])), ({}, [line]))
        corrected = "Photos are deleted after one week."
        wb.write_text(brief, f"# Brief\n\n{corrected}\n")
        result = self.read()
        self.assertEqual((result["read"], result["correct"]), ({line: corrected}, {}))
        wb.write_text(wb.meeting_pack(self.work) / brief.name, f"# Meeting note\n\n{corrected}\n")
        self.assertEqual(list(self.read(right=[line])["read"].values()), [corrected])
        wb.write_text(brief, f"# Brief\n\nPhotos help the driver.\n\n{corrected}\n")
        self.assertNotIn(f"{wb.BRIEF}:5", self.read()["read"], "a line that only moved keeps its result")

    def test_a_result_needs_an_entry_of_the_list_and_a_source(self):
        self.statement("Photos may be stored for a week.")
        before = self.read()
        for wrong in ({"right": ["DRV-999"]}, {"changed": {self.must: "it's different now"}}, {"closed": {self.must: None}},
                      {"changed": [self.must]}, {"right": self.must}, {"fine": [self.must]}):
            with self.subTest(wrong), self.assertRaises(wb.WorkbenchError):
                wb.reading(self.work, {"right": [next(iter(before["read"]))], **wrong})
            self.assertEqual(self.read(), before, "nothing was recorded")

    def test_all_empty_sections_of_the_brief_are_one_entry(self):
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, f"# Brief\n\n## 1. Goals\n\n{wb.NOT_KNOWN}\n\n## 2. Users\n\nThe office.\n\n## 3. Scope\n\n{wb.NOT_KNOWN}\n")
        self.statement("Photos may be stored for a week.")
        entries = [text for key, text in self.read()["read"].items() if key.startswith(wb.BRIEF)]
        self.assertEqual(entries, ["The office.", "Not yet known: 1. Goals; 3. Scope"])

    def test_the_command_takes_the_results(self):
        self.statement("Photos may be stored for a week.")
        path = self.root / "results.json"
        wb.write_json(path, {"right": list(self.read()["read"])})
        code, result = self.cli("review", "checks", "--root", str(self.work.root), "--results", str(path))
        self.assertEqual((code, result["read"], result["correct"]), (0, {}, {}), result)

    def test_a_finding_and_a_choice_without_a_reason_are_read(self):
        finding = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "minor", "dimension": "evidence", "evidence": ["EVD-001"],
            "description": "Nobody named a limit for the photos.", "affectedArtifacts": [wb.BRIEF],
            "consequence": "The costs may be too high."})["id"]
        self.change(finding, firstSeen="C000")
        rule = self.point(("Keep it for the whole year", "Delete it", "Archive it"), title="How long photos stay")
        self.work.item(rule)["selection"] = {"option": self.work.item(rule)["options"][0], "by": PERSON,
                                             "at": "2026-01-16T08:00:00Z", "question": "Q-001"}
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.statement("Photos may be stored for a week.")
        read = self.read()["read"]
        self.assertIn("Nobody named a limit", read[finding])
        self.assertIn("Keep it for the whole year", read[rule])
        self.change(finding, disposition="resolved")
        self.assertNotIn(finding, self.read()["read"])

    def old_finding(self, severity="major"):
        """A finding about a diagram that was corrected after the last review of its cycle."""
        supply_views(self.work)
        diagram = self.work.items("DIA")[0]
        finding = wb.add_item_with_rules(self.work, "F", {
            "type": "DIAGRAM_NARRATIVE_MISMATCH", "severity": severity, "dimension": "consistency", "evidence": ["EVD-001"],
            "description": "The picture still shows the old way of the photos.", "affectedArtifacts": [diagram["source"]],
            "consequence": "Readers see the wrong way."})["id"]
        self.change(finding, firstSeen="C000")
        self.statement("Photos may be stored for a week.")
        self.all_right(finding)
        return finding, diagram["id"]

    def test_an_earlier_finding_that_is_done_is_closed_by_its_result(self):
        finding, diagram = self.old_finding()
        self.read(closed={finding: f"{diagram} shows the new way"})
        review = deliver_review(self.work)
        self.assertEqual((review["noLongerDetected"], review["resolutionRefs"]), ([finding], {finding: [diagram]}))
        self.assertNotIn(finding, review["findings"])
        self.assertEqual(wb.settle_findings(self.work)["autoResolved"], [finding])
        self.assertEqual(self.work.item(finding)["dispositionRef"], diagram)
        wb._review_snapshot(self.work, self.work.current_cycle())

    def test_an_earlier_finding_cannot_be_closed_by_an_unrelated_item(self):
        question = self.unlinked()
        finding, _ = self.old_finding()
        self.read(closed={finding: f"{question}: no longer open"})
        with self.assertRaisesRegex(wb.WorkbenchError, f"{finding}: unrelated resolving ID {question}"):
            wb.write_review(self.work, "full", None, wb.VERSION)

    def test_a_new_fact_closes_an_earlier_finding_also_next_to_another_id(self):
        question = self.unlinked()
        finding, _ = self.old_finding()
        fact = self.statement("The old way of the photos is gone.")
        self.all_right(finding)
        self.read(closed={finding: f"{fact}: done, see also {question}"})
        self.assertEqual(deliver_review(self.work)["noLongerDetected"], [finding])

    def test_a_person_still_confirms_a_blocking_one(self):
        finding, diagram = self.old_finding("blocking")
        self.read(closed={finding: f"{diagram} shows the new way"})
        self.assertIn(finding, deliver_review(self.work)["findings"])
        self.assertEqual(wb.settle_findings(self.work)["needsPerson"], [finding])
        self.assertEqual(self.work.item(finding)["disposition"], "open")

    def test_a_finding_about_a_diagram_is_closed_after_the_correction_in_the_same_cycle(self):
        finding, diagram = self.old_finding()
        self.change(finding, firstSeen=self.work.current_cycle())
        deliver_review(self.work)
        with self.assertRaisesRegex(wb.WorkbenchError, "verified change"):
            wb.write_review(self.work, "affected", None, wb.VERSION, [f"{finding}={diagram}"])
        source = self.work.path(self.work.item(diagram)["source"])
        source.write_text(source.read_text("utf-8") + "\n", "utf-8")
        self.assertEqual(deliver_review(self.work, "affected", [f"{finding}={diagram}"], prepare=False)["noLongerDetected"],
                         [finding])

    def test_a_question_about_something_forbidden_leaves_the_list(self):
        conflict = wb.add_item_with_rules(self.work, "CFL", {
            "topics": ["TOP-business"], "evidence": ["EVD-001", self.statement("The driver wants to keep the photos.")],
            "description": "May a driver keep the photos of the packages?", "status": "open"})["id"]
        self.all_right(conflict)
        self.assertIn(conflict, self.read(closed={conflict: f"{self.must}: not allowed"})["correct"])
        self.change(conflict, status="obsolete")
        self.assertEqual(self.read(), {"new": [], "read": {}, "correct": {}})
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if conflict in p], [])


class ResolvedFinding(ProjectCase):
    """A card about a finding that the last review no longer raises takes a plain yes."""

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.fid = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence",
            "description": "Permission unproven", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        deliver_review(self.work)

    def fix(self):
        disposition_card(self.work, self.fid, PERSON, 2)
        self.dispose("open")
        self.work.item("EVD-001")["confidence"] = "low"
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        deliver_review(self.work, "affected", [f"{self.fid}=EVD-001"])

    def dispose(self, action):
        return wb.dispose_finding(self.work, self.fid, action, PERSON, "Test only", None, "Service owner", "C002")

    def card(self, mark=True):
        card = wb.add_item_with_rules(self.work, "Q", {"variant": "finding-disposition", "ref": self.fid,
                                      "title": "Is it resolved?", "whyItMatters": "Delay"})["id"]
        if mark:
            wb.mark_asked(self.work, card)
        return card

    def shown(self, card):
        native = wb.render_card(self.work, self.work.item(card), "native")
        return [(option["label"], option["description"]) for option in native["options"][1:4]]

    def test_the_card_offers_yes_no_and_later(self):
        self.fix()
        self.assertEqual(self.shown(self.card()), [
            ("Yes, it's resolved", "Close it under your name."), ("No, fix it now", "Route the fix and re-review."),
            ("Defer to next cycle with owner", "Keep an owner and due date for follow-up.")])
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "variant" in p], [])

    def test_each_answer_does_what_it_says(self):
        self.fix()
        for choice, text, action in ((2, None, "resolved"), (3, None, "open"), (4, None, "deferred"),
                                     *((6, words, "resolved") for words in (
                                         "Yes", "Yes, it is resolved", "It's resolved.", f"Confirm resolved {self.fid}",
                                         f"Yes, {self.fid} is resolved", "Yes, that has been resolved"))):
            with self.subTest(choice=choice, text=text):
                self.work.item(self.fid).update(disposition="open")
                card = disposition_card(self.work, self.fid, PERSON, choice, text=text)
                for other in {"resolved", "open", "deferred", "accepted-risk"} - {action}:
                    with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
                        self.dispose(other)
                result = self.dispose(action)
                self.assertEqual((result["disposition"], result["approval"]["by"], result["approval"]["question"]),
                                 (action, PERSON, card["id"]))
                self.assertEqual(wb._check_cp6(self.work, self.work.cycle_record("C001")), [])

    def test_a_finding_that_is_still_there_is_not_closed_by_a_yes(self):
        card = self.card()
        labels = [label for label, _ in self.shown(card)]
        self.assertEqual(labels, [label for _, label in wb.VARIANTS["finding-disposition"]])
        wb.apply_answer(self.work, card, 6, "Yes, it's resolved", PERSON, "direct", response_source="human")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose("resolved")

    def test_a_yes_about_another_finding_or_with_doubt_closes_nothing(self):
        self.fix()
        for words in ("confirm resolved f-009", "Yes, F-009 is resolved", "Yes, but not in the test system", "It isn't resolved"):
            with self.subTest(words):
                disposition_card(self.work, self.fid, PERSON, 6, text=words)
                with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
                    self.dispose("resolved")

    def test_a_skipped_card_can_be_reopened(self):
        self.fix()
        card = disposition_card(self.work, self.fid, PERSON, None)
        again = wb.reopen_gate(self.work, card["id"])["id"]
        wb.mark_asked(self.work, again)
        self.assertEqual(self.shown(again)[0][0], "Yes, it's resolved")

    def test_a_card_from_before_the_review_gets_the_answers_for_it(self):
        disposition_card(self.work, self.fid, PERSON, 2)
        self.dispose("open")
        waiting = self.card(mark=False)
        self.work.item("EVD-001")["confidence"] = "low"
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        deliver_review(self.work, "affected", [f"{self.fid}=EVD-001"])
        wb.mark_asked(self.work, waiting)
        self.assertEqual(self.shown(waiting)[0][0], "Yes, it's resolved")

    def test_a_test_agents_no_routes_the_fix_and_its_yes_does_not(self):
        self.fix()
        for choice, routed in ((2, []), (3, [self.fid])):
            with self.subTest(choice):
                disposition_card(self.work, self.fid, PERSON, choice, source="scripted")
                self.assertEqual(wb._check_cp6(self.work, self.work.cycle_record("C001")), routed)


class ExampleStates(ExampleCase):
    """An example fails when a decision is final too early, or provisional for no reason."""

    PLATFORMS = ("Microsoft Foundry", "Own model hosting on Azure", "Copilot Studio")

    def check(self, name):
        return next(c for c in golden.read(name, "expected.json")["afterCycle"] if c["check"] == "technology-decisions")

    def result(self, name="claims-check"):
        self.fresh()
        return golden._check(self.check(name), self.work, "C001")

    def begin(self, name="claims-check"):
        self.open(name)
        self.answer(name, waited_for=False)
        wb.technical_round(self.work, "start", PERSON, None)

    def platform(self, *questions, names=PLATFORMS, title="AI platform"):
        """The decision of the example, provisional if a question is given."""
        points = self.work.items("DP")
        dp = points[0]["id"] if points else self.point(names, title=title, kind="technology")
        self.advise(dp, conditional=bool(questions), conditions=list(questions))
        self.assertEqual(self.decide(dp)[0], 0)

    def model_question(self, title="Which model did the supervisor approve?"):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L1", "title": title,
            "whyItMatters": "Test.", "audience": "customer",
            "verifyWith": {"stakeholderRole": "Security officer", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in ("One of ours", "One of a provider", "None yet")]})["id"]

    def test_claims_check_waits_for_the_approved_model(self):
        self.begin()
        question = self.model_question()
        self.platform(question)
        ok, detail = self.result()
        self.assertFalse(ok, "nobody was asked")
        self.assertIn(question, detail)
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, 1, None, PERSON, response_source="human")
        ok, detail = self.result()
        self.assertTrue(ok, detail)
        wb.apply_answer(self.work, question, 6, "GPT-5.5, processed inside the EU", PERSON, "direct", from_request=True,
                        response_source="human")
        self.assertFalse(self.result()[0], "the fact is there, so the decision has to follow")
        self.platform()
        ok, detail = self.result()
        self.assertTrue(ok, detail)

    def test_a_final_decision_without_the_fact_fails(self):
        self.begin()
        self.platform(title="Claims processing technology")
        ok, detail = self.result()
        self.assertFalse(ok, "the general rule for the model isn't the approved model")
        self.assertIn("is final", detail)

    def test_asking_about_a_different_fact_does_not_verify_the_platform(self):
        self.begin()
        question = self.model_question("Who maintains the model?")
        self.platform(question)
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, 1, None, PERSON, response_source="human")
        ok, detail = self.result()
        self.assertFalse(ok, detail)
        self.assertIn(f"waits for ['{question}'], not the expected fact", detail)

    def test_a_further_decision_may_wait_for_a_question_that_was_asked(self):
        self.begin()
        model, foundation = self.model_question(), self.model_question("Is there a prepared foundation?")
        self.platform(model)
        runtime = self.point()
        self.advise(runtime, conditional=True, conditions=[foundation])
        self.assertEqual(self.decide(runtime)[0], 0)
        for question, expected in ((model, False), (foundation, True)):
            wb.mark_asked(self.work, question)
            wb.apply_answer(self.work, question, 1, None, PERSON, response_source="human")
            ok, detail = self.result()
            self.assertEqual(ok, expected, detail)

    def test_the_expected_decision_cannot_also_wait_for_an_unrelated_fact(self):
        self.begin()
        model, foundation = self.model_question(), self.model_question("Is there a prepared foundation?")
        self.platform(model, foundation)
        for question in (model, foundation):
            wb.mark_asked(self.work, question)
            wb.apply_answer(self.work, question, 1, None, PERSON, response_source="human")
        ok, detail = self.result()
        self.assertFalse(ok, "asking about both facts does not justify an extra dependency")
        self.assertIn(foundation, detail)

    def test_the_person_may_stop_before_the_question(self):
        self.begin()
        self.platform(self.model_question())
        wb.stop_clarification(self.work, "person-stopped", PERSON)
        ok, detail = self.result()
        self.assertTrue(ok, detail)

    def test_the_other_examples_wait_for_nothing(self):
        self.begin("service-desk")
        question = self.model_question()
        self.platform(question, names=("Copilot Studio", "Microsoft Foundry", "Agent in Microsoft 365 Copilot"))
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, 1, None, PERSON, response_source="human")
        self.assertFalse(self.result("service-desk")[0])
        for name in golden.TECHNOLOGY_EXAMPLES:
            self.assertEqual("waitsFor" in self.check(name), name == "claims-check")

    def test_only_the_fact_sheet_has_the_words_that_are_waited_for(self):
        words = self.check("claims-check")["waitsFor"]["AI platform"]
        folder = golden.golden_dir("claims-check")
        self.assertIn(words, (folder / "facts.md").read_text("utf-8"))
        for path in [folder / "seed.json", folder / "README.md", *(folder / "inputs").iterdir()]:
            self.assertNotIn(words, path.read_text("utf-8"), path.name)

    def test_a_direction_is_recognized_in_its_new_form(self):
        self.open("sparse-first-call")
        brief = self.work.path(wb.BRIEF)
        text = brief.read_text("utf-8")
        for line in ("Provisional, no decision yet: Copilot Studio", "**Provisional, no decision yet: Copilot Studio**"):
            wb.write_text(brief, f"{text}\n{line}\n")
            self.assertIn("Copilot Studio", golden._chosen_technologies(self.work, "C001")[0][0])


class SkillTexts(unittest.TestCase):
    """No text demands what the helper no longer needs."""

    def test_the_texts_fit_the_helper(self):
        skills = golden.WORKBENCH_ROOT / "skills"
        for path in sorted(skills.rglob("*.md")):
            text = " ".join(path.read_text("utf-8").split())
            for phrase in ("Confirm resolved", "outcome page.**", "content reviewed by"):
                self.assertFalse(phrase in text, f"{path.relative_to(skills)}: {phrase}")
        rule = (skills / "_shared/technology-decisions.md").read_text("utf-8")
        for marker in (wb.DIRECTION, wb.DIRECTION_START, wb.DIRECTION_END):
            self.assertIn(marker, rule)
        for name in ("_shared/technology-decisions.md", "arch-orchestrator/SKILL.md"):
            self.assertIn("`ask`", (skills / name).read_text("utf-8"), name)


if __name__ == "__main__":
    unittest.main()
