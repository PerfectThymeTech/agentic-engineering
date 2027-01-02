"""Decisions that become final when their own facts are there (#450)."""

from __future__ import annotations

import datetime as dt
import itertools
import json
import re
import shlex
import shutil
import unittest
from unittest import mock

import golden
from support import disposition_card, deliver_review, review_and_pack, supply_views, wb
from test_research_saves import FOLDER, draft_mode, mapping_evidence
from test_technology_decisions import (DecisionCase, ExampleCase, PERSON, REASON, SUCCESSOR_REASON, bank, candidates,
                                       example)

AUTHOR = "Kim Berg (coordinator)"
SKILLS = golden.WORKBENCH_ROOT / "skills"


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
        return "\n".join(self.work.path(p).read_text("utf-8") for p in (wb.BRIEF, wb.CURRENT_STATUS, wb.BACKLOG, wb.CONTEXT_SUMMARY))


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

    def test_a_numbered_file_answer_shows_the_choice_and_the_original_statement(self):
        question = self.fact(self.point())
        words = "Two people in the office configure all the tools."
        evidence = self.statement(words)
        self.assertEqual(self.from_file(question, evidence, 2)[0], 0)
        answer = self.work.item(question)["answer"]
        self.assertNotEqual(answer["text"], words)
        brief = self.pages()
        for text in (f"Answer: {answer['text']}", f"Statement: {words}", AUTHOR, "2026-01-15", evidence):
            self.assertIn(text, brief)

    def test_what_does_not_count(self):
        dp = self.point()
        question = self.fact(dp)
        wb.apply_answer(self.work, question, 2, None, PERSON, from_request=True, response_source="delegated")
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [question])
        other = self.statement("Developers maintain it.")
        cases = {"inferred": self.statement(inferred=True),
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
        self.change(evidence, freshness="superseded")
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


class TestProjects(FactCase):
    """A test agent stands in for a person in a test project, and nowhere else."""

    agent = "Test agent"

    def ask(self, item, choice=2, by="Kim Berg"):
        question = wb.add_item_with_rules(self.work, "Q", item)["id"]
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, choice, None, by, response_source="scripted")
        return self.work.item(question)

    def finding(self):
        finding = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence", "description": "Unproven",
            "evidence": ["EVD-001"], "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        deliver_review(self.work)
        return finding

    def test_an_answer_counts_and_names_the_test_agent(self):
        dp = self.point()
        for number, given in enumerate(("Kim Berg", "user", "Test agent", "test agent for Kim Berg", "Project owner")):
            with self.subTest(given):
                question = self.fact(dp, f"Who maintains part {number}?")
                result = wb.apply_answer(self.work, question, 2, None, given, from_request=True,
                                         response_source="scripted")
                self.assertEqual((result["status"], result.get("proposal")), ("answered", None))
                self.assertEqual(self.work.item(question)["answer"]["by"], self.agent)
                self.assertTrue(wb.answered(self.work, question))
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [])
        self.assertEqual(wb.current_proposals(self.work), [])
        pages = self.pages()
        self.assertIn(self.agent, pages)
        self.assertNotIn("Kim Berg", pages)

    def test_an_open_or_assumed_answer_is_not_a_suggestion(self):
        dp = self.point()
        for kind, status in (("assumption", "unknown-verify"), ("new-information", "open"), ("partial", "answered")):
            with self.subTest(kind):
                question = self.fact(dp, f"Who maintains it ({kind})?")
                wb.apply_answer(self.work, question, 6, "Perhaps the office.", "Kim Berg", kind, from_request=True,
                                response_source="scripted")
                self.assertEqual(self.work.item(question)["status"], status)
                self.assertIsNone(wb.proposal(self.work.item(question)))
                self.assertFalse(wb.answered(self.work, question))

    def test_checkpoint_cards(self):
        source = self.ask({"variant": "source-inclusion", "title": "Include it?", "whyItMatters": "Test.",
                           "ref": self.work.items("SRC")[0]["id"]})
        self.assertEqual((source["status"], source["answer"]["by"]), ("answered", self.agent))
        demo = self.ask({"variant": "demo", "title": "Show it?", "whyItMatters": "Test."}, 3)
        self.assertTrue(wb.answered(self.work, demo["id"]))
        self.assertNotIn(demo["id"], wb.question_budget(self.work)["pendingGates"])
        with self.assertRaises(wb.WorkbenchError):
            question = wb.add_item_with_rules(self.work, "Q", {"variant": "demo", "title": "Again?",
                                                               "whyItMatters": "Test."})["id"]
            wb.mark_asked(self.work, question)
            wb.apply_answer(self.work, question, 2, None, "Kim Berg", response_source="delegated")

    def test_a_spike_and_a_demo_are_approved(self):
        for work in (self.project, self.work):
            manifest = work.require_manifest()
            for name in ("spike", "demo"):
                manifest["capabilities"][name]["enabled"] = True
            work.save_manifest(manifest)
        supplied = "Kim Berg"

        def approve(checkpoint, decision, ref, field):
            code, result = self.cli("approve", "--root", str(self.work.root), "--checkpoint", checkpoint,
                                    "--by", supplied, "--decision", decision, "--ref", ref)
            self.assertEqual(code, 0, result)
            self.assertEqual(self.fresh().item(ref)[field]["by"], self.agent)

        asked = self.ask({"variant": "spike", "topic": "TOP-business", "depthLevel": "L0", "title": "Try it?",
                          "whyItMatters": "Test."}, 3)["id"]
        plan = "07-Technical-Spikes/SPK-001-x/spike-plan.md"
        wb.write_text(self.work.path(plan), "# plan\n")
        spike = wb.add_item_with_rules(self.work, "SPK", {
            "question": "Can X do Y?", "gateQuestion": asked, "timeboxHours": 4, "environment": "repo",
            "dataPolicy": "synthetic-only", "plan": plan})["id"]
        approve("CP4", "plan approved", spike, "approval")
        self.change(spike, status="approved")
        self.assertTrue(wb.spike_gate(self.fresh(), spike)["allowed"], wb.spike_gate(self.work, spike))
        asked = self.ask({"variant": "demo", "title": "Show it?", "whyItMatters": "Test."}, 3, supplied)["id"]
        demo = wb.add_item_with_rules(self.work, "DEM", {
            "type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only",
            "requestedBy": {"question": asked, "by": supplied, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})["id"]
        folder = self.work.path(f"10-Demonstrations/{demo}-journey")
        wb.write_text(folder / "storyboard.md", "Scene 1")
        story = folder / "storyboard.md"
        with self.assertRaisesRegex(wb.WorkbenchError, "valid storyboard approval"):
            wb.record_approval(self.work, "CP7b", self.agent, "final media approved", [demo])
        self.assertEqual(story.read_text("utf-8"), "Scene 1")
        approve("CP7a", "storyboard approved", demo, "storyboardApproval")
        self.change(demo, status="storyboard-approved")
        gate = wb.demo_gate(self.work, self.work.item(demo), "prototype")
        self.assertTrue(gate["allowed"], gate)
        wb.write_text(folder / "disclosures.md", "".join(f"## {text}\n" for text in wb.DEMO_DISCLOSURES))
        disclosures = folder / "disclosures.md"
        unmarked = disclosures.read_bytes()
        with self.assertRaisesRegex(wb.WorkbenchError, "distinct file paths"):
            wb.record_approval(self.work, "CP7b", self.agent, "final media approved", [demo])
        self.assertEqual(disclosures.read_bytes(), unmarked)
        wb.write_text(self.work.root / ".workbench-preview" / demo / "demo.txt", "Approved synthetic media")
        asset = folder / "media/demo.txt"
        self.change(demo, status="recorded", media=[asset.relative_to(self.work.root).as_posix()])
        approve("CP7b", "final media approved", demo, "finalApproval")
        self.change(demo, status="final-approved")
        gate = wb.demo_gate(self.work, self.work.item(demo), "publish")
        self.assertTrue(gate["allowed"], gate)

    def test_the_skill_texts_lead_through_both_gates(self):
        """The question, the pages and the approvals exactly as arch-spike and arch-demo describe them (#500)."""
        for work in (self.project, self.work):
            manifest = work.require_manifest()
            for name in ("spike", "demo"):
                manifest["capabilities"][name]["enabled"] = True
            work.save_manifest(manifest)
        dp = self.point()
        skills = {name: (SKILLS / name / "SKILL.md").read_text("utf-8") for name in ("arch-spike", "arch-demo")}
        later = re.compile(r"\{[^{}]*approved(?:[^{}]|\{[^{}]*\})*\}|(?<=\*\*Approved:\*\* )\{date\}", re.I)

        def command(skill, checkpoint, ref):
            text = next(c for c in re.findall(r"`(?:workbench\.py )?(approve [^`]+)`", skills[skill]) if checkpoint in c)
            for old, value in (("<name>", "Kim Berg"), ("SPK-###", ref), ("DEM-###", ref)):
                text = text.replace(old, value)
            code, result = self.cli(*(str(self.work.root) if part == "<work>" else part for part in shlex.split(text)))
            self.assertEqual(code, 0, result)
            self.fresh()

        def approve(skill, checkpoint, ref, page, template, status):
            path = self.work.path(page)
            wb.write_text(path, (SKILLS / skill / "templates" / template).read_text("utf-8"))
            command(skill, checkpoint, ref)
            self.change(ref, status=status)
            wb.write_text(path, later.sub("approved", path.read_text("utf-8")))  # What the page leaves open until then.

        def requested(skill, item):
            """The person has clearly asked for it, so the skill's own command answers the question (#521)."""
            question = wb.add_item_with_rules(self.work, "Q", item)["id"]
            words = 'Show "Find a backup" for $5 – it\'s for Kim\\Toni `today`'
            text = re.search(r"`workbench\.py (question answer [^`]+)`", skills[skill])[1]
            for old, value in (("<work>", self.work.root.as_posix()), ("Q-###", question), ("<2|3|4>", "3"),
                               ("<name>", "Kim Berg"), ("<their words, shell-quoted>", shlex.quote(words))):
                self.assertIn(old, text if old not in ("<2|3|4>",) else old)
                text = text.replace(old, value)
            code, result = self.cli(*shlex.split(text))
            self.assertEqual((code, result.get("status")), (0, "answered"), result)
            self.fresh()
            self.assertEqual(self.work.item(question)["answerEvents"][-1]["quote"], words)
            return question

        step = skills["arch-spike"].split("**Spike question.**")[1].split("|")[0]
        asked = requested("arch-spike", {
            "variant": "spike", "topic": "TOP-business", "depthLevel": "L0", "title": "Try it?", "whyItMatters": "Test.",
            "customerAnswerable": False, **({"ref": dp} if "`ref` =" in step else {})})
        plan = "07-Technical-Spikes/SPK-001-x/spike-plan.md"
        spike = wb.add_item_with_rules(self.work, "SPK", {
            "question": "Can X do Y?", "gateQuestion": asked, "decisionPoints": [dp], "timeboxHours": 4,
            "environment": "cowork", "dataPolicy": "synthetic-only", "plan": plan})["id"]
        approve("arch-spike", "CP4", spike, plan, "spike-plan.template.md", "approved")
        self.assertEqual(wb.spike_gate(self.fresh(), spike)["reasons"], [])
        wb.write_text(self.work.path("07-Technical-Spikes/SPK-001-x/evidence/try.py"), "print('synthetic')\n")

        asked = requested("arch-demo", {"variant": "demo", "title": "Show it?", "whyItMatters": "Test."})
        demo = wb.add_item_with_rules(self.work, "DEM", {
            "type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only", "requestedBy": {
                "question": asked, "by": self.agent, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})["id"]
        folder = f"10-Demonstrations/{demo}-journey"
        approve("arch-demo", "CP7a", demo, f"{folder}/storyboard.md", "storyboard.template.md", "storyboard-approved")
        self.assertEqual(wb.demo_gate(self.fresh(), self.work.item(demo), "prototype")["reasons"], [])
        wb.write_text(self.work.path(f"{folder}/disclosures.md"), "".join(f"## {x}\n" for x in wb.DEMO_DISCLOSURES))
        names = ("demo.mp4", "prototype.html")
        for name in names:
            wb.write_text(self.work.root / ".workbench-preview" / demo / name, f"Synthetic {name}")
        self.change(demo, media=[f"{folder}/media/{name}" for name in names],
                    prototypeLink=f"{folder}/media/prototype.html")
        command("arch-demo", "CP7b", demo)
        self.change(demo, status="final-approved")
        self.assertEqual(wb.demo_gate(self.work, self.work.item(demo), "publish")["reasons"], [])
        for name in names:
            wb.write_text(self.work.path(f"{folder}/media/{name}"), f"Synthetic {name}")
        self.assertEqual(wb.demo_gate(self.fresh(), self.work.item(demo), "publish")["reasons"], [])
        problems = wb.validate_tree(self.work)["problems"]
        self.assertFalse([p for p in problems if spike in p or demo in p], problems)

    def test_the_test_note_leaves_approved_pages_alone(self):
        with mock.patch.object(wb, "_add_test_note"):  # Approved with an earlier version.
            self.test_a_spike_and_a_demo_are_approved()
        plan, storyboard = (next(self.work.root.rglob(name)) for name in ("spike-plan.md", "storyboard.md"))
        wb._add_test_note(self.fresh())
        self.assertEqual((plan.read_text("utf-8"), storyboard.read_text("utf-8")), ("# plan\n", "Scene 1"))

    def test_a_rule_is_selected_with_a_scripted_card(self):
        dp = self.point(("Keep it", "Delete it", "Archive it"), kind="rule")
        point = self.work.item(dp)
        card = self.ask({"purpose": "CP3", "ref": dp, "topic": "TOP-business", "depthLevel": "L0",
                         "title": "Which rule?", "whyItMatters": "Test.",
                         "forward": [{"label": self.work.item(o)["name"], "optionId": o} for o in point["options"]]})
        wb.select_option(self.work, dp, point["options"][0], card["answer"]["by"])
        self.assertEqual(self.work.item(dp)["selection"]["by"], self.agent)
        self.assertTrue(wb._bound_selection(self.work, self.work.item(dp)))

    def test_a_blocking_finding_is_decided_with_a_recorded_approval(self):
        finding = self.finding()
        card = disposition_card(self.work, finding, "Kim Berg", 4, source="scripted")
        self.assertEqual((card["status"], card["answer"]["by"]), ("answered", self.agent))
        with self.assertRaisesRegex(wb.WorkbenchError, "named actor"):
            wb.dispose_finding(self.work, finding, "deferred", "Kim Berg", "Later", None, "Service owner", "C002")
        approval = wb.dispose_finding(self.work, finding, "deferred", self.agent, "Later", None, "Service owner",
                                      "C002")["approval"]
        self.assertEqual((approval["by"], approval["responseSource"], approval["question"]),
                         (self.agent, "scripted", card["id"]))
        self.assertEqual(self.work.item(finding)["disposition"], "deferred")
        self.assertEqual(wb._check_cp6(self.work, self.work.cycle_record("C001")), [])
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_a_fix_is_ordered_with_an_approval_too(self):
        finding = self.finding()
        disposition_card(self.work, finding, "Test agent", 2, source="scripted")
        approval = wb.dispose_finding(self.work, finding, "open", "Test agent", None, None, None, None)["approval"]
        self.assertEqual((approval["decision"], approval["by"]), ("open", "Test agent"))
        self.assertEqual(wb._check_cp6(self.work, self.work.cycle_record("C001")), [])

    def test_a_test_agent_goes_all_the_way_to_a_save(self):
        dp = self.point()
        question = self.fact(dp)
        wb.apply_answer(self.work, question, 2, None, "Kim Berg", from_request=True, response_source="scripted")
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        wb.accept_adr(self.work, adr, "Test agent")
        wb.stop_clarification(self.work, "person-stopped", "Test agent", None)
        supply_views(self.work)
        for view in self.work.items("DIA"):
            if view["type"] == "c4-container":
                view["adrs"] = [adr]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        review_and_pack(self.work)
        wb.commit_cycle(self.project, self.work, "Test agent")
        saved = wb.Project(self.root)
        self.assertEqual((saved.item(adr)["status"], saved.item(adr)["acceptedBy"]["by"]), ("accepted", "Test agent"))
        self.assertEqual(saved.cycle_record("C001")["approvals"][-1]["by"], "Test agent")

    def test_a_suggestion_of_an_earlier_build_stays_one(self):
        dp = self.point()
        question = self.fact(dp)
        wb.apply_answer(self.work, question, 2, None, "Kim Berg", from_request=True, response_source="delegated")
        self.work.item(question)["answerEvents"][-1]["responseSource"] = "scripted"
        self.assertIsNotNone(wb.proposal(self.work.item(question)))
        self.assertEqual(wb.unresolved(self.work, self.work.item(dp)), [question])


class RealProject(FactCase):
    """Nothing in the record of a real project comes from a test agent."""

    golden_name = "sparse-first-call"

    def setUp(self):
        super(DecisionCase, self).setUp()
        self.project.save_cycle_record({**self.project.cycle_record("C000"), "startedBy": PERSON})
        manifest = self.project.require_manifest()
        identity = manifest["project"]["recordId"]
        manifest["project"]["testRecord"] = False
        manifest["people"].update(primaryOwner=PERSON, secondaryOwner=PERSON, deciders=[PERSON], reviewers=[])
        manifest["locations"].update(backend="onedrive-sync", sharepointRoot=FOLDER)
        manifest["onboarding"]["attestations"].update(
            {key: {"by": PERSON, "result": "pass", "at": wb.iso(wb.now_utc()), "recordId": identity,
                   "sharepointRoot": FOLDER} for key in ("R5", "R6")})
        self.project.save_manifest(manifest)
        self.root = self.copy_tree("OneDrive - Example/Group Library/Architecture")
        self.project = wb.Project(self.root, mapping_evidence(self.tmp / "mapping.json", self.root, identity, PERSON))
        self.work = self.start_cycle(PERSON)

    def register(self, prefix, change):
        change(self.work.items(prefix)[0])
        self.work.save_register(wb.PREFIX_REGISTER[prefix])

    def attempt(self, by=PERSON):
        self.fresh()
        review_and_pack(self.work, self.project)
        return wb.commit_cycle(self.project, self.work, by)

    def test_a_downloaded_copy_of_a_real_project_runs_the_whole_draft_mode(self):
        wb.discard_cycle(self.project, self.work, PERSON)
        draft_mode(self, self.project, PERSON)

    def test_the_save_works_without_such_a_name(self):
        self.register("EVD", lambda e: e.update(speakerOrAuthor="Tess Agent", statement="Test agent results are private."))
        self.attempt()
        self.assertEqual(wb.Project(self.root).require_manifest()["state"]["currentCycle"], "C001")

    def test_a_scripted_answer_is_refused(self):
        question = wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Who?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in "ABC"]})["id"]
        with self.assertRaisesRegex(wb.WorkbenchError, "test record"):
            wb.apply_answer(self.work, question, 2, None, "Kim Berg", from_request=True, response_source="scripted")

    def test_a_name_is_refused_before_anything_is_saved(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                  if p.is_file() and p.name != wb.MANIFEST}
        question = wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Who?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in "ABC"]})["id"]
        cycle = lambda change: (lambda e: (change(e), self.work.save_cycle_record(e)))(self.work.cycle_record("C001"))
        ways = {
            "an approval": lambda: cycle(lambda e: e["approvals"].append({
                "checkpoint": "CP2", "by": "Test agent", "at": wb.iso(wb.now_utc()), "decision": "noted",
                "refs": [question]})),
            "a set of answers": lambda: cycle(lambda e: e.update(transfers=[{
                "id": "a" * 32, "digest": "b" * 64, "by": "Test agent for Kim Berg", "at": wb.iso(wb.now_utc()),
                "created": []}])),
            "a statement": lambda: self.register("EVD", lambda e: e.update(speakerOrAuthor="Test agent")),
            "an edited file": lambda: self.register("Q", lambda q: q.update(
                status="deferred", deferral={"owner": " test  AGENT for Kim", "until": "C002"})),
            "an owner": lambda: wb.add_item_with_rules(self.work, "RSK", {
                "description": "Late", "likelihood": "low", "impact": "low", "owner": "Test agent", "status": "open",
                "now": None}),
        }
        kept = self.copy_work()
        for name, change in ways.items():
            self.restore_work(kept)
            with self.subTest(name):
                change()
                found = [p for p in wb.lint_tree(self.fresh())["problems"] if "a real project" in p]
                self.assertEqual(len(found), 1, found)
                self.assertRegex(found[0].casefold(), r"test +agent")
                with self.assertRaises(wb.WorkbenchError) as refused:
                    self.attempt()
                self.assertIn(found[0], refused.exception.details or [str(refused.exception)])
        self.restore_work(kept)
        with self.assertRaisesRegex(wb.WorkbenchError, "Test agent"):
            self.attempt("Test agent")
        after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                 if p.is_file() and p.name != wb.MANIFEST}
        self.assertEqual(before, after)

    def copy_work(self):
        target = self.tmp / "kept"
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(self.work.root, target)
        return target

    def restore_work(self, kept):
        shutil.rmtree(self.work.root)
        shutil.copytree(kept, self.work.root)
        self.fresh()

    def test_a_person_in_the_manifest_is_refused(self):
        manifest = self.work.require_manifest()
        manifest["people"]["deciders"] = ["Test agent"]
        self.work.save_manifest(manifest)
        self.assertTrue(any("a real project" in p for p in wb.lint_tree(self.fresh())["problems"]))

    def test_a_historical_approval_is_refused_in_a_real_project(self):
        history = self.work.cycle_record("C000")
        history["approvals"].append({"checkpoint": "CP1", "by": "Test agent", "at": history["startedAt"],
                                     "decision": "include", "refs": [self.work.items("SRC")[0]["id"]]})
        self.work.save_cycle_record(history)
        problems = wb.lint_tree(self.fresh())["problems"]
        self.assertTrue(any("C000/cycle.json" in p and "a real project" in p for p in problems), problems)


