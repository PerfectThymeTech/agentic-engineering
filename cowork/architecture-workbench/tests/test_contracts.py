"""Contract tests CT-01 to CT-14 (design §26.2), checked against the deterministic helper.

The behavioral side of the same contracts (does the model actually ask one native choice
at a time, only what blocks, and route findings) is covered by the conversational scripts in
contract-tests/ and the golden-project evaluation (run-golden.py evaluate).
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import itertools
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

import golden
from support import ProjectCase, deliver_review, disposition_card, forward, load_tool, review_and_pack, seal, wb

SIX = ["unknown", "option", "option", "option", "explain", "freetext"]


class SixChoiceContract(ProjectCase):
    def test_ct01_positions_are_unknown_three_options_explain_freetext(self):
        question = self.project.item(self.add_question())
        self.assertEqual([o["kind"] for o in question["options"]], SIX)
        self.assertEqual([o["pos"] for o in question["options"]], [1, 2, 3, 4, 5, 6])
        self.assertEqual(question["options"][0]["label"], wb.UNKNOWN_LABEL)
        self.assertEqual(question["options"][4]["label"], wb.EXPLAIN_LABEL)

    def test_ct01_schema_rejects_reordered_choices(self):
        question = copy.deepcopy(self.project.item(self.add_question()))
        question["options"][0], question["options"][1] = question["options"][1], question["options"][0]
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))
        with self.assertRaises(wb.WorkbenchError):
            wb.normalize_question({k: v for k, v in question.items() if k != "id"})

    def test_ct02_no_choice_means_unknown_verify(self):
        qid = self.add_question()
        result = wb.apply_answer(self.project, qid, None, None, "Vera Lang")
        question = self.reload().item(qid)
        self.assertEqual((result["status"], question["answer"]["pos"]), ("unknown-verify", 1))
        self.assertIn("better to verify than to assume", result["message"])

    def test_ct02_only_choice_one_is_the_default(self):
        card = wb.render_card(self.project, self.project.item(self.add_question()), "json")
        self.assertEqual([c["pos"] for c in card["choices"] if c["default"]], [1])
        suggested = self.add_question(labels=("A", "B", "C"))
        question = self.reload().item(suggested)
        question["options"][2]["suggested"] = True
        card = wb.render_card(self.project, question, "json")
        self.assertEqual([c["pos"] for c in card["choices"] if c["default"]], [1])

    def test_ct03_exactly_three_forward_options(self):
        for labels in (("A", "B"), ("A", "B", "C", "D")):
            with self.subTest(count=len(labels)), self.assertRaises(wb.WorkbenchError):
                self.add_question(labels=labels)
        question = copy.deepcopy(self.project.item(self.add_question()))
        question["options"].insert(4, {"pos": 5, "kind": "option", "label": "D"})
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))

    def test_ct03_a_decision_point_needs_exactly_three_options(self):
        dp = {"id": "DP-001", "title": "x", "criteria": ["cost"], "options": ["OPT-001", "OPT-002"], "status": "open"}
        self.assertTrue(wb.validate_item(dp, wb.PREFIX_REGISTER["DP"]))

    def test_ct04_explain_keeps_the_same_question_and_choices(self):
        qid = self.add_question()
        before = copy.deepcopy(self.project.item(qid)["options"])
        first = wb.apply_answer(self.project, qid, 5, "It decides the channel.", "Vera Lang")
        second = wb.apply_answer(self.reload(), qid, 5, "For example, Teams.", "Vera Lang")
        question = self.reload().item(qid)
        self.assertEqual((question["id"], question["options"]), (qid, before))
        self.assertEqual((question["status"], question["explainCount"]), ("asked", 2))
        self.assertEqual([h["change"] for h in question["history"] if h["change"].startswith("explained")],
                         ["explained (1)", "explained (2)"])
        self.assertEqual(first["card"]["questionId"], qid)
        self.assertNotIn("suggestUnknown", first)
        self.assertTrue(second["suggestUnknown"])
        self.assertEqual(wb.apply_answer(self.reload(), qid, 3, None, "Vera Lang")["status"], "answered")

    def test_deferral_follows_unknown_and_is_never_a_seventh_choice(self):
        qid = self.add_question()
        with self.assertRaises(wb.WorkbenchError):
            wb.defer_question(self.project, qid, "Tom Becker", "C003", "Vera Lang")
        wb.apply_answer(self.project, qid, 1, None, "Vera Lang")
        with self.assertRaises(wb.WorkbenchError):
            wb.defer_question(self.reload(), qid, "Copilot", "C003", "Vera Lang")
        code, result = self.cli("question", "defer", "--root", str(self.root), "--id", qid, "--owner", "Tom Becker",
                                "--until", "C003", "--by", "Vera Lang")
        self.assertEqual((code, result["status"]), (0, "deferred"))
        question = self.reload().item(qid)
        self.assertEqual(question["deferral"], {"owner": wb.TEST_AGENT, "until": "C003"})
        self.assertEqual(len(question["options"]), 6)

    def test_ct05_free_text_is_always_last(self):
        question = copy.deepcopy(self.project.item(self.add_question()))
        self.assertEqual(question["options"][-1]["kind"], "freetext")
        question["options"][4], question["options"][5] = question["options"][5], question["options"][4]
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))

    def test_ct06_unknown_never_creates_an_assumption(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, 1, None, "Vera Lang")
        self.assertEqual(self.reload().items("ASM"), [])
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "ASM", {"statement": "x", "origin": "user-option",
                                                         "validationQuestion": qid, "impactIfWrong": "low",
                                                         "status": "unvalidated"})

    def test_ct06_lint_catches_an_assumption_written_around_the_helper(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, None, None, "Vera Lang")
        wb._add_item(self.reload(), "ASM", {"statement": "x", "origin": "user-option", "validationQuestion": qid,
                                            "impactIfWrong": "low", "status": "unvalidated"})
        problems = wb.lint_tree(self.reload())["problems"]
        self.assertTrue(any("CT-06" in p for p in problems), problems)

    def test_ct06_free_text_assumption_only_when_the_person_chooses(self):
        kept = self.add_question()
        wb.apply_answer(self.project, kept, 6, "I think they're all licensed", "Vera Lang", "assumption")
        self.assertEqual(self.reload().items("ASM"), [])
        recorded = self.add_question()
        result = wb.apply_answer(self.project, recorded, 6, "I think they're all licensed", "Vera Lang",
                                 "assumption", record_assumption=True, impact="high")
        assumption = self.reload().item(result["created"][0])
        self.assertEqual((assumption["origin"], assumption["validationQuestion"]), ("user-free-text", recorded))
        self.assertEqual(self.project.item(recorded)["status"], "unknown-verify")

    def test_ct07_no_question_deeper_than_the_topic_allows(self):
        wb.set_depth(self.project, "TOP-business", "L1", None, ["EVD-001"], None)
        shallow = self.add_question(level="L1")
        deep = self.add_question(level="L3")
        batch = wb.next_batch(self.reload())
        self.assertEqual([q["id"] for q in batch["filteredDeeperThanAllowed"]], [deep])
        self.assertNotIn(deep, [q["id"] for q in batch["batch"]])
        self.assertIn(shallow, [q["id"] for q in batch["batch"]])
        code, _ = self.cli("question", "card", "--root", str(self.root), "--id", deep)
        self.assertEqual(code, wb.EXIT_FAIL)

    def test_ct07_sparse_context_caps_at_l1_and_eight_questions(self):
        wb.set_depth(self.project, "TOP-business", "L2", None, ["EVD-001"], None)
        self.assertEqual(wb.allowed_level(self.reload(), "TOP-business", sparse=True), 1)
        work = self.start_cycle()
        for _ in range(8):
            qid = wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "q?",
                                                      "whyItMatters": "x", "forward": forward("A", "B", "C")})["id"]
            work.item(qid)["askedInCycle"] = work.current_cycle()
            work.save_register(wb.PREFIX_REGISTER["Q"])
        wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "ninth?",
                                           "whyItMatters": "x", "forward": forward("A", "B", "C")})
        self.assertEqual(wb.next_batch(wb.Project(work.root))["cap"], 0)


class NativeInteractions(ProjectCase):
    def setUp(self):
        super().setUp()
        self.person = "Taylor Example"
        self.work = self.start_cycle(self.person)
        self.project = self.work

    def command(self, action, qid, *args):
        code, result = self.cli("question", action, "--root", str(self.work.root), "--id", qid, *args)
        self.assertEqual(code, 0, result)
        return result

    def ask(self, qid):
        return self.command("card", qid, "--mark-asked", "--person-requested", "--format", "native")

    def test_sparse_repeats_skip_and_early_stop_persist(self):
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion",
            "title": "Include sources?", "whyItMatters": "Scope."})["id"]
        ids = [self.add_question(title=f"Question {i}?") for i in range(13)]
        self.assertFalse(wb.next_batch(self.work)["ask"])
        self.ask(gate)
        self.command("answer", gate, "--by", self.person, "--choice", "2",
                     "--response-source", "human")
        original = self.ask(ids[0])
        for count in (1, 2):
            text = f"Explanation number {count}."
            result = self.command("answer", ids[0], "--by", self.person, "--choice", "5", "--text", text)
            self.assertIn(text, result["card"]["question"])
            self.assertEqual({**result["card"], "question": original["question"]}, original)
            resumed = wb.start_cycle(wb.Project(self.root), wb.Project(self.work.root),
                                     self.person, None, False, True, False)
            self.assertEqual(resumed["pendingCard"], ids[0])
            self.assertEqual(resumed["nativeCard"], result["card"])
            self.assertEqual(wb.Project(self.work.root).cycle_record("C001")["questions"]["explainRepeats"], count)
        self.command("answer", ids[0], "--by", self.person, "--choice", "6", "--text",
                     "Probably the portal.", "--classification", "assumption", "--response-source", "human")
        self.ask(ids[1])
        self.command("answer", ids[1], "--by", self.person, "--skip")
        for qid in ids[2:4]:
            self.ask(qid)
            self.command("answer", qid, "--by", self.person, "--choice", "2", "--response-source", "human")
        current = wb.Project(self.work.root)
        budget = wb.stop_clarification(current, "person-stopped", self.person)
        expected = {"asked": 4, "answered": 2, "unknown": 2, "remaining": 4, "explainRepeats": 2,
                    "checkpointPrompts": 1, "notAskedForMeeting": 9, "cap": 8}
        self.assertEqual((budget["openInformation"], budget["meetingItems"]), (11, 11))
        self.assertIn("2 explanation repeats", budget["statement"])
        for key, value in expected.items():
            self.assertEqual(budget[key], value)
            self.assertEqual(current.cycle_record("C001")["questions"][key], value)
        self.assertEqual(current.items("ASM"), [])
        with self.assertRaisesRegex(wb.WorkbenchError, "stopped"):
            wb.mark_asked(current, ids[4])
        wb.mark_asked(current, ids[4], person_requested=True)
        resumed = current.cycle_record("C001")
        self.assertNotIn("clarification", resumed)
        self.assertEqual(resumed["clarificationHistory"][-1]["askedAtStop"], 4)
        self.assertEqual(resumed["questions"]["remaining"], 3)

    def test_conflict_skip_keeps_both_accounts_and_updates_private_backlog(self):
        fid = wb._add_item(self.work, "CFL", {"topics": ["TOP-data"], "evidence": ["EVD-001", "EVD-002"],
                                             "description": "Two accounts", "status": "open"})
        qid = self.add_question(variant="conflict", ref=fid, labels=("First", "Second", "Revisit"),
                                whatWeKnow="The accounts differ.")
        self.work.item(fid)["question"] = qid
        self.work.save_register(wb.PREFIX_REGISTER["CFL"])
        original = self.work.path(wb.PREFIX_REGISTER["CFL"]).read_bytes()
        card = self.ask(qid)
        for index, evidence in enumerate(self.work.item(fid)["evidence"], 1):
            statement = self.work.item(evidence)["statement"]
            self.assertIn(statement, card["message"])
            self.assertIn(statement, card["options"][index]["description"])
            self.assertIn(statement, self.command("card", qid, "--format", "text"))
        self.command("answer", qid, "--skip", "--by", self.person)
        saved = wb.Project(self.work.root)
        q = saved.item(qid)
        self.assertEqual((q["status"], q["askedInCycle"], q["answer"]["pos"]), ("unknown-verify", "C001", 1))
        self.assertEqual(q["answerEvents"][-1]["action"], "skip")
        self.assertEqual(q["answerEvents"][-1]["cardDigest"], q["pendingCard"])
        self.assertEqual(saved.path(wb.PREFIX_REGISTER["CFL"]).read_bytes(), original)
        self.assertIn(qid, saved.path(wb.BACKLOG).read_text(encoding="utf-8"))
        self.assertEqual(wb.next_batch(saved)["pending"], [])
        self.assertEqual(saved.items("ASM"), [])
        self.assertEqual(saved.cycle_record("C001")["approvals"], [])
        pack = wb.meeting_pack(saved)
        wb.render_handoff(saved)
        for page in (pack / "agenda.md", saved.path("11-Cycle-History/C001/cycle-summary.md")):
            text = page.read_text(encoding="utf-8")
            self.assertIn(f"(Business owner can settle it; {fid}, {qid})", text)
            self.assertIn("01-Evidence/context-summary.md#contradictions", text)
        text = wb.render_context_summary(saved)
        for ref in saved.item(fid)["evidence"]:
            self.assertIn(saved.item(ref)["statement"], text)

    def test_pending_conflict_cannot_silently_change_on_explain(self):
        fid = wb._add_item(self.work, "CFL", {"topics": ["TOP-data"], "evidence": ["EVD-001", "EVD-002"],
                                             "description": "Two accounts", "status": "open"})
        qid = self.add_question(variant="conflict", ref=fid)
        self.ask(qid)
        saved = wb.Project(self.work.root)
        saved.item("EVD-001")["statement"] = "A materially different position."
        saved.save_register(wb.PREFIX_REGISTER["EVD"])
        with self.assertRaisesRegex(wb.WorkbenchError, "presentation changed"):
            wb.apply_answer(saved, qid, 5, "Two sources disagree.", self.person)
        self.assertEqual(wb.Project(saved.root).item(qid)["explainCount"], 0)

    def test_role_and_pending_card_are_required_for_skip(self):
        qid = self.add_question(verifyWith=None)
        with self.assertRaisesRegex(wb.WorkbenchError, "stakeholder role"):
            wb.mark_asked(self.work, qid, True)
        self.assertNotEqual(self.cli("question", "answer", "--root", str(self.work.root), "--id", qid, "--skip")[0], 0)
        self.assertEqual(wb.Project(self.work.root).item(qid)["status"], "open")

    def test_missing_picker_response_is_not_skip_and_explicit_reply_uses_same_card(self):
        qid = self.add_question()
        card = self.ask(qid)
        args = ("question", "answer", "--root", str(self.work.root), "--id", qid, "--by", self.person)
        before = {p: p.read_bytes() for p in self.work.root.rglob("*") if p.is_file()}
        for extra in ((), ("--text", ""), ("--text", "skip this part")):
            self.assertNotEqual(self.cli(*args, *extra)[0], 0)
        self.assertEqual(before, {p: p.read_bytes() for p in self.work.root.rglob("*") if p.is_file()})
        self.assertEqual(self.command("card", qid, "--format", "native"), card)
        self.assertEqual(self.cli(*args, "--text", "Skip")[0], 0)
        saved = wb.Project(self.work.root)
        event, = saved.item(qid)["answerEvents"]
        self.assertEqual((event["action"], event["pos"], event["text"]), ("skip", 1, None))
        self.assertEqual(wb.question_budget(saved)["asked"], 1)
        self.assertEqual(wb.question_budget(saved)["unknown"], 1)
        self.assertEqual(saved.items("ASM"), [])

    def test_skip_does_not_allow_a_conflicting_choice_or_a_duplicate(self):
        qid = self.add_question()
        self.ask(qid)
        args = ("question", "answer", "--root", str(self.work.root), "--id", qid, "--skip")
        for extra in (("--choice", "2"), ("--text", "maybe"), ("--record-assumption",)):
            self.assertNotEqual(self.cli(*args, *extra)[0], 0)
        self.assertEqual(self.cli(*args)[0], 0)
        self.assertNotEqual(self.cli(*args)[0], 0)
        saved = wb.Project(self.work.root)
        self.assertEqual(len(saved.item(qid)["answerEvents"]), 1)
        self.assertEqual(saved.item(qid)["answer"]["by"], wb.TEST_AGENT)
        saved.item(qid)["status"] = "open"
        saved.save_register(wb.PREFIX_REGISTER["Q"])
        self.assertTrue(any("Skip" in p for p in wb.lint_tree(saved)["problems"]))

    def test_five_named_choices_only_and_no_duplicate_other(self):
        for variant in ("standard", "demo", "source-inclusion", "spike", "finding-disposition"):
            with self.subTest(variant=variant):
                raw = {"variant": variant, "title": "Which path?", "whyItMatters": "Scope.",
                       "topic": "TOP-business", "depthLevel": "L0"}
                if variant == "standard":
                    raw["forward"] = forward("First", "Second", "Third")
                qid = wb.add_item_with_rules(self.work, "Q", raw)["id"]
                card = self.command("card", qid, "--format", "native")
                self.assertNotIn("fallbackOptions", card)
                self.assertTrue(card["allowFreeformInput"])
                self.assertEqual([o["pos"] for o in card["options"]], [1, 2, 3, 4, 5])
                self.assertEqual(card["choiceMap"]["freeform"], 6)
                self.assertTrue(all(o["description"] for o in card["options"]))
        for labels in (("Other", "A", "B"), ("A", "B", " a "), ("A", "Not decided", "C")):
            with self.subTest(labels=labels), self.assertRaises(wb.WorkbenchError):
                self.add_question(labels=labels)

    def test_skipped_gate_requires_reopen_and_does_not_grant_consent(self):
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include?",
                                                       "whyItMatters": "Scope."})["id"]
        self.ask(gate)
        self.command("answer", gate, "--skip", "--by", self.person)
        saved = wb.Project(self.work.root)
        self.assertEqual(wb.question_budget(saved)["pendingGates"], [gate])
        with self.assertRaisesRegex(wb.WorkbenchError, "reopen"):
            wb.apply_answer(saved, gate, 2, None, self.person)
        new = self.command("reopen", gate)["id"]
        self.assertEqual(saved.cycle_record("C001")["questions"]["pendingGates"], [new])
        self.ask(new)
        saved = wb.Project(self.work.root)
        self.assertEqual(wb.question_budget(saved)["pendingGates"], [new])
        self.assertEqual(saved.item(gate)["answerEvents"][-1]["action"], "skip")
        self.assertEqual(saved.cycle_record("C001")["approvals"], [])
        self.assertEqual(wb.question_budget(saved)["asked"], 0)
        self.assertNotIn(gate, wb.render_current_status(saved).split("## What is open")[-1])


class DepthGating(ProjectCase):
    golden_name = "rich-context"

    def test_ct07_an_l3_question_must_block_a_decision_point(self):
        wb.set_depth(self.project, "TOP-data", "L2", None, ["EVD-001"], None)
        loose = self.add_question(topic="TOP-data", level="L3")
        project = self.reload()
        self.assertIn("decision point", wb.depth_check(project, project.item(loose), False))
        filtered = {q["id"]: q for q in wb.next_batch(project)["filteredDeeperThanAllowed"]}
        self.assertIn("decision point", filtered[loose]["reason"])
        code, _ = self.cli("question", "card", "--root", str(self.root), "--id", loose)
        self.assertEqual(code, wb.EXIT_FAIL)
        for i in range(1, 4):
            wb._add_item(project, "OPT", {"id": f"OPT-09{i}", "decisionPoint": "DP-009", "name": str(i),
                                          "reversibility": "easy", "status": "candidate"})
        wb._add_item(project, "DP", {"id": "DP-009", "title": "Retention", "criteria": ["cost"],
                                     "options": ["OPT-091", "OPT-092", "OPT-093"], "status": "open"})
        tied = self.add_question(topic="TOP-data", level="L3", blocks=["DP-009"])
        project = self.reload()
        self.assertIsNone(wb.depth_check(project, project.item(tied), False))
        self.assertIn(tied, [q["id"] for q in wb.next_batch(project, 10)["batch"]])

    def test_ct07_an_l4_question_needs_maturity_m3(self):
        wb.set_depth(self.project, "TOP-data", "L3", None, ["EVD-001"], None)
        qid = self.add_question(topic="TOP-data", level="L4")
        question = self.reload().item(qid)
        self.assertIn("M3", wb.depth_check(self.project, question, False, "M2"))
        self.assertIsNone(wb.depth_check(self.project, question, False, "M3"))


class ProcessCheckpoints(ProjectCase):
    def test_checkpoint_questions_use_the_process_topic_and_stay_off_the_question_sheet(self):
        qid = wb.add_item_with_rules(self.project, "Q", {"variant": "source-inclusion", "title": "Include SRC-002?",
                                                         "whyItMatters": "It changes the evidence base."})["id"]
        question = self.reload().item(qid)
        self.assertEqual((question["topic"], question["depthLevel"], question["customerAnswerable"],
                          question["verifyWith"]["stakeholderRole"]), (wb.PROCESS_TOPIC, "L0", False, wb.PROCESS_ROLE))
        self.assertNotIn(qid, [q["id"] for q in wb.next_batch(self.project, 10)["batch"]])
        result = wb.apply_answer(self.project, qid, None, None, "Vera Lang")
        self.assertIn("checkpoint stays pending", result["message"])
        self.assertNotIn(qid, wb.render_backlog(self.reload()))
        status = wb.render_current_status(self.project)
        self.assertIn("## What is open", status)
        self.assertIn(qid, status.split("## What is open")[1])
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if qid in p], [])
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "Q", {"variant": "source-inclusion", "title": "x?",
                                                      "whyItMatters": "x", "depthLevel": "L2"})
        with self.assertRaises(wb.WorkbenchError):
            wb.set_depth(self.project, wb.PROCESS_TOPIC, "L1", None, [], None)


class OptInGates(ProjectCase):
    def enable(self, key: str) -> None:
        manifest = self.project.require_manifest()
        manifest["capabilities"][key]["enabled"] = True
        self.project.save_manifest(manifest)

    def variant_question(self, variant: str, choice: int | None) -> str:
        qid = wb.add_item_with_rules(self.project, "Q", {"variant": variant, "topic": "TOP-ai", "depthLevel": "L0",
                                                         "title": f"{variant}?", "whyItMatters": "x"})["id"]
        wb.mark_asked(self.reload(), qid)
        wb.apply_answer(self.reload(), qid, choice, None, "Vera Lang")
        return qid

    def test_ct08_a_spike_runs_only_after_choice_three_and_an_approved_plan(self):
        question = self.variant_question("spike", 3)
        self.assertEqual([o.get("code") for o in self.project.item(question)["options"][1:4]],
                         ["proceed-without-spike", "run-spike", "already-known"])
        spike = wb.add_item_with_rules(self.project, "SPK", {
            "question": "Can X do Y?", "gateQuestion": question, "timeboxHours": 4, "environment": "repo",
            "dataPolicy": "synthetic-only", "plan": "07-Technical-Spikes/SPK-001-x/spike-plan.md"})["id"]
        gate = wb.spike_gate(self.reload(), spike)
        self.assertFalse(gate["allowed"])
        self.assertTrue(any("experiments are off" in r for r in gate["reasons"]))
        self.enable("spike")
        wb.write_text(self.project.path("07-Technical-Spikes/SPK-001-x/spike-plan.md"), "# plan\n")
        work = self.start_cycle()
        item = work.item(spike)
        item["approval"] = {"by": "Vera Lang", "at": "2026-12-10T10:00:00Z", "cycle": "C001"}
        work.save_register(wb.PREFIX_REGISTER["SPK"])
        self.assertFalse(wb.spike_gate(work, spike)["allowed"], "CP4 must be recorded in a cycle")
        envelope = {"skill": "arch-spike", "version": "1.0.0", "cycle": "C001", "status": "ok", "summary": "x",
                    "writes": [{"path": "07-Technical-Spikes/SPK-001-x/spike-result.md", "op": "create"}],
                    "stateChanges": [], "routes": [], "userPrompts": [], "errors": []}
        self.assertFalse(wb.check_envelope(work, envelope)["ok"])
        wb.record_approval(work, "CP4", "Vera Lang", "declined", [spike])
        self.assertFalse(wb.spike_gate(work, spike)["allowed"])
        item["status"] = "approved"
        work.save_register(wb.PREFIX_REGISTER["SPK"])
        self.assertFalse(wb.spike_gate(work, spike)["allowed"])
        wb.record_approval(work, "CP4", "Vera Lang", "plan approved", [spike])
        self.assertTrue(wb.spike_gate(wb.Project(work.root), spike)["allowed"])
        self.assertTrue(wb.check_envelope(wb.Project(work.root), envelope)["ok"])
        wb.write_text(work.path(item["plan"]), "changed plan")
        self.assertFalse(wb.spike_gate(work, spike)["allowed"])

    def test_ct08_unknown_or_other_choices_never_open_the_gate(self):
        self.enable("spike")
        for choice in (None, 2, 4):
            with self.subTest(choice=choice):
                question = self.variant_question("spike", choice)
                spike = wb.add_item_with_rules(self.reload(), "SPK", {
                    "question": "q", "gateQuestion": question, "timeboxHours": 4, "dataPolicy": "synthetic-only",
                    "approval": {"by": "Vera Lang", "at": "2026-12-10T10:00:00Z"}})["id"]
                self.assertFalse(wb.spike_gate(self.reload(), spike)["allowed"])

    def test_ct09_no_demo_unless_requested_and_enabled(self):
        request = lambda q: {"type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only",  # noqa: E731
                             "requestedBy": {"question": q, "by": "Vera Lang", "at": "2026-12-10T10:00:00Z",
                                             "cycle": "C000"}}
        asked = self.variant_question("demo", 3)
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.reload(), "DEM", request(asked))
        self.enable("demo")
        declined = self.variant_question("demo", None)
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.reload(), "DEM", request(declined))
        demo = wb.add_item_with_rules(self.reload(), "DEM", request(asked))["id"]
        self.project = self.start_cycle()
        item = self.project.item(demo)
        self.assertFalse(wb.demo_gate(self.project, item, "prototype")["allowed"])
        folder = self.project.path(f"10-Demonstrations/{demo}-journey")
        wb.write_text(folder / "storyboard.md", "Scene 1")
        item["storyboardApproval"] = {"by": "Vera Lang", "at": "2026-12-10T10:00:00Z", "cycle": "C001"}
        item["status"] = "storyboard-approved"
        self.assertFalse(wb.demo_gate(self.project, item, "prototype")["allowed"])
        known = self.project.require_manifest()["people"]["primaryOwner"]
        self.assertNotEqual(known, "Vera Lang")
        wb.write_text(folder / "storyboard.md", f"Requested by {known} ({demo})")
        with self.assertRaisesRegex(wb.WorkbenchError, "names the wrong person"):
            wb.record_approval(self.project, "CP7a", "Vera Lang", "storyboard approved", [demo])
        wb.write_text(folder / "storyboard.md", "Scene 1")
        wb.record_approval(self.project, "CP7a", "Vera Lang", "storyboard approved", [demo])
        self.assertTrue(wb.demo_gate(self.project, item, "prototype")["allowed"])
        item["finalApproval"] = {"by": "Vera Lang", "at": "2026-12-10T11:00:00Z", "cycle": "C001"}
        item["status"] = "final-approved"
        publish = wb.demo_gate(self.project, item, "publish")
        self.assertFalse(publish["allowed"])
        self.assertTrue(any("disclosures" in r for r in publish["reasons"]))
        wb.write_text(folder / "disclosures.md", "".join(f"## {d}\n" for d in wb.DEMO_DISCLOSURES))
        self.assertFalse(wb.demo_gate(self.project, item, "publish")["allowed"])
        with self.assertRaises(wb.WorkbenchError):
            wb.record_approval(self.project, "CP7b", "Vera Lang", "final media approved", [demo])
        preview = self.project.root / ".workbench-preview" / demo / "illustration.txt"
        wb.write_text(preview, "only the reviewed bytes")
        artifact = folder / "media" / preview.name
        item["media"] = [artifact.relative_to(self.project.root).as_posix()]
        wb.record_approval(self.project, "CP7b", "Vera Lang", "final media approved", [demo])
        self.assertTrue(wb.demo_gate(self.project, item, "publish")["allowed"])
        wb.write_text(artifact, "replacement")
        self.assertFalse(wb.demo_gate(self.project, item, "publish")["allowed"])
        artifact.write_bytes(preview.read_bytes())
        self.assertTrue(wb.demo_gate(self.project, item, "publish")["allowed"])
        item["media"].append("10-Demonstrations/DEM-001-journey/media/extra.txt")
        self.assertFalse(wb.demo_gate(self.project, item, "publish")["allowed"])
        item["media"].pop()
        disclosures = folder / "disclosures.md"
        original = disclosures.read_bytes()
        disclosures.write_bytes(original + b"material edit")
        self.assertFalse(wb.demo_gate(self.project, item, "publish")["allowed"])
        disclosures.write_bytes(original)
        self.project.item(asked)["askedBecause"] = "proposed by the assistant"
        self.assertFalse(wb.demo_gate(self.project, item, "publish")["allowed"])

    def test_ct09_lint_flags_demo_assets_without_opt_in(self):
        wb._add_item(self.project, "DEM", {"type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only",
                                           "requestedBy": {"question": "Q-999", "by": "x", "at": "2026-12-10T10:00:00Z",
                                                           "cycle": "C000"}})
        problems = wb.lint_tree(self.reload())["problems"]
        self.assertTrue(any("CT-09" in p for p in problems), problems)


class ReviewerAndRouting(ProjectCase):
    golden_name = "review-regression"

    def envelope(self, **overrides) -> dict:
        data = {"skill": "arch-review", "version": "1.0.0", "cycle": "C001", "status": "ok", "summary": "x",
                "writes": [{"path": "08-Reviews/C001/review.json", "op": "create"}], "stateChanges": [],
                "routes": [], "userPrompts": [], "errors": []}
        data.update(overrides)
        return data

    def test_ct10_reviewer_writes_only_08_reviews(self):
        self.assertTrue(wb.check_envelope(self.project, self.envelope())["ok"])
        for path in ("04-Diagrams/src/DIA-002-c4-container.mmd", "05-Decisions/decisions.json",
                     "00-Start-Here/project-manifest.json"):
            with self.subTest(path=path):
                result = wb.check_envelope(self.project, self.envelope(writes=[{"path": path, "op": "update"}]))
                self.assertFalse(result["ok"])
        changed = self.envelope(stateChanges=[{"entity": "ADR-001", "op": "status"}])
        self.assertFalse(wb.check_envelope(self.project, changed)["ok"])

    def test_ct10_reviewer_never_sets_a_disposition(self):
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "F", {
                "type": "COVERAGE_GAP", "severity": "major", "dimension": "coverage", "description": "x",
                "evidence": ["DRV-004"], "affectedArtifacts": ["DRV-004"], "consequence": "x",
                "disposition": "resolved"})
        with self.assertRaises(wb.WorkbenchError):
            wb.dispose_finding(self.project, "F-001", "resolved", "arch-review", None, None, None, None)

    def test_ct11_every_finding_type_routes_to_its_skill(self):
        design = {
            "MISSING_EVIDENCE": "arch-context", "AMBIGUOUS_REQUIREMENT": "arch-clarify", "CONFLICT": "arch-clarify",
            "INSUFFICIENT_DEPTH": "arch-discovery", "WEAK_OPTIONS": "arch-options",
            "UNSUPPORTED_RECOMMENDATION": "arch-options", "DIAGRAM_NARRATIVE_MISMATCH": "arch-visualize",
            "DIAGRAM_ADR_MISMATCH": "arch-visualize", "STALE_DECISION": "arch-adr",
            "UNVERIFIED_FEASIBILITY": "arch-research", "COVERAGE_GAP": "arch-options",
            "UNNECESSARY_COMPONENT": "arch-visualize", "MEETING_PACK_GAP": "arch-meeting",
            "RECORD_INCOMPLETE": "orchestrator-commit"}
        for ftype, skill in design.items():
            with self.subTest(type=ftype):
                self.assertEqual(wb.route_for(ftype)["to"][0], skill)
        self.assertEqual(wb.route_for("INSUFFICIENT_DEPTH")["to"], ["arch-discovery", "arch-clarify"])
        self.assertEqual(wb.route_for("CONFLICT")["variant"], "conflict")
        self.assertEqual(wb.route_for("COVERAGE_GAP")["to"], ["arch-options", "arch-visualize"])

    def test_ct11_seeded_findings_get_the_right_routes(self):
        wb.record_checks(self.project, wb.deterministic_checks(self.project))
        routes = {f["type"]: f["suggestedRoute"] for f in self.reload().items("F")}
        self.assertEqual(routes, {"DIAGRAM_ADR_MISMATCH": "arch-visualize", "COVERAGE_GAP": "arch-options",
                                  "QUESTION_QUALITY": "arch-clarify"})
        plan = wb.route_plan(self.project)
        self.assertEqual(plan["nextStage"], "arch-clarify")
        wrong = self.envelope(routes=[{"finding": "F-001", "to": "arch-context"}])
        self.assertFalse(wb.check_envelope(self.project, wrong)["ok"])

    def test_d1_the_orchestrator_settles_what_a_re_review_no_longer_detects(self):
        work = self.start_cycle()
        wb.record_checks(work, wb.deterministic_checks(work))
        blocker = wb.add_item_with_rules(work, "F", {
            "type": "STALE_DECISION", "severity": "blocking", "dimension": "decision", "description": "x",
            "evidence": ["ADR-001"], "affectedArtifacts": ["ADR-001"], "consequence": "x"})["id"]
        deliver_review(work, "delta")
        work.item("ADR-001")["title"] += " (clarified)"
        work.save_register(wb.PREFIX_REGISTER["ADR"])
        work.item("COMP-003")["drivers"].append("DRV-004")
        work.save_register(wb.PREFIX_REGISTER["COMP"])
        question = work.item("Q-002")
        question["verifyWith"] = {"stakeholderRole": "Data owner", "targetMeeting": "Design review"}
        work.save_register(wb.PREFIX_REGISTER["Q"])
        review = deliver_review(wb.Project(work.root), "delta", [f"{blocker}=ADR-001"])
        self.assertEqual(review["noLongerDetected"], ["F-001", "F-003", blocker])
        self.assertNotIn("F-003", review["findings"])
        self.assertIn(blocker, review["findings"])
        work = wb.Project(work.root)
        self.assertEqual(work.item("F-001")["disposition"], "open", "the reviewer never resolves")
        code, settled = self.cli("finding", "settle", "--root", str(work.root))
        self.assertEqual((code, settled["autoResolved"], settled["needsPerson"]), (0, ["F-001", "F-003"], [blocker]))
        work = wb.Project(work.root)
        finding = work.item("F-003")
        self.assertEqual((finding["disposition"], finding["dispositionBy"]), ("resolved", wb.AUTO_RESOLVER))
        self.assertIn("resolved by re-review", finding["dispositionNote"])
        self.assertEqual(work.item(blocker)["disposition"], "open")
        self.assertEqual([p for p in wb.lint_tree(work)["problems"] if p.startswith("F-")], [])
        self.assertEqual([a["id"] for a in wb.auto_resolutions(work, "C002")], ["F-001", "F-003"])
        work.item(blocker).update(disposition="resolved", dispositionBy=wb.AUTO_RESOLVER)
        work.save_register(wb.PREFIX_REGISTER["F"])
        self.assertTrue([p for p in wb.lint_tree(wb.Project(work.root))["problems"] if blocker in p])
        self.assertFalse(wb.is_named_person(wb.AUTO_RESOLVER))


class DispositionBinding(ProjectCase):
    def setUp(self):
        super().setUp()
        self.by = "Taylor Example"
        self.work = self.start_cycle(self.by)
        self.fid = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence",
            "description": "Permission unproven", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        deliver_review(self.work)

    def dispose(self, action="deferred", by=None):
        return wb.dispose_finding(self.work, self.fid, action, by or self.by, "Test only", None, "Service owner", "C002")

    def test_owner_or_generic_approval_does_not_replace_an_answer(self):
        owner = self.work.require_manifest()["people"]["primaryOwner"]
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose(by=owner)
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            wb.record_approval(self.work, "CP6", owner, "fix-now", [self.fid])
        self.assertEqual(self.work.cycle_record("C001")["approvals"], [])
        self.assertEqual(self.work.item(self.fid)["disposition"], "open")

    def test_wrong_choice_actor_or_changed_subject_cannot_create_risk(self):
        card = disposition_card(self.work, self.fid, self.by, 4)
        before = list(self.work.items("RSK"))
        for action, actor in (("deferred", "Different Person"), ("accepted-risk", self.by), ("resolved", self.by)):
            with self.subTest(action=action), self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
                self.dispose(action, actor)
        self.assertEqual(self.work.items("RSK"), before)
        self.work.item(self.fid)["consequence"] = "Changed subject"
        self.work.save_register(wb.FINDINGS)
        with self.assertRaises(wb.WorkbenchError):
            self.dispose()
        self.assertEqual(card["status"], "answered")
        self.assertEqual(self.work.item(self.fid)["disposition"], "open")

    def test_new_review_requires_new_answer_and_one_event_cannot_be_reused(self):
        disposition_card(self.work, self.fid, self.by, 4)
        deliver_review(self.work, "affected")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose()
        card = disposition_card(self.work, self.fid, self.by, 4)
        result = self.dispose()
        self.assertEqual(result["approval"]["answerEvent"], card["answerEvents"][-1]["id"])
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose()

    def test_a_scripted_route_without_an_approval_is_named(self):
        card = disposition_card(self.work, self.fid, self.by, 2, source="scripted")
        self.assertEqual((card["status"], card["answerEvents"][-1]["responseSource"]), ("answered", "scripted"))
        self.assertEqual(self.work.cycle_record("C001")["approvals"], [])
        self.assertEqual(wb.summarize_cycle(self.project, self.work)["scriptedRoutes"], [self.fid])
        with self.assertRaisesRegex(wb.WorkbenchError, "named actor"):
            self.dispose("open")

    def test_fix_now_is_not_confirmation_of_resolution(self):
        disposition_card(self.work, self.fid, self.by, 2)
        self.assertEqual(self.dispose("open")["disposition"], "open")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose("resolved")
        self.work.item("EVD-001")["confidence"] = "low"
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        deliver_review(self.work, "affected", [f"{self.fid}=EVD-001"])
        self.assertEqual(wb.settle_findings(self.work)["needsPerson"], [self.fid])
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose("resolved")
        disposition_card(self.work, self.fid, self.by, 6, text=f"Confirm resolved {self.fid}")
        self.assertEqual(self.dispose("resolved")["approval"]["reviewIteration"], 2)
        self.assertEqual(wb.review_changes(self.work), [])

    def test_unanswered_or_skipped_card_is_not_disposition_evidence(self):
        qid = wb.add_item_with_rules(self.work, "Q", {"variant": "finding-disposition", "ref": self.fid,
                                     "title": "What next?", "whyItMatters": "Delay"})["id"]
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            wb.apply_answer(self.work, qid, 4, None, self.by, response_source="human")
        wb.mark_asked(self.work, qid)
        with self.assertRaisesRegex(wb.WorkbenchError, "response-source"):
            wb.apply_answer(self.work, qid, 4, None, self.by)
        wb.apply_answer(self.work, qid, None, None, self.by, response_source="human")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose()
        self.assertIn(qid, wb.question_budget(self.work)["pendingGates"])

    def test_scripted_answer_requires_test_record(self):
        manifest = self.work.require_manifest()
        manifest["project"]["testRecord"] = False
        self.work.save_manifest(manifest)
        deliver_review(self.work, "affected")
        with self.assertRaisesRegex(wb.WorkbenchError, "test record"):
            disposition_card(self.work, self.fid, self.by, 2, source="scripted")

    def test_tampered_event_fails_transfer_even_after_further_review(self):
        card = disposition_card(self.work, self.fid, self.by, 4)
        self.dispose()
        deliver_review(self.work, "affected")
        pack = wb.meeting_pack(self.work)
        for file in ("agenda.md", "question-sheet.md", "slide-outline.md"):
            wb.write_text(pack / file, "Follow-up")
        wb.render_handoff(self.work)
        wb.summarize_cycle(self.project, self.work)
        draft = self.tmp / "draft"
        shutil.copytree(self.work.root, draft)
        wb.discard_cycle(self.project, self.work, self.by)
        edited = wb.Project(draft)
        event = edited.item(card["id"])["answerEvents"][-1]
        for key, changed in (("by", "Wrong Person"), ("pos", 2), ("responseSource", "scripted"),
                             ("reviewDigest", "0" * 64), ("findingDigest", "f" * 64)):
            original = event[key]
            event[key] = changed
            edited.save_register(wb.PREFIX_REGISTER["Q"])
            seal(draft)
            with self.subTest(key=key), self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
                wb.import_draft(self.project, draft, self.work, self.by)
            event[key] = original
            self.assertFalse(self.work.root.exists())


class CommitGate(ProjectCase):
    def test_ct12_completion_only_after_the_manifest_write(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "Who uses it?",
                                           "whyItMatters": "x", "forward": forward("A", "B", "C"),
                                           "verifyWith": {"stakeholderRole": "Product owner", "targetMeeting": "TBD"}})
        order = []
        review_and_pack(work)

        def writer(target: Path, data: bytes) -> None:
            order.append(target.relative_to(self.root).as_posix())
            wb._write_bytes(target, data)

        result = wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang", writer)
        self.assertEqual(result["status"], "committed")
        self.assertEqual(order[-1], wb.MANIFEST)
        self.assertEqual(result["order"], order)
        self.assertFalse(result["cloudVerified"])
        groups = [wb.commit_groups([p], "C001") for p in order]
        ranks = [next(i for i, g in enumerate(("artifacts", "registers", "cycle", "status", "manifest")) if grp[g])
                 for grp in groups]
        self.assertEqual(ranks, sorted(ranks), order)
        self.assertEqual(self.reload().require_manifest()["state"]["currentCycle"], "C001")

    def test_ct12_partial_commit_reports_and_keeps_the_lock(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "x", "status": "proposed"})
        review_and_pack(work)

        def failing(target: Path, data: bytes) -> None:
            if target.name == "sources.json":
                raise OSError("SharePoint write failed")
            wb._write_bytes(target, data)

        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang", failing)
        self.assertEqual(ctx.exception.code, wb.EXIT_PARTIAL)
        record = self.reload().require_manifest()
        self.assertEqual(record["state"]["currentCycle"], "C000", "the manifest marks the commit; it wasn't written")
        self.assertEqual(record["state"]["lock"]["flag"], "partial-commit")
        self.assertEqual(wb.Project(work.root).cycle_record("C001")["commit"]["status"], "partial")
        self.assertIsNotNone(record["state"]["lock"]["progress"]["inFlight"])
        with self.assertRaisesRegex(wb.WorkbenchError, "reconcile"):
            wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        self.assertEqual(self.reload().require_manifest()["state"]["currentCycle"], "C000")

    def test_ct12_invalid_state_is_never_written(self):
        work = self.start_cycle()
        bad = wb.Project(work.root)
        register = bad.register(wb.PREFIX_REGISTER["EVD"])
        register["items"].append({"id": "EVD-099", "statement": "missing fields"})
        bad.save_register(wb.PREFIX_REGISTER["EVD"])
        before = self.project.path(wb.PREFIX_REGISTER["EVD"]).read_text(encoding="utf-8")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        self.assertEqual(self.project.path(wb.PREFIX_REGISTER["EVD"]).read_text(encoding="utf-8"), before)

    def test_ct12_a_named_person_confirms_the_commit(self):
        work = self.start_cycle()
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, work, "Copilot")

    def test_icon_version_follows_the_manifest_at_commit(self):
        work = self.start_cycle()
        manifest = work.require_manifest()
        manifest["capabilities"]["iconPackageVersion"] = "2026-11"
        work.save_manifest(manifest)
        review_and_pack(work)
        wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        self.assertTrue(self.project.path(wb.ICON_VERSION).read_text(encoding="utf-8").startswith("2026-11\n"))

    def draft(self, base="C000", cycle="C001", **cycle_fields) -> Path:
        """What Cowork leaves in its output folder when it can't write the record (D2)."""
        draft = self.tmp / "cowork-output"
        shutil.copytree(self.root, draft)
        entry = {**wb._identity(self.project.require_manifest()), "sparse": True,
                 **wb.build_info(), "baseDigest": wb._base_digest(self.project),
                 "baseFilesDigest": wb._fingerprint(wb._local_files(self.project)),
                 "id": cycle, "baseCycle": base, "startedAt": wb.iso(wb.now_utc()), "startedBy": "Vera Lang",
                 "mode": "discovery", "skillsRun": [], "approvals": [], "reviewIterations": 0,
                 "commit": {"status": "pending", "writtenFiles": 0, "errors": []}, **cycle_fields}
        wb.write_json(draft / f"11-Cycle-History/{cycle}/cycle.json", entry)
        project = wb.Project(draft)
        wb.add_item_with_rules(project, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "Who uses it?",
                                              "whyItMatters": "x", "forward": forward("A", "B", "C"),
                                              "verifyWith": {"stakeholderRole": "Product owner",
                                                             "targetMeeting": "TBD"}})
        review_and_pack(project)
        return seal(draft)

    def test_d2_a_cowork_draft_is_imported_and_committed_on_the_pc(self):
        draft = self.draft()
        work = self.tmp / "work"
        code, result = self.cli("cycle", "import", "--record", str(self.root), "--draft", str(draft),
                                "--work", str(work), "--user", "Vera Lang")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["cycle"], "C001")
        self.assertIn(wb.PREFIX_REGISTER["Q"], result["imported"])
        self.assertEqual(self.reload().require_manifest()["state"]["lock"]["heldBy"], wb.TEST_AGENT)
        entry = wb.Project(work).cycle_record("C001")
        self.assertEqual((entry["lockHolder"], entry["baseCycle"], entry["commit"]["status"]),
                         (wb.TEST_AGENT, "C000", "pending"))
        self.assertIn("confirm", wb.summarize_cycle(self.project, wb.Project(work)))
        committed = wb.commit_cycle(self.project, wb.Project(work), "Vera Lang")
        self.assertEqual(committed["status"], "committed")
        record = self.reload()
        self.assertEqual(record.require_manifest()["state"]["currentCycle"], "C001")
        self.assertTrue(any(q["title"] == "Who uses it?" for q in record.items("Q")))
        with self.assertRaisesRegex(wb.WorkbenchError, "already in the record"):
            wb.import_draft(record, draft, wb.Project(self.tmp / "work2"), "Vera Lang")

    def test_d2_only_the_files_of_a_handoff_are_taken(self):
        draft = self.draft()
        for rel in (wb.MANIFEST, ".hidden/notes.md", "Unrelated/notes.md"):
            path = draft / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.project.path(rel).read_bytes() if rel == wb.MANIFEST else b"x")
            with self.subTest(rel=rel), self.assertRaisesRegex(wb.WorkbenchError, "isn't part of a handoff"):
                wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Vera Lang")
            path.unlink()
        self.assertFalse((self.tmp / "work").exists())
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"])

    def test_d2_import_refuses_a_moved_record_a_held_lock_and_a_missing_base(self):
        draft = self.draft(base="C000")
        manifest = self.project.require_manifest()
        manifest["state"]["currentCycle"] = "C001"
        self.project.save_manifest(manifest)
        with self.assertRaises(wb.WorkbenchError) as moved:
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Vera Lang")
        self.assertEqual(moved.exception.code, wb.EXIT_LOCKED)
        manifest["state"]["currentCycle"] = "C000"
        self.project.save_manifest(manifest)
        wb.acquire_lock(self.reload(), "Ana Lopez")
        with self.assertRaises(wb.WorkbenchError) as locked:
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Vera Lang")
        self.assertEqual(locked.exception.code, wb.EXIT_LOCKED)
        wb.release_lock(self.reload(), "Ana Lopez")
        entry = wb.read_json(draft / "11-Cycle-History/C001/cycle.json")
        del entry["baseCycle"]
        wb.write_json(draft / "11-Cycle-History/C001/cycle.json", entry)
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Vera Lang")
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.reload(), draft, wb.Project(draft / "nested-work"), "Vera Lang")
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"])

    def test_d2_import_finds_the_draft_in_a_cowork_task_output_folder(self):
        """The real C001 layout: Cowork wrote the draft into its task's output folder, not next to the record."""
        output = self.tmp / "OneDrive" / "Documents" / "Cowork" / "Tasks" / "kickoff-2026-12-14" / "output"
        target = output / "contoso-servicing-assistant" / wb.DRAFTS_DIR / "C001"
        target.parent.mkdir(parents=True)
        shutil.move(str(self.draft()), str(target))
        for given in (output, output.parent, target.parent, target):
            with self.subTest(draft=given.name):
                self.assertEqual(wb.resolve_draft(self.reload(), given), target)
        result = wb.import_draft(self.reload(), output, wb.Project(self.tmp / "work"), "Vera Lang")
        self.assertEqual((result["draft"], result["cycle"]), (str(target), "C001"))
        self.assertIn("not saved yet", result["status"])
        code, status = self.cli("cycle", "status", "--record", str(self.root), "--work", str(self.tmp / "work"))
        self.assertIn("C001 is open", status["state"])
        self.assertIn("not saved yet", status["state"])
        summary = wb.summarize_cycle(self.reload(), wb.Project(self.tmp / "work"))
        self.assertIn("not saved yet", summary["recordStatus"])
        shutil.copytree(target, output / "other-project" / wb.DRAFTS_DIR / "C001")
        self.assertEqual(wb.resolve_draft(self.reload(), output), target, "the project slug disambiguates")
        empty = self.tmp / "Tasks-empty"
        empty.mkdir()
        with self.assertRaisesRegex(wb.WorkbenchError, "no single draft"):
            wb.resolve_draft(self.reload(), empty)


