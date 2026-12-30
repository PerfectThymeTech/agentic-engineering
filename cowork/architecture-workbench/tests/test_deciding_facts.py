"""Every fact that decides a technology is known, asked or named before a round ends (#512)."""

from __future__ import annotations

import re
import unittest
from unittest import mock

import golden
from support import wb
from test_missing_facts import MissingCase
from test_technology_decisions import PERSON, REASON

LIST = golden.WORKBENCH_ROOT / "skills" / "_shared" / "technology-decisions.md"
MODEL = "Which AI model did the supervisor approve, and for which region?"


class DecidingCase(MissingCase):
    """A round about technologies, in a project without a recorded decision."""

    def question(self, title, code=None, **extra):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L1", "title": title, "whyItMatters": "Test.", "audience": "customer",
            "verifyWith": {"stakeholderRole": "Security officer", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in ("First", "Second", "Third")], **({"decides": code} if code else {}),
            **extra})["id"]

    def lead(self, title, code=None, **extra):
        return self.question(title, code, audience="technical-lead", **extra)

    def helper(self, *args):
        result = self.cli("question", args[0], "--root", str(self.work.root), *args[1:])
        self.fresh()
        return result

    def ok(self, *args):
        code, result = self.helper(*args)
        self.assertEqual(code, 0, result)
        return result

    def refuse(self, expected, *args):
        code, result = self.helper(*args)
        self.assertNotEqual(code, 0, result)
        self.assertRegex(str(result), expected)

    def start(self, *decisions, known=()):
        flags = [part for decision in decisions for part in ("--decision", decision)]
        return self.ok("start", *flags, *(part for pair in known for part in ("--known", pair)))

    def answer(self, question, choice="2", *extra):
        self.ok("card", "--id", question, "--mark-asked")
        return self.ok("answer", "--id", question, "--choice", choice, "--by", PERSON, "--response-source", "human", *extra)

    def states(self, technology="AI platform"):
        return wb._fact_states(self.work, self.work.cycle_record("C001")).get(technology, {})

    def state(self, code):
        return next(states[code]["state"] for states in
                    wb._fact_states(self.work, self.work.cycle_record("C001")).values() if code in states)

    def known(self, *codes):
        evidence = self.statement()
        return [f"{code}={evidence}" for code in codes]

    AI = ("QB-AI-01", "QB-USR-01", "QB-USR-03", "QB-AI-12", "QB-AI-04", "QB-DLV-06")

    def all_but(self, *codes, technology="AI platform"):
        return self.known(*(code for code in wb.DECIDING_FACTS[technology] if code not in codes))