class CorrectedFacts(FactCase):
    """#635: a corrected fact doesn't ask anybody to accept the same choice again."""

    OLD = "Each sensor sends one reading every minute."
    NEW = "Each sensor sends one reading every two minutes."
    REASON = "Why: {} readings a minute are no problem.\n\nThis would change it: own calculations."

    def setUp(self):
        super().setUp()
        start, seconds = wb.now_utc(), itertools.count()  # Times are stored in seconds.
        clock = mock.patch.object(wb, "now_utc", side_effect=lambda: start + dt.timedelta(seconds=next(seconds)))
        clock.start()
        self.addCleanup(clock.stop)
        self.old = self.statement(self.OLD)
        self.dp = self.point(facts=[self.old])
        self.assertEqual(self.decide(self.dp, 0, self.REASON.format(530))[0], 0)
        self.record = self.adr(self.dp)
        self.change(self.record, sourceRefs=[self.old])
        wb.accept_adr(self.work, self.record, PERSON)

    def next_cycle(self):
        supply_views(self.work)
        self.work.items("DIA")[0]["adrs"] = [self.record]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)

    def correct(self, text=NEW):
        new = self.statement(text)
        self.change(self.old, freshness="superseded", supersededBy=new)
        return new

    def test_the_page_names_a_replaced_source_that_decided_nothing(self):
        """#693"""
        old, new = map(self.statement, ("It costs 400 euros a month.", "It costs 700 euros a month."))
        path = self.work.path(self.work.item(self.record)["file"])
        wb.write_text(path, f"{wb.HANDOFF_START}\nADR-only checks: the limit ({old}, {self.old}).\n{wb.HANDOFF_END}\n"
                      + path.read_text("utf-8"))
        text = wb.decision_text(self.work, self.work.item(self.dp))
        self.assertNotIn("Changed since", text)
        self.change(old, freshness="superseded", supersededBy=new)
        text = wb.decision_text(self.work, self.work.item(self.dp))
        self.assertIn(f"Changed since:\n- It costs 700 euros a month. ({new}), before: It costs 400 euros a month. ({old})", text)
        self.assertNotIn(self.old, text.partition("Changed since")[2])

    def outdated(self):
        return [f["affectedArtifacts"] for f in wb.deterministic_checks(self.work) if f["type"] == "STALE_DECISION"]

    # #657
    def test_a_corrected_fact_that_was_in_the_list_already_is_a_correction(self):
        new = self.statement(self.NEW)
        other = self.point(facts=[self.old, new])
        self.assertEqual(self.decide(other, 0, self.REASON.format(530))[0], 0)
        wb.accept_adr(self.work, self.adr(other), PERSON)
        self.change(self.old, freshness="superseded", supersededBy=new)
        code, result = self.decide(other, 0, self.REASON.format(265))
        self.assertEqual((code, result["pendingReplacement"]), (0, False), result)
        self.assertIn(f": {self.NEW} ({new}), before: {self.OLD} ({self.old}). The choice stays.", result["text"])

    def current_pages(self):
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        wb.render_handoff(self.work)
        wb.render_all(self.work)
        folder, cycle = pack.relative_to(self.work.root).as_posix(), self.work.current_cycle()
        return {rel: self.work.path(rel).read_text("utf-8") for rel in (
            self.work.item(self.dp)["file"], wb.BRIEF, wb.CURRENT_STATUS, f"{folder}/agenda.md",
            f"{folder}/slide-outline.md", f"11-Cycle-History/{cycle}/cycle-summary.md")}

    def test_the_same_choice_stays_accepted_and_every_page_has_the_current_fact(self):
        self.next_cycle()
        document = self.work.path(self.work.item(self.record)["file"]).read_bytes()
        new = self.correct()
        self.assertIn(f"{self.old} was corrected", self.messages("warnings"))
        self.assertEqual(self.outdated(), [[self.record]])
        code, result = self.decide(self.dp, 0, self.REASON.format(265))
        self.assertEqual(self.outdated(), [])
        self.assertEqual((code, result["pendingReplacement"], result["provisional"]), (0, False, False), result)
        self.assertEqual(self.work.item(self.dp)["facts"], [new])
        self.assertNotIn("pendingSelection", self.work.item(self.dp))
        self.assertNotIn("was corrected", self.messages("warnings"))
        self.assertEqual([adr["id"] for adr in self.work.items("ADR")], [self.record])
        line = (f"Corrected on {self.work.item(self.dp)['selection']['at'][:10]}: {self.NEW} ({new}), "
                f"before: {self.OLD} ({self.old}). The choice stays.")
        pages = self.current_pages()
        for rel, text in pages.items():
            with self.subTest(rel):
                self.assertEqual(text.replace(line, "").count(self.OLD), 0)
                self.assertNotIn("530 readings", text)
                self.assertNotIn("eplacement", text)
                if rel.endswith(("agenda.md", "cycle-summary.md")) or "03-Options" in rel:
                    self.assertEqual(text.count(line), 1)
        self.assertIn("265 readings", pages[self.work.item(self.dp)["file"]])
        self.assertEqual(wb._waiting_decisions(self.work), [])
        self.next_cycle()
        self.assertEqual(self.work.path(self.work.item(self.record)["file"]).read_bytes(), document)
        pages = self.current_pages()
        self.assertEqual(sum(line in text for text in pages.values()), 1, "later only the decision's page has the line")

    def test_another_choice_is_still_a_proposed_replacement(self):
        self.next_cycle()
        new = self.correct("Each sensor sends a hundred readings a second.")
        self.advise(self.dp, rec=2)
        code, result = self.decide(self.dp, 2, SUCCESSOR_REASON, "--fact", new)
        self.assertEqual((code, result["pendingReplacement"]), (0, True), result)
        self.assertEqual(self.work.item(self.dp)["selection"]["option"], "OPT-001")
        page = self.current_pages()[self.work.item(self.dp)["file"]]
        self.assertIn("Proposed replacement: OPT-003", page)
        self.assertNotIn("Corrected on", page)

    def test_without_a_corrected_fact_it_is_no_correction(self):
        self.next_cycle()
        active = self.work.item(self.dp)["selection"]
        for flags in ((), ("--fact", self.old, "--fact", self.statement("There are 530 sensors."))):
            with self.subTest(flags=flags):
                code, result = self.decide(self.dp, 0, self.REASON.format(265), *flags)
                self.assertEqual((code, result["pendingReplacement"]), (0, True), result)
                self.assertEqual(self.work.item(self.dp)["selection"], active)
                self.assertNotIn("Corrected on", result["text"])

    def test_the_reason_can_be_improved_and_the_fact_corrected_back(self):
        self.next_cycle()
        new = self.correct()
        for cycle, flags in ((None, ()), (None, ()), ("next", ()), ("next", ("--fact", self.statement(self.OLD + " Yes.")))):
            if cycle:
                self.next_cycle()
            code, result = self.decide(self.dp, 0, self.REASON.format(f"{len(flags)} or 265"), *flags)
            self.assertEqual((code, result["pendingReplacement"]), (0, False), result)
            self.assertIn(f", before: {self.OLD} ({self.old}). The choice stays.", result["text"])
        self.assertNotIn(new, result["text"])
        self.change(self.old, freshness="current", supersededBy=None)
        code, result = self.decide(self.dp, 0, self.REASON.format(530), "--fact", self.old)
        self.assertEqual((code, result["pendingReplacement"]), (0, False), result)
        self.assertNotIn("Corrected on", result["text"])
        self.next_cycle()

    def test_a_correction_withdraws_an_open_replacement(self):
        self.next_cycle()
        new = self.correct()
        self.advise(self.dp, rec=1)
        self.assertEqual(self.decide(self.dp, 1, SUCCESSOR_REASON, "--fact", new)[0], 0)
        proposal = self.adr(self.dp, 1)
        self.advise(self.dp, rec=0)
        self.assertEqual(self.decide(self.dp, 0, self.REASON.format(265))[0], 0)
        self.assertNotIn("pendingSelection", self.work.item(self.dp))
        self.assertEqual([self.work.item(ref)["status"] for ref in (self.record, proposal)], ["accepted", "superseded"])
        self.next_cycle()

    def test_lint_names_what_an_older_build_left_open_and_the_command_clears_it(self):
        self.next_cycle()
        new = self.correct()
        with mock.patch.object(wb, "_correction", return_value=None):  # As before #635.
            self.assertTrue(self.decide(self.dp, 0, self.REASON.format(265), "--fact", new)[1]["pendingReplacement"])
        proposals = [self.adr(self.dp), self.adr(self.dp)]
        self.reopen(proposals[0])
        warnings = self.messages("warnings")
        self.assertIn(f"{self.old} was corrected; decide again with `option select`", warnings)
        self.assertIn(f"{' and '.join(proposals)} are open for the same decision; `option select` with the same option "
                      "closes them", warnings)
        self.assertEqual(self.decide(self.dp, 0, self.REASON.format(265))[0], 0)
        self.assertEqual([self.work.item(ref)["status"] for ref in (self.record, *proposals)],
                         ["accepted", "superseded", "superseded"])
        warnings = self.messages("warnings")
        self.assertNotIn("was corrected", warnings)
        self.assertNotIn("open for the same decision", warnings)

    def reopen(self, ref):
        """Builds before #627 left a replaced proposal open."""
        adr = self.work.item(ref)
        path = self.work.path(adr["file"])
        wb.write_text(path, path.read_text("utf-8").replace(f"superseded by {adr['supersededBy']}", "proposed"))
        self.change(ref, status="proposed", supersededBy=None)

    def test_a_new_record_closes_two_proposals_without_a_corrected_fact(self):
        other = self.point(facts=[self.old])
        self.assertEqual(self.decide(other, 0, self.REASON.format(530))[0], 0)
        proposals = [self.adr(other), self.adr(other)]
        self.assertNotIn("open for the same decision", str(wb.lint_tree(self.work)))
        self.reopen(proposals[0])
        self.assertIn(f"{other}: {' and '.join(proposals)} are open for the same decision; write the record of the current "
                      "choice again with `add --prefix ADR`", str(wb.lint_tree(self.work)["warnings"]))
        self.adr(other)
        self.assertNotIn("open for the same decision", str(wb.lint_tree(self.work)))

    def test_a_changed_recommendation_for_the_same_option_proposes_a_replacement(self):
        self.next_cycle()
        new = self.correct()
        point = self.work.item(self.dp)
        active = point["selection"]
        self.change(self.dp, recommendation={**point["recommendation"], "otherwise": None})
        code, result = self.decide(self.dp, 0, self.REASON.format(265), "--fact", new)
        self.assertEqual((code, result["pendingReplacement"]), (0, True), result)
        self.assertEqual(self.work.item(self.dp)["selection"], active)
        self.assertNotIn("was corrected", self.messages("warnings"), "a real replacement can't be cleared this way")

    def test_save_refuses_an_in_place_recommendation_change(self):
        self.next_cycle()
        self.correct()
        self.assertEqual(self.decide(self.dp, 0, self.REASON.format(265))[0], 0)
        point = self.work.item(self.dp)
        advice = {**point["recommendation"], "otherwise": None}
        selection = {**point["selection"], "recommendationAtSelection": advice,
                     "decisionDigest": wb._decision_digest(self.work, {**point, "recommendation": advice},
                                                          point["selection"]["facts"])}
        self.change(self.dp, recommendation=advice, selection=selection)
        with self.assertRaisesRegex(wb.WorkbenchError, "do not replace the active selection without superseding CP5"):
            self.save()

    def test_a_changed_comparison_is_no_correction(self):
        self.next_cycle()
        self.correct()
        self.change("OPT-001", scores={"Simple to run": 3, "Load": 3})
        self.decide(self.dp, 0, self.REASON.format(265))
        with self.assertRaises(wb.WorkbenchError):
            self.save()