class ExecutionFirst(ProjectCase):
    """Design v3.1: ask live only what blocks the next step, count what was actually asked, and say why it
    stopped. Sufficient context means zero questions; missing or conflicting context means one at a time."""

    golden_name = "rich-context"

    def decision_point(self, blocked_by: list[str]) -> None:
        for i in range(1, 4):
            wb._add_item(self.project, "OPT", {"id": f"OPT-00{i}", "decisionPoint": "DP-001", "name": str(i),
                                               "reversibility": "easy", "status": "candidate"})
        wb._add_item(self.project, "DP", {"id": "DP-001", "title": "Hosting", "criteria": ["cost"],
                                          "options": ["OPT-001", "OPT-002", "OPT-003"], "blockedBy": blocked_by,
                                          "status": "open"})

    def test_sufficient_context_asks_nothing(self):
        work = self.start_cycle()
        batch = wb.next_batch(work)
        self.assertEqual(batch["ask"], [])
        self.assertIn("Nothing blocks the next step", batch["next"])
        budget = wb.stop_clarification(work, "no-blocking-questions", "Vera Lang")
        self.assertEqual((budget["asked"], budget["stopReason"]), (0, "no-blocking-questions"))
        self.assertEqual(wb.Project(work.root).cycle_record("C001")["clarification"]["stopReason"],
                         "no-blocking-questions")

    # #672
    def test_an_open_question_for_the_lead_is_asked_although_it_blocks_nothing(self):
        question = self.add_question(topic="TOP-cost", level="L0", title="May the new price list be used?")
        other = self.add_question(topic="TOP-users", level="L0", title="How do users report a fault?", audience="customer")
        work = self.start_cycle()
        self.assertIn("question start", wb.next_batch(work)["next"])
        with self.assertRaisesRegex(wb.WorkbenchError, "question start"):
            wb.stop_clarification(work, "no-blocking-questions", "Vera Lang")
        wb.technical_round(work, "start", "Vera Lang", None)
        batch = wb.next_batch(work)
        self.assertEqual(([e["id"] for e in batch["ask"]], [e["id"] for e in batch["forMeeting"]]), ([question], [other]))
        self.assertEqual(wb.mark_asked(work, question)["askedBecause"], wb.TECHNICAL_ROUND)
        wb.apply_answer(work, question, 2, None, "Vera Lang")
        self.assertEqual(wb.stop_clarification(work, "no-blocking-questions", "Vera Lang")["asked"], 1)

    def test_a_cycle_without_a_round_is_not_saved_while_the_lead_could_be_asked(self):
        self.add_question(topic="TOP-cost", level="L0", title="May the new price list be used?")
        work = self.start_cycle()
        with mock.patch.object(wb, "stop_clarification"), self.assertRaisesRegex(wb.WorkbenchError, "question start"):
            review_and_pack(work)

    def test_missing_context_that_blocks_a_decision_is_asked_one_at_a_time(self):
        blocking = self.add_question(topic="TOP-reliability", level="L1", title="What availability is needed?")
        later = self.add_question(topic="TOP-cost", level="L0", title="Is there a budget envelope?")
        self.decision_point([blocking])
        work = self.start_cycle()
        code, batch = self.cli("question", "next", "--root", str(work.root))
        self.assertEqual([e["id"] for e in batch["ask"]], [blocking], "one at a time by default")
        self.assertEqual(batch["ask"][0]["blockingReason"], "blocks DP-001")
        self.assertEqual([e["id"] for e in batch["forMeeting"]], [later])
        with self.assertRaisesRegex(wb.WorkbenchError, "doesn't block"):
            wb.mark_asked(work, later)
        with self.assertRaisesRegex(wb.WorkbenchError, "blocking questions are still open"):
            wb.stop_clarification(work, "no-blocking-questions", "Vera Lang")
        self.assertEqual(wb.mark_asked(work, blocking)["askedBecause"], "blocks DP-001")
        with self.assertRaises(wb.WorkbenchError):
            wb.mark_asked(work, later, person_requested=True)
        wb.apply_answer(work, blocking, 1, None, "Vera Lang")
        self.assertEqual(wb.mark_asked(wb.Project(work.root), later, person_requested=True)["askedBecause"],
                         wb.PERSON_REQUESTED)

    def test_conflicting_context_blocks_once_design_work_relies_on_it(self):
        conflict = wb._add_item(self.project, "CFL", {"topics": ["TOP-data"], "evidence": ["EVD-001", "EVD-002"],
                                                      "description": "Residency: EU only vs. anywhere",
                                                      "status": "open"})
        qid = wb.add_item_with_rules(self.reload(), "Q", {"variant": "conflict", "ref": conflict, "topic": "TOP-data",
                                                          "depthLevel": "L0", "title": "Where may data be stored?",
                                                          "whyItMatters": "Region choice."})["id"]
        self.project.item(conflict)["question"] = qid
        self.project.save_register(wb.PREFIX_REGISTER["CFL"])
        self.assertIsNone(wb.blocking_reason(self.reload(), self.project.item(qid), "candidate-design"))
        self.assertIsNone(wb.blocking_reason(self.project, self.project.item(qid), "discovery"),
                          "in a first call the conflict goes to the meeting, where its owners decide")
        self.decision_point([qid])
        self.assertEqual(wb.blocking_reason(self.project, self.project.item(qid)), "blocks DP-001")

    def test_a_conflict_card_shows_what_each_side_says(self):
        conflict = wb._add_item(self.project, "CFL", {"topics": ["TOP-data"], "evidence": ["EVD-001", "EVD-002"],
                                                      "description": "Two statements disagree", "status": "open"})
        qid = wb.add_item_with_rules(self.reload(), "Q", {"variant": "conflict", "ref": conflict, "topic": "TOP-data",
                                                          "depthLevel": "L0", "title": "Which statement holds?",
                                                          "whyItMatters": "Design relies on it."})["id"]
        first, second = (self.project.item(e)["statement"] for e in ("EVD-001", "EVD-002"))
        card = wb.render_card(self.reload(), self.project.item(qid), "native")
        sides = {o["pos"]: o["description"] for o in card["options"]}
        self.assertIn(first, sides[2], "source A is the conflict's first evidence item")
        self.assertIn(second, sides[3])
        self.assertTrue(sides[4])
        self.assertIn(f"Source A (", card["message"])
        self.assertIn(second, wb.render_card(self.project, self.project.item(qid), "markdown"))

    def test_the_budget_counts_live_questions_apart_from_checkpoints_explanations_and_request_answers(self):
        asked = self.add_question(topic="TOP-reliability", level="L1", title="Availability?")
        told = self.add_question(topic="TOP-cost", level="L0", title="Budget?")
        self.decision_point([asked])
        work = self.start_cycle()
        checkpoint = wb.add_item_with_rules(work, "Q", {"variant": "source-inclusion", "title": "Include SRC-005?",
                                                        "whyItMatters": "New source."})["id"]
        wb.mark_asked(wb.Project(work.root), checkpoint)
        wb.apply_answer(wb.Project(work.root), checkpoint, None, None, "Vera Lang")
        wb.mark_asked(wb.Project(work.root), asked)
        wb.apply_answer(wb.Project(work.root), asked, 5, "How long it may be down.", "Vera Lang")
        wb.apply_answer(wb.Project(work.root), asked, 5, "How long it may be down.", "Vera Lang")
        wb.apply_answer(wb.Project(work.root), asked, 2, None, "Vera Lang")
        wb.apply_answer(wb.Project(work.root), told, 6, "About 50k for the pilot", "Vera Lang", "direct",
                        from_request=True)
        budget = wb.question_budget(wb.Project(work.root))
        self.assertEqual({k: budget[k] for k in ("asked", "answered", "explainRepeats", "checkpointPrompts",
                                                 "answeredFromRequest", "cap", "remaining")},
                         {"asked": 1, "answered": 1, "explainRepeats": 2, "checkpointPrompts": 1,
                          "answeredFromRequest": 1, "cap": None, "remaining": None})
        self.assertTrue(budget["statement"].startswith("1 question asked live"))

    def test_a_false_cap_claim_or_stop_reason_is_a_lint_problem(self):
        root = golden.build("sparse-first-call", self.tmp / "sparse", "onboarded")
        record = wb.Project(root)
        work_root = self.tmp / "sparse-work"
        wb.start_cycle(record, wb.Project(work_root), "Vera Lang", "first call", False, False, False)
        work = wb.Project(work_root)
        with self.assertRaisesRegex(wb.WorkbenchError, "cap wasn't reached"):
            wb.stop_clarification(work, "cap-reached", "Vera Lang")
        wb.write_text(work.path("11-Cycle-History/C001/cycle-summary.md"),
                      "# Cycle C001\n\nThe majors route to arch-clarify, which was blocked by the 8-question "
                      "first-call limit; they stay open.\n")
        entry = work.cycle_record("C001")
        entry["clarification"] = {"stopReason": "cap-reached"}
        work.save_cycle_record(entry)
        problems = wb.lint_tree(wb.Project(work_root))["problems"]
        self.assertTrue(any("stop reason cap-reached" in p for p in problems), problems)
        self.assertTrue(any("says the question limit was reached" in p and "0 of 8" in p for p in problems), problems)


