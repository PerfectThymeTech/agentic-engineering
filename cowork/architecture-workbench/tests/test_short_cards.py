"""Short cards, a complete list on request and the right next step (#514, #547)."""

from __future__ import annotations

import datetime as dt
import unittest
from unittest import mock

import golden
from support import wb
from test_direct_upload import UploadCase
from test_missing_facts import MissingCase
from test_readable_pages import PageCase, TARGET, points
from test_technology_decisions import PERSON, SUCCESSOR_REASON


class CardCase(PageCase, MissingCase):
    """A cycle to which nothing happened yet; each test adds what it needs."""

    def setUp(self):
        super().setUp()
        for question in self.work.items("Q"):
            question.update(status="obsolete")
        self.work.save_register(wb.PREFIX_REGISTER["Q"])

    def assert_readable(self, question, sentences=2):
        """Cowork drops line breaks in the question of a card. One of its lines has about 70 characters; five are enough."""
        self.assertNotIn("\n", question)
        self.assertLessEqual(len(question), 350, question)
        self.assertLessEqual(question.count(". ") + question.count("? ") + 1, sentences, question)
        self.assertNotRegex(question, r"[A-Z]{2,4}-\d{3}|https?:|/|\\\\")

    def lines(self):
        shown = points(wb.short_summary(self.work))
        self.assertEqual([label for label, _ in shown], ["New", "Open"])
        return dict(shown)

    def new(self):
        return self.lines()["New"]

    def open(self):
        return self.lines()["Open"]

    def item(self, prefix, **fields):
        ref = wb._add_item(self.work, prefix, fields)
        self.change(ref, createdCycle="C000", updatedCycle="C000")
        return ref

    def spike(self, **fields):
        return self.item("SPK", question="Does the first yes win?", status="proposed", timeboxHours=2,
                         dataPolicy="synthetic-only", **fields)

    def demo(self, **fields):
        return self.item("DEM", type="storyboard", status="requested", dataPolicy="synthetic-only", requestedBy={
            "question": "Q-999", "by": PERSON, "at": "2026-12-10T10:00:00Z", "cycle": "C000"}, **fields)

    def approve(self, checkpoint, ref, decision=None):
        decision = decision or wb.OPTIONAL_DECISIONS.get(checkpoint, ["included"])[0]
        entry = self.work.cycle_record("C001")
        entry["approvals"].append({"checkpoint": checkpoint, "by": PERSON, "at": wb.iso(wb.now_utc()), "decision": decision,
                                   "refs": [ref]})
        self.work.save_cycle_record(entry)