class RepeatedStatements(FactCase):
    def test_the_same_words_from_the_same_source_exist_once(self):
        first = self.statement()
        before = self.work.path(wb.PREFIX_REGISTER["EVD"]).read_bytes()
        self.assertEqual(self.statement("They configure tools.  They don't write software."), first)
        self.assertEqual(self.work.path(wb.PREFIX_REGISTER["EVD"]).read_bytes(), before)
        self.assertNotEqual(self.statement(speakerOrAuthor="Kim Berg"), first)
        self.assertNotEqual(self.statement(inferred=True), first, "marked as an inference later")
        sources = [s for s in self.work.items("SRC") if s["status"] == "included" and s["type"] != "web-public"]
        self.assertNotEqual(self.statement(sourceId=sources[1]["id"], sourceType=sources[1]["type"]), first)

    # #652
    def test_an_outdated_statement_can_be_confirmed_again(self):
        dp = self.point()
        question, text = self.fact(dp), "Two people configure all tools."
        stale = self.statement(text, freshness="possibly-stale")
        self.assertEqual(self.statement(text, freshness="possibly-stale"), stale, "read again, not confirmed")
        confirmed = self.statement(text, sourceDate="2026-02-20")
        self.assertNotEqual(confirmed, stale)
        self.assertEqual(self.from_file(question, confirmed)[0], 0)
        first, second = self.statement("There are 500 sensors."), self.statement("There are 520 sensors.")
        self.change(first, freshness="superseded", supersededBy=second)
        third = self.statement("There are 500 sensors.")
        self.assertNotIn(third, (first, second))
        self.assertEqual(self.work.item(third)["freshness"], "current")

    def test_a_new_question_names_the_statements_that_may_answer_it(self):
        answer = self.statement("The security review takes three weeks from complete documents: description, data flow, "
                                "roles, deletion plan and emergency plan.")
        self.statement("The security team sits in Hamburg.")
        self.statement("The complete documents for the security review are in the archive.", topics=["TOP-data"])
        question = {"topic": "TOP-business", "depthLevel": "L0", "title": "What must the complete documents for the "
                    "security review contain?", "whyItMatters": "Test.", "forward": [{"label": x} for x in "ABC"],
                    "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"}}
        related = wb.add_item_with_rules(self.work, "Q", question)["related"]
        self.assertEqual(related[0]["id"], answer)
        self.assertIn("deletion plan", related[0]["statement"])
        self.assertEqual(len(related), 1, "one shared word is no hint")
        self.assertNotIn("related", wb.add_item_with_rules(self.work, "Q", {**question, "title": "Who pays?"}))


class LeftToTheWorkbench(FactCase):
    """#667: "You decide, and tell me why." is no answer and no proposal, and must not hold up a decision for good."""

    def setUp(self):
        super().setUp()
        self.dp = self.point()
        self.question = self.fact(self.dp)
        self.advise(self.dp, rec=0, conditional=True, conditions=(self.question,))
        self.assertEqual(self.decide(self.dp, 0, SUCCESSOR_REASON)[0], 0)
        self.result = wb.apply_answer(self.work, self.question, 6, "You decide, and tell me why.", PERSON, "direct",
                                      from_request=True, response_source="delegated")

    def accept(self):
        self.advise(self.dp, rec=0)
        code, decision = self.decide(self.dp)
        self.assertEqual((code, decision["provisional"]), (0, False), decision)
        return decision["text"], wb.accept_adr(self.work, self.adr(self.dp), PERSON)

    def test_until_then_the_decision_waits_and_nothing_is_proposed(self):
        self.assertIn("question answer --evidence", self.result["message"])
        self.assertEqual(wb.current_proposals(self.work), [])
        self.assertEqual(wb.missing_facts(self.work, self.work.item(self.dp)), [self.question])

    def test_an_inferred_statement_answers_it(self):
        inferred = self.statement("Office staff look after the tools, so they maintain this one.", inferred=True)
        code, result = self.from_file(self.question, inferred)
        self.assertEqual((code, result["decideAgain"]), (0, [self.dp]), result)
        self.assertNotIn("openChecks", self.accept()[1])
        other = self.fact(self.dp, "Which rules apply?")
        self.assertEqual(self.from_file(other, inferred)[0], 1, "only if somebody left the question to the Workbench")

    def test_somebody_else_can_know_it_and_the_decision_says_so(self):
        question = {key: self.work.item(self.question)[key] for key in ("topic", "depthLevel", "title", "whyItMatters")}
        added = wb.add_item_with_rules(self.work, "Q", {
            **question, "audience": "customer", "forward": [{"label": x} for x in "ABC"],
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"}})
        self.assertIn(f"decide {self.dp} again", str(added["warnings"]))
        self.assertEqual(self.work.item(self.question)["supersededBy"], added["id"])
        line = f"{question['title']} (Operations lead can know it; {added['id']})"
        text, accepted = self.accept()
        self.assertIn(f"Check before acceptance:\n- {line}", text)
        self.assertEqual(accepted["openChecks"], [line])
        # The acceptance hides nothing (#677).
        point = self.work.item(self.dp)
        self.assertIn(f"Still to check:\n- {line}", wb.decision_text(self.work, point))
        self.assertIn("(in force, 1 check open)", wb._decision_state(self.work, point))
        wb.apply_answer(self.work, added["id"], 6, "The operations team does.", PERSON, "direct",
                        from_request=True)
        self.assertNotIn("Still to check", wb.decision_text(self.work, point))
        self.assertIn("(in force)", wb._decision_state(self.work, point))


class Contradictions(FactCase):
    """#666 and #673: the sides are all statements that nobody took back."""

    def contradiction(self, evidence, **extra):
        conflict = wb.add_item_with_rules(self.work, "CFL", {
            "topics": ["TOP-business"], "evidence": evidence, "description": "They disagree.", "status": "open", **extra})["id"]
        question = wb.add_item_with_rules(self.work, "Q", {
            "variant": "conflict", "ref": conflict, "topic": "TOP-business", "depthLevel": "L0", "title": "May guests book?",
            "whyItMatters": "Test.", "audience": "customer",
            "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}})["id"]
        self.change(conflict, question=question)
        return conflict, question

    def options(self):
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        wb.render_handoff(self.work)
        sheet = (pack / "question-sheet.md").read_text("utf-8").split("**May guests book?**")[1]
        return next(line for line in sheet.splitlines() if "Options:" in line)

    def test_three_statements_need_two_sides_and_all_are_shown(self):
        texts = ("Guests should book rooms.", "Visitors need to book, too.", "Only staff may book rooms.")
        first, second, rule = map(self.statement, texts)
        with self.assertRaisesRegex(wb.WorkbenchError, "`sides`"):
            self.contradiction([first, second, rule])
        conflict, question = self.contradiction([first, second, rule], sides=[[first, second], [rule]])
        for text in texts:
            self.assertIn(text, self.options())
        card = wb.render_card(self.work, self.work.item(question), "native")["options"]
        self.assertTrue(all(text in card[1]["description"] for text in texts[:2]), card)
        self.assertIn(texts[2], card[2]["description"])
        self.change(conflict, sides=None)  # Recorded by an earlier build.
        self.assertIn(f"{conflict}: name in `sides`", self.messages_about(conflict))
        for text in texts:
            self.assertIn(text, self.options())

    def messages_about(self, conflict):
        return " ".join(w for w in wb.lint_tree(self.work)["warnings"] if conflict in w)

    def test_a_statement_that_was_taken_back_settles_it(self):
        old, rule = self.statement("Guests should book rooms."), self.statement("Only staff may book rooms.")
        conflict, question = self.contradiction([old, rule])
        self.assertEqual(self.messages_about(conflict), "")
        new = self.statement("I take that back: only staff book rooms.")
        self.change(old, freshness="superseded", supersededBy=new)
        self.assertIn(f"{old} was replaced", self.messages_about(conflict))
        with self.assertRaises(IndexError, msg="the sheet doesn't ask about it any more"):
            self.options()
        with self.assertRaisesRegex(wb.WorkbenchError, "was replaced"):
            wb.render_card(self.work, self.work.item(question), "native")
        self.assertEqual(self.from_file(question, new, 3)[0], 0)
        settled = self.work.item(conflict)
        self.assertEqual((settled["status"], settled["resolution"]["outcome"], settled["resolution"]["by"]),
                         ("resolved", "source-b", AUTHOR))
        self.assertEqual(self.messages_about(conflict), "")
        self.assertIsNone(wb._statement_problem(self.work, rule))
        answer = next(row["answer"] for row in wb.current_answers(self.work) if row["id"] == question)
        self.assertIn(rule, answer)
        self.assertNotIn(new, answer)

    def test_review_shows_both_sides_after_a_statement_is_replaced(self):
        old = self.statement("The first release starts in April.")
        other = self.statement("The first release starts in June.", speakerOrAuthor="Mara Li")
        conflict, _ = self.contradiction([old, other])
        interim = self.statement("The first release starts in May.")
        latest = self.statement("The first release starts in March.", sourceDate="2026-02-05")
        self.change(old, freshness="superseded", supersededBy=interim)
        self.change(interim, freshness="superseded", supersededBy=latest)

        text = wb._still_valid(self.work)[1][conflict]
        self.assertIn(f'{AUTHOR}, 2026-02-05: "The first release starts in March."', text)
        self.assertIn('Mara Li, 2026-01-15: "The first release starts in June."', text)
        self.assertNotIn("April", text)
        self.assertNotIn("May", text)

    def test_a_settled_contradiction_quotes_the_replacement(self):
        withdrawn, replacement = "Guests should book rooms.", "I take that back: only staff book rooms."
        old, rule = self.statement(withdrawn), self.statement("Only staff may book rooms.")
        _, question = self.contradiction([old, rule])
        new = self.statement(replacement)
        self.change(old, freshness="superseded", supersededBy=new)
        self.assertEqual(self.from_file(question, new, 2)[0], 0)
        answer = next(row["answer"] for row in wb.current_answers(self.work) if row["id"] == question)
        self.assertIn(replacement, answer)
        self.assertIn(new, answer)
        self.assertNotIn(withdrawn, answer)

    def test_file_evidence_does_not_replace_the_text_of_the_chosen_side(self):
        side = self.statement("Guests should book rooms.")
        rule = self.statement("Only staff may book rooms.")
        _, question = self.contradiction([side, rule])
        evidence = self.statement("The office pays for the meeting.")
        self.assertEqual(self.from_file(question, evidence, 2)[0], 0)
        answer = next(row for row in wb.current_answers(self.work) if row["id"] == question)
        self.assertEqual(answer["evidence"], evidence)
        decision_fact, = wb._fact_texts(self.work, {"facts": [question]})
        for text in (answer["answer"], decision_fact["text"]):
            self.assertIn(side, text)
            self.assertNotIn(evidence, text)

    # #680
    def test_an_answer_follows_the_statement_that_replaces_its_own(self):
        old, other = self.statement("The records stay for five years."), self.statement("The records stay for one year.")
        conflict, question = self.contradiction([other, old])
        source = self.statement("The policy says five years.")
        self.assertEqual(self.from_file(question, source, 3)[0], 0)
        plain = self.fact(self.point(), "How long do the records stay?")
        self.assertEqual(self.from_file(plain, old, 6)[0], 0)
        new = self.statement("The records stay for ten years.", speakerOrAuthor="Kim Berg", sourceDate="2026-03-01")
        for ref in (old, other, source):
            self.change(ref, freshness="superseded", supersededBy=new)
        current = {entry["id"]: entry for entry in wb.current_answers(self.work)}
        for ref in (question, plain):
            self.assertTrue(current[ref]["answer"].startswith("The records stay for ten years. (Kim Berg, 2026-03-01"), current[ref])
            self.assertEqual((current[ref]["by"], current[ref]["evidence"]), ("Kim Berg", new))
        self.assertIn("before: The records stay for five years.", current[plain]["answer"])
        self.assertNotIn(question, [q["id"] for q in wb._open_information(self.work)])
        self.assertNotIn(plain, [q["id"] for q in wb._open_information(self.work)])
        self.change(new, freshness="superseded")
        self.assertFalse(wb.answered(self.work, plain), "the newer one has to hold, too")


class EarlyCase(FactCase):
    """A project whose other topics are still thin, as after a first conversation."""

    golden_name = "sparse-first-call"

    def setUp(self):
        super(DecisionCase, self).setUp()
        self.work = self.start_cycle(PERSON)

    def options(self, names=("Power Automate", "Azure Logic Apps", "Azure Functions")):
        return [{"name": name, "reversibility": "easy", "status": "candidate",
                 "scores": {"Simple to run": 3 - i, "Load": 2}} for i, name in enumerate(names)]

    def item(self, facts=(), names=("Power Automate", "Azure Logic Apps", "Azure Functions"), **extra):
        return {"title": "Runtime", "options": self.options(names), "blockedBy": [], "status": "proposed",
                "criteria": [{"name": "Simple to run", "ref": None, "weight": 3},
                             {"name": "Load", "ref": None, "weight": 1}],
                "recommendation": {"option": names[0], "conditional": False, "conditions": []},
                **({"facts": list(facts)} if facts else {}), **extra}

    def add(self, item):
        return wb.add_item_with_rules(self.work, "DP", item)["id"]

    def answered_fact(self, title="Who maintains it?", choice=2):
        question = wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in ("Office staff", "Developers", "A partner")]})["id"]
        if choice:
            wb.apply_answer(self.work, question, choice, None, PERSON, from_request=True, response_source="human")
        return question

    def assess(self):
        code, result = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertEqual(code, 0, result)
        self.fresh()
        return result

    def accept(self, dp):
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        wb.accept_adr(self.work, adr, PERSON)
        return adr

    def deepen(self, *, but=()):
        """Every core topic known in detail, with enough evidence for a design."""
        for topic in self.work.items("TOP"):
            topic["level"] = "L1" if topic["id"] in but else "L2"
            for number in range(wb.SPARSE_EVIDENCE_PER_TOPIC):
                self.statement(f"{topic['id']} fact {number}", topics=[topic["id"]])
        self.work.save_register(wb.PREFIX_REGISTER["TOP"])
        if not self.work.items("DRV"):
            driver = wb.add_item_with_rules(self.work, "DRV", {
                "type": "business-goal", "statement": "One place for bookings", "priority": "must", "status": "confirmed",
                "topics": ["TOP-business"], "sourceRefs": ["EVD-001"]})["id"]
            wb.add_item_with_rules(self.work, "QAS", {
                "quality": "availability", "source": "Office", "stimulus": "Outage", "environment": "Workdays",
                "artifact": "Bookings", "response": "Service is restored", "measure": "Within 4 hours",
                "status": "draft", "drivers": [driver], "sourceRefs": ["EVD-001"], "validation": None})
        self.fresh()


class OwnFactsOnly(EarlyCase):
    def test_a_thin_project_decides_accepts_and_saves(self):
        self.assertTrue(wb.select_mode(self.work)["sparse"])
        facts = [self.answered_fact(), self.statement()]
        dp = self.add(self.item(facts))
        point = self.work.item(dp)
        self.assertEqual((point["early"], point["facts"], len(point["options"])), (True, facts, 3))
        self.assertEqual(point["recommendation"]["option"], point["options"][0])
        self.assertTrue(all(self.work.item(o)["decisionPoint"] == dp for o in point["options"]))
        adr = self.accept(dp)
        self.assertEqual(wb.compute_maturity(self.work)["maturity"] < "M2", True)
        self.assess()
        self.assertEqual(wb.check_diagrams(self.work)["required"], ["c4-context"])
        self.save()
        self.assertEqual(self.project.item(adr)["status"], "accepted")
        self.assertEqual({d["type"] for d in self.project.items("DIA")}, {"c4-context"})

    def test_one_command_records_the_decision_with_its_options(self):
        path = self.tmp / "dp.json"
        wb.write_json(path, self.item([self.answered_fact()]))
        code, result = self.cli("add", "--root", str(self.work.root), "--prefix", "DP", "--file", str(path))
        self.assertEqual(code, 0, result)
        self.fresh()
        self.assertEqual(result["options"], self.work.item(result["id"])["options"])

    def test_what_is_refused_leaves_nothing_behind(self):
        fact, unanswered = self.answered_fact(), self.answered_fact("How many?", None)
        opinion = self.statement(statementType="opinion")
        broken = self.item([fact])
        broken["options"][2]["reversibility"] = "maybe"
        unknown = self.item([fact])
        unknown["options"][1]["ruledOutBy"] = ["Q-999"]
        elsewhere = self.item([fact])
        elsewhere["recommendation"]["option"] = "Something else"
        two = self.item([fact])
        two["options"] = two["options"][:2]
        cases = {
            "no fact": self.item(), "an open fact": self.item([unanswered]), "an opinion": self.item([opinion]),
            "an unknown fact": self.item(["Q-999"]), "a rule": self.item([fact], kind="rule", earliest=None),
            "rules without a kind": self.item([fact], ("Keep it", "Delete it", "Archive it"), earliest=None),
            "an open question": self.item([fact], blockedBy=[unanswered]),
            "a condition": self.item([fact], recommendation={
                "option": "Power Automate", "conditional": True, "conditions": [unanswered],
                "routes": [{"when": str(i), "option": o["name"]} for i, o in enumerate(self.options())]}),
            "a mark": self.item([fact], early=True), "a broken option": broken, "an unknown exclusion": unknown,
            "another option": elsewhere, "two options": two}
        rel = wb.PREFIX_REGISTER["DP"]
        before = self.work.path(rel).read_bytes()
        for name, item in cases.items():
            with self.subTest(name):
                with self.assertRaises(wb.WorkbenchError):
                    self.add(item)
                self.assertEqual(self.work.path(rel).read_bytes(), before)
                self.assertEqual((self.work.items("DP"), self.work.items("OPT")), ([], []))
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.work, "OPT", {**self.options()[0], "decisionPoint": "DP-001"})
        self.assertEqual(self.add(self.item([fact])), "DP-001")

    def test_a_topic_that_is_not_known_in_detail_is_no_obstacle(self):
        self.deepen(but=("TOP-data",))
        self.assess()
        self.assertFalse(wb.select_mode(self.work)["sparse"])
        with self.assertRaises(wb.WorkbenchError):
            self.add(self.item([self.answered_fact()], ("Keep it", "Delete it", "Archive it")))
        unanswered = self.answered_fact("How many?", None)
        dp = self.add(self.item([self.answered_fact("Since when?")], blockedBy=[unanswered], recommendation={
            "option": "Power Automate", "conditional": True, "conditions": ["How many"],
            "routes": [{"when": str(i), "option": o["name"]} for i, o in enumerate(self.options())]}))
        self.assertTrue(self.work.item(dp)["early"], "it may also be provisional")
        self.assertEqual(wb.compute_maturity(self.work)["maturity"], "M1")

    def test_discovery_goes_on_to_the_first_full_design(self):
        """With and without another decision point, the first full design still needs its views."""
        dp = self.add(self.item([self.answered_fact()]))
        self.accept(dp)
        self.assertEqual(self.assess()["mode"], "discovery")
        self.deepen()
        self.assertEqual(self.assess()["mode"], "candidate-design", "the assessment can be repeated")
        self.assertTrue(wb._full_design(self.work))
        self.assertIn("c4-container", wb.check_diagrams(self.work)["required"])
        with self.assertRaises(wb.WorkbenchError):
            self.save()
        rule = self.add(self.item([], ("Keep it", "Delete it", "Archive it"), title="Retention", earliest=None))
        self.assertNotIn("early", self.work.item(rule))

    def test_the_first_full_design_can_be_saved_without_another_decision(self):
        adr = self.accept(self.add(self.item([self.answered_fact()])))
        self.deepen()
        self.assess()
        supply_views(self.work)
        for view in self.work.items("DIA"):
            if view["type"] == "c4-container":
                view["adrs"] = [adr]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        self.assertEqual({d["type"] for d in self.project.items("DIA")} >= {"c4-container", "sequence"}, True)
        self.assertTrue(wb._full_design(self.project))

    def test_an_assessment_before_the_first_decision_does_not_start_the_design(self):
        self.deepen()
        self.assertEqual(self.assess()["mode"], "candidate-design")
        self.change("TOP-data", level="L1")
        self.fresh()
        entry = self.work.cycle_record("C001")
        entry["handoffAt"] = entry["startedAt"]
        self.work.save_cycle_record(entry)
        dp = self.add(self.item([self.answered_fact()]))
        self.change(dp, createdAt=wb.iso(wb.parse_ts(entry["handoffAt"]) + wb._dt.timedelta(seconds=5)))
        self.assertTrue(self.work.item(dp)["early"])
        self.assertFalse(wb._full_design(self.work))
        self.assertLess(wb.compute_maturity(self.work)["maturity"], "M2")

    def test_a_decision_of_an_earlier_build_counts_as_before(self):
        self.deepen()
        options = [wb._add_item(self.work, "OPT", {**o, "decisionPoint": "DP-001"}) for o in self.options()]
        wb._add_item(self.work, "DP", {"title": "Runtime", "options": options, "criteria": ["cost"],
                                       "status": "proposed", "kind": "technology"})
        self.assertTrue(wb._full_design(self.work))
        self.assertNotEqual(wb.select_mode(self.work)["mode"], "candidate-design")
        self.assertNotIn("M2", {k for k, v in wb.compute_maturity(self.work)["missing"].items()
                                if any("design" in m or "decision point" in m for m in v)})

    def test_a_first_conversation_ends_with_the_decision(self):
        entry = self.work.cycle_record("C001")
        entry["provisionalEvidence"] = "EVD-001"
        self.work.save_cycle_record(entry)
        self.add(self.item([self.answered_fact()]))
        self.assertNotIn("provisionalEvidence", self.work.cycle_record("C001"))

    def test_the_mark_can_not_be_changed_by_hand(self):
        dp = self.add(self.item([self.answered_fact()]))
        self.accept(dp)
        self.assess()
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.fresh()
        del self.work.item(dp)["early"]
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        with self.assertRaisesRegex(wb.WorkbenchError, "early"):
            self.assess()
            review_and_pack(self.work)


