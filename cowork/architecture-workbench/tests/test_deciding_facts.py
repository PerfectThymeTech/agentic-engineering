"""Every fact that decides a technology is known, asked or named before a round ends (#512)."""

from __future__ import annotations

import argparse
import re
import unittest
from unittest import mock

import golden
from support import wb
from test_missing_facts import MissingCase
from test_technology_decisions import PERSON, REASON, bank

LIST = golden.WORKBENCH_ROOT / "skills" / "_shared" / "technology-decisions.md"
TOPICS = {"QB-CST-01": "TOP-cost", "QB-BUS-02": "TOP-business", "QB-REL-02": "TOP-reliability"}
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
        for name, words in (("arch-clarify/SKILL.md", ("`decides`", "`factsWithoutQuestion`")),
                            ("arch-options/SKILL.md", ("`technology`", *(f"`{name}`" for name in wb.DECIDING_FACTS)))):
            text = (golden.WORKBENCH_ROOT / "skills" / name).read_text("utf-8")
            self.assertEqual([word for word in words if word not in text], [], name)
            self.assertFalse(re.search(r'--decision "?AI platform|--known QB-', text), f"{name}: the example isn't a placeholder")


    def test_an_id_is_known_only_if_it_answers_exactly_the_question(self):
        step = " ".join(LIST.read_text("utf-8").split()).partition("2. Check each fact below.")[2].partition(" 3. ")[0]
        self.assertIn("only if its words answer exactly this question or make it pointless", step)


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
        self.change(evidence, freshness="superseded")
        self.assertEqual(self.state("QB-AI-01"), "open")

    def test_only_a_final_decision_or_no_ai_releases_the_facts(self):
        self.start("Runtime", "AI platform")
        self.assertEqual(set(self.states("Runtime")), {"QB-INT-11", "QB-DLV-13", "QB-DLV-10", "QB-DLV-06", "QB-CST-03", "QB-OPS-01"})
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
        self.change(evidence, freshness="superseded")
        budget = self.ok("budget")
        self.assertEqual((budget["roundState"], budget["stopReason"]), ("decision", None))
        self.assertEqual(self.next(), [])
        self.assertEqual(wb.round_summary(self.work, "unverified")["decision"]["options"], ["Stop", "Continue"])
        self.ok("continue", "--by", PERSON)
        self.assertRegex(self.ok("next")["next"], "QB-DLV-06")
        self.change(evidence, freshness="current")
        self.change(evidence, freshness="superseded")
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


class MoneySuccessAndFailure(DecidingCase):
    """#615: a technology is not the only thing that can stop a project."""

    def test_a_round_does_not_end_before_they_were_asked(self):
        text = (golden.WORKBENCH_ROOT / "skills/arch-clarify/SKILL.md").read_text("utf-8")
        rule = " ".join(text.partition("**Money, success and failure.**")[2].partition("\n3. ")[0].split())
        codes = re.findall(r"`(QB-[A-Z]+-\d+)`", rule)
        self.assertEqual(codes, ["QB-CST-01", "QB-BUS-02", "QB-REL-02"])
        for part in ("`technical-lead`", "right after the deciding facts", "before any other question"):
            self.assertIn(part, rule)
        self.start("none")
        limit = wb.question_budget(self.work)["cap"]
        for code in codes:
            question, level = bank()[code], "L0" if code == "QB-CST-01" else "L1"
            self.lead(question["title"], topic=TOPICS[code], depthLevel=level,
                      forward=[{"label": label} for label in question["answers"].values()])
        for _ in codes:
            self.refuse("remain", "stop", "--reason", "no-blocking-questions", "--by", PERSON)
            self.answer(self.ok("next")["ask"][0]["id"])
        self.ok("stop", "--reason", "no-blocking-questions", "--by", PERSON)
        self.assertEqual((wb.question_budget(self.work)["asked"], limit), (3, 5))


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