class Dates(CardCase):
    """Dangers and dates that don't wait for the meeting (#669, #674, #675)."""

    def agenda(self):
        page = wb.meeting_pack(self.work) / "agenda.md"
        wb.write_text(page, "# Agenda\n")
        return page

    def day(self, days):
        return (wb.now_utc() + dt.timedelta(days=days)).date().isoformat()

    def risk(self, **now):
        return wb.add_item_with_rules(self.work, "RSK", {
            "description": "Volunteers upload old price lists, and people order from them.", "likelihood": "high", "impact": "high",
            "status": "open", "now": {"action": "Stop the uploads", "owner": "Kim Berg", "due": self.day(2), **now}})["id"]

    def test_a_danger_that_grows_gets_a_person_and_a_date_before_the_meeting(self):
        wb.set_meeting(self.work, self.day(10), "Review")
        for now, said in (({"owner": "Owner to agree in the meeting"}, "name the person"), ({"owner": ""}, "name the person"),
                          ({"due": "Next meeting"}, "needs a date"), ({"due": self.day(10)}, "before the meeting"),
                          ({"due": self.day(-5)}, "has passed")):
            with self.subTest(now), self.assertRaisesRegex(wb.WorkbenchError, said):
                self.risk(**now)
        for fields, said in (({}, "grows already"), ({"now": True}, "needs a date")):
            with self.subTest(fields), self.assertRaisesRegex(wb.WorkbenchError, said):
                wb.add_item_with_rules(self.work, "RSK", {
                    "description": "Late", "likelihood": "low", "impact": "low", "status": "open", **fields})
        self.assertEqual(self.work.items("RSK"), [])

        agenda = self.agenda()
        entry = self.work.cycle_record("C001")
        entry["startedAt"] = f"{self.day(-5)}T08:00:00Z"
        self.work.save_cycle_record(entry)
        with self.assertRaisesRegex(wb.WorkbenchError, "has passed"):
            self.risk(due=self.day(-1))
        ref, stop = self.risk(), f"Stop the uploads (Kim Berg, by {self.day(2)})"
        self.assertEqual(wb.validate_tree(self.work)["problems"], {})
        self.assertIn(f"stop now: {stop}", self.open())
        self.assertIn(stop, wb.open_points(self.work))
        self.assertIn("1 danger to stop now", wb.upload_card(self.work, TARGET)["card"]["question"])
        _, result = self.cli("render", "handoff", "--root", str(self.work.root))
        self.assertEqual(result["stopNow"], [stop])
        self.assertIn(stop, wb._still_valid(self.work)[1][ref])
        for page in (agenda, self.work.path("11-Cycle-History/C001/cycle-summary.md")):
            text = page.read_text("utf-8")
            self.assertIn(f"- {stop}. Volunteers upload old price lists, and people order from them. ({ref})", text)
            self.assertIn("Before the meeting, not done yet", text)

        wb.set_meeting(self.work, self.day(1), None)
        self.assertIn(f"{ref}: `now.due` must be before the meeting", " ".join(wb.check_handoff(self.work)["problems"]))
        self.change(ref, now=True)
        wb.render_handoff(self.work)
        self.assertIn("06-Questions-Assumptions-Risks/risks.json", wb.validate_tree(self.work)["problems"])
        self.change(ref, now=None)
        self.assertNotIn("stop now", self.open())

    def test_an_option_cannot_count_on_a_date_before_a_notice_period_ends(self):
        def add(*starts, **fields):
            options = [{"name": name, "reversibility": "easy", "scores": {"Testers have time": 2}, **({"start": start} if start else {}),
                        **(fields if name == "Trial now" else {})}
                       for name, start in zip(("Trial now", "Trial later", "No trial"), starts)]
            return wb.add_item_with_rules(self.work, "DP", {
                "title": "Start of the trial", "options": options, "blockedBy": [], "status": "proposed",
                "file": "03-Options/DP-001-trial.md", "criteria": [{"name": "Testers have time", "ref": None, "weight": 1}],
                **earliest})

        earliest = {}
        with self.assertRaisesRegex(wb.WorkbenchError, "`earliest`"):
            add(None, None, None)
        earliest = {"earliest": {"date": self.day(28), "why": "four weeks' notice from today, DRV-001"}}
        for starts, said in (((None, self.day(30), self.day(30)), "`start`"), (("January", self.day(30), self.day(30)), "schema"),
                             ((self.day(9), self.day(30), self.day(30)), "Trial now counts on .* nothing can start before")):
            with self.subTest(said), self.assertRaisesRegex(wb.WorkbenchError, said):
                add(*starts)
        for options in ({}, {"options": None}):
            with self.subTest(options), self.assertRaisesRegex(wb.WorkbenchError, "schema"):
                wb.add_item_with_rules(self.work, "DP", {"title": "Trial", "kind": "rule", "criteria": ["cost"], "status": "open",
                                                         **earliest, **options})
        self.assertEqual((self.work.items("DP"), self.work.items("OPT")), ([], []))
        add(self.day(9), self.day(28), self.day(60), ruledOutBy=[self.work.items("EVD")[0]["id"]])
        self.assertEqual(wb.validate_tree(self.work)["problems"], {})
        wb.render_handoff(self.work)
        self.assertIn(f"Earliest date: {self.day(28)} (four weeks' notice from today, DRV-001).",
                      self.work.path("03-Options/DP-001-trial.md").read_text("utf-8"))

    def test_a_time_for_each_item_is_compared_with_the_available_days(self):
        agenda, source = self.agenda(), self.work.items("EVD")[0]
        new = [wb._add_item(self.work, "EVD", {**{k: v for k, v in source.items() if k != "id"}, "statement": text})
               for text in ("Checking takes 15 minutes per form.", "She has 8 hours a week.", "Each takes about two hours.")]
        self.assertEqual([hint.partition(":")[0] for hint in wb._work_hints(self.work)], [f"{new[0]}, {new[2]}"])
        wb.write_text(agenda, agenda.read_text("utf-8") + f"\n400 forms × 15 minutes = 100 hours ({new[0]}).\n")
        self.change(new[2], createdCycle="C000")
        self.assertEqual(wb._work_hints(self.work), [])