class TextCase(FactCase):
    def research(self, conclusion="unresolved", statement="Whether 90 days of waiting are possible"):
        source = wb._add_item(self.work, "SRC", {
            "type": "web-public", "title": "Limits of the service", "location": "https://learn.microsoft.com/x/limits",
            "status": "included", "includedBy": {"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})
        return wb._add_item(self.work, "EVD", {
            "sourceId": source, "sourceType": "web-public", "sourceTitle": "Limits of the service",
            "sourceDate": "2026-01-15", "speakerOrAuthor": None, "statement": statement, "statementType": "fact",
            "topics": ["TOP-integration"], "confidence": "medium", "freshness": "current", "supersededBy": None,
            "conflictsWith": [], "research": {
                "publisher": "Microsoft", "consulted": "2026-01-16", "scope": "maximum run time of one flow",
                "conclusion": conclusion, "limitations": "The page names no limit."}})

    def waiting(self, *conditions, dp=None, rec=0, reason=REASON):
        dp = dp or self.point()
        self.advise(dp, rec=rec, conditional=True, conditions=conditions)
        code, result = self.decide(dp, rec, reason)
        self.assertEqual((code, result["provisional"]), (0, True), result)
        return dp

    def unlinked(self, title="How many steps?"):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
            "forward": [{"label": x} for x in ("Few", "Some", "Many")]})["id"]

    def say(self, question, choice=2):
        return wb.apply_answer(self.work, question, choice, None, PERSON, from_request=True, response_source="human")

    def text(self, dp, **which):
        return wb.decision_text(self.work, self.work.item(dp), **which)

    def missing(self, dp):
        return wb.missing_facts(self.work, self.work.item(dp))

    def checks(self, code):
        return [f for f in wb.deterministic_checks(self.work) if f["checkId"] == code]

    def line(self, text, part):
        return next(line for line in text.split("\n\n") if line.startswith(part + ":"))


class OldSources(TextCase):
    """#701: age alone blocks no decision; each old source is one check before the acceptance."""

    def setUp(self):
        super().setUp()
        self.old = self.statement("The office looks after the tools.", freshness="possibly-stale")
        self.source = self.work.item(self.old)["sourceId"]
        self.more = self.statement("There is no cloud environment.", freshness="possibly-stale", sourceId=self.source)
        self.dp = self.point()
        question = self.unlinked("Is there a cloud environment?")
        self.assertEqual(self.from_file(question, self.more)[0], 0)
        code, self.result = self.decide(self.dp, 0, REASON, "--fact", self.old, "--fact", question)
        self.assertEqual((code, self.result["provisional"]), (0, False), self.result)
        self.record = self.adr(self.dp)

    def asked(self):
        return [q for q in self.work.items("Q") if q.get("ref") == self.source]

    def test_one_question_for_the_source_and_a_yes_releases_everything(self):
        question, = self.asked()
        self.assertRegex(question["title"], r"^Is '.+' of \d+ \w+ \d{4} still right\?$")
        self.assertIn(f"Check before acceptance:\n- {question['title']} ({AUTHOR} can know it; {question['id']})", self.result["text"])
        self.accepts_too_early(self.work, self.record, PERSON, question["id"])
        other = self.point()
        self.assertEqual(self.decide(other, 0, REASON, "--fact", self.old)[0], 0)
        self.assertEqual(self.asked(), [question], "asked once for all decisions")
        replaced = self.statement("Five people.", freshness="superseded", supersededBy=self.old, sourceId=self.source)
        self.say(question["id"])
        self.assertEqual([self.work.item(ref)["freshness"] for ref in (self.old, self.more, replaced)],
                         ["current", "current", "superseded"])
        self.assertTrue(wb.accept_adr(self.work, self.record)["accepted"])

    def test_without_a_full_yes_its_statements_no_longer_count(self):
        question, = self.asked()
        topic = self.work.item(self.old)["topics"][0]
        count = wb.evidence_per_core_topic(self.work)[topic]
        self.assertIn("decide again", self.say(question["id"], 3)["message"])
        self.assertEqual(wb.missing_facts(self.work, self.work.item(self.dp)), self.work.item(self.dp)["facts"],
                         "the statement, and the question that another one of the source answered")
        self.assertEqual(wb.evidence_per_core_topic(self.work)[topic], count - 2)
        self.assertTrue(wb.is_provisional(self.work, self.work.item(self.dp)))
        self.assertNotEqual(self.from_file(self.unlinked(), self.old)[0], 0)

    def test_rejected_source_stops_contributing_to_topic_coverage(self):
        question, = self.asked()
        topic = self.work.item(self.old)["topics"][0]
        current = self.statement("The office looks after the current tools.")
        before = wb.evidence_per_core_topic(self.work)[topic]
        prompt = {"topic": topic, "title": "Who looks after the tools?"}
        self.say(question["id"], 3)
        self.assertEqual(wb.evidence_per_core_topic(self.work)[topic], before - 2)
        related = {item["id"] for item in wb._related_statements(self.work, prompt)}
        self.assertIn(current, related)
        self.assertNotIn(self.old, related)

    def test_a_file_answer_to_a_passed_on_fact_blocks_acceptance_if_its_source_is_rejected(self):
        dp = self.point()
        fact = self.fact(dp, "Who looks after the tools?")
        wb.apply_answer(self.work, fact, 6, "You decide, and tell me why.", PERSON, "direct", from_request=True,
                        response_source="delegated")
        question = self.work.item(fact)
        passed_on = wb.add_item_with_rules(self.work, "Q", {
            **{key: question[key] for key in ("topic", "depthLevel", "title", "whyItMatters", "verifyWith")},
            "audience": "customer", "forward": [{"label": x} for x in ("Office staff", "Technical lead", "Vendor")]})["id"]
        self.assertEqual(self.work.item(fact)["supersededBy"], passed_on)
        self.assertEqual(self.from_file(passed_on, self.old)[0], 0)
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", fact)[0], 0)

        source_check, = self.asked()
        self.say(source_check["id"], 4)
        self.assertEqual(self.missing(dp), [passed_on])
        result = wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertEqual((result["accepted"], result["waitsFor"]), (False, [passed_on]))

    def test_an_old_statement_cannot_confirm_its_source(self):
        question, = self.asked()
        self.assertNotEqual(self.from_file(question["id"], self.more)[0], 0)
        self.assertFalse(wb.answered(self.work, question["id"]))

    def test_a_source_that_got_old_later_is_asked_about_at_the_acceptance(self):
        other = wb._add_item(self.work, "SRC", {**{k: v for k, v in self.work.item(self.source).items() if k != "id"},
                                               "title": "Team list", "location": "Mail: Team list"})
        late = self.statement("Ten people.")
        self.change(late, sourceId=other)
        dp = self.point()
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", late)[0], 0)
        self.change(late, freshness="possibly-stale")
        result = wb.accept_adr(self.work, self.adr(dp), PERSON)
        question, = [q["id"] for q in self.work.items("Q") if q.get("ref") == other]
        self.assertEqual((result["accepted"], result["waitsFor"]), (False, [question]))

    def test_the_cycle_can_be_saved_with_the_open_question(self):
        self.save()
        self.assertEqual(self.project.item(self.dp)["status"], "proposed")


class DecisionText(TextCase):
    """The text, the conditions and the review come from one source."""

    def test_every_place_names_the_same_missing_facts(self):
        question, product = self.unlinked(), self.research()
        dp = self.waiting(question, product)
        self.assertIn(question, self.work.item(dp)["blockedBy"], "a question in the conditions is linked")
        self.assertEqual(self.missing(dp), [question, product])
        text = self.text(dp)
        self.assertTrue(text.startswith("Provisional: Power Automate\n\nWhy: few fixed steps"), text)
        line = self.line(text, "Missing")
        for part in ("How many steps?", f"(Operations lead can know it; {question})", "Whether 90 days of waiting are possible",
                     "maximum run time of one flow", "Limits of the service", product):
            self.assertIn(part, line)
        self.assertEqual([p.split(":")[0] for p in text.split("\n\n")], [
            "Provisional", "Why", "Deciding facts", "Missing", "This would change it", "You can object at any time."])
        page = "\n".join(wb._choice_lines(self.work, self.work.item(dp), wb.BRIEF))
        for entry in line.split("\n")[1:]:
            self.assertIn(wb._plain(entry), page)
        adr = self.adr(dp)
        rel = self.work.item(adr)["file"]
        acceptance = self.unlinked("Who signs the record?")
        self.change(adr, conditions=[acceptance, question])
        self.accepts_too_early(self.work, adr, PERSON, f"(?s){question}.*{product}|{product}.*{question}")
        for blockers in (f"{question}, {product}", product):
            wb.render_handoff(self.work)
            page = self.work.path(rel).read_text("utf-8")
            self.assertIn(f"Decision blockers: {blockers}.", page)
            self.assertIn(f"ADR-only checks: {acceptance}.", page)
            if not wb.answered(self.work, question):
                self.say(question)
        self.assertEqual(self.checks("DQ-03") + self.checks("DQ-08"), [])

    def test_a_product_fact_waits_for_newer_research(self):
        product = self.research()
        dp = self.waiting(product)
        self.assertEqual(self.missing(dp), [product])
        self.change(product, freshness="superseded", supersededBy=self.research("unresolved"))
        self.assertEqual(len(self.missing(dp)), 1)
        latest = self.work.item(product)["supersededBy"]
        self.change(latest, freshness="superseded", supersededBy=self.research("supported"))
        self.assertEqual(self.missing(dp), [])
        found = self.checks("DQ-08")
        self.assertEqual([(f["severity"], f["evidence"], f["type"]) for f in found],
                         [("major", [dp], "UNSUPPORTED_RECOMMENDATION")])
        self.assertIn("decide again", self.messages("warnings"))
        self.assertNotEqual(self.decide(dp)[0], 0, "nothing is missing, so the advice can't be conditional")
        self.advise(dp)
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertEqual((self.checks("DQ-08"), self.missing(dp)), ([], []))
        self.assertTrue(self.text(dp).startswith("Decision: Power Automate\n\n"))
        self.assertNotIn("Missing", self.text(dp))

    def test_words_wait_as_long_as_they_are_a_condition(self):
        legacy = "Whether the service can wait 90 days; no page could be read"
        dp = self.waiting(f"{legacy} (Service owner can know it)")
        point = self.work.item(dp)
        for advice in (point["recommendation"], point["selection"]["recommendationAtSelection"]):
            advice["conditions"] = [legacy]
            for route in advice["routes"]:
                route["when"] = "Recorded before free-text routes were checked"
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.assertEqual(self.missing(dp), [legacy])
        self.assertIn(legacy, self.line(self.text(dp), "Missing"))

    def test_only_an_open_fact_can_be_a_condition(self):
        dp = self.point()
        for wrong in ("Q-999", "EVD-999", self.research("supported"), self.statement()):
            with self.subTest(wrong):
                self.advise(dp, conditional=True, conditions=[wrong])
                self.assertNotEqual(self.decide(dp)[0], 0)
                self.assertIsNone(self.work.item(dp).get("selection"))

    def test_what_only_the_acceptance_needs_keeps_nothing_provisional(self):
        dp, question = self.point(), self.unlinked("Who approves the record?")
        self.assertEqual(self.decide(dp, 0, REASON + "\n\nCheck before acceptance: the price of the service.")[0], 0)
        adr = self.adr(dp)
        self.change(adr, conditions=[question])
        self.assertEqual(self.missing(dp), [])
        text = self.text(dp)
        self.assertTrue(text.startswith("Decision: "))
        self.assertNotIn("Missing", text)
        line = self.line(text, "Check before acceptance")
        self.assertIn("the price of the service", line)
        self.assertIn(f"- Who approves the record? (Operations lead can know it; {question})", line)
        self.accepts_too_early(self.work, adr, PERSON, question)
        self.say(question)
        wb.accept_adr(self.work, adr, PERSON)
        self.assertNotIn(question, self.text(dp))

    def test_generated_parts_and_facts_that_do_not_count_are_refused(self):
        dp, unanswered = self.point(), self.unlinked()
        before = self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes()
        for part in ("Decision: Power Automate", "Provisional: Power Automate", "Deciding facts: steps",
                     "Deciding fact: steps", "Missing: who maintains it"):
            for text in (f"{part}\n\n{REASON}", f"{REASON}\n\n{part}"):
                with self.subTest(text):
                    self.assertNotEqual(self.decide(dp, 0, text)[0], 0)
        for flags in (("--fact", unanswered), ("--fact", "Q-999"), ("--fact", self.statement(inferred=True))):
            with self.subTest(flags):
                self.assertNotEqual(self.decide(dp, 0, REASON, *flags)[0], 0)
        self.assertEqual(self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes(), before)

    def test_the_deciding_facts_are_the_recorded_ones(self):
        dp, question = self.point(), self.unlinked()
        self.say(question)
        statement = self.statement("The office maintains it.")
        code, result = self.decide(dp, 0, REASON, "--fact", question, "--fact", statement)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.work.item(dp)["facts"], [question, statement])
        self.assertEqual(self.line(self.text(dp), "Deciding facts"),
                         f"Deciding facts:\n- How many steps? Few ({question})\n- The office maintains it. ({statement})")
        self.assertEqual(result["text"], self.text(dp))

    def test_a_contradiction_makes_it_provisional_until_it_is_accepted(self):
        dp, statement = self.point(), self.statement("The office maintains it.")
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", statement)[0], 0)
        conflict = self.conflict(statement, self.statement("Developers maintain it."))
        self.assertEqual(self.missing(dp), [statement])
        text = self.text(dp)
        self.assertTrue(text.startswith("Provisional: "))
        self.assertIn(conflict, self.line(text, "Missing"))
        self.assertNotIn("Deciding facts", text)
        self.assertEqual([f["evidence"] for f in self.checks("DQ-03")], [[dp, statement]])
        adr = self.adr(dp)
        self.accepts_too_early(self.work, adr, PERSON, statement)
        self.change(conflict, status="obsolete")
        wb.accept_adr(self.work, adr, PERSON)
        accepted = self.text(dp)
        self.change(conflict, status="open")
        self.assertEqual(self.text(dp), accepted)
        self.assertEqual(len(self.checks("DQ-03")), 1, "the review reports it")

    def test_a_replacement_has_its_own_missing_facts(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        accepted, question = self.text(dp), self.unlinked()
        self.waiting(question, dp=dp, rec=1, reason=SUCCESSOR_REASON)
        self.assertEqual(self.text(dp), accepted)
        pending = self.text(dp, pending=True)
        self.assertTrue(pending.startswith("Provisional: Azure Logic Apps\n\nWhy: the team can run it."), pending)
        self.assertIn(question, self.line(pending, "Missing"))

    def test_a_changed_fact_asks_for_a_new_decision(self):
        dp, statement = self.point(), self.statement("The office maintains it.")
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", statement)[0], 0)
        self.assertEqual(self.messages(), "")
        self.change(statement, statement="A partner maintains it.")
        self.assertIn("decide again", self.messages())
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertEqual(self.messages(), "")
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        accepted = self.text(dp)
        self.change(statement, statement="Nobody maintains it.")
        self.assertEqual((self.messages(), self.text(dp)), ("", accepted))
        self.work.item(dp)["selection"]["facts"][0]["text"] = "Something else"
        self.assertNotEqual(self.messages(), "", "the wording belongs to the decision")

    def test_the_last_answer_names_the_decision_to_repeat(self):
        first, last = self.unlinked("How many steps?"), self.unlinked("Who maintains it?")
        dp = self.waiting(first, last)
        self.assertNotIn("decideAgain", self.say(first))
        self.assertEqual(self.checks("DQ-08"), [])
        self.assertEqual(self.say(last)["decideAgain"], [dp])
        self.assertEqual(len(self.checks("DQ-08")), 1)

    def test_a_different_answer_after_a_file_lapses_requires_a_new_decision(self):
        dp, question = self.point(), self.unlinked()
        evidence = self.statement("Only a few steps are needed.")
        self.assertEqual(self.from_file(question, evidence, 2)[0], 0)
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", question)[0], 0)
        self.assertTrue(self.text(dp).startswith("Decision: "))
        self.change(evidence, freshness="superseded")
        result = self.say(question, 3)
        self.assertEqual(result.get("decideAgain"), [dp])
        self.assertEqual(len(self.checks("DQ-08")), 1)
        self.assertTrue(self.text(dp).startswith("Provisional: "))
        self.assertIn("Some", self.line(self.text(dp), "Deciding facts"))
        self.assertEqual(self.missing(dp), [])
        adr = self.adr(dp)
        self.accepts_too_early(self.work, adr, PERSON, "decide again")
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertTrue(self.text(dp).startswith("Decision: "))
        self.assertEqual(self.checks("DQ-08"), [])
        wb.accept_adr(self.work, adr, PERSON)

    def test_a_decision_of_an_earlier_build_shows_todays_state(self):
        dp = self.point()
        question = self.fact(dp)
        self.advise(dp, conditional=True)
        point = self.work.item(dp)
        del point["facts"]
        old = ("Provisional: Power Automate\n\nWhy: few steps.\n\nMissing: who maintains it (Q-007).\n\n"
               "Deciding facts: few steps (EVD-001)\n\nThis would change it: own logic.\n\nYou can object at any time.")
        point["selection"] = {"option": point["options"][0], "by": "workbench", "at": wb.iso(wb.now_utc()),
                              "cycle": "C001", "reason": old, "recommendationAtSelection": point["recommendation"],
                              "decisionDigest": wb._decision_digest(self.work, point)}
        self.work.item(point["options"][0])["status"] = "selected"
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.assertEqual(self.messages(), "", "its digest stays valid")
        text = self.text(dp)
        self.assertEqual(text.count("Provisional: "), 1)
        self.assertEqual(text.count("Missing:"), 1)
        self.assertIn(question, self.line(text, "Missing"))
        self.assertNotIn("Q-007", text)
        self.assertEqual(self.line(text, "Deciding facts"), "Deciding facts:\n- few steps (EVD-001)")
        self.say(question)
        self.assertEqual(self.missing(dp), [])
        self.assertEqual(len(self.checks("DQ-08")), 1)


class ShownWork(TextCase):
    """People find what was tried and shown, and the brief has the risks of the register (#519)."""

    agent, ask = TestProjects.agent, TestProjects.ask

    def page(self, rel):
        return self.work.path(rel).read_text("utf-8")

    def test_a_closed_experiment_and_an_approved_demo_are_found_everywhere(self):
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(wb.meeting_pack(self.work) / name, "# Page\n")
        wb.render_all(self.work)
        wb.render_handoff(self.work)
        pages = (wb.START_HERE, wb.CURRENT_STATUS, "11-Cycle-History/C001/cycle-summary.md", wb.BRIEF)
        for page in pages:
            self.assertNotIn(wb.SHOWN_WORK, self.page(page))
        TestProjects.test_a_spike_and_a_demo_are_approved(self)
        folder = "07-Technical-Spikes/SPK-001-x"
        wb.render_all(self.work)
        self.assertIn("approved, not run yet", self.page(wb.CURRENT_STATUS))
        wb.write_text(self.work.path(f"{folder}/spike-result.md"), "# result\n")
        spike, demo = (self.work.items(prefix)[0]["id"] for prefix in ("SPK", "DEM"))
        self.change(spike, status="closed", outcome="partially-confirmed", implication="Keep one queue.",
                    result=f"{folder}/spike-result.md")
        self.change(demo, intent="The journey of one request", prototypeLink="10-Demonstrations/missing.md")
        media = self.work.item(demo)["media"][0]
        wb.write_text(self.work.path(media), "media")
        how = media.split("/media/")[0] + "/prototype-link.md"
        wb.write_text(self.work.path(how), "https://example.com/prototype\n")
        for _ in range(2):
            wb.render_all(self.work)
            wb.render_handoff(self.work)
        for page in pages:
            text = self.page(page)
            self.assertEqual(text.count(f"## {wb.SHOWN_WORK}"), 1, page)
            shown = text.split(f"## {wb.SHOWN_WORK}")[1].split("\n## ")[0]
            for part in ("Can X do Y?", "partially confirmed", "spike-plan.md)", "spike-result.md)",
                         "The journey of one request", "approved", "media/demo.txt)", "prototype-link.md)"):
                self.assertIn(part, shown, page)
            self.assertNotIn("missing.md", shown)
            self.assertEqual(shown.count("prototype-link.md)"), 1, page)
            self.assertEqual(wb._link_problems(self.work, page, shown), [], page)
        self.change(demo, prototypeLink=media)
        wb.render_all(self.work)
        self.assertEqual(self.page(wb.CURRENT_STATUS).count("media/demo.txt)"), 1)
        self.assertIn("Keep one queue.", self.page(wb.BRIEF))
        self.assertLess(self.page(wb.BRIEF).index(wb.SHOWN_WORK), self.page(wb.BRIEF).index("## 1. "))
        line = wb.open_points(self.work).split("Tried and shown:\n")[1].split("\n\n")[0]
        for part in ("Can X do Y? (experiment; partially confirmed)", "(demo; approved)"):
            self.assertIn(part, line)
        self.change(spike, status="cancelled")
        self.change(demo, status="rejected")
        wb.render_all(self.work)
        wb.render_handoff(self.work)
        for state in ("cancelled", "rejected"):
            self.assertIn(state, self.page(wb.CURRENT_STATUS))
        self.assertNotIn(wb.SHOWN_WORK, self.page(wb.BRIEF))

    def risk(self, text, **fields):
        return wb.add_item_with_rules(self.work, "RSK", {"description": text, "likelihood": "medium", "impact": "high",
                                                         "status": "open", "now": None, **fields})["id"]

    def section(self, number=11):
        return self.page(wb.BRIEF).split(f"## {number}. ")[1].split("\n## ")[0]

    def write_section(self, title, written):
        brief = self.work.path(wb.BRIEF)
        text = wb._without_records(brief.read_text("utf-8"))
        start = text.index(f"## {title}")
        wb.write_text(brief, text[:start] + f"## {title}\n\n{written}" + text[text.index("\n## ", start):])

    def test_the_sections_come_from_the_registers(self):
        """Each section replaces the copy that people wrote, once (#685)."""
        self.statement()
        add = lambda prefix, **fields: wb.add_item_with_rules(self.work, prefix, fields)["id"]
        driver = lambda kind, text, **more: add("DRV", **{"type": kind, "statement": text, "priority": "must", "status": "confirmed",
                                                          "topics": ["TOP-business"], "sourceRefs": ["EVD-001"], **more})
        limit = driver("constraint", "Data stays in the EU")
        quality, unmeasured = driver("quality", "Bookings open fast"), driver("quality", "Simple to run", priority="should")
        scenario = add("QAS", quality="performance", source="Office", stimulus="Somebody opens a booking", environment="Workdays",
            artifact="Bookings", response="It opens", measure="Within 2 seconds", status="draft", drivers=[quality],
            sourceRefs=["EVD-001"], validation=None)
        office, service = (add("COMP", name=name, kind=kind, status="proposed", layer=None, description=text, drivers=[]) for
                           name, kind, text in (("Office", "person", "Books rooms"), ("Service", "container", "Keeps bookings")))
        steps = [{"n": n, "from": a, "to": b, "interaction": text, "humanApproval": False, "sync": True, "protocol": protocol,
                  "auth": "user-delegated"} for n, a, b, text, protocol in (
                      (1, office, service, "Book a room", "HTTPS"), (2, service, office, "Send the confirmation", "HTTPS, SMTP"))]
        flow = add("FLW", name="Booking", requiresHumanApproval=False, steps=steps)
        open_question = self.unlinked("Who maintains it?")
        copies = {
            wb.CONSTRAINTS: f"- Everything stays in Europe ({limit}).\n",
            wb.BLOCKS: f"| Block | Role |\n| --- | --- |\n| Service ({service}) | Bookings |\n",
            wb.RUNTIME: "| Step | What |\n| --- | --- |\n| 1.1 | Book |\n| 1.2 | Confirm |\n",
            wb.SCENARIOS: f"- {scenario}: a booking\n  opens fast.\n",
            wb.UNKNOWNS: f"- Nobody maintains it yet ({open_question}).\n"}
        for title, copy in copies.items():
            self.write_section(title, f"{copy}\nWhat Kim Berg wrote.\n")
        for _ in range(2):
            wb.render_handoff(self.work)
        constraints, blocks, runtime, scenarios, unknowns = (self.section(n) for n in (2, 5, 6, 10, 12))
        for section in (constraints, blocks, runtime, scenarios, unknowns):
            self.assertEqual(section.count("What Kim Berg wrote."), 1, section)
        self.assertIn(f"- Data stays in the EU ({limit})\n- Simple to run (should, {unmeasured})\n", constraints)
        for text in ("Europe", "Bookings open fast"):
            self.assertNotIn(text, constraints)
        self.assertIn(f"- **Service** (proposed; {service}): Keeps bookings", blocks)
        self.assertNotIn("| Block |", blocks)
        self.assertIn("| 1.2 | Service | Office | Send the confirmation | HTTPS, SMTP | user-delegated |", runtime)
        self.assertNotIn("| 1.1 | Book |", runtime)
        self.assertIn(f"- Somebody opens a booking: Within 2 seconds ({scenario})", scenarios)
        self.assertNotIn("opens fast", scenarios)
        self.assertNotIn("Nobody maintains it yet", unknowns)
        self.assertIn("Who maintains it?", wb.render_backlog(self.work))

        # What somebody writes there later is no copy of an older build.
        brief = self.work.path(wb.BRIEF)
        later = f"- {limit} also counts for the backup."
        wb.write_text(brief, brief.read_text("utf-8").replace("What Kim Berg wrote.", later, 1))
        view = {"id": "DIA-001", "type": "sequence", "title": "Booking", "source": "04-Diagrams/src/DIA-001.mmd", "flows": [flow]}
        items = self.work.items
        with mock.patch.object(wb.Project, "items", lambda project, prefix: [view] if prefix == "DIA" else items(prefix)):
            shown = wb._runtime_lines(self.work)
        wb.render_handoff(self.work)
        self.assertIn(later, self.section(2))
        self.assertEqual(shown, f"- Booking: 2 steps; sign-in user-delegated; over HTTPS, SMTP "
                                f"([DIA-001](../04-Diagrams/src/DIA-001.mmd), {flow})")

    def test_the_brief_has_the_high_risks_and_the_backlog_all(self):
        self.risk("Later", impact="low")
        self.assertIn("| Later |", wb._risk_lines(self.work), "without a high one all are shown")
        self.risk("Nobody maintains it")
        self.risk("Grows already", impact="medium", now={"action": "Stop it", "owner": "Kim Berg", "due": "2099-08-10"})
        wb.render_handoff(self.work)
        for shown in ("| Nobody maintains it |", "| Grows already |"):
            self.assertIn(shown, self.section())
        self.assertNotIn("| Later |", self.section())
        self.assertIn("1 more with a lower impact: [backlog]", self.section())
        backlog = wb.render_backlog(self.work)
        self.assertLess(backlog.index("| Nobody maintains it |"), backlog.index("| Later |"))

    def test_legacy_risk_rows_are_removed_once_even_without_current_risks(self):
        closed = self.risk("Settled")
        self.change(closed, status="closed")
        self.write_section(wb.RISKS, f"| Risk | Impact |\n| --- | --- |\n| {closed} old copy | high |\n\nKeep this note.\n")
        wb.render_handoff(self.work)
        self.assertNotIn("old copy", self.section())
        self.assertNotIn("| Risk |", self.section())
        self.assertIn("Keep this note.", self.section())

        brief = self.work.path(wb.BRIEF)
        later = f"| {closed} is still worth mentioning | high |"
        wb.write_text(brief, brief.read_text("utf-8").replace("Keep this note.", later))
        for _ in range(2):
            wb.render_handoff(self.work)
        self.assertIn(later, self.section())

    def test_a_brief_of_an_earlier_build_gets_the_missing_sections_in_order(self):
        brief = self.work.path(wb.BRIEF)
        brief.write_bytes(b"# Brief\r\n\r\n## 1. Goals and success criteria\r\n\r\nOne place.\r\n\r\n## 13. Glossary\r\n\r\nWords.\r\n")
        self.risk("Nobody maintains it")
        self.unlinked()
        for _ in range(2):
            wb.render_handoff(self.work)
        text = brief.read_bytes().decode()
        self.assertNotRegex(text.partition("## 1. ")[2], r"(?<!\r)\n")
        places = [text.index(f"## {number}. ") for number in (1, 11, 12, 13)]
        self.assertEqual(places, sorted(places))
        self.assertTrue(text.endswith("Words.\r\n"))

    def test_the_risk_table_of_the_brief_is_the_register(self):
        first, second = self.risk("One owner | no deputy", mitigation="Name a deputy"), self.risk("Two at once")
        closed = self.risk("Settled")
        self.change(closed, status="closed")
        brief = self.work.path(wb.BRIEF)
        head = "| Risk | Likelihood |\n| --- | --- |\n"
        for written, kept in (("_Not yet known._\n", ""), (f"{head}| {first} One owner | low |\n", ""),
                              (f"{head}| {first} | low |\n| Our own row | low |\n\nA note.\n", "Our own row")):
            with self.subTest(written=written):
                text = wb._without_records(brief.read_text("utf-8"))
                start = text.index("## 11. ")
                stop = text.index("\n## ", start)
                wb.write_text(brief, text[:start] + f"## {wb.RISKS}\n\n{written}" + text[stop:])
                for _ in range(2):
                    wb.render_handoff(self.work)
                section = self.section()
                self.assertRegex(section, rf"One owner .*\| medium \| high \| Name a deputy \| open \| {first} \|")
                self.assertRegex(section, rf"\| Two at once \| medium \| high \| – \| open \| {second} \|")
                self.assertNotIn("Settled", section)
                self.assertNotIn("Not yet known", section)
                self.assertNotIn("| low |" if not kept else "One owner | low", section)
                self.assertIn(kept, section)
                self.assertEqual(section.count("| Risk |"), 2 if kept else 1)
                self.assertEqual("A note." in section, bool(kept))
        for risk in (first, second):
            self.change(risk, status="closed")
        wb.render_handoff(self.work)
        self.assertNotIn("Name a deputy", self.section())

    def test_a_demo_or_a_risk_after_the_review_leaves_the_review_valid(self):
        for ending in ("\n", "\r\n"):
            with self.subTest(ending=ending):
                brief = self.work.path(wb.BRIEF)
                before = brief.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", ending.encode())
                brief.write_bytes(before)
                wb.render_handoff(self.work)
                before = brief.read_bytes()
                reviewed = wb._design_files(self.work.root)[wb.BRIEF]
                risk = self.risk("Accepted later", status="accepted")
                demo = [("Demo", "The journey", "approved", {"id": "DEM-001", "links": []})]
                with mock.patch.object(wb, "_shown_work", return_value=demo), \
                        mock.patch.object(wb, "review_iterations", return_value=wb.review_limit(self.work)):
                    wb.render_handoff(self.work)
                text = brief.read_bytes().decode()
                self.assertIn("Accepted later", text)
                self.assertIn("The journey", text)
                self.assertEqual(text.count("\n") - text.count(ending),
                                 before.count(b"\n") - before.count(ending.encode()))
                self.assertEqual(wb._without_records(text), wb._without_records(before.decode()))
                self.assertEqual(wb._design_files(self.work.root)[wb.BRIEF], reviewed)
                brief.write_bytes(before)
                self.change(risk, status="closed")
        brief.write_bytes(before + b"Changed.\n")
        self.assertNotEqual(wb._design_files(self.work.root)[wb.BRIEF], reviewed)


class SameTextEverywhere(TextCase):
    """The decision page and the conversation never differ from the stored decision; the brief has its state and reason."""

    def brief(self):
        return self.work.path(wb.BRIEF).read_text("utf-8")

    def section(self, number):
        found = re.search(rf"(?ms)^## {number}\. .*?(?=^## \d|\Z)", self.brief())
        return found[0] if found else ""

    def on_its_page(self, dp, text):
        wb.render_handoff(self.work)
        page = self.work.path(self.work.item(dp)["file"]).read_text("utf-8")
        for line in wb._decision_lines(text):
            self.assertIn(line, page)

    def printed(self, *flags):
        code, text = self.cli("option", "text", "--root", str(self.work.root), *flags)
        self.assertEqual(code, 0, text)
        return text.strip()

    def test_the_brief_follows_each_decision_and_acceptance(self):
        wb.render_handoff(self.work)
        self.assertIn("_Not yet known._", self.section(4), "nothing decided yet")
        dp = self.point()
        code, result = self.decide(dp)
        self.assertEqual(code, 0, result)
        self.on_its_page(dp, result["text"])
        self.assertIn("Power Automate (not accepted yet). Why: few fixed steps", self.section(4))
        self.assertNotIn("Deciding facts", self.section(4))
        self.assertNotIn("Not yet known", self.section(4) + self.section(9))
        self.assertIn("No decision record yet", self.section(9))
        adr = self.adr(dp)
        wb.render_handoff(self.work)
        self.assertIn(f"{adr}", self.section(9))
        self.assertIn("proposed", self.section(9))
        wb.accept_adr(self.work, adr, PERSON)
        self.assertIn("accepted", self.section(9))
        wb.render_handoff(self.work)
        self.assertEqual(self.brief().count("Why: few fixed steps"), 1, "the part at the top only links")
        self.assertEqual([p for p in wb.check_handoff(self.work)["problems"] if wb.BRIEF in p], [])
        wb.render_all(self.work)
        self.assertNotIn("No ADRs yet", self.work.path(wb.CURRENT_STATUS).read_text("utf-8"))

    def test_a_decision_without_a_record_is_named_on_the_status_page(self):
        self.assertEqual(self.decide(self.point())[0], 0)
        wb.render_all(self.work)
        self.assertNotIn("No ADRs yet", self.work.path(wb.CURRENT_STATUS).read_text("utf-8"))

    def test_the_same_text_in_the_result_the_command_and_its_page(self):
        question, product = self.unlinked(), self.research()
        dp = self.waiting(question, product)
        text = self.text(dp)
        self.assertEqual(self.printed("--dp", dp), text)
        self.assertIn(text, self.printed())
        self.on_its_page(dp, text)
        self.say(question)
        wb.render_handoff(self.work)
        self.assertNotEqual(self.text(dp), text)
        self.on_its_page(dp, self.text(dp))
        self.assertNotEqual(self.cli("option", "text", "--root", str(self.work.root), "--dp", "DP-999")[0], 0)

    def test_every_state_of_a_decision_is_printed(self):
        dp, rule = self.point(), self.point(("Keep it", "Delete it", "Archive it"), title="Retention")
        self.assertIn("Not decided yet", self.printed("--dp", dp))
        self.assertIn("CP3", self.printed("--dp", rule))
        self.assertEqual(self.decide(dp)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        accepted, question = self.text(dp), self.unlinked()
        self.waiting(question, dp=dp, rec=1, reason=SUCCESSOR_REASON)
        both = self.printed("--dp", dp)
        self.assertTrue(both.startswith(accepted), both)
        self.assertIn("not effective yet", both)
        self.assertTrue(both.endswith(self.text(dp, pending=True)), both)
        self.on_its_page(dp, self.text(dp, pending=True))
        self.assertIn("Power Automate (in force; proposed instead: Azure Logic Apps)", self.section(4))

    def test_earlier_text_stays_once_below_its_label(self):
        direction = "Provisional: Copilot Studio\n\nMissing: who maintains it."
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8").replace(
            "## 4. Solution strategy\n\n_Not yet known._", f"## 4. Solution strategy\n\n{direction}").replace(
            "## 9. Decisions\n\n_Not yet known._", "## 9. Decisions\n\nNone so far."))
        wb.render_handoff(self.work)
        others = [self.section(n) for n in (3, 5, 10)]
        self.assertNotIn("Written earlier", self.brief(), "without a decision point it's the current text")
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        for _ in range(3):
            wb.render_handoff(self.work)
        self.assertEqual(self.decide(dp)[0], 0)
        for number, earlier in ((4, direction), (9, "None so far.")):
            section = self.section(number)
            self.assertEqual((section.count("Written earlier"), section.count(earlier)), (1, 1), section)
            self.assertLess(section.index("Written earlier"), section.index(earlier))
        self.assertLess(self.section(4).index("Why: few fixed steps"), self.section(4).index("Written earlier"))
        self.assertEqual([self.section(n) for n in (3, 5, 10)], others)

    def test_an_objection_stands_with_its_decision(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        code, result = self.decide(dp, 0, REASON, "--objection", "We have another tool", "--objection-by", PERSON)
        self.assertEqual(code, 0, result)
        wb.render_handoff(self.work)
        self.assertEqual(self.brief().count(f"Objection by {PERSON}"), 1)
        self.assertIn("We have another tool", self.work.path(self.work.item(dp)["file"]).read_text("utf-8"))

    def test_a_brief_without_the_section_gets_one(self):
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, "# Architecture brief\n\n## Goals\n\nOne place for bookings.\n")
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertIn("Why: few fixed steps", self.section(4))
        self.assertIn("One place for bookings.", self.brief())

    def generated(self):
        self.assertEqual(self.decide(self.point())[0], 0)
        self.adr("DP-001")
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        wb.render_handoff(self.work)
        wb.render_all(self.work)
        docs = {*wb._handoff_documents(self.work, "C001"), wb.START_HERE, wb.CURRENT_STATUS, wb.BACKLOG}
        docs.update(page.relative_to(self.work.root).as_posix() for page in pack.glob("*.md"))
        self.assertGreater(len(docs), 8)
        return {rel: self.work.path(rel).read_text("utf-8") for rel in docs}

    def test_every_generated_page_of_a_test_project_says_so(self):
        for rel, text in self.generated().items():
            with self.subTest(rel):
                self.assertIn("**Test record:**", text)

    def test_no_page_of_a_real_project_does(self):
        manifest = self.work.require_manifest()
        manifest["project"]["testRecord"] = False
        self.work.save_manifest(manifest)
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, self.brief().replace(wb.TEST_RECORD_BANNER, ""))
        for rel, text in self.generated().items():
            with self.subTest(rel):
                self.assertNotIn("Test record", text)

    def waiting_rows(self):
        wb.render_all(self.work)
        text = self.work.path(wb.CURRENT_STATUS).read_text("utf-8")
        return text.split("## What is open")[1].split("\n## ")[0], text

    def test_a_checkpoint_is_named_only_while_it_waits(self):
        def finding(severity):
            return wb.add_item_with_rules(self.work, "F", {
                "type": "MISSING_EVIDENCE", "severity": severity, "dimension": "evidence",
                "description": f"{severity} gap", "evidence": ["EVD-001"], "affectedArtifacts": ["EVD-001"],
                "consequence": "Delay"})["id"]

        for source in self.work.items("SRC"):
            self.assertNotEqual(source["status"], "proposed")
        major = finding("major")
        rows, text = self.waiting_rows()
        self.assertNotIn("CP", rows)
        self.assertRegex(rows, rf"\| major gap \|.*\| {major}, EVD-001 \|")
        blocking = finding("blocking")
        self.assertRegex(self.waiting_rows()[0], rf"\| blocking gap \|.*\| {blocking}, EVD-001, CP6 \|")
        source = wb.add_item_with_rules(self.work, "SRC", {"type": "sharepoint", "title": "Notes", "location": "https://a.b/c",
                                                           "status": "proposed"})["id"]
        self.assertRegex(self.waiting_rows()[0], rf"\| May the source 'Notes' be used\? \|.*\| {source}, CP1 \|")
        question = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include Notes?",
                                                           "whyItMatters": "Review the source.", "ref": source})["id"]
        pack = wb.meeting_pack(self.work)
        wb.render_handoff(self.work)
        pages = [pack / "agenda.md", self.work.path("11-Cycle-History/C001/cycle-summary.md")]
        title = self.work.item(question)["title"]
        self.assertRegex(self.waiting_rows()[0], rf"\| {re.escape(title)} \|.*\| {question}, CP1 \|")
        for page in pages:
            self.assertIn(f"{title} ({question}, CP1)", page.read_text("utf-8"))
        wb.mark_asked(self.work, question)
        wb.apply_answer(self.work, question, 4, None, PERSON)
        wb.render_handoff(self.work)
        for page in pages:
            self.assertNotIn(question, page.read_text("utf-8"))