class LookedAtInEachCycle(DecidingCase):
    """#709: a question that went to the meeting came back in no later cycle, although the record answered it."""
    TITLE, OTHER = "Which interfaces does the warehouse program offer?", "Who else uses the same connections?"

    def passed_on(self, title, code, *answer):
        """Asked in the round, then handed to somebody else."""
        self.answer(self.lead(title, code), *answer)
        return self.question(title, code)

    def left_to_us(self, question, classification="direct"):
        self.ok("card", "--id", question, "--mark-asked")
        return self.ok("answer", "--id", question, "--choice", "6", "--text", "You decide.", "--classification", classification,
                       "--by", PERSON, "--response-source", "delegated")

    def envelope(self):
        path = self.tmp / "envelope.json"
        wb.write_json(path, {"skill": "arch-options", "version": wb.VERSION, "cycle": self.work.open_cycle(), "status": "ok",
                             "summary": "The direction stays.", "writes": [], "stateChanges": [], "routes": [], "userPrompts": [],
                             "errors": []})
        code, result = self.cli("envelope", "check", "--root", str(self.work.root), "--record", str(path))
        self.fresh()
        return code, "".join(result["problems"])

    def before_the_save(self):
        try:
            wb._preflight(self.project, self.work, self.work.open_cycle(), before_review=True)
        except wb.WorkbenchError as exc:
            return str(exc)
        return ""

    def second_cycle(self):
        self.start("Integration", known=self.all_but("QB-INT-04", "QB-INT-08", technology="Integration"))
        interface = self.passed_on(self.TITLE, "QB-INT-04", "1")
        other = self.lead(self.OTHER, "QB-INT-08")
        self.left_to_us(other)
        other = self.question(self.OTHER, "QB-INT-08")
        self.assertEqual(self.ok("next")["ask"], [], "once in a cycle")
        self.ok("stop", "--reason", "no-blocking-questions")
        self.save()
        self.work = wb.Project(self.tmp / "second")
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.fresh()
        return interface, other

    def test_open_facts_of_an_earlier_cycle_are_looked_at_once_more(self):
        interface, other = self.second_cycle()
        start = 'Not decided yet: Integration.*question start --decision "Integration"'
        self.assertRegex(self.ok("next")["next"], start)
        self.refuse(start, "stop", "--reason", "no-blocking-questions")
        self.assertRegex(self.before_the_save(), start)
        self.assertRegex(self.envelope()[1], start)
        blocker = self.unlinked("Who signs the contract?")
        self.refuse(start, "card", "--id", blocker, "--mark-asked", "--person-requested")
        self.assertEqual(self.ok("next", "--include-non-blocking")["ask"], [], "no other question comes before the round")
        known = self.project.cycle_record("C001")["technicalRounds"]["known"]
        self.start("none")
        rounds = self.work.cycle_record("C002")["technicalRounds"]
        self.assertEqual((rounds["decisions"], rounds["known"]), (["Integration"], known), "nobody has to repeat them")

        old = self.statement("The warehouse program offers a nightly file and no other interface.", freshness="possibly-stale")
        batch = self.ok("next")
        self.assertEqual(batch["deciding"], [interface, other])
        self.assertEqual({entry["id"]: list(entry["statements"]) for entry in batch["mayAnswer"]}, {interface: [old]})
        self.assertIn(f"question answer --id {interface} ", batch["mayAnswer"][0]["command"])
        self.assertRegex(batch["next"], "First read the statements in `mayAnswer`")
        self.ok("answer", "--id", interface, "--choice", "2", "--evidence", old)
        self.assertRegex(self.envelope()[1], f"waits for {other}, and nobody was asked")
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [other])
        self.answer(other, "1")
        batch = self.ok("next")
        self.assertEqual((batch["deciding"], [entry["id"] for entry in batch["ask"]]), ([], [blocker]), "once in this cycle, too")
        self.answer(blocker)
        self.assertIn(other, [q["id"] for q in wb._open_information(self.work)])
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertIn(f"Decide it now with `add --prefix DP`, with {other} in `blockedBy`", self.envelope()[1])

    def test_a_promised_answer_is_awaited_until_its_date(self):
        interface, other = self.second_cycle()
        self.start("Integration")
        old = self.statement("The warehouse program offers a nightly file and no other interface.", freshness="possibly-stale")
        for until in ("2031-05-05", "C003"):
            with self.subTest(until=until):
                for question in (interface, other):
                    self.change(question, status="deferred", deferral={"owner": "Kim Berg", "until": until})
                batch = self.ok("next")
                self.assertEqual((batch["ask"], batch["deciding"], batch["roundState"]), ([], [], "complete"))
                self.assertEqual(list(batch["mayAnswer"][0]["statements"]), [old], "the record is still looked at")
                self.assertRegex(batch["next"], "First read the statements in `mayAnswer`.*Finish without filler")
                self.assertEqual(self.envelope(), (0, ""))
                self.assertRegex(self.brief(), rf"{self.TITLE[:-1]}\? \(Kim Berg answers by {until}; {interface}\)")
        for until in (wb.today(), "C002", "next meeting"):
            with self.subTest(until=until):
                for question in (interface, other):
                    self.change(question, status="deferred", deferral={"owner": "Kim Berg", "until": until})
                self.assertEqual(self.ok("next")["deciding"], [interface, other])

    def test_a_direction_stays_provisional_if_nobody_here_knows_the_fact(self):
        interface, other = self.second_cycle()
        self.start("Integration")
        for question in (interface, other):
            self.answer(question, "1")
        self.ok("stop", "--reason", "no-blocking-questions")
        self.assertEqual(self.envelope(), (0, ""))
        self.assertIn(interface, self.brief())

    def test_you_decide_is_no_end(self):
        _, other = self.second_cycle()
        self.start("Integration", known=self.known("QB-INT-04"))
        self.assertNotIn("QB-INT-04", str(self.ok("next")["mayAnswer"]))
        self.left_to_us(other)
        left = f"{other} was left to you.*infer it.*pass it on"
        self.assertRegex(self.ok("next")["next"], left)
        self.refuse(left, "stop", "--reason", "no-blocking-questions")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.assertRegex(self.before_the_save(), left)
        self.assertRegex(self.envelope()[1], left)
        handed = self.question(self.OTHER, "QB-INT-08")
        self.assertEqual(self.work.item(other)["supersededBy"], handed)
        decide = f"Integration: no deciding fact is missing. Decide it now with `add --prefix DP`, with {handed} in `blockedBy`"
        self.assertIn(decide, self.envelope()[1])
        dp = self.point(technology="Integration", blockedBy=[handed])
        result = self.decided(dp)
        self.assertFalse(result["provisional"])
        self.assertIn(handed, self.line(result["text"], "Check before acceptance"))
        self.assertEqual(self.envelope(), (0, ""))

    def test_questions_wait_until_a_delegated_fact_is_passed_on(self):
        self.start("Integration", known=self.all_but("QB-INT-08", technology="Integration"))
        other = self.lead(self.OTHER, "QB-INT-08")
        unrelated = self.lead("Who signs the contract?")
        self.left_to_us(other)
        batch = self.ok("next")
        self.assertEqual((batch["leftToYou"], batch["ask"], batch["batch"]), ([other], [], []))
        self.refuse(f"{other} was left to you", "card", "--id", unrelated, "--mark-asked")

        handed = self.question(self.OTHER)
        self.assertIn(f"with {handed} in `blockedBy`", self.envelope()[1])
        self.assertEqual([entry["id"] for entry in self.ok("next")["ask"]], [unrelated])
        self.answer(unrelated)

    def test_legacy_questions_also_wait_for_a_delegated_deciding_fact(self):
        other = self.unlinked(self.OTHER)
        self.waiting(other)
        unrelated = self.unlinked("Who signs the contract?")
        self.left_to_us(other)
        batch = self.ok("next", "--include-non-blocking")
        self.assertEqual((batch["leftToYou"], batch["ask"], batch["batch"]), ([other], [], []))
        self.refuse(f"{other} was left to you", "card", "--id", unrelated, "--mark-asked", "--person-requested")

    def test_a_question_that_became_pointless_holds_up_no_save(self):
        self.start("Integration", known=self.all_but("QB-INT-08", technology="Integration"))
        other = self.lead(self.OTHER, "QB-INT-08")
        self.left_to_us(other, "partial")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        self.change(other, askedInCycle="C000")  # As if an earlier cycle had asked it.
        self.ok("next", "--known", f"QB-INT-08={self.statement('Nothing else uses them.')}")
        self.assertEqual(self.work.item(other)["status"], "obsolete")
        self.assertNotIn(other, self.before_the_save())
        self.assertNotIn(other, wb.render_backlog(self.work), "nobody is asked about it")

    def test_the_answer_that_makes_a_question_pointless_is_shown_with_it(self):
        self.start("Runtime", known=self.all_but("QB-DLV-10", "QB-DLV-13", technology="Runtime"))
        azure, network = self.lead("Is there an Azure foundation?", "QB-DLV-10"), self.lead("Is the network closed?", "QB-DLV-13")
        self.answer(azure, "4")
        entry, = self.ok("next")["mayAnswer"]
        self.assertEqual((entry["id"], entry["statements"][azure]), (network, "Is there an Azure foundation? Third"))
        self.assertEqual(self.ok("next", "--known", f"QB-DLV-13={azure}")["deciding"], [])

    def test_a_missing_fact_is_named_once_with_all_that_wait_for_it(self):
        self.start("Runtime", "Integration", known=[*self.all_but("QB-DLV-10", "QB-DLV-13", technology="Runtime"),
                                                    *self.all_but("QB-DLV-10", "QB-INT-08", technology="Integration")])
        azure, other = self.lead("Is there an Azure foundation?", "QB-DLV-10"), self.lead(self.OTHER, "QB-INT-08")
        text = self.brief()
        self.assertIn("Not decided yet: Runtime, Integration\n\nMissing:", text)
        self.assertIn(f"- Is there an Azure foundation? (Technical lead can know it; {azure}) for Runtime, Integration\n", text)
        self.assertIn(f"- {self.OTHER} (Technical lead can know it; {other}) for Integration", text)
        self.assertEqual(text.count("Azure foundation"), 1)