class New(CardCase):
    """What this cycle brings."""

    def test_nothing_new(self):
        self.question("How long does a loan last?")
        self.spike()
        self.assertEqual(self.new(), "no answer, source or decision.")

    def test_only_an_answer_that_counts_is_an_answer(self):
        for number, (choice, extra, counts) in enumerate((
                (2, {"response_source": "human", "from_request": True}, True),
                (1, {"from_request": True}, False),
                (2, {"response_source": "delegated", "from_request": True}, False),
                (6, {"text": "Probably", "classification": "assumption", "response_source": "human", "from_request": True}, False))):
            with self.subTest(number):
                before = self.new()
                text = extra.pop("text", None)
                wb.apply_answer(self.work, self.question(f"What about case {number}?"), choice, text, PERSON, **extra)
                self.assertEqual(self.new() != before, counts, self.new())
        self.assertEqual(self.new(), "1 answer.")
        self.assertEqual(self.from_file(self.question("Who runs it?"), self.statement("The board runs it."))[0], 0)
        self.assertEqual(self.new(), "2 answers.")
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include?",
                                                       "whyItMatters": "Only approved sources count."})["id"]
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        self.assertEqual(self.new(), "2 answers.", "a checkpoint is a permission")

    def test_sources_experiments_demos_and_no_ai(self):
        rules = self.statement()
        for source in self.work.items("SRC")[:2]:
            source.update(status="included", includedBy={"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])
        self.assertEqual(self.new(), "2 sources.")
        self.approve("CP4", self.spike())
        demo = self.demo()
        for checkpoint in ("CP7a", "CP7b"):
            self.approve(checkpoint, demo)
        self.assertEqual(self.new(), "2 sources, 1 experiment, 1 demo.")
        wb.set_depth(self.work, "TOP-ai", None, False, [rules], "Fixed rules are enough")
        self.assertEqual(self.new(), "2 sources, 1 experiment, 1 demo. The solution uses no AI.")

    def test_only_what_was_really_tried_or_included(self):
        spike, demo = self.spike(), self.demo()
        self.approve("CP4", spike, "rejected")
        self.approve("CP7a", demo, "rejected")
        self.approve("CP1", spike)
        source = self.work.items("SRC")[0]
        source.update(status="excluded", includedBy={"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        self.assertEqual(self.new(), "no answer, source or decision.")
        self.change(spike, createdCycle="C001")
        self.assertEqual(self.new(), "1 experiment.")
        self.change(spike, status="cancelled")
        self.assertEqual(self.new(), "no answer, source or decision.")

    def test_what_was_switched_on_for_the_project(self):
        entry = self.work.cycle_record("C001")
        for names, line, listed in ((["spike"], "experiments are switched on for this project.", "- experiments"),
                                    (["spike", "demo"], "experiments and demos are switched on for this project.", "- experiments\n- demos")):
            self.work.save_cycle_record({**entry, "enabled": names})
            card = wb.upload_card(self.work, TARGET)
            self.assertEqual(self.new(), line)
            self.assertIn(f"New: {line}", card["card"]["message"])
            self.assertIn(f"Switched on for this project:\n{listed}\n\n", card["details"] + "\n\n")
        self.say(self.question("Who runs it?"))
        self.assertEqual(self.new(), f"{line} 1 answer.")

    def test_a_handed_over_question_counts_once(self):
        skipped, asked = self.question("Who runs it?", "Technical lead", "technical-lead"), self.question("Who will run it?")
        root, evidence = str(self.work.root), self.statement("The board runs it.")
        for argv in (("start", "--decision", "none"), ("card", "--id", skipped, "--mark-asked"),
                     ("answer", "--id", skipped, "--skip", "--by", PERSON), ("follow-up", "--id", skipped, "--follow-up", asked)):
            code, result = self.cli("question", argv[0], "--root", root, *argv[1:])
            self.assertEqual(code, 0, result)
        self.fresh()
        self.assertEqual(self.from_file(asked, evidence)[0], 0)
        self.assertEqual(self.new(), "1 answer.")

    def test_decisions_with_their_state(self):
        dp, missing = self.point(), self.unlinked()
        self.assertEqual(self.new(), "no answer, source or decision.", "a comparison isn't a decision")
        self.routes(dp, missing, other=missing)
        self.decided(dp)
        self.assertEqual(self.new(), "Runtime: Power Automate (provisional).")
        self.say(missing)
        self.advise(dp)
        self.decided(dp)
        self.assertEqual(self.new(), "1 answer. Runtime: Power Automate (not accepted yet).")

    def test_a_record_that_is_only_accepted(self):
        dp = self.point()
        self.decided(dp)
        adr = self.adr(dp)
        self.change(dp, history=[{**entry, "cycle": "C000"} for entry in self.work.item(dp)["history"]])
        self.assertEqual(self.new(), "no answer, source or decision.")
        wb.accept_adr(self.work, adr, PERSON)
        self.assertEqual(self.new(), "Runtime: Power Automate (in force).")

    def test_a_provisional_replacement_does_not_displace_the_accepted_choice(self):
        dp = self.point()
        self.decided(dp)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.waiting(self.unlinked(), dp=dp, rec=1, reason=SUCCESSOR_REASON)
        self.assertEqual(self.new(), "Runtime: Power Automate (in force; provisional replacement: Azure Logic Apps).")

    def test_long_names_and_many_decisions(self):
        for number in range(4):
            self.decided(self.point(("Power Automate cloud flow with standard connectors and a very long name indeed", "B", "C"),
                                    title=f"Where and how the part with the number {number} of the whole finder runs every day"))
        text = self.new()
        self.assertTrue(text.endswith("; and 1 more."), text)
        self.assertEqual(text.count("…"), 6)
        card = wb.upload_card(self.work, TARGET)["card"]
        self.assertIn("It brings 4 proposed decisions; nothing is open.", card["question"])
        self.assert_readable(card["question"])
        self.assertLess(len(card["message"].split()), 130, "the longest possible one")


class Open(CardCase):
    """What is open, without a question or a statement."""

    def test_nothing_is_open(self):
        self.assertEqual(self.open(), "nothing.")

    def test_contradictions_come_first_and_each_question_counts_once(self):
        _, self.conflicting = self.conflict()
        self.assertEqual(self.open(), "your sources disagree on 1 point.")
        self.question("How long does it take?")
        self.change(self.conflicting, title="How long does the first loan last?")
        self.conflict()
        self.assertEqual(self.open(), "your sources disagree on 2 points; 1 question.")

    def test_technologies_without_a_final_decision(self):
        self.point(title="Where the data lives")
        self.assertEqual(self.open(), "Where the data lives isn't decided yet.")
        self.point(technology="Runtime")
        self.assertEqual(self.open(), "Where the data lives and Runtime aren't decided yet.")
        wb.technical_round(self.work, "start", "", None, wb._round_scope(self.work, ["Runtime", "Integration"], []))
        self.assertEqual(self.open(), "Where the data lives, Runtime and Integration aren't decided yet.")
        dp = self.point(title="How people are asked", technology="other")
        missing = self.unlinked()
        self.routes(dp, missing, other=missing)
        self.decided(dp)
        self.assertEqual(self.open(), "Where the data lives, Runtime and Integration aren't decided yet; "
                                      "How people are asked is provisional; 1 question.")

    def test_two_decisions_about_one_technology_keep_their_names(self):
        first, _ = (self.point(technology="Runtime", title=f"Runtime of the {part}") for part in ("finder", "import"))
        self.assertEqual(self.open(), "Runtime of the finder and Runtime of the import aren't decided yet.")
        self.decided(first)
        self.assertEqual(self.open(), "Runtime of the import isn't decided yet.")

    def test_without_ai_its_platform_is_not_open(self):
        rules = self.statement()
        self.point(technology="AI platform")
        self.assertEqual(self.open(), "AI platform isn't decided yet.")
        wb.set_depth(self.work, "TOP-ai", None, False, [rules], "Fixed rules are enough")
        self.assertEqual(self.open(), "nothing.")

    def test_a_rule_waits_for_a_person(self):
        self.point(("Keep it", "Delete it", "Archive it"), title="Retention", kind="rule")
        self.assertEqual(self.open(), "1 rule waits for a person.")


class TheCard(CardCase):
    """The card before the upload, and everything that it no longer has."""

    def test_the_card_is_short_and_the_list_is_complete(self):
        self.conflict()
        for number in range(7):
            self.question(f"Which rule applies to case {number} of the loans?")
        self.decided(self.point())
        wb.write_json(self.work.path(wb.WORK_MARKER), {**wb.read_json(self.work.path(wb.WORK_MARKER)), "uploadFiles": 82})
        result = wb.upload_card(self.work, TARGET)
        self.assertEqual(result["card"]["question"], 'Should Cowork upload cycle C001 to the folder "tool-library"? '
                         "It brings 1 proposed decision; still open: 1 contradiction and 7 questions.")
        self.assertIn("82 files need 2 approvals", result["card"]["descriptions"]["Upload"])
        text = result["card"]["message"]
        self.assertEqual([label for label, _ in points(text)], ["New", "Open", "Target", "Good to know"])
        self.assertLess(len(text.split()), 120)
        self.assertNotRegex(text.replace(TARGET, ""), r"[A-Z]{1,4}-\d{3}|\?|A loan lasts")
        details = result["details"]
        self.assertEqual(details, wb.open_points(self.work))
        for number in range(7):
            self.assertIn(f"\n- Which rule applies to case {number} of the loans? (End-user representative)", details)
        for words in ("A loan lasts 7 days.", "(Business owner can settle it)", "Required:", "Next: "):
            self.assertIn(words, details)
        self.assertNotIn("more", details.split("Required:")[0])

    def test_the_longest_question_of_the_card(self):
        many, most = [f"{n} of these" for n in range(12)], list(range(12))
        with mock.patch.object(wb, "_brought", return_value=(
                ["12 answers", "12 sources", "2 experiments", "2 demos"], [{"status": "decided"}, {"status": "proposed"}] * 2, True)), \
                mock.patch.object(wb, "_open_state", return_value=(most, many, many, many, [{"id": f"Q-{n}"} for n in most])), \
                mock.patch.object(wb, "short_summary", return_value=""):
            question = wb.upload_card(self.work, "Projects/" + "long name " * 9)["card"]["question"]
        self.assert_readable(question)
        self.assertIn("2 decisions, 2 proposed decisions and the choice to use no AI; still open: 12 contradictions, 12 undecided technologies", question)

    def closed(self, implication, outcome="partially-confirmed", **fields):
        spike = self.spike()
        self.approve("CP4", spike)
        self.change(spike, status="closed", outcome=outcome, implication=implication, **fields)
        return spike

    def test_the_result_of_an_experiment_comes_first(self):
        """In a live run, the card only said "1 experiment", so somebody could upload without knowing the result (#574)."""
        before = wb.upload_card(self.work, TARGET)["card"]
        self.closed("Reminders run at 06:00,\n because a run in the evening reminded people wrongly.")
        card = wb.upload_card(self.work, TARGET)["card"]
        result = ("Result of the experiment: Reminders run at 06:00, because a run in the evening reminded people wrongly "
                  "(partially confirmed). ")
        self.assertEqual(card["question"], result + before["question"].replace("no answer, source or decision", "1 experiment"))
        self.assertEqual(card["header"], before["header"])
        self.assert_readable(card["question"], 3)

    def test_each_outcome_and_several_experiments(self):
        for outcome in ("confirmed", "refuted", "inconclusive"):
            with self.subTest(outcome):
                spike = self.closed("One step handles all answers", outcome)
                self.assertTrue(wb.upload_card(self.work, TARGET)["card"]["question"].startswith(
                    f"Result of the experiment: One step handles all answers ({outcome}). Should"))
                self.change(spike, implication=None)
                self.assertTrue(wb.upload_card(self.work, TARGET)["card"]["question"].startswith(
                    f"Result of the experiment: {outcome}. Should"))
                self.change(spike, status="cancelled")
        for _ in range(2):
            self.closed("The queue handles one answer after the other, and " + "nobody is confirmed twice " * 20)
        question = wb.upload_card(self.work, TARGET)["card"]["question"]
        self.assertTrue(question.startswith("Results of 2 experiments: The queue handles one answer after the other"), question)
        self.assertEqual((question.count("… (partially confirmed)"), question.count("; The queue handles")), (2, 1), question)
        self.assert_readable(question, 3)

    def test_the_result_is_worth_more_than_the_numbers(self):
        """The numbers also stand directly above the card."""
        numbers = {"_new_numbers": "5 answers, 2 sources, 1 experiment, 1 demo, 3 decisions and 2 proposed decisions",
                   "_open_numbers": "1 contradiction, 2 undecided technologies, 1 provisional decision and 7 questions"}
        result = "Reminders run at 06:00, because a run in the evening reminded people wrongly"
        with mock.patch.multiple(wb, **{name: mock.Mock(return_value=text) for name, text in numbers.items()}):
            before = wb.upload_card(self.work, TARGET)["card"]["question"]
            self.closed("One step handles all answers", "confirmed")
            self.assertTrue(wb.upload_card(self.work, TARGET)["card"]["question"].endswith(f"(confirmed). {before}"))
            for count in (2, 3):
                self.closed(result)
                question = wb.upload_card(self.work, TARGET)["card"]["question"]
                with self.subTest(count):
                    self.assert_readable(question, 3)
                    self.assertTrue(question.endswith(f'. {before.split("? ")[0]}?'), question)
                    self.assertEqual(question.count("(partially confirmed)"), count - 1)
                    self.assertEqual(f"{result} (" in question, count == 2, question)

    def test_only_a_result_of_this_cycle_is_new(self):
        before = wb.upload_card(self.work, TARGET)["card"]["question"]
        old = self.spike()
        self.change(old, status="closed", outcome="confirmed", implication="Known since the last cycle.", approval={
            "by": PERSON, "at": "2026-12-10T10:00:00Z", "cycle": "C000"})
        with mock.patch.object(wb, "_record_of", return_value=self.work):
            self.assertEqual(wb.upload_card(self.work, TARGET)["card"]["question"], before)
        self.assertIn("Result of the experiment: Known since the last cycle (confirmed).", wb.upload_card(self.work, TARGET)["card"]["question"],
                      "approved in the last cycle, closed in this one")
        for status in ("approved", "running", "cancelled"):
            self.change(old, status=status)
            self.assertNotIn("Result", wb.upload_card(self.work, TARGET)["card"]["question"])

    def test_the_folder_has_its_short_name(self):
        for folder in ("https://contoso.sharepoint.com/sites/a/Shared%20Documents/Tool%20library/Architecture-drafts/C001",
                       "https://contoso.sharepoint.com/sites/a/Shared%20Documents/Tool%20library/Architecture/",
                       "C:\\Projects\\Tool library\\Architecture\\Architecture-drafts\\C001", "Documents/Tool library", "Tool library"):
            with self.subTest(folder):
                name = "Architecture" if "Architecture\\Architecture-drafts" in folder else "Tool library"
                self.assertEqual(wb._folder_name(folder), name)

    def test_the_list_names_the_facts_of_an_undecided_technology(self):
        facts = {code: self.statement() for code in wb.DECIDING_FACTS["Runtime"] if code != "QB-DLV-13"}
        wb.technical_round(self.work, "start", "", None, wb._round_scope(
            self.work, ["Runtime"], [f"{code}={ref}" for code, ref in facts.items()]))
        self.assertIn("Not decided yet:\n- Runtime (whether the network must be closed: Security / compliance officer, nobody was asked)",
                      wb.open_points(self.work))
        self.assertEqual(self.open(), "Runtime isn't decided yet.")

    def test_both_depend_on_neither_the_date_nor_the_folder(self):
        self.conflict()
        for text in (wb.short_summary(self.work), wb.open_points(self.work)):
            self.assertNotIn(str(self.tmp), text)
            self.assertNotIn(wb.today(), text)


class RoundEnd(CardCase):
    """The card for Stop or Continue."""

    def round(self, count, *, limit="5", customers=0, decision="none"):
        lead = [self.question(f"Which case is number {n}?", "Technical lead", "technical-lead") for n in range(count)]
        for number in range(customers):
            self.question(f"Who owns part {number}?")
        root = str(self.work.root)
        self.assertEqual(self.cli("question", "start", "--decision", decision, "--round-size", limit, "--root", root)[0], 0)
        for ref in lead[:int(limit)]:
            for argv in (("card", "--mark-asked", "--format", "native"),
                         ("answer", "--by", PERSON, "--choice", "2", "--response-source", "human")):
                self.assertEqual(self.cli("question", argv[0], "--root", root, "--id", ref, *argv[1:])[0], 0)
        self.fresh()
        return lead

    def shown(self):
        decision = self.summary()["decision"]
        self.assert_readable(decision["question"])
        self.assertEqual([label for label, _ in points(decision["message"])], ["Open", "Target", "Saved"])
        return dict(points(decision["message"])), decision

    def test_the_result_of_an_experiment_comes_first_here_too(self):
        self.round(6)
        before = self.shown_now()
        spike = self.spike()
        self.approve("CP4", spike)
        self.change(spike, status="closed", outcome="confirmed", implication="One step handles all answers.")
        question = wb.round_summary(self.work, "unverified")["decision"]["question"]
        self.assertEqual(question, f"Result of the experiment: One step handles all answers (confirmed). {before}")
        self.assert_readable(question, 3)

    def shown_now(self):
        question = wb.round_summary(self.work, "unverified")["decision"]["question"]
        self.assert_readable(question)
        return question

    def test_the_numbers_are_those_of_the_questions_that_wait(self):
        self.round(6, customers=4)
        text, decision = self.shown()
        self.assertEqual(text["Open"], "1 question for you, 4 for others.")
        self.assertEqual(decision["question"], "Stop here, or continue with 1 more question for you? Also open: 4 other questions.")
        self.assertEqual(decision["descriptions"], {
            "Stop": "The review comes next. Nothing is uploaded or saved without asking you.",
            "Continue": "Your answers can lead to more questions."})
        self.assertEqual(decision["details"], wb.open_points(self.work))
        self.assertEqual(decision["details"].count("Who owns part 3? (End-user representative)"), 1)
        self.assertEqual(decision["options"], ["Stop", "Continue"])

    def test_more_than_a_round_takes(self):
        self.round(14)
        self.assertEqual(self.shown()[1]["question"],
                         "Stop here, or continue with the next 5 of 9 questions for you? Nothing else is open.")

    def test_deciding_facts_count_once_with_and_without_a_question(self):
        wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Must the network be closed?", "whyItMatters": "Test.",
            "audience": "technical-lead", "verifyWith": {"stakeholderRole": "Security officer", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in "ABC"], "decides": "QB-DLV-13"})
        entry = self.work.cycle_record("C001")
        wb.technical_round(self.work, "start", "", None, wb._round_scope(self.work, ["Runtime"], [
            f"{code}={self.statement()}" for code in wb.DECIDING_FACTS["Runtime"] if code not in ("QB-DLV-13", "QB-OPS-01")]))
        self.question("Is there a fixed date?", "Technical lead", "technical-lead")
        with mock.patch.object(wb, "SPARSE_MAX_QUESTIONS", 8):
            budget = wb.question_budget(self.work)
            self.assertEqual(len(wb._waiting_questions(self.work, budget)), 3, entry["id"])
            self.assertNotIn("waiting", budget, "only the card needs it")

    def test_after_the_last_review_no_question_can_come(self):
        self.round(6)
        with mock.patch.object(wb, "review_iterations", return_value=3), \
                mock.patch.object(wb, "review_limit", return_value=3):
            question = self.shown_now()
        self.assertEqual(question, "Stop here or continue? No more questions can come in this cycle; still open: 1 question.")

    def test_contradictions_and_technologies_stay_first(self):
        self.conflict()
        self.point()
        self.round(6)
        text, decision = self.shown()
        self.assertEqual(text["Open"], "your sources disagree on 1 point; Runtime isn't decided yet; 1 question for you.")
        self.assertTrue(decision["question"].endswith("Also open: 1 contradiction and 1 undecided technology."))

    def test_the_question_of_a_contradiction_counts_once(self):
        _, question = self.conflict()
        self.change(question, audience="technical-lead", customerAnswerable=False)
        self.round(5)
        self.assertEqual(self.shown()[0]["Open"], "your sources disagree on 1 point.")

    def test_the_target_of_a_shared_and_of_a_test_record(self):
        self.round(6)
        manifest = self.work.require_manifest()
        for test, root, expected in ((False, "https://contoso.sharepoint.com/sites/a/Shared%20Documents/x", "https://contoso.sharepoint.com/"),
                                     (True, "file:///C:/Projects/x", "test record, C:\\Projects\\x"),
                                     (True, "https://contoso-my.sharepoint.com/personal/x/Documents/y", "test record, https://contoso-my")):
            with self.subTest(root):
                manifest["project"]["testRecord"] = test
                manifest["locations"].update(sharepointRoot=root, localPath="C:\\Projects\\x")
                self.work.save_manifest(manifest)
                text = wb.round_summary(self.work, "unverified")["decision"]["message"]
                self.assertTrue(dict(points(text))["Target"].startswith(expected), text)


class Approvals(CardCase):
    """A card that asks for a permission."""

    def gate(self):
        source = self.item("SRC", type="web-public", title="Batching", status="proposed",
                           location="https://learn.microsoft.com/en-us/graph/json-batching")
        card = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include it?",
                                                       "whyItMatters": "Only approved sources count."})["id"]
        return source, card

    def shown(self, ref, fmt="native"):
        return wb.render_card(self.work, self.work.item(ref), fmt)

    def test_an_approval_has_no_default_and_a_fact_has_one(self):
        _, gate = self.gate()
        for ref, default in ((gate, False), (self.question("Who runs it?"), True)):
            with self.subTest(ref):
                shown = self.shown(ref, "json")
                self.assertEqual((shown["default"], shown["choices"][0]["default"]), (1 if default else None, default))
                self.assertTrue(shown["choices"][0]["label"].startswith("I don't know yet"))
                for fmt in ("native", "text", "markdown"):
                    self.assertEqual("(default)" in str(self.shown(ref, fmt)), default, fmt)
                self.assertEqual("Skip approves nothing" in self.shown(ref, "text"), not default)

    def test_sources_have_their_site_on_the_card_and_the_address_above_it(self):
        _, gate = self.gate()
        card = self.shown(gate)
        self.assertTrue(card["question"].endswith("Public sources: Batching (learn.microsoft.com)"), card["question"])
        self.assertIn("https://learn.microsoft.com/en-us/graph/json-batching", card["message"])

    def test_an_approval_that_an_earlier_build_showed_can_still_be_answered(self):
        source, gate = self.gate()
        wb.mark_asked(self.work, gate)
        card = self.shown(gate)
        first = card["options"][0]
        old = {**card, "question": card["question"].split("Public sources:")[0] + card["sourceText"],
               "options": [{**first, "label": f"{first['label']} (default)"}, *card["options"][1:]]}
        self.change(gate, presentationDigest=wb._fingerprint(old))
        self.assertEqual(self.shown(gate), card)
        self.change(source, title="Another page")
        with self.assertRaisesRegex(wb.WorkbenchError, "presentation changed"):
            self.shown(gate)
        self.change(source, title="Batching")
        wb.apply_answer(self.work, gate, 2, None, PERSON, response_source="human")
        self.assertEqual(self.work.item(gate)["status"], "answered")