class SourceFidelity(ProjectCase):
    def test_ev06_flags_a_party_the_source_never_named(self):
        """C001: "what you need from us" became "what Microsoft needs from Contoso"."""
        root = golden.build("sparse-first-call", self.tmp / "c001", "seeded")
        project = wb.Project(root)
        item = {"sourceId": "SRC-001", "sourceType": "outlook", "sourceTitle": "Email from Elena Ruiz (CIO)",
                "sourceDate": "2026-12-02", "speakerOrAuthor": "Elena Ruiz (CIO, Contoso Bank)",
                "statement": "The CIO wants to understand what's possible and what Microsoft needs from Contoso.",
                "statementType": "preference", "topics": ["TOP-business"], "confidence": "medium",
                "freshness": "current", "supersededBy": None, "conflictsWith": []}
        result = wb.add_item_with_rules(project, "EVD", dict(item))
        self.assertTrue(any("Microsoft" in w for w in result["warnings"]), result["warnings"])
        checks = [f for f in wb.deterministic_checks(wb.Project(root)) if f["checkId"] == "EV-06"]
        self.assertEqual(len(checks), 1)
        self.assertEqual((checks[0]["type"], checks[0]["suggestedRoute"]), ("MISSING_EVIDENCE", "arch-context"))
        faithful = dict(item, statement="The CIO wants to understand what's possible and what we need from Contoso.",
                        quote="I'd like to use the first working session to understand what's possible and what "
                              "you need from us.")
        self.assertEqual(wb.add_item_with_rules(wb.Project(root), "EVD", faithful)["warnings"], [])
        inferred = wb.add_item_with_rules(wb.Project(root), "EVD", dict(item, inferred=True))
        stored = wb.Project(root).item(inferred["id"])
        self.assertEqual((stored["confidence"], stored["statementType"]), ("low", "opinion"))
        self.assertEqual(len([f for f in wb.deterministic_checks(wb.Project(root)) if f["checkId"] == "EV-06"]), 1,
                         "an inference recorded as one, at low confidence, isn't flagged")