class WhatDecides(DecidingCase):
    def test_the_helper_and_the_shared_list_name_the_same_facts(self):
        text = LIST.read_text("utf-8")
        for technology, facts in wb.DECIDING_FACTS.items():
            with self.subTest(technology):
                section = re.search(rf"(?ms)^## {technology}\n(.*?)(?=^## |\Z)", text)[1]
                table = section[section.index("| # | Candidate | Ruled out by"):]
                self.assertEqual(set(facts), set(re.findall(r"QB-[A-Z]+-\d+", table)))
                self.assertTrue(all(words and role for words, role in facts.values()))

    def test_the_start_of_a_round_states_what_it_is_about(self):
        path = self.work.path("11-Cycle-History/C001/cycle.json")
        before, web = path.read_bytes(), self.research("supported")
        opinion = self.statement(statementType="opinion")
        for expected, args in (("--decision", ()), ("Platform is none of", ("--decision", "Platform")),
                               ("none", ("--decision", "none", "--decision", "Runtime")),
                               ("QB-XX-01", ("--decision", "Runtime", "--known", "QB-XX-01=EVD-001")),
                               ("CODE=ID", ("--decision", "Runtime", "--known", "QB-DLV-06")),
                               ("EVD-999", ("--decision", "Runtime", "--known", "QB-DLV-06=EVD-999")),
                               (opinion, ("--decision", "Runtime", "--known", f"QB-DLV-06={opinion}")),
                               (web, ("--decision", "Runtime", "--known", f"QB-DLV-06={web}"))):
            with self.subTest(args):
                self.refuse(expected, "start", *args)
                self.assertEqual(path.read_bytes(), before)
        self.start("none")
        self.assertEqual(self.work.cycle_record("C001")["technicalRounds"]["decisions"], [])
        self.assertEqual(self.states(), {})

    def test_each_fact_has_one_state(self):
        self.start("AI platform", known=self.known("QB-USR-01", "QB-DLV-06"))
        self.assertEqual(self.state("QB-USR-01"), "known")
        self.assertEqual(self.state("QB-AI-12"), "no question")
        steps = self.question("How predictable are the steps?", "QB-AI-12")
        self.assertEqual(self.state("QB-AI-12"), "open")
        self.answer(steps)
        self.assertEqual(self.state("QB-AI-12"), "known")
        self.answer(self.question(MODEL, "QB-AI-04"), "1")
        self.assertEqual(self.state("QB-AI-04"), "asked")
        self.question("Who writes the software?", "QB-DLV-06")
        self.assertEqual(self.state("QB-DLV-06"), "open", "a source next to a question that nobody was asked")
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_a_follow_up_and_an_outdated_answer(self):
        self.start("AI platform")
        where = self.question("Where do people work?", "QB-USR-03")
        self.answer(where, "6", "--text", "The clerks in a portal", "--classification", "partial")
        rest = self.question("Where do the customers work?")
        self.ok("follow-up", "--id", where, "--follow-up", rest)
        self.assertEqual(self.state("QB-USR-03"), "open")
        self.answer(where_now := rest, "1")
        self.assertEqual(self.state("QB-USR-03"), "asked", where_now)
        steps = self.lead("How predictable are the steps?", "QB-AI-12")
        self.answer(steps, "1")
        self.ok("follow-up", "--id", steps, "--follow-up", self.question("How predictable is each case?"))
        self.assertEqual(self.state("QB-AI-12"), "asked", "handed over after an answer that settles nothing")
        fixed, evidence = self.question("Are fixed rules enough?", "QB-AI-01"), self.statement("It judges photos.")
        self.assertEqual(self.from_file(fixed, evidence)[0], 0)
        self.assertEqual(self.state("QB-AI-01"), "known")
        self.change(evidence, freshness="possibly-stale")
        self.assertEqual(self.state("QB-AI-01"), "open")

    def test_only_a_final_decision_or_no_ai_releases_the_facts(self):
        self.start("Runtime", "AI platform")
        self.assertEqual(set(self.states("Runtime")), {"QB-INT-11", "QB-DLV-13", "QB-DLV-10", "QB-DLV-06"})
        dp, missing = self.point(technology="Runtime"), self.unlinked()
        self.assertTrue(self.states("Runtime"), "nothing is decided yet")
        self.routes(dp, missing, other=missing)
        self.decided(dp)
        self.assertTrue(self.states("Runtime"), "provisional")
        self.advise(dp)
        self.decided(dp, REASON + f"\n\nCheck before acceptance:\n- the steps ({missing})")
        self.assertEqual(self.states("Runtime"), {})
        self.assertEqual(set(self.states()), set(self.AI))
        wb.set_depth(self.work, "TOP-ai", None, False, [self.statement()], "Fixed rules are enough")
        self.assertEqual(self.states(), {})

    def test_a_decision_during_the_round_says_which_technology_it_settles(self):
        self.start("Runtime")
        with self.assertRaisesRegex(wb.WorkbenchError, "technology"):
            self.point()
        self.point(technology="other")
        self.point(("Keep it", "Delete it", "Archive it"), title="Retention")

    def test_a_saved_round_without_the_new_fields_stays_as_it_is(self):
        self.start("none")
        entry = self.work.cycle_record("C001")
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        entry = self.project.cycle_record("C001")
        del entry["technicalRounds"]["decisions"]
        self.project.save_cycle_record(entry)
        saved = self.project.path("11-Cycle-History/C001/cycle.json").read_bytes()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.save()
        self.assertEqual(self.project.path("11-Cycle-History/C001/cycle.json").read_bytes(), saved)


