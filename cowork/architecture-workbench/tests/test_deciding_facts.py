"""Every fact that decides a technology is known, asked or named before a round ends (#512)."""

from __future__ import annotations

import argparse
import re
import unittest
from unittest import mock

import golden
from support import wb
from test_missing_facts import MissingCase
from test_technology_decisions import PERSON, REASON

LIST = golden.WORKBENCH_ROOT / "skills" / "_shared" / "technology-decisions.md"
MODEL = "Which AI model did the supervisor approve, and for which region?"


class SkillTexts(unittest.TestCase):
    """The commands in the skills are the helper's own."""

    def test_the_commands_exist(self):
        commands = next(a for a in wb.build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices
        known = {name: {o for action in commands[name]._actions for o in action.option_strings}
                 for name in ("question", "depth", "option")}
        seen = set()
        for path in sorted((golden.WORKBENCH_ROOT / "skills").rglob("*.md")):
            for text in re.findall(r"`([^`]+)`", path.read_text("utf-8")):
                name, *words = text.replace("workbench.py ", "").split() or [""]
                if name in known:
                    used = {word for word in words if word.startswith("--")}
                    self.assertLessEqual(used, known[name], f"{path.name}: {text}")
                    seen |= used
        self.assertLessEqual({"--decision", "--known", "--applies"}, seen)

    def test_the_skills_name_the_new_fields(self):
        for name, words in (("arch-clarify/SKILL.md", ("`decides`", "`factsWithoutQuestion`", "`decisions`", "`known`")),
                            ("arch-options/SKILL.md", ("`technology`", *(f"`{name}`" for name in wb.DECIDING_FACTS)))):
            text = (golden.WORKBENCH_ROOT / "skills" / name).read_text("utf-8")
            self.assertEqual([word for word in words if word not in text], [], name)
            self.assertFalse(re.search(r'--decision "?AI platform|--known QB-', text), f"{name}: the example isn't a placeholder")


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

    def brief(self):
        wb.render_handoff(self.work)
        text = self.work.path(wb.BRIEF).read_text("utf-8")
        return text.partition("## 4. Solution strategy\n")[2].partition("\n## 5.")[0]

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
                before = re.search(r"(?ms)^## Before a decision is accepted\n(.*?)(?=^## |\Z)", text)[1]
                also = {re.search(r"QB-[A-Z]+-\d+", row)[0] for row in before.splitlines()
                        if row.startswith("| ") and technology in row}
                self.assertEqual(set(facts), set(re.findall(r"QB-[A-Z]+-\d+", table)) | also)
                self.assertEqual(also, set(facts) & set(wb.BEFORE_ACCEPTANCE))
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
        self.assertEqual(set(self.states("Runtime")), {"QB-INT-11", "QB-DLV-10", "QB-DLV-06", "QB-CST-03", "QB-OPS-01"})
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
        self.assertRegex(batch["next"], "QB-AI-12.*--known.*`decides`")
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
        self.start("Runtime", known=self.all_but("QB-DLV-13", "QB-INT-11", technology="Runtime"))
        dp, network = self.point(technology="Runtime"), self.question("Must the network be closed?", "QB-DLV-13")
        self.routes(dp, network, other=network)
        self.assertEqual(self.decided(dp)["ask"], [network])
        self.answer(network, "1")
        self.assertRegex(self.ok("next")["next"], "QB-INT-11")


class FromTheReview(DecidingCase):
    """Dead ends and gaps that a review of the implementation found."""

    def close(self, topic, *basis, note=None):
        return self.cli("depth", "--root", str(self.work.root), "--topic", topic, "--applies", "no",
                        *(part for ref in basis for part in ("--basis", ref)), *(("--note", note) if note else ()))

    def test_a_closed_topic_does_not_block_a_fact_that_decides(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", technology="Runtime"))
        self.assertEqual(self.close("TOP-platform", self.statement(), note="No Azure resources")[0], 0)
        self.fresh()
        with self.assertRaisesRegex(wb.WorkbenchError, "closed"):
            self.lead("Which region?", topic="TOP-platform")
        network = self.question("Must the network be closed?", "QB-DLV-13", topic="TOP-platform", depthLevel="L2")
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [network])
        self.answer(network)
        self.assertEqual(self.state("QB-DLV-13"), "known")
        self.assertIs(self.work.depth_map()["TOP-platform"]["applies"], False)
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()

    def test_no_ai_needs_its_own_reason(self):
        self.start("AI platform")
        evidence = self.statement()
        wb.set_depth(self.work, "TOP-ai", "L1", None, [evidence], "The email asks for an AI assistant")
        code, result = self.close("TOP-ai", evidence)
        self.assertNotEqual(code, 0)
        self.assertIn("--note", str(result))
        code, result = self.close("TOP-ai", note="Fixed rules are enough")
        self.assertNotEqual(code, 0, "no source")
        self.assertIn("--basis", str(result))
        self.fresh()
        self.assertIsNot(self.work.depth_map()["TOP-ai"]["applies"], False)
        check = {"check": "deciding-facts", "value": ["AI platform"]}
        for fields in ({"note": ""}, {"note": "Fixed rules are enough", "basis": []}):
            self.change("TOP-ai", applies=False, level="L0", **fields)
            wb.render_handoff(self.work)
            self.assertEqual(golden._check(check, self.work, "C001"), (False, "no AI, without a reason and its source"))

    def test_the_cards_name_what_a_provisional_technology_waits_for(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", technology="Runtime"))
        dp, network = self.point(technology="Runtime"), self.question("Must the network be closed?", "QB-DLV-13")
        self.routes(dp, network, other=network)
        self.decided(dp)
        self.answer(network, "1")
        for number in range(4):
            self.answer(self.lead(f"What about part {number}?"))
        self.lead("Is there a fixed date?")
        card = wb.round_summary(self.work, "unverified")["decision"]
        for text in (card["message"], wb.short_summary(self.work)):
            self.assertIn("Runtime is provisional", text)
        self.assertIn("1 provisional decision", card["question"])
        self.assertIn("- Runtime (whether the network must be closed: Security officer)", card["details"])
        self.assertEqual(card["details"].count("the network"), 1)
        self.assertNotIn("Also open", "".join(wb.undecided_text(self.work)), "its own block has it")

    def test_a_later_cycle_says_which_technology_it_settles(self):
        self.start("Runtime", known=self.all_but(technology="Runtime"))
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.fresh()
        with self.assertRaisesRegex(wb.WorkbenchError, "technology"):
            self.point()

    def test_an_unprompted_guess_is_no_answer_to_a_deciding_fact(self):
        for flags in (("--choice", "2", "--response-source", "delegated"),
                      ("--choice", "6", "--text", "Maybe fixed", "--classification", "assumption", "--response-source", "human")):
            with self.subTest(flags):
                if "technicalRounds" not in self.work.cycle_record("C001"):
                    self.start("AI platform", known=self.all_but("QB-AI-12"))
                steps = self.question(f"How predictable are the steps {flags[1]}?", "QB-AI-12")
                self.ok("answer", "--id", steps, "--by", PERSON, "--from-request", *flags)
                self.assertEqual(self.state("QB-AI-12"), "open")
                self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [steps])
                self.answer(steps, "1")
                self.assertEqual(self.state("QB-AI-12"), "asked")

    def test_a_pending_card_comes_back_after_a_resume(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", technology="Runtime"))
        network = self.question("Must the network be closed?", "QB-DLV-13", topic="TOP-platform", depthLevel="L3")
        self.ok("card", "--id", network, "--mark-asked")
        for topic_closed in (False, True):
            if topic_closed:
                self.assertEqual(self.close("TOP-platform", self.statement(), note="No Azure resources")[0], 0)
            self.fresh()
            batch = self.ok("next")
            self.assertEqual(([entry["id"] for entry in batch["ask"]], batch["pending"]), ([network], [network]))
        self.ok("answer", "--id", network, "--choice", "1", "--by", PERSON)
        self.assertEqual(self.state("QB-DLV-13"), "asked")

    def test_a_wrong_code_and_an_existing_question(self):
        self.start("AI platform", known=self.all_but("QB-DLV-06"))
        with self.assertRaisesRegex(wb.WorkbenchError, "QB-AI-21"):
            self.question("Which skills does the team have?", "QB-AI-21")
        with self.assertRaisesRegex(wb.WorkbenchError, "checkpoint"):
            wb.add_item_with_rules(self.work, "Q", {
                "variant": "spike", "topic": "TOP-business", "depthLevel": "L0", "title": "Do we need an experiment?",
                "whyItMatters": "Test.", "decides": "QB-DLV-06"})
        old = self.question("Which skills does the team have?")
        with self.assertRaisesRegex(wb.WorkbenchError, f"{old}.*question follow-up"):
            self.question("Which skills does the team have?", "QB-DLV-06")
        self.ok("follow-up", "--id", old, "--follow-up", self.question("Who maintains it, with which skills?", "QB-DLV-06"))
        self.assertEqual(self.state("QB-DLV-06"), "open")

    def test_no_warning_about_the_depth_of_a_question_that_comes_next(self):
        self.start("AI platform", known=self.all_but("QB-DLV-06"))
        for code, warned in (("QB-DLV-06", False), (None, True)):
            result = wb.add_item_with_rules(self.work, "Q", {
                "topic": "TOP-operations", "depthLevel": "L3", "title": f"Who maintains it, {code}?", "whyItMatters": "Test.",
                "audience": "customer", "forward": [{"label": x} for x in "ABC"], **({"decides": code} if code else {})})
            self.assertEqual(any("won't be asked" in text for text in result["warnings"]), warned)


class OnlyWhatChangesSomething(DecidingCase):
    """Issue #573: superfluous questions came, while licences, owner and time limit for data weren't asked."""

    NOTES = {"list": "All loans are in one Microsoft List with member, tool, due date and returned yes or no.",
             "daily": "It's enough if a reminder goes out once a day.",
             "none": "There is no Azure subscription, and nothing else has to be connected."}
    ALL = ("Runtime", "Data store", "Integration")

    def left(self):
        return [text.split()[0] for text in self.ok("budget")["factsWithoutQuestion"]]

    def test_the_example_of_the_live_run_gets_the_questions_that_matter(self):
        notes = {name: self.statement(text) for name, text in self.NOTES.items()}
        self.start(*self.ALL, known=[f"QB-DLV-10={notes['none']}", f"QB-INT-04={notes['list']}", f"QB-INT-03={notes['daily']}"])
        asked = []
        for _ in range(12):
            batch = self.ok("next")
            if not batch["factsWithoutQuestion"]:
                break
            code = batch["factsWithoutQuestion"][0].split()[0]
            asked.append(code)
            self.answer(self.lead(f"What about {code}?", code))
            if self.ok("next")["roundState"] == "decision":
                self.ok("continue", "--by", PERSON)
        self.assertEqual(sorted(asked), ["QB-CST-03", "QB-DAT-01", "QB-DAT-06", "QB-DAT-11", "QB-DLV-06", "QB-INT-11", "QB-OPS-01"])
        self.assertLessEqual(len(asked), 7, "the live run asked seven on cards")
        self.ok("stop", "--reason", "no-blocking-questions")

    def test_the_network_needs_an_azure_foundation_or_a_source_about_it(self):
        self.start("Runtime")
        self.assertNotIn("QB-DLV-13", self.left(), "nobody knows yet whether there is a foundation")
        foundation = self.statement("Yes, a landing zone in Azure run by the platform team")
        self.ok("next", "--known", f"QB-DLV-10={foundation}")
        for text, needed in (("The platform team runs a landing zone.", True), ("No", False),
                             ("No, nothing", False), ("No Azure at all", False), ("We don't use Azure today.", False),
                             ("The library uses nothing in Azure.", False), ("Azure isn't used here", False),
                             ("Not applicable (no Azure resources)", False), ("No AWS, only Azure", True),
                             ("Partially: subscriptions exist without consistent guardrails", True),
                             ("There is no Azure policy yet, only a subscription.", True),
                             ("No guardrails yet, but two subscriptions exist", True),
                             ("No, but we have two Azure subscriptions that the solution can use.", True),
                             ("We don't host anything outside Azure.", True),
                             ("No separate Azure subscription is needed; the platform team gives us one.", True),
                             ("We don't know yet which Azure subscription we get.", True),
                             ("There is no Azure yet.", False), ("We have no Azure tenant.", False),
                             ("There is no Azure subscription, and nothing else has to be connected.", False)):
            with self.subTest(text):
                self.change(foundation, statement=text)
                self.assertEqual("QB-DLV-13" in self.left(), needed)
                self.assertEqual("QB-DLV-13" in wb._pointless(self.work), not needed)
        self.change(foundation, statement="No Azure at all")
        with self.assertRaisesRegex(wb.WorkbenchError, "QB-DLV-13.*Azure foundation"):
            self.lead("Must the network be closed?", "QB-DLV-13")
        rule = self.statement("Replaced below.")
        for text, names in (("The application must not be reachable from the internet.", True), ("The network must be closed.", True),
                            ("Services may only be reached from the corporate network.", True), ("Public endpoints are forbidden.", True),
                            ("Private Link is mandatory.", True), ("All traffic must stay within the virtual network.", True),
                            ("The library is a network of volunteers. Members must return tools on time.", False),
                            ("Members find the club on the internet.", False),
                            ("No connection may run over the public internet.", True)):
            with self.subTest(text):
                self.change(rule, statement=text)
                self.assertEqual("QB-DLV-13" in self.left(), names)
        self.conflict(rule, self.statement("Any connection is fine."))
        self.assertIn("QB-DLV-13", self.left(), "a contested rule")
        self.change(rule, freshness="possibly-stale")
        self.assertNotIn("QB-DLV-13", self.left())

    def test_the_answer_on_a_card_decides_about_the_network_too(self):
        self.start("Runtime")
        cards = [self.lead(f"Which Azure foundation exists, {label}?", forward=[{"label": x} for x in (label, "B", "C")])
                 for label in ("No Azure at all", "A landing zone")]
        for card, needed in zip(cards, (False, True)):
            self.change(card, decides="QB-DLV-10")
            self.answer(card)
            self.assertEqual("QB-DLV-13" in self.left(), needed)
            self.change(card, decides=None)

    def test_a_network_question_from_before_the_round_is_not_asked_without_azure(self):
        network, date = self.lead("Must the network be closed?", "QB-DLV-13"), self.lead("Is there a fixed date?")
        nothing = self.statement(self.NOTES["none"])
        self.start("Runtime", known=[*self.all_but("QB-DLV-10", "QB-DLV-13", technology="Runtime"), f"QB-DLV-10={nothing}"])
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [date])
        self.refuse("eligible", "card", "--id", network, "--mark-asked")

    def test_existing_questions_wait_for_their_prerequisites(self):
        cases = (("Runtime", "QB-DLV-13", "QB-DLV-10", "The organization has an Azure landing zone."),
                 ("Data store", "QB-DAT-06", "QB-DAT-01", "The solution stores its own data about members."))
        cards = {code: self.lead(f"What about {code}?", code) for _, code, _, _ in cases}
        # Also cover a queued lead card when the round has no missing fact in scope.
        self.assertEqual(wb._lead_questions_left(self.work, "C001", sparse=True), [])
        self.start(*(technology for technology, _, _, _ in cases))
        for _, code, prerequisite, text in cases:
            with self.subTest(code):
                batch = self.ok("next")
                self.assertNotIn(cards[code], batch["deciding"])
                self.assertNotIn(cards[code], [entry["id"] for entry in batch["ask"]])
                batch = self.ok("next", "--known", f"{prerequisite}={self.statement(text)}")
                self.assertIn(cards[code], batch["deciding"])

    def test_retention_is_not_requested_or_reported_for_read_only_data(self):
        limit = self.lead("How long does it keep the member records?", "QB-DAT-06")
        basis = self.statement("The solution only reads existing data in place.")
        known = self.all_but("QB-DAT-01", "QB-DAT-06", technology="Data store")
        self.start("Data store", known=[f"QB-DAT-01={basis}", *known])
        batch = self.ok("next")
        self.assertNotIn(limit, batch["deciding"])
        self.assertEqual(batch["ask"], [])
        self.assertNotIn("QB-DAT-06", self.left())
        self.assertNotIn("member records", wb.open_points(self.work) + self.brief())
        with self.assertRaisesRegex(wb.WorkbenchError, "QB-DAT-06.*keeps no data"):
            self.lead("What is the retention limit?", "QB-DAT-06")
        self.change(basis, statement="The solution only reads existing data in place, but it keeps its own audit log.")
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [limit])

    def test_nothing_else_to_connect_answers_who_else_uses_it(self):
        self.start("Integration")
        self.assertIn("QB-INT-08", self.left())
        for text, answers in (("No other system has to be connected.", True), ("Nothing else must be connected", True),
                              ("Two other systems have to be connected.", False),
                              ("No more than three systems have to be connected.", False),
                              ("No other tool fits, so SAP and the CRM have to be connected.", False),
                              ("No further approval is needed before the CRM is connected.", False),
                              ("No other system is connected today, but sales will use the same connection.", False),
                              ("Nothing is decided. The CRM has to be connected.", False)):
            with self.subTest(text):
                statement = self.statement(text)
                self.assertEqual("QB-INT-08" not in self.left(), answers)
                self.change(statement, freshness="possibly-stale")

    def test_the_interfaces_of_microsoft_services_are_looked_up(self):
        self.start("Integration")
        for code, warned in (("QB-INT-04", True), ("QB-INT-03", False)):
            result = wb.add_item_with_rules(self.work, "Q", {
                "topic": "TOP-business", "depthLevel": "L0", "title": f"What about {code}?", "whyItMatters": "Test.",
                "audience": "customer", "decides": code, "forward": [{"label": x} for x in "ABC"]})
            self.assertEqual(any("look up their interfaces" in text for text in result["warnings"]), warned)
        interfaces = next(q["id"] for q in self.work.items("Q") if q.get("decides") == "QB-INT-04")
        self.ok("next", "--known", f"QB-INT-04={self.statement('All loans are in one Microsoft List.')}")
        self.assertEqual((self.state("QB-INT-04"), self.work.item(interfaces)["status"]), ("known", "obsolete"))
        self.assertNotIn(interfaces, wb._deciding_questions(self.work, self.work.cycle_record("C001")))
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_a_known_fact_does_not_remove_a_question_that_somebody_saw(self):
        self.start("Integration")
        seen = self.lead("Which interfaces does the ticket system offer?", "QB-INT-04")
        self.answer(seen, "1")
        self.ok("next", "--known", f"QB-INT-04={self.statement('The ticket system has an interface.')}")
        self.assertEqual((self.work.item(seen)["status"], self.state("QB-INT-04")), ("unknown-verify", "asked"))

    def test_an_open_question_is_offered_in_the_next_cycle_too(self):
        self.start("Data store", known=self.known("QB-DAT-01"))
        limit = self.lead("How long is the log kept?", "QB-DAT-06")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.fresh()
        known = {**wb.DECIDING_FACTS["Runtime"]}
        evidence = self.statement()
        self.ok("start", "--decision", "Runtime", *(part for code in known for part in ("--known", f"{code}={evidence}")))
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [limit])

    def test_a_fact_that_comes_up_later_can_be_given_during_the_round(self):
        self.start("Data store")
        own = self.lead("Does it keep data of its own?", "QB-DAT-01")
        self.assertNotIn("QB-DAT-06", self.left(), "first whether it keeps data at all")
        self.answer(own)
        self.assertIn("QB-DAT-06", self.left())
        batch = self.ok("next", "--known", f"QB-DAT-06={own}", "--known", f"QB-DAT-11={own}")
        self.assertFalse({"QB-DAT-06", "QB-DAT-11"} & {text.split()[0] for text in batch["factsWithoutQuestion"]})
        self.assertIn("--known", batch["next"])
        self.refuse("EVD-999", "next", "--known", "QB-DLV-06=EVD-999")
        self.refuse("question start.*question next", "budget", "--known", f"QB-DLV-06={own}")

    def test_a_decision_that_is_not_accepted_still_needs_licences_owner_and_time_limit(self):
        self.start("Runtime", known=self.all_but("QB-CST-03", "QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        self.assertEqual(self.states("Runtime"), {}, "the technology itself is decided")
        self.assertEqual(self.left(), ["QB-CST-03", "QB-OPS-01"])
        self.refuse("QB-OPS-01", "stop", "--reason", "no-blocking-questions")
        for code, title in (("QB-CST-03", "Which licences do people have?"), ("QB-OPS-01", "Who runs it, and who takes over?")):
            self.answer(self.lead(title, code), "1")
        self.ok("stop", "--reason", "no-blocking-questions")
        for title in ("Which licences do people have?", "Who runs it, and who takes over?"):
            self.assertRegex(wb.open_points(self.work), re.escape(title) + r" \(\w+")
        self.assertNotIn("Not decided yet", wb.open_points(self.work))

    def test_other_technologies_need_neither_licences_nor_an_owner_of_a_flow(self):
        self.start("Runtime", known=self.all_but("QB-CST-03", "QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        option = self.work.item(self.work.item(dp)["selection"]["option"])
        for name, needed in (("Power Automate", ["QB-CST-03", "QB-OPS-01"]), ("Azure Functions", [])):
            with self.subTest(name):
                option["name"] = name
                self.assertEqual([text.split()[0] for text in wb.question_budget(self.work)["factsWithoutQuestion"]], needed)
                self.assertEqual(len(wb._unasked_before_acceptance(self.work)), len(needed))

    def test_without_own_data_nobody_is_asked_about_it(self):
        own = self.statement("Replaced below.")
        self.start("Data store", known=[f"QB-DAT-01={own}"])
        for text, keeps in (("It also notes what it sent, such as the date of each reminder.", True), ("It keeps no data of its own.", False),
                            ("Reads existing data in place only", False), ("It reads the list only on Mondays and writes a log.", True),
                            ("It doesn't store its own data, but it notes the date.", True)):
            with self.subTest(text):
                self.change(own, statement=text)
                self.assertEqual({"QB-DAT-06", "QB-DAT-11"} & set(self.left()), {"QB-DAT-06", "QB-DAT-11"} if keeps else set())

    def test_after_a_stop_they_are_named_although_the_technology_is_decided(self):
        self.start("Runtime", known=self.all_but("QB-CST-03", "QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        for text in (wb.open_points(self.work), self.brief(), "\n".join(self.ok("summary")["undecided"])):
            for words in ("Which licences people already have (Platform / infrastructure owner", "Who runs it, and who takes over"):
                self.assertEqual(text.count(words), 1, text)
            self.assertNotIn("Not decided yet: Runtime", text)
            self.assertNotIn("Not decided yet:\n- Runtime", text)
        self.assertIn("2 questions", wb.upload_card(self.work, "Documents/x")["card"]["question"])
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertNotIn("Which licences", wb.open_points(self.work) + self.brief())

    def test_an_accepted_decision_needs_nothing_more(self):
        self.start("Runtime", known=self.all_but("QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertEqual(self.left(), [])


class ExampleRounds(DecidingCase):
    """The rounds of two example projects, one without Azure and one with it (#573)."""

    def example(self, name):
        self.project = wb.Project(golden.build(name, self.tmp / name))
        self.work = wb.Project(self.tmp / f"{name}-work")
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.fresh()

    def said(self, words):
        return next(e["id"] for e in self.work.items("EVD") if words in e["statement"])

    def left(self):
        return {text.split()[0] for text in self.ok("next")["factsWithoutQuestion"]}

    def test_without_azure_nobody_is_asked_about_the_network(self):
        self.example("bike-library")
        self.start("Runtime", "Data store", "Integration", known=[f"QB-DAT-01={self.said('remember who was asked')}"])
        foundation = self.lead("Is there an Azure foundation?", "QB-DLV-10", forward=[
            {"label": x} for x in ("A landing zone", "Some subscriptions", "No, the library uses nothing in Azure")])
        self.answer(foundation, "4")
        left = self.left()
        self.assertLessEqual({"QB-CST-03", "QB-OPS-01", "QB-DAT-06"}, left)
        self.assertFalse({"QB-DLV-13", "QB-INT-08"} & left)
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        named = "\n".join(wb.undecided_text(self.work))
        for words in ("Which licences people already have (Platform / infrastructure owner can know it",
                      "Who runs it, and who takes over if that person leaves (Service owner can know it",
                      "How long it keeps data about people (Data protection officer can know it"):
            self.assertIn(words, named)
        self.assertNotIn("network", named)
        wb.render_handoff(self.work)
        check = next(c for c in golden.read("bike-library", "expected.json")["afterCycle"] if c["check"] == "deciding-facts")
        self.assertEqual(golden._check(check, self.work, "C001"), (True, "known, asked or named"))
        self.question("Must the services be reachable only through a private network?")
        self.assertIn("network", golden._check(check, self.work, "C001")[1])

    def test_with_azure_the_network_question_stays(self):
        self.example("claims-check")
        zone = self.statement("The company runs a landing zone in Azure.")
        self.start("Runtime", known=[f"QB-DLV-10={zone}"])
        self.assertIn("QB-DLV-13", self.left())
        self.change(self.said("over the public internet"), freshness="possibly-stale")
        self.assertIn("QB-DLV-13", self.left(), "without the rule in the notes, too")
        network = self.question("Must the services be reachable only through a private network?", "QB-DLV-13")
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [network])


class TheExamples(DecidingCase):
    """An example project fails if a deciding fact is neither known, asked nor named."""

    def check(self, kind, name="claims-check"):
        checks = golden.read(name, "expected.json")["afterCycle"]
        return golden._check(next(c for c in checks if c["check"] == kind), self.work, "C001")

    def passes(self, passes=True, kind="deciding-facts", name="claims-check"):
        wb.render_handoff(self.work)
        ok, detail = self.check(kind, name)
        self.assertEqual(ok, passes, detail)
        return detail

    def begin(self, *decisions, without=()):
        """A round of claims-check in which the notes give everything else."""
        codes = {code for name in decisions for code in wb.DECIDING_FACTS[name]}
        self.start(*decisions, known=self.known(*sorted(codes - set(without))))

    def test_the_live_run_fails_and_asking_passes(self):
        self.passes(False)
        self.begin("AI platform", "Runtime", without=("QB-AI-12",))
        self.assertIn("QB-AI-12", self.passes(False))
        steps = self.question("How predictable are the steps?", "QB-AI-12")
        self.assertIn("QB-AI-12", self.passes(False))
        self.answer(steps)
        self.assertIn("GPT-5.5", self.passes(False), "the notes have the rule, not the name of the model")
        model = self.question(MODEL)
        self.assertIn("GPT-5.5", self.passes(False), "the live run: a question without what it decides")
        self.change(model, decides="QB-AI-04")
        self.assertIn("QB-AI-04", self.passes(False))
        self.answer(model, "1")
        self.passes()

    def test_after_a_stop_naming_is_enough(self):
        self.begin("AI platform", "Runtime", without=("QB-AI-12", "QB-AI-04"))
        self.question(MODEL, "QB-AI-04")
        self.passes(False)
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.passes()
        path = self.work.path(wb.BRIEF)
        text = path.read_text("utf-8")
        for changed in (re.sub(r"(?m)^- How predictable.*\n", "", text), text.replace(" (Product owner can know it;", " ("),
                        re.sub(r"(?s)<!-- workbench:decisions.*?<!-- /workbench:decisions -->", "", text)):
            self.assertNotEqual(changed, text)
            wb.write_text(path, changed)
            self.assertIn("section 4", self.check("deciding-facts")[1])
            self.assertFalse(self.check("deciding-facts")[0])

    def test_after_a_stop_the_model_can_be_named_without_a_question(self):
        self.begin("AI platform", "Runtime", without=("QB-AI-04",))
        self.assertIn("GPT-5.5", self.passes(False))
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.passes()

    def test_a_stop_does_not_excuse_a_model_that_is_wrongly_known(self):
        self.begin("AI platform", "Runtime", without=("QB-AI-12",))
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.assertIn("GPT-5.5", self.passes(False))

    def test_a_round_about_something_else_fails(self):
        self.begin("Runtime")
        self.assertIn("AI platform", self.passes(False))

    def test_a_deciding_question_may_be_deeper_in_a_first_conversation(self):
        steps = self.lead("How predictable are the steps?", depthLevel="L2")
        self.passes(False, "max-question-depth", "sparse-first-call")
        self.change(steps, decides="QB-AI-12")
        self.passes(True, "max-question-depth", "sparse-first-call")

    def test_only_a_question_that_offers_products_asks_for_a_technology(self):
        licence = "the Microsoft 365 licence covers it"
        for passes, title, first in (
                (True, "Does the library's Microsoft 365 plan include Power Automate for its users?", "Yes, for everybody"),
                (True, "Is Power Automate included in the Microsoft 365 plan that people have?", "Yes"),
                (True, "What does your Microsoft 365 plan include besides Power Automate?", "Nothing"),
                (False, "Which automation service should our Microsoft 365 plan include for the pilot?", "Power Automate"),
                (False, "Do we want our Microsoft 365 plan to include Power Automate?", "Yes"),
                (False, "Should our plan include Microsoft Foundry?", "Yes"),
                (False, "Do you plan to include Microsoft Foundry in the solution?", "Yes"),
                (False, "Does the plan for the pilot include Azure Functions?", "Yes"),
                (False, "What should the finder run on?", f"Power Automate ({licence})")):
            with self.subTest(title):
                question = self.question(title, forward=[{"label": first}, {"label": "No"}, {"label": "Only some"}])
                self.passes(passes, "no-technology-question")
                self.change(question, status="obsolete", createdCycle="C000")
        wb.add_item_with_rules(self.work, "Q", {
            "variant": "source-inclusion", "title": "May the Workbench use the documentation of Copilot Studio?",
            "whyItMatters": "Only approved sources count."})
        self.passes(True, "no-technology-question")


class NamedEverywhere(DecidingCase):
    """What stays open is named with who can know it and which technology it decides."""

    def option_text(self, *flags):
        code, text = self.cli("option", "text", "--root", str(self.work.root), *flags)
        self.assertEqual(code, 0, text)
        return text

    def unknown(self):
        """Every open fact of claims-check, answered with "I don't know yet"."""
        self.start("AI platform", known=self.all_but("QB-AI-04", "QB-AI-12"))
        model, steps = self.question(MODEL, "QB-AI-04"), self.lead("How predictable are the steps?", "QB-AI-12")
        self.answer(model, "1")
        self.answer(steps, "1")
        return model, steps

    def test_an_answer_that_nobody_knows_is_named_with_its_role(self):
        model, steps = self.unknown()
        block = (f"Not decided yet: AI platform\n\nMissing:\n- How predictable are the steps? (Technical lead can know it; {steps})"
                 f"\n- {MODEL} (Security officer can know it; {model})")
        self.assertIn(block, self.brief())
        self.assertIn(block, self.option_text())
        card = wb.upload_card(self.work, "Documents/x")
        for text in (card["card"]["message"], wb.short_summary(self.work)):
            self.assertIn("Open: AI platform isn't decided yet;", text)
        self.assertIn("1 undecided technology", card["card"]["question"])
        self.assertIn("Not decided yet:\n- AI platform (how predictable the steps are: Technical lead; "
                      "which AI model, region and network are approved: Security officer)", card["details"])
        self.assertNotIn(MODEL, card["details"], "nothing twice")
        for number in range(3):
            self.answer(self.lead(f"What about part {number}?"))
        self.lead("Is there a fixed date?")
        decision = wb.round_summary(self.work, "unverified")["decision"]
        self.assertIn("AI platform isn't decided yet", decision["message"])
        self.assertIn("approved: Security officer)", decision["details"])
        self.assertNotIn(MODEL, decision["details"])

    def test_after_a_stop_the_facts_without_a_question_are_named_too(self):
        self.start("Runtime", known=self.all_but("QB-DLV-10", technology="Runtime"))
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.assertIn("- Whether an Azure foundation exists (Platform / infrastructure owner can know it; nobody was asked)",
                      self.brief())
        self.assertIn("Runtime (whether an Azure foundation exists: Platform / infrastructure owner, nobody was asked)",
                      wb.open_points(self.work))

    def test_the_summary_names_them_without_a_choice_too(self):
        self.start("Runtime", "AI platform", known=self.all_but("QB-DLV-10", technology="Runtime") + self.known("QB-AI-01"))
        wb.set_depth(self.work, "TOP-ai", None, False, [reason := self.statement()], "Fixed rules are enough")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        summary = self.ok("summary")
        self.assertIsNone(summary["decision"])
        self.assertEqual(summary["undecided"], wb.undecided_text(self.work, own_block=False))
        self.assertIn("No AI: Fixed rules are enough.", summary["undecided"])
        self.assertIn(f"No AI: Fixed rules are enough ({reason}).", wb.undecided_text(self.work))
        self.assertIn("Whether an Azure foundation exists (Platform / infrastructure owner can know it; nobody was asked)",
                      "".join(summary["undecided"]))

    def test_the_summary_after_a_normal_end(self):
        self.unknown()
        self.ok("stop", "--reason", "no-blocking-questions")
        summary = self.ok("summary")
        self.assertIsNone(summary["decision"])
        self.assertIn(f"- {MODEL} (Security officer can know it)", "".join(summary["undecided"]))

    def test_the_summary_names_what_a_provisional_technology_waits_for(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", technology="Runtime"))
        dp, network = self.point(technology="Runtime"), self.question("Must the network be closed?", "QB-DLV-13")
        self.routes(dp, network, other=network)
        self.decided(dp)
        self.answer(network, "1")
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertEqual(self.ok("summary")["undecided"], [
            "Not decided yet: Runtime\n\nMissing:\n- Must the network be closed? (Security officer can know it)"])
        self.assertEqual(wb.undecided_text(self.work), [], "the brief has it in the block of the decision")

    def test_a_decided_technology_is_not_named_and_a_provisional_one_names_the_rest(self):
        self.start("Runtime", known=self.all_but("QB-DLV-13", "QB-INT-11", technology="Runtime"))
        network = self.question("Must the network be closed?", "QB-DLV-13")
        dp = self.point(technology="Runtime")
        self.routes(dp, network, other=network)
        self.decided(dp)
        text = self.brief()
        self.assertEqual((text.count("Must the network be closed?"), text.count("Not decided yet")), (1, 0))
        self.assertIn("Also open for Runtime\n\nMissing:\n- How much happens between the start and the result", text)
        self.answer(network)
        self.advise(dp)
        self.decided(dp)
        for text in (self.brief(), self.option_text(), wb.open_points(self.work)):
            self.assertNotIn("Also open", text)
            self.assertNotIn("between the start and the result", text)

    def test_nothing_missing_any_more(self):
        self.start("Runtime", known=self.all_but(technology="Runtime"))
        self.assertIn("Not decided yet: Runtime\n\nEvery deciding fact is known.", self.brief())

    def test_the_text_stays_after_the_save_until_another_round(self):
        model, _ = self.unknown()
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        self.assertIn(model, wb._with_decisions(self.project, "## 4. Solution strategy\n"))
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.assertIn(model, self.brief())
        self.start("none")
        self.assertIn(model, self.brief())
        code, result = self.helper("answer", "--id", model, "--choice", "2", "--by", PERSON, "--from-request",
                                   "--response-source", "human")
        self.assertEqual(code, 0, result)
        self.assertNotIn(model, self.brief())

    def test_no_ai_is_said_with_the_recorded_reason(self):
        self.start("AI platform", known=self.all_but("QB-AI-01"))
        fixed = self.lead("Are fixed rules enough?", "QB-AI-01")
        self.answer(fixed, "4")
        for note in ("Fixed rules are enough.", "Not part of the first release"):
            code, result = self.cli("depth", "--root", str(self.work.root), "--topic", "TOP-ai", "--applies", "no",
                                    "--basis", fixed, "--note", note)
            self.assertEqual(code, 0, result)
            self.fresh()
            line = f"No AI: {note.rstrip('.')}"
            for text, end in ((self.brief(), f" ({fixed})."), (self.option_text(), f" ({fixed})."), (wb.open_points(self.work), ".")):
                self.assertEqual(text.count(line + end), 1)
                self.assertNotIn("Not decided yet", text)

    def test_text_of_a_person_stays_once(self):
        path = self.work.path(wb.BRIEF)
        text = path.read_text("utf-8")
        mine = "We prefer something small.\n\n    indented"
        before, _, rest = text.partition("## 4. Solution strategy\n")
        wb.write_text(path, f"{before}## 4. Solution strategy\n\n{mine}\n\n{rest[rest.index('## 5.'):]}")
        self.unknown()
        first = self.brief()
        for _ in range(3):
            self.assertEqual(self.brief(), first)
        self.assertEqual((first.count(mine), first.count("Not decided yet")), (1, 1))
        self.assertNotIn("Written earlier", first, "without a decision it is the current text")
        self.assertEqual([p for p in wb.check_handoff(self.work)["problems"] if wb.BRIEF in p], [])


if __name__ == "__main__":
    unittest.main()