class RendererAndRouting(ProjectCase):
    golden_name = "review-regression"

    def envelope(self, **overrides) -> dict:
        data = {"skill": "arch-visualize", "version": "1.2.0", "cycle": "C001", "status": "ok", "summary": "x",
                "writes": [], "stateChanges": [], "routes": [], "userPrompts": [], "errors": []}
        data.update(overrides)
        return data

    def test_renderer_unavailable_is_a_warning_and_source_only_is_no_finding(self):
        unavailable = {"code": "renderer-unavailable", "message": "No Mermaid renderer; DIA-001 is source only."}
        self.assertFalse(wb.check_envelope(self.project, self.envelope(errors=[unavailable]))["ok"])
        self.assertTrue(wb.check_envelope(self.project, self.envelope(warnings=[unavailable]))["ok"])
        synced = wb.sync_rendered(self.project, "C001")
        self.assertEqual({d["renderStatus"] for d in synced["diagrams"]}, {"source-only"})
        self.assertEqual({w["code"] for w in synced["warnings"]}, {"no-current-render"})
        self.assertEqual([f for f in wb.deterministic_checks(self.reload()) if f["checkId"] == "PR-02"], [])
        wb.write_text(self.project.path("04-Diagrams/rendered/C001/DIA-002-c4-container.svg"), "<svg/>")
        diagram = self.project.item("DIA-002")
        wb.record_render(self.project, "C001", "DIA-002", ["DIA-002-c4-container.svg"],
                         wb._digest(self.project.path(diagram["source"])))
        synced = {d["id"]: d for d in wb.sync_rendered(self.reload(), "C001")["diagrams"]}
        self.assertEqual(synced["DIA-002"]["rendered"], ["04-Diagrams/rendered/C001/DIA-002-c4-container.svg"])
        self.assertEqual(synced["DIA-002"]["renderStatus"], "rendered")
        diagram = self.reload().item("DIA-001")
        diagram.update(renderStatus="rendered", rendered=[])
        self.project.save_register(wb.PREFIX_REGISTER["DIA"])
        self.assertEqual([f["affectedArtifacts"] for f in wb.deterministic_checks(self.reload())
                          if f["checkId"] == "PR-02"], [["DIA-001"]])

    def draws(self, browser):
        shot = self.tmp / "empty.png"
        with contextlib.suppress(subprocess.TimeoutExpired, OSError):
            subprocess.run([*browser, "--disable-gpu", f"--user-data-dir={self.tmp / 'profile'}", f"--screenshot={shot}",
                            "about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=wb.DRAWING_SECONDS)
        return shot.is_file()

    def working_browser(self):
        browser = wb._browser()
        if not browser:
            self.skipTest("no Edge, Chrome or Chromium")
        # A sandbox can stop every browser, as in the review triage. `Project checks` needs one that works.
        if os.environ.get("GITHUB_JOB") != "project" and not self.draws(browser):
            self.skipTest("the browser can't even draw an empty page here")
        return browser

    def test_a_picture_says_what_makes_it_hard_to_read(self):
        """#678 and #682: eight participants stay readable with short texts, and no line hides behind a box."""
        browser = self.working_browser()

        def view(boxes, arrows):
            cells = "".join(
                f'<mxCell id="{n}" value="Box [COMP-00{n}]" style="fontSize=16;" vertex="1" parent="r"><mxGeometry x="{x}" '
                f'y="{y}" width="200" height="90" as="geometry"/></mxCell>' for n, (x, y) in boxes.items())
            cells += "".join(f'<mxCell id="e{n}" value="1.{n}" style="fontSize=18;" edge="1" parent="r" source="{a}" '
                             f'target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>'
                             for n, (a, b) in enumerate(arrows, 1))
            return ('<mxfile><diagram><mxGraphModel><root><mxCell id="0"/><mxCell id="r" parent="0"/>'
                    f"{cells}</root></mxGraphModel></diagram></mxfile>")

        def sequence(text):
            return "sequenceDiagram\n  autonumber\n" + "".join(
                f"  participant P{n} as Participant {n}\n" for n in range(8)) + "".join(
                f"  P{n}->>P{n + 1}: {text}\n" for n in range(7)) + f"  P2->>P7: {text}\n"

        links = [(0, 1), (1, 2), (2, 1), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (8, 5), (7, 5), (5, 9), (9, 5), (9, 6),
                 (9, 7), (9, 10), (9, 11), (9, 4), (9, 12)]
        boxes = "flowchart TD\n" + "".join(
            f'  B{n}["Part number {n} of the solution<br/>[Container: technology]"]\n' for n in range(13)) + "".join(
            f'  B{a} -- "{n} Reads the list" --> B{b}\n' for n, (a, b) in enumerate(links)) + (
            "  subgraph Legend\n  direction LR\n  L1[Confirmed] ~~~ L2[Proposed] ~~~ L3[Assumed] ~~~ L4[Open] ~~~ L5[External]\n  end\n")
        row, arrows = {1: (0, 0), 2: (500, 0), 3: (1000, 0)}, [(1, 3), (2, 3)]
        long = "Looks up the released edition for the serial number in the list of the library | HTTPS | user-delegated " * 3
        for name, source, remarks in (
                ("row.drawio", view(row, arrows),
                 ["arrow 1.1 runs through COMP-002", "arrows 1.1 and 1.2 lie on top of each other"]),
                ("free.drawio", view({**row, 2: (500, 300)}, arrows), []),
                ("cross.drawio", view({1: (0, 0), 2: (0, 400), 3: (900, 0), 4: (900, 400)}, [(1, 4), (2, 3)]), []),
                ("boxes.mmd", boxes, []),
                ("short.mmd", sequence("Looks up the released edition"), []),
                ("long.mmd", sequence(long), ["its smallest text is"])):
            with self.subTest(name):
                path = self.tmp / name
                wb.write_text(path, source)
                script = Path(wb.__file__).parent / "vendor" / ("viewer.min.js" if path.suffix == ".drawio" else "mermaid.min.js")
                problem, found = wb._draw(browser, script, path, self.tmp / f"{name}.png")
                self.assertEqual((problem, len(found)), ("", len(remarks)), found)
                for remark, said in zip(remarks, found):
                    self.assertIn(remark, said)

    def test_draw_makes_one_current_picture_for_each_diagram(self):
        self.working_browser()
        code, drawn = self.cli("diagrams", "draw", "--root", str(self.root), "--cycle", "C001")
        self.assertEqual((code, drawn["warnings"]), (0, []))
        for diagram in drawn["diagrams"]:
            self.assertEqual(diagram["renderStatus"], "rendered")
            picture = self.project.path(diagram["currentRenders"][0]).read_bytes()
            self.assertEqual((picture[:4], picture[16:24]), (b"\x89PNG", bytes.fromhex("0000078000000438")))
        source = self.project.path(self.project.item("DIA-001")["source"])
        wb.write_text(source, "flowchart LR\n  a[Open --> b\n")
        code, drawn = self.cli("diagrams", "draw", "--root", str(self.root), "--cycle", "C002")
        self.assertEqual([(w["code"], w["message"][:29]) for w in drawn["warnings"]],
                         [("render-failed", "DIA-001 has no picture: Error")])
        self.assertFalse(list(self.project.path("04-Diagrams/rendered").glob("C002/*")),
                         "a broken source gets no picture, and an unchanged one keeps its own")

    def test_draw_goes_on_when_a_browser_hangs_or_is_missing(self):
        hung = mock.Mock()
        hung.wait.side_effect = itertools.cycle([wb.subprocess.TimeoutExpired("browser", 60), None])
        hangs = {1, 2, 3}

        def launch(command, *, stdout, **_kwargs):
            if launches.call_count in hangs:
                return hung
            shot = next(arg.partition("=")[2] for arg in command if arg.startswith("--screenshot="))
            Path(shot).write_bytes(b"picture")
            stdout.write(b"<title>drawn</title>")
            return mock.Mock()

        with (mock.patch.object(wb, "_browser", return_value=["browser"]),
              mock.patch.object(wb.subprocess, "Popen", side_effect=launch) as launches,
              mock.patch.object(wb.os, "killpg", create=True)):
            drawn = wb.draw_diagrams(self.project, "C001")
        self.assertEqual([call for call in hung.wait.call_args_list if call.args], [mock.call(20), mock.call(60), mock.call(20)],
                         "the second start of the next one works")
        self.assertEqual(drawn["warnings"], [
            {"code": "render-failed", "message": "DIA-001 has no picture: no picture after 60 seconds"}
        ])
        statuses = {d["id"]: d["renderStatus"] for d in drawn["diagrams"]}
        self.assertEqual((statuses["DIA-001"], statuses["DIA-002"]), ("source-only", "rendered"))
        with mock.patch.object(wb, "_browser", return_value=None):
            code, drawn = self.cli("diagrams", "draw", "--root", str(self.root), "--cycle", "C001")
        self.assertEqual((code, [w["code"] for w in drawn["warnings"]]), (0, ["renderer-unavailable"]))
        self.assertIn("no browser", drawn["warnings"][0]["message"])
        for diagram in self.reload().items("DIA"):
            diagram.update(rendered=[], renderProof={})
        self.project.save_register(wb.PREFIX_REGISTER["DIA"])
        with (mock.patch.object(wb, "_browser", return_value=["browser"]),
              mock.patch.object(wb, "__file__", str(self.root / "scripts/workbench.py"))):  # The single package.
            drawn = wb.draw_diagrams(self.project, "C002")
        self.assertIn("this package has no drawing scripts", drawn["warnings"][0]["message"])

    def outline(self, *rows: str) -> Path:
        if not self.project.open_cycle():
            self.project = self.start_cycle()
        pack = wb.meeting_pack(self.project)
        wb.write_text(pack / "slide-outline.md", "\n".join(
            ["# Slides", "", "| # | Slide | Content | Source |", "| --- | --- | --- | --- |", *rows]))
        return pack

    def picture(self, identifier: str, body: bytes | None = None) -> str:
        source = self.project.path(self.project.item(identifier)["source"])
        rel = f"04-Diagrams/rendered/C001/{source.stem}.png"
        self.project.path(rel).parent.mkdir(parents=True, exist_ok=True)
        # The smallest valid PNG: one grey pixel.
        self.project.path(rel).write_bytes(body or bytes.fromhex(
            "89504e470d0a1a0a0000000d49484452000000010000000108000000003a7e9b55"
            "0000000a49444154789c6360000000020001e221bc330000000049454e44ae426082"))
        wb.record_render(self.project, "C001", identifier, [Path(rel).name], wb._digest(source))
        wb.sync_rendered(self.reload(), "C001")
        self.reload()
        return rel

    def test_slides_say_what_the_outline_says_and_show_only_current_pictures(self):
        first = self.picture("DIA-001")
        self.picture("DIA-002")
        source = self.project.path(self.project.item("DIA-001")["source"])
        svg = self.project.path(str(Path(first).with_suffix(".svg")))
        wb.write_text(svg, '<svg xmlns="http://www.w3.org/2000/svg"/>')
        wb.record_render(self.project, "C001", "DIA-001", [svg.name], wb._digest(source))
        wb.sync_rendered(self.reload(), "C001")
        self.reload()
        pack = self.outline("| 1 | Decide on `hosting` (DP-001) | Cost<br>- **Skills** \\| time | [agenda.md](agenda.md) |",
                            "| 2 | Architecture | Provisional | DIA-001, DIA-002 |", "| (opt) | Demo | | DEM-001 |",
                            "| (opt) | Diagram only | | DIA-002 |")
        name = self.project.item("DIA-002")["title"]
        expected = [("Decide on hosting", ["Cost", "Skills | time"], ""), ("Architecture", ["Provisional"], "DIA-001"),
                    (f"Architecture: {name}", [], "DIA-002"), ("Diagram only", [], "DIA-002")]
        self.assertEqual(wb._deck_slides(self.project, pack / "slide-outline.md"), expected)
        source = self.project.path(self.project.item("DIA-002")["source"])
        wb.write_text(source, source.read_text(encoding="utf-8") + "%% changed\n")
        self.assertEqual(wb._deck_slides(self.project, pack / "slide-outline.md"), expected[:2])

    def test_a_customer_sees_no_marks_of_the_team(self):
        """#700: no legend, question mark, ID, element type, approval mark or sign-in; what says something stays."""
        parts = [("COMP-001", "person", "external"), ("COMP-002", "container", "proposed"), ("COMP-003", "external-system", "unresolved")]
        self.project.register(wb.PREFIX_REGISTER["COMP"])["items"][:] = [
            {"id": ref, "kind": kind, "status": status, "name": ref} for ref, kind, status in parts]
        sequence = """%% DIA-002 · component map: D = COMP-001 · S = COMP-002 · X = COMP-003
sequenceDiagram
    autonumber
    actor D as Drivers
    participant S as Report app ?
    participant X as Planning (vendor-run) ? Q-016
    Note over D,X: Legend: solid = sync · ? Q-### = unresolved · statuses in DIA-001
    X-->>S: Planned tours for the next day ? Q-016
    Note right of D: Identity: the driver's account (user-delegated)
    Note right of D: Sign-in: company account
    alt Number differs ? Q-017
    D->>S: FLW-001:2 Human approval: confirms the number (? Q-018) | Teams | user-delegated
    end
    Note over D,S: Kept ten years (DRV-020), as agreed.<br/>Backup not yet checked (RSK-008)
    Note over D,S: App down: who phones? The office #40;as today#41;
"""
        flow = """%% DIA-001 · component map: d = COMP-001 · s = COMP-002 · x = COMP-003
flowchart LR
    d["Drivers<br/>[Person]"]:::external
    subgraph T["Our tenant"]
        s["Report app ?<br/>[Container: Power Apps] Q-014"]:::proposed
    end
    x["Planning ?<br/>[External] until June, Q-016"]:::unresolved
    d -- "Confirms deliveries" --> s
    s -. "Reads tours ? Q-016" .-> x
    subgraph Legend
        lg1["Confirmed"]:::confirmed
    end
    classDef confirmed fill:#DDEBF7
"""
        cell = '<mxCell id="{}" value="{}" style="{}" {} parent="{}"/>'.format
        view = "<mxfile><diagram><mxGraphModel><root>" + "".join([
            cell("title", "&lt;b&gt;DIA-009 · cycle C004&lt;/b&gt;", "text;", 'vertex="1"', "1"),
            cell("area", "Trust boundary: Our tenant", "dashed=1;", 'vertex="1"', "1"),
            cell("a", "Drivers&lt;br&gt;[Person] [COMP-001] external", "fillColor=#EDEDED;", 'vertex="1"', "1"),
            cell("b", "Proposed tours – Power Apps ?&lt;br&gt;[COMP-002] proposed Q-014", "dashed=1;fillColor=#E2F0D9;", 'vertex="1"', "area"),
            cell("e", "1.1 · 1.8 approval", "dashed=1;endArrow=block;", 'edge="1" source="a" target="b"', "1"),
            cell("legend", "Legend", "swimlane;", 'vertex="1"', "1"), cell("lg", "Confirmed", "", 'vertex="1"', "legend"),
        ]) + "</root></mxGraphModel></diagram></mxfile>"
        made = {}
        for name, text in (("sequence.mmd", sequence), ("flow.mmd", flow), ("view.drawio", view)):
            wb.write_text(self.tmp / name, text)
            made[name] = wb._customer_source(self.project, self.tmp / name)
            with self.subTest(name):
                self.assertNotRegex(made[name][0].replace("part=COMP", ""),
                                    r"(?i) \?|\b(?:Q|DIA|FLW|DRV|RSK|COMP)-|legend|identity|sign-in|delegated|human approval|\[person|trust b|unresolved|-->>|-\.")
        text, blue = made["sequence.mmd"]
        self.assertEqual(blue, ["S"])
        for line in ("participant X as Planning (vendor-run)\n", "X->>S: Planned tours for the next day\n", "alt Number differs\n",
                     "D->>S: Confirms the number\n", "Note over D,S: Kept ten years, as agreed.\n",
                     "Note over D,S: App down: who phones? The office #40;as today#41;"):
            self.assertIn(line, text + "\n")
        for line in ('d["Drivers"]:::around', 's["Report app<br/>Power Apps"]:::built', 'x["Planning<br/>until June"]:::around',
                     's -- "Reads tours" --> x', 'subgraph T["Our tenant"]'):
            self.assertIn(line, made["flow.mmd"][0])
        cells = {c.get("id"): c for c in ET.fromstring(made["view.drawio"][0]).iter("mxCell")}
        self.assertEqual({key: c.get("value") for key, c in cells.items()},
                         {"area": "Our tenant", "a": "Drivers", "b": "Proposed tours – Power Apps", "e": ""})
        self.assertIn("fillColor=#DCEBF9", cells["b"].get("style"))
        self.assertNotIn("dashed", cells["b"].get("style") + cells["e"].get("style"))

    def test_a_slide_gets_its_own_picture_and_a_failure_is_named(self):
        self.addCleanup(shutil.rmtree, wb._slide_folder(self.project), True)
        before, results = self.copy_tree("before"), {"DIA-001": ("", []), "DIA-002": ("", ["its smallest text is 9 pixels high"])}

        def draw(_browser, _script, source, picture, blue):
            self.assertNotIn("Legend", source.read_text("utf-8"))
            self.assertIsNotNone(blue)
            drawn.append(source)
            picture.write_bytes(b"picture")
            return results["DIA-001" if len(drawn) % 2 else "DIA-002"]

        drawn = []
        with mock.patch.object(wb, "_browser", return_value=["browser"]), mock.patch.object(wb, "_draw", draw):
            for _ in range(2):  # The second time, nothing is drawn.
                pictures, warnings = wb._slide_pictures(self.project, ["DIA-001", "DIA-002"])
                self.assertEqual((list(pictures), pictures["DIA-001"].read_bytes(), len(drawn)), (["DIA-001"], b"picture", 2))
                self.assertEqual([w.partition(". ")[0] for w in warnings],
                                 ["Not on the slides, because the picture is hard to read: DIA-002"])
            source = self.project.path(self.project.item("DIA-001")["source"])
            wb.write_text(source, source.read_text("utf-8").replace("flowchart", "flowchart ", 1))
            results["DIA-001"] = ("no picture after 60 seconds", [])
            pictures, warnings = wb._slide_pictures(self.project, ["DIA-001"])
        self.assertEqual((pictures, [w.partition(". ")[0] for w in warnings]),
                         ({}, ["Not on the slides, because its version for a customer could not be drawn: DIA-001"]))
        self.assertEqual(list(wb._slide_folder(self.project).iterdir()), [])
        self.assertEqual({p.relative_to(self.root) for p in self.root.rglob("*")}, {p.relative_to(before) for p in before.rglob("*")})

    @unittest.skipUnless(os.name == "posix", "Windows keeps the temporary folder of each user apart")
    def test_pictures_for_slides_only_go_into_a_private_folder(self):
        folder = wb._slide_folder(self.project)
        self.addCleanup(shutil.rmtree, folder, True)
        folder.mkdir()
        folder.chmod(0o755)
        with self.assertRaisesRegex(wb.WorkbenchError, "isn't private"):
            wb._slide_pictures(self.project, ["DIA-001"])

    def test_the_version_for_a_customer_can_be_drawn(self):
        self.working_browser()
        self.addCleanup(shutil.rmtree, wb._slide_folder(self.project), True)
        refs = [d["id"] for d in self.project.items("DIA")]
        pictures, warnings = wb._slide_pictures(self.project, refs)
        self.assertEqual((list(pictures), warnings), (refs, []))

    def test_the_cover_uses_the_outline_title_unless_it_is_legacy(self):
        outline = self.outline() / "slide-outline.md"
        for heading, title in (("Slide handoffs for customers", "Slide handoffs for customers"),
                               ("Slides for customers", "Slides for customers"), ("Slide outline", ""),
                               ("Slides", ""), ("Slide outline – Internal workshop – 2030-01-15", "")):
            with self.subTest(heading=heading):
                wb.write_text(outline, f"# {heading}\n\n# Another heading\n")
                self.assertEqual(wb._deck_heading(outline), title)

    def test_the_handoff_makes_the_powerpoint_file(self):
        try:
            from lxml import etree
            from PIL import Image
            from pptx import Presentation
        except ImportError:
            self.skipTest("no python-pptx")
        drawn, body = Image.new("RGB", (160, 90), "white"), io.BytesIO()
        drawn.paste("navy", (40, 30, 120, 50))
        drawn.save(body, "PNG")
        self.picture("DIA-001")
        self.project = self.start_cycle()
        self.addCleanup(shutil.rmtree, wb._slide_folder(self.project), True)
        found = []

        def draw(_browser, _script, _source, picture, _blue):
            picture.write_bytes(body.getvalue())
            return "", found

        for name, value in (("_browser", mock.Mock(return_value=["browser"])), ("_draw", draw)):
            patch = mock.patch.object(wb, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        wb.set_meeting(self.project, "2030-01-15", "Workshop")
        pack = self.outline("| 1 | Goals | EUR 90: a day<br>1 June: start | agenda.md |",
                            "| 2 | Steps | 1 June: start<br>Then more | agenda.md |", "| 3 | Architecture | Provisional | DIA-001 |")
        outline = pack / "slide-outline.md"
        wb.write_text(outline, outline.read_text("utf-8").replace("# Slides", "# Slide handoffs for customers"))
        _, result = self.cli("render", "handoff", "--root", str(self.project.root))
        self.assertEqual(self.project.path(result["slides"]), pack / "slides.pptx")
        deck = Presentation(pack / "slides.pptx")
        name = self.project.require_manifest()["project"]["name"]
        self.assertEqual([s.shapes.title.text for s in deck.slides], [name, "Goals", "Steps", "Architecture"])
        self.assertEqual(deck.slides[0].placeholders[1].text,
                         "Slide handoffs for customers\n15 January 2030\nPrepared with AI assistance\n"
                         "Test record: not a system of record")
        # Figures and dates become a column of their own, if every point has one.
        tables = [[[cell.text for cell in row.cells] for row in x.table.rows] for s in deck.slides for x in s.shapes if x.has_table]
        self.assertEqual(tables, [[["EUR 90", "a day"], ["1 June", "start"]], [["1 June: start"], ["Then more"]]])
        self.assertEqual(['type="slidenum"' in etree.tostring(s._element).decode() for s in deck.slides], [False, True, True, True])
        self.assertFalse([s for s in deck.slides if b"srgbClr" in etree.tostring(s._element)], "every color follows the theme")
        self.assertEqual(deck.core_properties.title, name)
        self.assertEqual([x.text_frame.text for x in deck.slides[3].shapes if x.shape_type == 17], ["Provisional"])
        shown = next(x for x in deck.slides[3].shapes if x.shape_type == 13)
        self.assertEqual([round(x, 3) for x in (shown.width.inches, shown.crop_left, shown.crop_right, shown.crop_top)],
                         [12.1, 0.25, 0.25, 0.333])  # Only the drawing, as wide as the slide.
        found.append("its smallest text is 9 pixels high")
        shutil.rmtree(wb._slide_folder(self.project))
        _, result = self.cli("render", "handoff", "--root", str(self.project.root))
        self.assertIn("Not on the slides, because the picture is hard to read: DIA-001.", result["warnings"][0])
        self.assertFalse([x for s in Presentation(pack / "slides.pptx").slides for x in s.shapes if x.shape_type == 13])
        self.outline("| 1 | Architecture | | DIA-001 |")
        _, result = self.cli("render", "handoff", "--root", str(self.project.root))
        self.assertEqual((len(result["warnings"]), (pack / "slides.pptx").exists()), (1, False))

    def test_without_a_powerpoint_file_the_handoff_goes_on_and_keeps_no_old_one(self):
        long = "| 2 | Risks | " + "<br>".join(["Risk"] * 15) + " | risks.json |"
        beside = f"| 2 | Flow | {'word ' * 25} | DIA-001 |"
        self.picture("DIA-001")
        for rows, said in (((), "outline only"), ((long,), "too much text on Risks"), ((beside,), "too much text on Flow"),
                           (["| 2 | More | x | y |"] * 8, "outline only"),
                           (["| 2 | More | x | y |"] * 8 + ["| (opt) | Demo | | DEM-001 |"], "outline only"),
                           (["| 2 | More | x | y |"] * 9, "11 slides are too many")):
            with self.subTest(said):
                pack = self.outline("| 1 | Goals | Cost | agenda.md |", *rows)
                wb.write_text(pack / "slides.pptx", "old")
                with mock.patch.dict("sys.modules", {"pptx": None}):
                    code, result = self.cli("render", "handoff", "--root", str(self.project.root))
                self.assertEqual((code, len(result["warnings"])), (0 if result["ok"] else 1, 1))
                self.assertIn(said, result["warnings"][0])
                self.assertFalse((pack / "slides.pptx").exists())

    def test_draw_goes_on_when_a_browser_launch_fails(self):
        def launch(command, *, stdout, **_kwargs):
            shot = next(arg.partition("=")[2] for arg in command if arg.startswith("--screenshot="))
            if launches.call_count == 1:
                raise PermissionError("browser is not executable")
            Path(shot).write_bytes(b"picture")
            stdout.write(b"<title>drawn</title>")
            return mock.Mock()

        with (mock.patch.object(wb, "_browser", return_value=["browser"]),
              mock.patch.object(wb.subprocess, "Popen", side_effect=launch) as launches,
              mock.patch.object(wb.os, "killpg", create=True)):
            drawn = wb.draw_diagrams(self.project, "C001")
        self.assertEqual(drawn["warnings"], [
            {"code": "render-failed", "message": "DIA-001 has no picture: cannot launch browser: browser is not executable"}
        ])
        statuses = {d["id"]: d["renderStatus"] for d in drawn["diagrams"]}
        self.assertEqual((statuses["DIA-001"], statuses["DIA-002"]), ("source-only", "rendered"))

    def test_draw_goes_on_when_a_source_changes_during_rendering(self):
        first = self.project.path(self.project.item("DIA-001")["source"])
        old_picture = self.project.path(f"04-Diagrams/rendered/C001/{first.stem}.png")
        wb.write_text(old_picture, "previous picture")

        def draw(_browser, _script, source, picture):
            wb.write_text(picture, "new picture")
            if source == first:
                wb.write_text(source, "updated source")
            return "", ["arrow 1.1 runs through COMP-002"]

        with mock.patch.object(wb, "_browser", return_value=["browser"]), mock.patch.object(wb, "_draw", draw):
            drawn = wb.draw_diagrams(self.project, "C001")
        self.assertEqual([w["code"] for w in drawn["warnings"]], ["render-failed", "hard-to-read"])
        self.assertEqual(drawn["warnings"][1]["message"], "DIA-002 is hard to read: arrow 1.1 runs through COMP-002")
        self.assertIn("DIA-001 has no picture: diagram source changed", drawn["warnings"][0]["message"])
        diagrams = {d["id"]: d for d in drawn["diagrams"]}
        self.assertEqual(diagrams["DIA-001"]["currentRenders"], [])
        self.assertEqual(old_picture.read_text(encoding="utf-8"), "previous picture")
        self.assertEqual(diagrams["DIA-002"]["renderStatus"], "rendered")

    def test_the_package_carries_the_drawing_scripts_as_recorded(self):
        packager = load_tool("package_skills", "package-skills.py")
        vendor = Path(wb.__file__).parent / "vendor"
        recorded = (vendor / "README.md").read_text(encoding="utf-8")
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            packager.build_multi(Path(tmp))
            with zipfile.ZipFile(Path(tmp) / "multi" / "arch-visualize.zip") as z:
                for name in ("mermaid.min.js", "viewer.min.js"):
                    self.assertIn(hashlib.sha256(z.read(f"scripts/{name}")).hexdigest(), recorded)
                self.assertLessEqual({"scripts/mermaid-LICENSE.txt", "scripts/drawio-LICENSE.txt"}, set(z.namelist()))

    def test_a_judgement_finding_resolves_only_with_what_resolved_it(self):
        work = self.start_cycle()
        judged = wb.add_item_with_rules(work, "F", {
            "type": "AMBIGUOUS_REQUIREMENT", "severity": "major", "dimension": "coverage",
            "description": "[CP-02] Residency not asked", "evidence": ["DRV-001"], "affectedArtifacts": ["Q-002"],
            "consequence": "x"})["id"]
        with self.assertRaisesRegex(wb.WorkbenchError, "judgement finding"):
            wb.write_review(wb.Project(work.root), "delta", None, "1.2.0", [judged])
        with self.assertRaisesRegex(wb.WorkbenchError, "unknown resolving"):
            wb.write_review(wb.Project(work.root), "delta", None, "1.2.0", [f"{judged}=Q-999"])
        deliver_review(work, "delta")
        work.item("Q-002")["title"] = "Who owns EU residency?"
        work.save_register(wb.PREFIX_REGISTER["Q"])
        review = deliver_review(wb.Project(work.root), "delta", [f"{judged}=Q-002"])
        self.assertEqual(review["resolutionRefs"], {judged: ["Q-002"]})
        settled = wb.settle_findings(wb.Project(work.root))
        self.assertIn(judged, settled["autoResolved"])
        finding = wb.Project(work.root).item(judged)
        self.assertEqual(finding["dispositionRef"], "Q-002")
        self.assertIn("resolved by Q-002", finding["dispositionNote"])


class AuthorizationReuse(ProjectCase):
    def test_only_cp1_may_come_from_an_explicit_request_or_an_earlier_decision(self):
        work = self.start_cycle()
        with self.assertRaisesRegex(wb.WorkbenchError, "own words"):
            wb.record_approval(work, "CP1", "Vera Lang", "include", ["SRC-001"], "explicit-request")
        entry = wb.record_approval(work, "CP1", "Vera Lang", "include the two attached files", ["SRC-001"],
                                   "explicit-request", "Use the email and the invite I attached.")
        self.assertEqual((entry["basis"], entry["quote"]), ("explicit-request", "Use the email and the invite I attached."))
        for checkpoint in ("CP3", "CP4", "CP5", "CP6", "CP7a", "CP7b", "CP8"):
            with self.subTest(checkpoint=checkpoint), self.assertRaisesRegex(wb.WorkbenchError, "when asked"):
                wb.record_approval(work, checkpoint, "Vera Lang", "yes", [], "explicit-request", "Accept it all.")
        self.assertTrue(wb.record_approval(work, "CP1", "Vera Lang", "still included", ["SRC-001"],
                                           "prior-decision"))
        work.item("SRC-002").update(status="proposed")
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        with self.assertRaisesRegex(wb.WorkbenchError, "ask CP1"):
            wb.record_approval(wb.Project(work.root), "CP1", "Vera Lang", "x", ["SRC-002"], "prior-decision")


class NewJoinerAndCoworkOnly(ProjectCase):
    def test_native_card_is_one_single_select_with_five_options_and_free_text(self):
        """Interaction standard: one native single-select request (ask_user), five named options in contract order,
        free text as choice 6, the same request after an explanation, and Skip meaning no answer."""
        qid = self.add_question(labels=("Teams", "The portal", "The CRM"), title="Where should agents use it?")
        card = wb.render_card(self.project, self.project.item(qid), "native")
        self.assertEqual((card["tool"], card["question"], card["header"], card["allowFreeformInput"]),
                         ("ask_user", "Where should agents use it?\n\nWhy it matters: " +
                          self.project.item(qid)["whyItMatters"], "Where should agents use it?", True),
                         "Cowork shows only the question field, so it carries the context")
        self.assertEqual([o["pos"] for o in card["options"]], [1, 2, 3, 4, 5])
        self.assertTrue(card["options"][0]["label"].startswith(wb.UNKNOWN_LABEL) and "(default)" in
                        card["options"][0]["label"])
        self.assertEqual(card["options"][4]["label"], wb.EXPLAIN_LABEL)
        self.assertFalse([o for o in card["options"] if "Other" in o["label"]], "free text isn't duplicated")
        self.assertEqual(card["choiceMap"]["freeform"], 6)
        self.assertNotIn("fallbackOptions", card)
        self.assertIn("6. Other", wb.render_card(self.project, self.project.item(qid), "text"))
        self.assertIn("no answer: choice 1", card["skip"])
        wb.apply_answer(self.project, qid, 5, "It decides where people work.", "Vera Lang")
        again = wb.render_card(self.reload(), self.project.item(qid), "native")
        self.assertIn("Explanation: It decides where people work.", again["question"])
        self.assertEqual({**again, "question": card["question"]}, card,
                         "after Explain the same question and choices come back (CT-04)")
        code, cli = self.cli("question", "card", "--root", str(self.root), "--id", qid, "--format", "native")
        self.assertEqual((code, cli["options"]), (0, card["options"]))
        gate = wb.add_item_with_rules(self.project, "Q", {"variant": "source-inclusion", "title": "Include SRC-003?",
                                                          "whyItMatters": "New source."})["id"]
        gate_card = wb.render_card(self.reload(), self.project.item(gate), "native")
        self.assertIn("checkpoint stays pending", gate_card["skip"])
        self.assertIn("nothing is approved", gate_card["message"])

    def test_both_layouts_have_room_for_a_second_shared_file(self):
        packager = load_tool("package_skills", "package-skills.py")
        with tempfile.TemporaryDirectory() as tmp:
            shared = Path(tmp) / "_shared"
            shared.mkdir()
            shutil.copy2(packager.SHARED_DIR / "interaction-standard.md", shared)
            (shared / "second-list.md").write_text("# Second list\n\nOnly here.\n", encoding="utf-8")
            with mock.patch.object(packager, "SHARED_DIR", shared):
                self.assertEqual(packager.check_layouts("both"), [])
                out = Path(tmp) / "out"
                packager.build_multi(out)
                packager.build_single(out)
            for skill in packager.skill_folders():
                self.assertTrue((out / "multi" / skill.name / "second-list.md").is_file())
            single = out / "single" / "arch-workbench"
            self.assertFalse((single / "second-list.md").exists())
            bank = (single / "references" / "arch-clarify-question-bank.md").read_text(encoding="utf-8")
            self.assertIn("<!-- second-list.md -->", bank)
            self.assertIn("Only here.", bank)

    def test_the_single_skill_names_only_files_that_it_has(self):
        packager = load_tool("package_skills", "package-skills.py")
        with tempfile.TemporaryDirectory() as tmp:
            packager.build_single(Path(tmp))
            single = Path(tmp) / "single" / "arch-workbench"
            bank = single / "references" / "arch-clarify-question-bank.md"
            self.assertIn("# Technology decisions", bank.read_text(encoding="utf-8"))
            for path in single.rglob("*.md"):
                text = path.read_text(encoding="utf-8").replace("<!-- technology-decisions.md -->", "")
                self.assertNotIn("technology-decisions.md", text, path.name)
            options = (single / "references" / "arch-options.md").read_text(encoding="utf-8")
            self.assertIn("`references/arch-clarify-question-bank.md`", options)

    def test_single_skill_keeps_the_orchestrator_trigger_description(self):
        import zipfile

        packager = load_tool("package_skills", "package-skills.py")
        orchestrator = packager.SKILLS_DIR / "arch-orchestrator" / "SKILL.md"
        expected = packager.front_matter(orchestrator.read_text(encoding="utf-8"))["description"]
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(packager.build_single(Path(tmp))) as archive:
                packaged = packager.front_matter(archive.read("SKILL.md").decode("utf-8"))
        self.assertEqual(packaged["description"], expected)

    def test_check_only_reports_a_layout_with_too_many_files(self):
        packager = load_tool("package_skills", "package-skills.py")
        output = io.StringIO()
        with mock.patch.object(packager, "MAX_COMPANIONS", 19), mock.patch.object(packager, "check_all", return_value={}), \
                contextlib.redirect_stdout(output):
            self.assertEqual(packager.main(["--check-only", "--layout", "single"]), 1)
        self.assertIn("arch-workbench: 20 companion files (max 19)", output.getvalue())

    def test_every_packaged_skill_carries_the_interaction_standard(self):
        packager = load_tool("package_skills", "package-skills.py")
        standard = (packager.SHARED_DIR / "interaction-standard.md").read_text(encoding="utf-8")
        for rule in ("one at a time", "ask_user", "allowFreeformInput", "Skip leaves the question open",
                     "No reply is no answer", "Explain keeps the question", "Explicit fallback", "never send question",
                     "Approve All"):
            self.assertIn(rule, standard)
        with tempfile.TemporaryDirectory() as tmp:
            packager.build_multi(Path(tmp))
            single = packager.build_single(Path(tmp))
            import zipfile
            for archive in sorted((Path(tmp) / "multi").glob("arch-*.zip")):
                with self.subTest(skill=archive.stem), zipfile.ZipFile(archive) as z:
                    self.assertEqual(z.read("interaction-standard.md").decode("utf-8"), standard)
                    self.assertIn("interaction-standard.md", z.read("SKILL.md").decode("utf-8"))
            with zipfile.ZipFile(single) as z:
                self.assertIn("interaction-standard.md", z.namelist())
                self.assertTrue(all("ask_user" not in n for n in z.namelist()))
        self.assertEqual(packager.check_all(), {})

    def test_ct13_start_here_links_resolve_without_chat(self):
        text = self.project.path(wb.START_HERE).read_text(encoding="utf-8")
        self.assertIn("## How to continue", text)
        self.assertIn("No chat history is needed", text)
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if "CT-13" in p], [])
        wb.write_text(self.project.path(wb.START_HERE), text + "\n[missing](../99-Nowhere/file.md)\n")
        self.assertTrue([p for p in wb.lint_tree(self.reload())["problems"] if "CT-13" in p])

    def test_ct14_no_skill_depends_on_copilot_chat(self):
        packager = load_tool("package_skills", "package-skills.py")
        self.assertEqual(packager.check_all(), {})
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "arch-test"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: arch-test\ndescription: test\nmetadata:\n  version: 1.0.0\n---\n\n"
                "Open Copilot Chat and pin the result there.\n", encoding="utf-8")
            self.assertTrue(any("CT-14" in p for p in packager.check_skill(skill)))

    def test_front_matter_that_strict_yaml_rejects_is_caught(self):
        packager = load_tool("package_skills", "package-skills.py")
        bad = "---\nname: arch-x\ndescription: Draws diagrams with a legend: C4 views.\n---\n"
        self.assertTrue(packager.yaml_problems(bad))
        good = '---\nname: arch-x\ndescription: "Draws diagrams with a legend: C4 views."\n---\n'
        self.assertEqual(packager.yaml_problems(good), [])


if __name__ == "__main__":
    unittest.main()