class OfficialDocumentation(EarlyCase):
    """One approval per project for the maker's own documentation, and for nothing else."""

    pages = ("https://learn.microsoft.com/en-us/power-automate/limits", "https://azure.microsoft.com/en-us/products/functions")

    def approve(self, decision="include", *flags, by=PERSON):
        result = self.cli("approve", "--root", str(self.work.root), "--checkpoint", "CP1", "--official-docs",
                          "--decision", decision, "--by", by, *flags)
        self.fresh()
        return result

    def page(self, location, title="Limits", kind="web-public"):
        ref = wb.add_item_with_rules(self.work, "SRC", {
            "type": kind, "title": title, "location": location, "status": "proposed"})["id"]
        return self.work.item(ref)

    def read(self, source, statement="One flow runs for 30 days."):
        return wb.add_item_with_rules(self.work, "EVD", {
            "sourceId": source["id"], "sourceType": "web-public", "sourceTitle": source["title"],
            "sourceDate": "2026-01-15", "statement": statement, "statementType": "fact", "topics": ["TOP-integration"],
            "confidence": "medium", "freshness": "current", "research": {
                "publisher": "Microsoft", "consulted": wb.today(), "scope": "Run time", "conclusion": "supported",
                "limitations": "Only the public limits."}})["id"]

    def test_one_approval_covers_two_pages_in_two_cycles(self):
        self.assertEqual(self.approve()[0], 0)
        approvals = [a for a in self.work.cycle_record("C001")["approvals"] if a.get("scope") == "official-docs"]
        self.assertEqual([(a["by"], a["refs"]) for a in approvals], [(wb.TEST_AGENT, [])])
        first = self.page(self.pages[0], "Limits of automated flows")
        self.assertEqual((first["status"], first["includedBy"]["by"], first["includedBy"]["cycle"]),
                         ("included", wb.TEST_AGENT, "C001"))
        self.read(first)
        supply_views(self.work)
        self.assess()
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        second = self.page(self.pages[1], "Azure Functions")
        self.assertEqual((second["status"], second["includedBy"]["cycle"]), ("included", "C002"))
        self.read(second, "There is a plan without a fixed cost.")
        self.assess()
        for view in self.work.items("DIA"):
            source = self.work.path(view["source"])
            wb.write_text(source, source.read_text("utf-8").replace("C001", "C002"))
            view["cycle"] = "C002"
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        summary = self.project.path(wb.CONTEXT_SUMMARY).read_text("utf-8")
        for title, page in (("Limits of automated flows", self.pages[0]), ("Azure Functions", self.pages[1])):
            line = next(line for line in summary.splitlines() if "consulted" in line and page in line)
            self.assertIn(title, line)
            self.assertIn(f"consulted {wb.today()}", line)

    def test_a_card_offers_the_whole_project_and_includes_what_waits(self):
        waiting = [self.page(page) for page in self.pages]
        self.assertEqual({s["status"] for s in waiting}, {"proposed"})
        gate = wb.add_item_with_rules(self.work, "Q", {
            "variant": "source-inclusion", "title": "Which sources may I read?", "whyItMatters": "Test."})["id"]
        labels = [o["label"] for o in self.work.item(gate)["options"][1:4]]
        self.assertIn("whole project", labels[0])
        self.assertIn("Only these pages", labels[1])
        self.assertIn("learn.microsoft.com", self.work.item(gate)["options"][1]["consequence"])
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON, response_source="human")
        self.assertEqual(self.approve()[0], 0)
        self.assertEqual({self.work.item(s["id"])["status"] for s in waiting}, {"included"})
        self.read(self.work.item(waiting[0]["id"]))

    def test_the_card_stays_as_it_is_for_other_sources(self):
        for extra in (("https://example.com/limits", "web-public"), ("https://a.sharepoint.com/x", "sharepoint")):
            with self.subTest(extra):
                self.page(self.pages[0])
                other = self.page(extra[0], kind=extra[1])
                gate = wb.add_item_with_rules(self.work, "Q", {
                    "variant": "source-inclusion", "title": "Which?", "whyItMatters": "Test."})["id"]
                self.assertEqual(self.work.item(gate)["options"][1]["label"], "Include all proposed")
                self.change(gate, status="obsolete")
                self.change(other["id"], status="excluded")

    def test_the_person_s_own_words_are_enough(self):
        self.assertNotEqual(self.approve("include", "--basis", "explicit-request")[0], 0)
        self.assertEqual(self.approve("include", "--basis", "explicit-request", "--quote",
                                      "You may read the Microsoft documentation")[0], 0)
        self.read(self.page(self.pages[0]))

    def test_withdrawn_the_next_page_asks_again(self):
        def at(seconds):
            return wb.iso(wb.now_utc() - wb._dt.timedelta(seconds=seconds))

        self.assertEqual(self.approve()[0], 0)
        used = self.page(self.pages[0])
        self.read(used)
        self.change(used["id"], includedBy={**used["includedBy"], "at": at(8)})
        self.assertEqual(self.approve("exclude")[0], 0)
        entry = self.work.cycle_record("C001")
        entry["approvals"][-2]["at"], entry["approvals"][-1]["at"] = at(9), at(5)
        self.work.save_cycle_record(entry)
        wb._source_permission(self.project, self.work, self.work.item(used["id"]), "C001")
        later = self.page(self.pages[1])
        self.assertEqual(later["status"], "proposed")
        with self.assertRaises(wb.WorkbenchError):
            self.read(later)
        self.change(later["id"], status="included", includedBy={"by": PERSON, "at": at(1), "cycle": "C001"})
        with self.assertRaises(wb.WorkbenchError):
            wb._source_permission(self.project, self.work, self.work.item(later["id"]), "C001")

    def test_other_pages_need_their_own_approval(self):
        self.assertEqual(self.approve()[0], 0)
        for page in ("https://learn.microsoft.com/en-us/answers/questions/1", "https://learn.microsoft.com/answers/",
                     "https://learn.microsoft.com/en-us/%61nswers/questions/1",
                     "https://learn.microsoft.com/en-us/x/../answers/questions/1",
                     "https://learn.microsoft.com.example.com/x", "https://evil-learn.microsoft.com/x",
                     "https://techcommunity.microsoft.com/x", "https://example.com/learn.microsoft.com"):
            with self.subTest(page):
                source = self.page(page)
                self.assertEqual(source["status"], "proposed")
                self.change(source["id"], status="included",
                            includedBy={"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
                with self.assertRaises(wb.WorkbenchError):
                    self.read(source)
        self.assertEqual(self.page(self.pages[0], kind="sharepoint")["status"], "proposed")

    def test_an_exclusion_and_the_project_s_rules_keep_the_last_word(self):
        self.assertEqual(self.approve()[0], 0)
        excluded = wb.add_item_with_rules(self.work, "SRC", {
            "type": "web-public", "title": "Limits", "location": self.pages[0], "status": "excluded"})["id"]
        self.assertEqual(self.work.item(excluded)["status"], "excluded")
        with self.assertRaises(wb.WorkbenchError):
            self.read(self.work.item(excluded))
        for project in (self.project, self.work):
            manifest = project.require_manifest()
            manifest["governance"]["allowedSourceTypes"].remove("web-public")
            project.save_manifest(manifest)
        self.assertEqual(self.page(self.pages[1])["status"], "proposed")
        self.assertNotEqual(self.approve()[0], 0)

    def test_a_wrong_approval_is_refused(self):
        source = self.page(self.pages[0])["id"]
        before = json.dumps(self.work.cycle_record("C001"), sort_keys=True)
        for decision, flags in (("include", ("--ref", source)), ("maybe", ()), ("include", ("--basis", "prior-decision"))):
            with self.subTest(decision=decision, flags=flags):
                self.assertNotEqual(self.approve(decision, *flags)[0], 0)
        with self.assertRaises(wb.WorkbenchError):
            wb.record_approval(self.work, "CP1", "agent", "include", [], scope=wb.OFFICIAL_DOCS)
        self.assertNotEqual(self.cli("approve", "--root", str(self.work.root), "--checkpoint", "CP2", "--official-docs",
                                     "--decision", "include", "--by", PERSON)[0], 0)
        self.assertNotEqual(self.cli("approve", "--root", str(self.work.root), "--checkpoint", "CP1",
                                     "--decision", "include", "--by", PERSON)[0], 0)
        self.assertEqual(json.dumps(self.fresh().cycle_record("C001"), sort_keys=True), before)


class SkillTexts(unittest.TestCase):
    """Each rule stands in one place, and no text contradicts the helper."""

    @classmethod
    def setUpClass(cls):
        cls.texts = {path.relative_to(SKILLS).as_posix(): " ".join(path.read_text("utf-8").split())
                     for path in SKILLS.rglob("*.md")}

    def having(self, pattern):
        return sorted(name for name, text in self.texts.items() if re.search(pattern, text, re.I))

    def test_each_rule_has_one_place(self):
        for rule, place in {
                r"\"Test agent\" in a test project": "arch-orchestrator/checkpoints.md",
                r"\*\*What counts as a fact\.\*\*": "_shared/technology-decisions.md",
                r"condition only if an answer leads to another option": "_shared/technology-decisions.md",
                r"Deciding facts: - \{": "_shared/technology-decisions.md",
                r"approve --checkpoint CP1 --official-docs": "arch-context/SKILL.md",
                r"decision text unchanged": "_shared/interaction-standard.md"}.items():
            with self.subTest(rule):
                self.assertEqual(self.having(rule), [place])

    def test_no_text_keeps_an_old_rule(self):
        for name, text in self.texts.items():
            for sentence in re.split(r"(?<=[.:;])\s", text):
                with self.subTest(name, sentence=sentence[:80]):
                    self.assertFalse(re.search(r"\bscripted\b", sentence) and re.search(r"\bproposal", sentence))
                    self.assertNotRegex(sentence, r"(?i)summari[sz]e (the|a|your) decision")
                    self.assertNotRegex(sentence, r"--reason \"<the text>\"|next-id --root <work> OPT")

    def test_the_commands_in_the_texts_exist(self):
        for name, command in (("arch-context/SKILL.md", "--evidence EVD-###"), ("arch-options/SKILL.md", "--fact ID"),
                              ("_shared/technology-decisions.md", "`option text`"),
                              ("arch-clarify/SKILL.md", "`decideAgain`"), ("arch-orchestrator/SKILL.md", "`decideAgain`"),
                              ("arch-review/review-checklist.md", "DQ-08")):
            with self.subTest(name):
                self.assertIn(command, self.texts[name])


class Examples(ExampleCase):
    """All four examples become final, whichever way their facts arrive."""

    way = "answers"

    def give(self, question, position, answer):
        if self.way == "answers":
            super().give(question, position, answer)
        elif self.way == "test agent":
            wb.apply_answer(self.work, question, position, None, "Kim Berg", from_request=True, response_source="scripted")
        else:
            if not self.work.item("SRC-900"):
                wb.write_text(self.work.path("01-Evidence/sources/more-notes.md"), "Notes\n")
                wb._add_item(self.work, "SRC", {
                    "id": "SRC-900", "type": "sharepoint", "title": "More notes", "status": "included",
                    "location": "01-Evidence/sources/more-notes.md",
                    "includedBy": {"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})
            evidence = wb._add_item(self.work, "EVD", {
                "sourceId": "SRC-900", "sourceType": "sharepoint", "sourceTitle": "More notes", "sourceDate": "2026-12-11",
                "speakerOrAuthor": AUTHOR, "statement": answer, "statementType": "fact", "topics": ["TOP-business"],
                "confidence": "medium", "freshness": "current", "supersededBy": None, "conflictsWith": []})
            wb.apply_answer(self.work, question, position, None, "", evidence=evidence)

    def decided(self, name, answered):
        """The steps of arch-options: the candidates that no fact rules out, in the order of the shared list."""
        points = {}
        for family, technology in example(name)[1].items():
            if technology is None:
                continue
            found = [(c, sorted(answered[key] for key in rules if key in answered)) for c, rules in candidates(family)]
            found.sort(key=lambda entry: bool(entry[1]))
            points[family] = dp = wb.add_item_with_rules(self.work, "DP", {
                "title": family, "kind": "technology", "status": "proposed", "facts": list(answered.values()),
                "criteria": [{"name": "Simple to run", "ref": None, "weight": 3}],
                "recommendation": {"option": found[0][0], "conditional": False, "conditions": []},
                "options": [{"name": c, "reversibility": "easy", "scores": {"Simple to run": 3 - i},
                             **({"ruledOutBy": rules} if rules else {})} for i, (c, rules) in enumerate(found[:3])]})["id"]
            self.assertIn(technology, found[0][0])
            code, result = self.decide(dp, 0, REASON)
            self.assertEqual((code, result.get("provisional"), result.get("openFacts")), (0, False, []), result)
            self.assertTrue(result["text"].startswith(f"Decision: {found[0][0]}\n"), result["text"])
        return points

    def test_the_decisions_are_final_whichever_way_the_facts_arrive(self):
        for name in golden.TECHNOLOGY_EXAMPLES:
            for self.way, stage in (("answers", "seeded"), ("note", "seeded"), ("answers", "onboarded"),
                                    ("note", "onboarded")):
                with self.subTest(example=name, way=self.way, stage=stage):
                    self.tmp = self.tmp / f"{self.way}-{stage}"
                    self.open(name, stage)
                    answered = self.answer(name)
                    if stage == "onboarded":
                        self.assertTrue(wb.select_mode(self.work)["sparse"], "the other topics are thin")
                    self.decided(name, answered)
                    check = next(c for c in golden.read(name, "expected.json")["afterCycle"]
                                 if c["check"] == "technology-decisions")
                    ok, detail = golden._check(check, self.work, "C001")
                    self.assertTrue(ok, detail)

    def test_a_test_agent_alone_reaches_an_accepted_and_saved_record(self):
        self.way = "test agent"
        self.open("service-desk", "onboarded", "Test agent")
        for page in (wb.BRIEF, wb.RACI):
            self.assertEqual(self.project.path(page).read_text("utf-8").count(wb.TEST_RECORD_BANNER), 1)
        self.assertEqual(wb.select_mode(self.work)["mode"], "discovery")
        dp = self.decided("service-desk", self.answer("service-desk"))["AI platform"]
        adr = self.adr(dp)
        wb.accept_adr(self.work, adr, "Test agent")
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.fresh()
        review_and_pack(self.work)
        wb.commit_cycle(self.project, self.work, "Test agent")
        saved = wb.Project(self.root)
        self.assertEqual(saved.item(adr)["status"], "accepted")
        self.assertEqual({d["type"] for d in saved.items("DIA")}, {"c4-context"})
        for page in (wb.BRIEF, wb.RACI):
            self.assertEqual(saved.path(page).read_text("utf-8").count(wb.TEST_RECORD_BANNER), 1)
        pages = list(saved.path("09-Meeting-Packs").glob("*/*.md"))
        self.assertIn("meeting-outcome.md", {page.name for page in pages})
        for page in pages:
            with self.subTest(page=page.name):
                self.assertEqual(page.read_text("utf-8").count(wb.TEST_RECORD_BANNER), 1)
        result = golden.evaluate("service-desk", self.root)
        self.assertTrue(result["ok"], [r for r in result["results"] if not r["ok"]])
        for question in saved.items("Q"):
            self.assertTrue(question["answer"]["by"].startswith("Test agent"), question["answer"]["by"])

    def test_the_fact_sheets_are_complete_and_name_no_technology(self):
        questions = bank()
        for name in golden.TECHNOLOGY_EXAMPLES:
            sheet = (golden.golden_dir(name) / "facts.md").read_text("utf-8")
            facts = example(name)[0]
            with self.subTest(name):
                self.assertFalse(wb.names_technology(sheet))
                codes = dict(re.findall(r"\| (QB-[A-Z]+-\d+) ([A-C]) \|", sheet))
                self.assertEqual({k: facts.get(k) for k in codes}, codes)
                self.assertEqual(set(facts) - set(questions), set())
        for name, code in (("handbook-helper", "QB-AI-01"), ("bike-library", "QB-CST-03")):
            self.assertIn(code, (golden.golden_dir(name) / "facts.md").read_text("utf-8"))


class IndependentReview(TextCase):
    """Defects that an independent review of the finished code found."""

    def chosen_by_a_person(self, conditions=(), accept=True):
        """A technology that a person selected, as an earlier build recorded it."""
        dp = self.point()
        del self.work.item(dp)["facts"]
        if conditions:
            self.advise(dp, conditional=True, conditions=conditions)
        with mock.patch.object(wb, "_refuse_technology_card"):
            gate = wb.add_item_with_rules(self.work, "Q", {
                "purpose": "CP3", "ref": dp, "title": "Which runtime?", "whyItMatters": "Test.", "blocks": [dp],
                "topic": "TOP-business", "depthLevel": "L0"})["id"]
            wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, dp, self.work.item(dp)["options"][0], PERSON)
        adr = self.adr(dp)
        if accept:
            wb.accept_adr(self.work, adr, PERSON)
        return dp, adr

    def object(self, dp, option, *flags):
        return self.decide(dp, option, SUCCESSOR_REASON, "--objection", "It has to scale.", "--objection-by", PERSON,
                           *flags)

    def test_a_replacement_leaves_a_person_s_accepted_choice_valid(self):
        dp, adr = self.chosen_by_a_person()
        question = self.unlinked()
        self.advise(dp, rec=1, conditional=True, conditions=[question])
        code, result = self.object(dp, 1, "--fact", "EVD-001")
        self.assertEqual((code, result.get("provisional"), result.get("openFacts")), (0, True, [question]), result)
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if dp in p or adr in p], [])

    def test_a_person_s_choice_is_accepted_although_its_advice_had_conditions(self):
        for condition in ("Who maintains it", "Q-900 resolves to office staff"):
            with self.subTest(condition):
                dp, adr = self.chosen_by_a_person([condition], accept=False)
                wb.accept_adr(self.work, adr, PERSON)
                self.assertEqual(self.work.item(dp)["status"], "decided")

    def test_accepting_a_human_choice_does_not_ask_about_an_old_source(self):
        fact = self.statement("The office keeps the paper records for five years.", freshness="possibly-stale")
        source = self.work.item(fact)["sourceId"]
        dp = self.point(("Keep it", "Delete it", "Archive it"), kind="rule", facts=[fact])
        card = wb.add_item_with_rules(self.work, "Q", {
            "purpose": "CP3", "ref": dp, "title": "Which rule?", "whyItMatters": "Test.", "blocks": [dp],
            "topic": "TOP-business", "depthLevel": "L0"})["id"]
        wb.mark_asked(self.work, card)
        wb.apply_answer(self.work, card, 2, None, PERSON)
        wb.select_option(self.work, dp, self.work.item(dp)["options"][0], PERSON)

        self.assertTrue(wb.accept_adr(self.work, self.adr(dp), PERSON)["accepted"])
        self.assertFalse(any(q.get("ref") == source for q in self.work.items("Q")))

    def test_a_condition_that_starts_with_its_question_is_that_question(self):
        question = self.unlinked()
        dp = self.waiting(f"{question} resolves to few steps")
        self.assertEqual(self.missing(dp), [question])
        self.assertIn(question, self.work.item(dp)["blockedBy"])
        self.assertEqual(self.say(question)["decideAgain"], [dp])
        self.assertEqual((self.missing(dp), len(self.checks("DQ-08"))), ([], 1))

    def test_new_information_of_a_person_is_no_answer_from_a_file(self):
        question = self.unlinked()
        wb.apply_answer(self.work, question, 6, "There are two offices.", PERSON, "new-information", from_request=True,
                        response_source="human")
        item = self.work.item(question)
        self.assertNotIn("evidence", item["answer"])
        self.assertNotIn("evidence", item["answerEvents"][-1])
        self.assertEqual((item["history"][-1]["by"], item["history"][-1]["change"]),
                         (PERSON, "free-text answer (new-information)"))

    def test_an_excluded_page_stays_out_under_another_id(self):
        page = {"type": "web-public", "title": "Limits", "location": "https://learn.microsoft.com/en-us/x/limits"}
        wb.record_approval(self.work, "CP1", PERSON, "include", [], scope=wb.OFFICIAL_DOCS)
        wb.add_item_with_rules(self.work, "SRC", {**page, "status": "excluded"})
        for location in (page["location"], page["location"] + "/", page["location"].replace("learn", "LEARN")):
            again = wb.add_item_with_rules(self.work, "SRC", {**page, "location": location, "status": "proposed"})["id"]
            self.assertEqual(self.work.item(again)["status"], "proposed", location)

    def test_text_above_the_decisions_stays_too(self):
        self.assertEqual(self.decide(self.point())[0], 0)
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8").replace(
            "## 4. Solution strategy\n", "## 4. Solution strategy\n\nWritten by a person.\n"))
        for _ in range(3):
            wb.render_handoff(self.work)
        text = brief.read_text("utf-8")
        self.assertEqual((text.count("Written by a person."), text.count("**Written earlier**")), (1, 1))
        self.assertLess(text.index(wb.DECISIONS_END), text.index("Written by a person."))

    def test_a_brief_with_windows_line_endings_keeps_one_section(self):
        brief = self.work.path(wb.BRIEF)
        brief.write_bytes(brief.read_text("utf-8").replace("\n", "\r\n").encode())
        self.assertEqual(self.decide(self.point())[0], 0)
        brief.write_bytes(brief.read_text("utf-8").replace("\n", "\r\n").encode())
        wb.render_handoff(self.work)
        text = brief.read_text("utf-8")
        self.assertEqual([text.count(f"\n## {n}. ") for n in (4, 9)], [1, 1])
        self.assertEqual(text.count("**Test record:**"), 1)
        authored = "\r\n## My notes\r\n\r\nKeep  this\ttext.   \r\n".encode()
        brief.write_bytes(brief.read_bytes() + authored)
        self.assertEqual(self.decide("DP-001")[0], 0)
        wb.render_handoff(self.work)
        self.assertTrue(brief.read_bytes().endswith(authored), "text of a person stays byte for byte")
        self.assertEqual([p for p in wb.check_handoff(self.work)["problems"] if wb.BRIEF in p], [])

    def test_authored_bodies_in_both_decision_sections_stay_byte_for_byte(self):
        brief = self.work.path(wb.BRIEF)
        original = brief.read_text("utf-8").replace("\n", "\r\n")
        bodies = {
            4: "\r\n    first line of code\r\n    second line\r\n\r\nKeep **Written earlier** here.  \r\n\r\n",
            9: "    keep the indentation\r\n\r\n**Written earlier**\r\n\r\nKeep this too.  \r\n\r\n",
        }
        for number, body in bodies.items():
            heading = f"## {number}. {wb.BRIEF_SECTIONS[number - 1]}\r\n"
            original = original.replace(f"{heading}\r\n_Not yet known._\r\n\r\n", heading + body)
        brief.write_bytes(original.encode("utf-8"))
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        for _ in range(3):
            text = brief.read_bytes().decode("utf-8")
            for number, body in bodies.items():
                with self.subTest(section=number):
                    section = re.search(rf"(?ms)^## {number}\. .*?(?=^## |\Z)", text)[0]
                    self.assertTrue(section.endswith(f"{wb.DECISIONS_END}\n\n{wb.EARLIER}\n\n{body}"), section)
            wb.render_handoff(self.work)
        self.assertEqual([p for p in wb.check_handoff(self.work)["problems"] if wb.BRIEF in p], [])

    def test_a_contradicted_fact_can_be_the_condition(self):
        dp, statement = self.point(), self.statement("The office maintains it.")
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", statement)[0], 0)
        self.conflict(statement, self.statement("Developers maintain it."))
        self.assertIn(statement, str(self.decide(dp)[1]))
        self.advise(dp, conditional=True, conditions=[statement])
        code, result = self.decide(dp)
        self.assertEqual((code, result.get("openFacts")), (0, [statement]), result)

    def test_an_objection_is_kept_while_an_accepted_decision_stays(self):
        dp, statement = self.point(), self.statement("The office maintains it.")
        self.assertEqual(self.decide(dp, 0, REASON, "--fact", statement)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.conflict(statement, self.statement("Developers maintain it."))
        accepted = self.text(dp)
        self.assertEqual(self.object(dp, 0)[0], 0)
        self.assertEqual((len(self.work.item(dp)["objections"]), self.text(dp)), (1, accepted))

    def test_an_objection_to_an_earlier_choice_needs_no_new_conditions(self):
        dp, _ = self.chosen_by_a_person(["DRV-001"], accept=False)
        code, result = self.object(dp, 0)
        self.assertEqual((code, result.get("by")), (0, PERSON), result)

    def test_an_accepted_record_survives_a_partial_answer_after_a_contradiction(self):
        dp = self.point()
        question, evidence = self.fact(dp), self.statement()
        self.assertEqual(self.from_file(question, evidence)[0], 0)
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        self.change(adr, conditions=[question])
        wb.accept_adr(self.work, adr, PERSON)
        self.change(evidence, freshness="superseded")
        wb.apply_answer(self.work, question, 6, "The office, partly.", PERSON, "partial", from_request=True,
                        response_source="human")
        self.assertEqual(wb.unresolved(self.work, self.work.item(adr)), [])
        wb.link_follow_up(self.work, question, self.unlinked("Who else maintains it?"))
        self.assertEqual(wb.unresolved(self.work, self.work.item(adr)), [])
        self.assertEqual([p for p in wb.lint_tree(self.work)["problems"] if adr in p or dp in p], [])

    def test_a_real_project_refuses_a_scripted_answer_under_any_name(self):
        question = self.unlinked()
        wb.apply_answer(self.work, question, 2, None, "Kim Berg", from_request=True, response_source="scripted")
        manifest = self.work.require_manifest()
        manifest["project"]["testRecord"] = False
        manifest["people"]["customerStakeholders"] = [{"name": "Test agent", "role": "Sponsor"}]
        self.work.save_manifest(manifest)
        self.work.item(question)["answer"]["by"] = self.work.item(question)["answerEvents"][-1]["by"] = "Kim Berg"
        found = [p for p in wb.lint_tree(self.work)["problems"] if "a real project" in p]
        self.assertTrue(any("scripted" in p and "questions.json" in p for p in found), found)
        self.assertTrue(any(wb.MANIFEST in p for p in found), found)


class DiscoveryRoute(ExampleCase):
    """Follow the route that the orchestrator's skill gives for discovery, with the commands of the helper only."""

    def run_cli(self, *argv, item=None):
        if item is not None:
            path = self.tmp / "item.json"
            wb.write_json(path, item)
            argv = (*argv, "--file", str(path))
        code, result = self.cli(argv[0], *argv[1:])
        self.assertEqual(code, 0, (argv, result))
        self.fresh()
        return result

    def on_work(self, *argv, item=None):
        return self.run_cli(argv[0], *(("select",) if argv[0] == "option" else ("accept",) if argv[0] == "adr" else ()),
                            "--root", str(self.work.root), *argv[1:], item=item)

    def decide_step(self):
        """Step 5: arch-options."""
        facts = [q["id"] for q in self.work.items("Q") if wb.answered(self.work, q["id"])]
        name = example(self.name)[1]["AI platform"]
        found = [c for c, rules in candidates("AI platform") if not rules & set(example(self.name)[0].items())]
        self.assertIn(name, found[0])
        ruled_out = [c for c, _ in candidates("AI platform") if c not in found][:2]
        options = [found[0], *ruled_out]
        dp = self.on_work("add", "--prefix", "DP", item={
            "title": "AI platform", "kind": "technology", "status": "proposed", "facts": facts,
            "criteria": [{"name": "Simple to run", "ref": None, "weight": 3}],
            "recommendation": {"option": found[0], "conditional": False, "conditions": []},
            "options": [{"name": c, "reversibility": "easy", "scores": {"Simple to run": 3 - i},
                         **({"ruledOutBy": facts[:1]} if i else {})} for i, c in enumerate(options)]})
        self.shown = self.on_work("option", "--dp", dp["id"], "--option", dp["options"][0], "--reason", REASON)["text"]

    def record_step(self):
        """Step 6: the context view, then the decision record that a named person accepts."""
        dp = self.work.items("DP")[0]
        supply_views(self.work)
        path = "05-Decisions/ADR-001-ai-platform.md"
        adr = self.on_work("add", "--prefix", "ADR", item={
            "title": "AI platform", "file": path, "decisionPoint": dp["id"],
            "chosenOption": dp["selection"]["option"]})["id"]
        wb.write_text(self.work.path(path), "# AI platform\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        self.on_work("adr", "--id", adr, "--by", PERSON)

    def review_step(self):
        """Step 7, and the save that follows."""
        review_and_pack(self.work)
        wb.commit_cycle(self.project, self.work, PERSON)

    def test_a_thin_project_follows_the_skill_to_a_saved_decision(self):
        text = " ".join((SKILLS / "arch-orchestrator/SKILL.md").read_text("utf-8").split())
        discovery = text.partition("In discovery,")[2].partition("For `follow-up`")[0]
        route = [n for a, b in re.findall(r"\bsteps? (\d)(?:–(\d))?", discovery) for n in range(int(a), int(b or a) + 1)]
        for self.name in ("handbook-helper", "service-desk"):
            with self.subTest(self.name):
                self.shown = None
                self.open(self.name, "onboarded")
                self.answer(self.name)
                self.assertEqual(self.work.cycle_record("C001")["mode"], "discovery")
                for step in route:
                    {5: self.decide_step, 6: self.record_step, 7: self.review_step}[step]()
                saved = wb.Project(self.root)
                self.assertEqual([(dp["status"], dp["early"]) for dp in saved.items("DP")], [("decided", True)])
                self.assertEqual([a["acceptedBy"]["by"] for a in saved.items("ADR")], [wb.TEST_AGENT])
                self.assertTrue(self.shown.startswith("Decision: "), self.shown)
                page = saved.path(saved.items("DP")[0]["file"]).read_text("utf-8")
                for line in wb._decision_lines(self.shown):
                    self.assertIn(line, page)


if __name__ == "__main__":
    unittest.main()