class TheRound(DecidingCase):
    """What decides is asked first, and the round doesn't end without it."""

    def live_run(self):
        """The questions of claims-check in the live run, two of them after the answers of the notes."""
        date, sign_in = self.lead("Is there a fixed date?"), self.lead("Which sign-in do clerks use?")
        model = self.question(MODEL, "QB-AI-04")
        return date, sign_in, model

    def next(self):
        return [entry["id"] for entry in self.ok("next")["ask"]]

    def ready(self, **stage):
        try:
            wb._preflight(self.project, self.work, "C001", **(stage or {"before_review": True}))
        except wb.WorkbenchError as exc:
            return str(exc)
        return ""

    def test_the_questions_of_the_live_run(self):
        date, sign_in, model = self.live_run()
        started = self.start("AI platform", known=self.all_but("QB-AI-04", "QB-AI-12"))
        self.assertEqual(started["factsWithoutQuestion"], ["QB-AI-12 (how predictable the steps are)"])
        self.assertEqual(self.next(), [model])
        self.refuse("eligible", "card", "--id", date, "--mark-asked")
        self.answer(model, "1")
        batch = self.ok("next")
        self.assertEqual((batch["ask"], batch["roundState"]), ([], "active"))
        self.assertRegex(batch["next"], "decides.*QB-AI-12")
        self.refuse("QB-AI-12 .how predictable the steps are", "stop", "--reason", "no-blocking-questions")
        self.assertNotIn("no further question", wb.question_budget(self.work)["statement"])
        self.assertIn("QB-AI-12", self.ready())
        self.answer(self.question("How predictable are the steps?", "QB-AI-12"), "1")
        self.assertEqual(self.next(), [date])
        self.answer(date)
        self.answer(sign_in)
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if "round" in p or "live reason" in p], [])
        self.assertNotIn("QB-", self.ready())

    def test_the_whole_way_after_a_full_round_that_ended_by_itself(self):
        self.start("AI platform", known=self.all_but("QB-AI-12", "QB-USR-03"))
        where = self.question("Where do people work?", "QB-USR-03")
        steps = self.lead("How predictable are the steps?", "QB-AI-12")
        self.answer(where)
        self.answer(steps)
        for number in range(3):
            self.answer(self.lead(f"What about part {number}?"))
        self.ok("stop", "--reason", "no-blocking-questions")
        evidence = self.work.cycle_record("C001")["technicalRounds"]["known"]["QB-DLV-06"]
        self.change(evidence, freshness="possibly-stale")
        budget = self.ok("budget")
        self.assertEqual((budget["roundState"], budget["stopReason"]), ("decision", None))
        self.assertEqual(self.next(), [])
        self.assertEqual(wb.round_summary(self.work, "unverified")["decision"]["options"], ["Stop", "Continue"])
        self.ok("continue", "--by", PERSON)
        self.assertRegex(self.ok("next")["next"], "QB-DLV-06")
        self.change(evidence, freshness="current")
        self.change(evidence, freshness="possibly-stale")
        for code in [text.split()[0] for text in self.ok("budget")["factsWithoutQuestion"]]:
            question = self.question(f"What about {wb.DECIDING_FACTS['AI platform'][code][0]}?", code)
            self.assertIn(question, self.ok("next")["deciding"])
            self.answer(question)
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if "round" in p], [])

    def test_only_the_persons_stop_ends_it_early(self):
        self.live_run()
        self.start("AI platform")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.assertEqual((self.next(), wb.question_budget(self.work)["factsWithoutQuestion"]), ([], []))
        self.save()

    def test_a_round_about_nothing_and_a_draft_that_does_not_say_it(self):
        date = self.lead("Is there a fixed date?")
        self.start("none")
        self.assertEqual(self.next(), [date])
        self.answer(date)
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertNotIn("decisions", self.ready())
        entry = self.work.cycle_record("C001")
        del entry["technicalRounds"]["decisions"]
        self.work.save_cycle_record(entry)
        self.assertIn("technicalRounds.decisions", self.ready())

    def test_nothing_is_offered_after_the_last_review(self):
        self.lead("Is there a fixed date?")
        self.start("none")
        with mock.patch.object(wb, "review_iterations", return_value=3), mock.patch.object(wb, "review_limit", return_value=3):
            batch = wb.next_batch(self.work)
        self.assertEqual(batch["ask"], [])
        self.assertIn("next cycle", batch["next"])
        self.assertEqual(len(wb.next_batch(self.work)["ask"]), 1)

    def test_a_provisional_decision_does_not_hide_other_facts(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", "QB-DLV-10", technology="Runtime"))
        dp, network = self.point(technology="Runtime"), self.question("Must the network be closed?", "QB-DLV-13")
        self.routes(dp, network, other=network)
        self.assertEqual(self.decided(dp)["ask"], [network])
        self.answer(network, "1")
        self.assertRegex(self.ok("next")["next"], "QB-DLV-10")


if __name__ == "__main__":
    unittest.main()