class NextConversation(UploadCase):
    """The sentence that a person copies after a save."""

    def expected(self):
        slug = self.project.require_manifest()["project"]["id"].removeprefix("PRJ-")
        return f"Continue architecture design for {slug}."

    def assert_continuation(self, result, expected):
        self.assertEqual((result["continueWith"], result["afterSave"]), (expected, expected))

    def test_it_is_for_after_the_save(self):
        self.assert_continuation(self.handoff()[1], self.expected())
        self.assertIn("After the save, open a new conversation", wb.render_start_here(self.project))

    def test_the_preparation_of_a_draft_returns_it(self):
        draft = self.manual_draft()
        self.assert_continuation(self.command("upload", "prepare", "--folder", str(draft)), self.expected())
        path = draft / "11-Cycle-History/C001/cycle.json"
        wb.write_json(path, {key: value for key, value in wb.read_json(path).items() if key != "projectId"})
        self.assert_continuation(self.command("upload", "prepare", "--folder", str(draft)), None)


class SkillTexts(unittest.TestCase):
    """What the skills say about cards, typed text and the next conversation."""

    ROOT = golden.WORKBENCH_ROOT / "skills"

    def words(self, name):
        return " ".join((self.ROOT / name).read_text("utf-8").split())

    def test_an_answer_ends_the_turn_and_the_card_comes_back(self):
        text = (self.ROOT / "_shared/interaction-standard.md").read_text("utf-8")
        rule = next(" ".join(part.split()) for part in text.split("\n\n") if part.startswith("**Text typed into"))
        for card in ("Stop / Continue", "Upload / Not now"):
            with self.subTest(card=card):
                self.assertIn(card, rule.split("**")[1])
        for part in ("never the choice", "last message of your turn, without a card", 'Write "go on"', "from the current state"):
            self.assertIn(part, rule)

    def test_the_upload_step(self):
        step = self.words("arch-orchestrator/commit-modes.md").split("### Upload the files")[1].split("### Choose a mode")[0]
        for part in ("Never ask on a card of your own whether to save or upload", "On **Not now** show `details`",
                     'End with "Write go on"',
                     '"Open a new conversation and write: {`afterSave`}"', "say nothing else about deleting"):
            self.assertIn(part, step)
        self.assertNotRegex(step, "names contradictions, open questions and decisions")

    def test_small_points_of_the_live_run(self):
        for name, words in (
                ("arch-onboarding/SKILL.md", "put their name and words in `rationale`"),
                ("arch-context/SKILL.md", "`rationale` has the name and the words"),
                ("arch-context/SKILL.md", "in this request or when the project was created, and sources an earlier cycle"),
                ("arch-orchestrator/commit-modes.md", "Never say that the cycle has to be discarded"),
                ("_shared/interaction-standard.md", "Don't announce or number facts and questions"),
                ("_shared/interaction-standard.md", 'IDs ("DP-002"), counters')):
            self.assertIn(words, self.words(name), name)
        self.assertNotIn("word for word", self.words("arch-orchestrator/SKILL.md"))
        for text in (self.words("arch-review/SKILL.md"), (golden.WORKBENCH_ROOT / "tools/workbench.py").read_text("utf-8")):
            self.assertNotIn("discard uncommitted work", text)

    def test_every_closing_message_names_the_new_conversation(self):
        for name, word in (("arch-orchestrator/SKILL.md", "Continue"), ("arch-onboarding/SKILL.md", "Run")):
            self.assertIn(f'"Open a new conversation and write: {word} architecture design for ', self.words(name), name)

    def test_a_pending_draft_stays_in_its_conversation(self):
        last = self.words("arch-orchestrator/SKILL.md").split("**How to continue:**")[1]
        self.assertRegex(last, "^ before the upload .*Don't close this conversation.*Only after a save .*Open a new conversation")

    def test_the_design_describes_both_texts(self):
        text = (self.ROOT.parent / "docs/implementation-design.md").read_text("utf-8")
        line = next(line for line in text.splitlines() if line.startswith("`short_summary` in the helper"))
        for part in ("in two lines", "`open_points` is the complete list"):
            self.assertIn(part, line)

    def test_a_cycle_starts_with_a_sentence(self):
        self.assertIn("Before the first command, say in one sentence", self.words("arch-orchestrator/SKILL.md"))


if __name__ == "__main__":
    unittest.main()