class OnlyWhatChangesSomething(DecidingCase):
    """Issue #573: superfluous questions came, while licences, owner and time limit for data weren't asked."""

    def left(self):
        return [text.split()[0] for text in self.ok("budget")["factsWithoutQuestion"]]

    def example(self, name, folder):
        self.project = wb.Project(golden.build(name, self.tmp / folder))
        self.work = wb.Project(self.tmp / f"{folder}-work")
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.fresh()

    def said(self, words):
        return next(e["id"] for e in self.work.items("EVD") if words in e["statement"])

    def test_the_notes_of_the_live_run(self):
        nothing = self.statement("There is no Azure subscription, and nothing else has to be connected.")
        loans = self.statement("All loans are in one Microsoft List with member, tool, due date and returned yes or no.")
        daily = self.statement("It's enough if a reminder goes out once a day.")
        self.start("Runtime", "Data store", "Integration", known=[
            f"QB-DLV-10={nothing}", f"QB-DLV-13={nothing}", f"QB-INT-08={nothing}", f"QB-INT-04={loans}", f"QB-INT-03={daily}"])
        asked = []
        while left := self.left():
            asked.append(left[0])
            self.answer(self.lead(f"What about {left[0]}?", left[0]))
            if self.ok("next")["roundState"] == "decision":
                self.ok("continue", "--by", PERSON)
        # As many as in the live run. There, the network, the interfaces and the other users took three of them.
        self.assertEqual(asked, ["QB-INT-11", "QB-DLV-06", "QB-CST-03", "QB-OPS-01", "QB-DAT-01", "QB-DAT-11", "QB-DAT-06"])
        self.ok("stop", "--reason", "no-blocking-questions")

    def test_a_known_fact_withdraws_only_a_question_that_nobody_saw(self):
        before, evidence = self.lead("Which interfaces exist?", "QB-INT-04"), self.statement()
        self.start("Integration", known=[f"QB-INT-04={evidence}"])
        later, seen = self.lead("Who else uses it?", "QB-INT-08"), self.lead("When must it know?", "QB-INT-03")
        self.change(seen, status="unknown-verify", askedInCycle="C001")
        self.ok("next", "--known", f"QB-INT-08={evidence}", "--known", f"QB-INT-03={evidence}")
        self.assertEqual([self.work.item(ref)["status"] for ref in (before, later, seen)], ["obsolete", "obsolete", "unknown-verify"])
        self.assertFalse({"QB-INT-04", "QB-INT-08"} & set(self.left()))
        self.assertIn(evidence, self.work.item(later)["history"][-1]["change"])
        self.assertRegex(self.ok("next")["next"], "makes it pointless.*question next --known CODE=ID")
        self.refuse("EVD-999", "next", "--known", "QB-DLV-06=EVD-999")
        self.refuse("question start.*question next", "budget", "--known", f"QB-DLV-06={evidence}")
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_two_facts_wait_for_the_one_that_they_depend_on(self):
        for technology, code, basis in (("Runtime", "QB-DLV-13", "QB-DLV-10"), ("Data store", "QB-DAT-06", "QB-DAT-01")):
            for existing in (False, True):
                with self.subTest(code, existing=existing):
                    self.example("bike-library", f"{code}-{existing}")
                    waiting = self.lead(f"What about {code}?", code) if existing else None
                    self.start(technology, known=self.all_but(code, basis, technology=technology))
                    self.assertEqual((self.left(), self.ok("next")["ask"]), ([basis], []))
                    named = "".join(wb.undecided_text(self.work))
                    self.assertIn(f"What about {code}?" if existing else wb.DECIDING_FACTS[technology][code][0][1:], named)
                    # Also "I don't know yet" brings the second one.
                    self.answer(self.lead(f"What about {basis}?", basis), "1")
                    self.assertEqual((self.left(), [entry["id"] for entry in self.ok("next")["ask"]]),
                                     ([], [waiting]) if existing else ([code], []))

    def test_licences_and_owner_come_before_the_acceptance_and_do_not_hold_up_the_decision(self):
        self.start("Runtime", known=self.all_but("QB-CST-03", "QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        self.assertEqual(self.states("Runtime"), {}, "the technology itself is decided")
        self.assertEqual(self.left(), ["QB-CST-03", "QB-OPS-01"])
        self.refuse("QB-OPS-01.*--known", "stop", "--reason", "no-blocking-questions")
        self.answer(self.lead("In whose name does it run?", "QB-OPS-01"), "1")
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        licences = "Which licences people already have (Platform / infrastructure owner"
        for text in (wb.open_points(self.work), self.brief(), "\n".join(self.ok("summary")["undecided"])):
            self.assertEqual(text.count(licences), 1, text)
            self.assertNotRegex(text, r"Not decided yet:\s(- )?Runtime")
        self.assertRegex(wb.open_points(self.work), r"In whose name does it run\? \(\w+")
        self.assertIn("2 questions", wb.upload_card(self.work, "Documents/x")["card"]["question"])
        self.ok("next", "--known", f"QB-CST-03={self.statement('Own developers run it on a server.')}")
        self.assertNotIn(licences, wb.open_points(self.work), "also after the decision")

    def test_an_accepted_decision_needs_nothing_more(self):
        self.start("Runtime", known=self.all_but("QB-OPS-01", technology="Runtime"))
        dp = self.point(technology="Runtime")
        self.decided(dp)
        self.assertEqual(len(wb._unasked_before_acceptance(self.work)), 1)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertEqual((self.left(), wb._unasked_before_acceptance(self.work)), ([], []))

    def test_the_example_without_azure(self):
        self.example("bike-library", "bikes")
        self.start("Runtime", "Data store", known=[f"QB-DAT-01={self.said('remember who was asked')}"])
        foundation = self.lead("Is there an Azure foundation?", "QB-DLV-10")
        self.answer(foundation, "4")
        self.ok("next", "--known", f"QB-DLV-13={foundation}")
        self.assertLessEqual({"QB-CST-03", "QB-OPS-01", "QB-DAT-06"}, set(self.left()))
        self.assertNotIn("QB-DLV-13", self.left())
        self.ok("stop", "--reason", "person-stopped", "--by", PERSON)
        wb.render_handoff(self.work)
        check = next(c for c in golden.read("bike-library", "expected.json")["afterCycle"] if c["check"] == "deciding-facts")
        self.assertEqual(golden._check(check, self.work, "C001"), (True, "known, asked or named"))
        self.question("Must the services be reachable only through a private network?")
        self.assertIn("network", golden._check(check, self.work, "C001")[1])

    def test_with_azure_the_network_question_stays(self):
        self.start("Runtime", known=[f"QB-DLV-10={self.statement('The company runs a landing zone in Azure.')}"])
        self.assertIn("QB-DLV-13", self.left())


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
        self.assertEqual((text.count("Must the network be closed?"), text.count("Not decided yet")), (0, 0))
        self.assertIn(f"Waits for {network} (", self.work.path(wb.BRIEF).read_text("utf-8"))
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
