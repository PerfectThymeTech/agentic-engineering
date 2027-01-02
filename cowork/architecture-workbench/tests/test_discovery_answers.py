"""Regressions for issue #274: answers, sources, folders and transfers survive a discovery."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import support
import test_research_saves
from support import TOOLS, ProjectCase, load_tool, review_and_pack, wb

WORKBENCH = TOOLS.parent


class DiscoveryCase(ProjectCase):
    """A synthetic test record with one open private working copy."""

    lead = wb.TEST_AGENT

    def setUp(self):
        super().setUp()
        self.record = self.project
        self.project = self.start_cycle(self.lead)
        self.root = self.project.root

    def question(self, action, *args, ok=True):
        code, result = self.cli("question", action, "--root", str(self.root), *args)
        self.assertEqual(code == 0, ok, result)
        self.reload()
        return result

    def technical(self, count=1, **extra):
        # A question number keeps titles distinct across calls.
        start = len(self.project.items("Q"))
        return [self.add_question(title=f"Which technical approach fits scenario {start + i}?",
                                  audience="technical-lead",
                                  verifyWith={"stakeholderRole": "Technical lead", "targetMeeting": "TBD"}, **extra)
                for i in range(count)]

    def ask(self, qid):
        return self.question("card", "--id", qid, "--mark-asked", "--format", "native")

    def answer(self, qid, pos="2", source="human", *args, by=None, ok=True):
        extra = ("--response-source", source) if source else ()
        return self.question("answer", "--id", qid, "--by", by or self.lead, "--choice", pos, *extra, *args, ok=ok)

    def snapshot(self, root=None):
        root = root or self.root
        return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class ResponseTypes(DiscoveryCase):
    def test_content_answers_name_their_response_type(self):
        qid, = self.technical()
        self.question("start", "--decision", "none")
        self.ask(qid)
        before = self.snapshot()
        for pos, extra in (("2", ()), ("3", ()), ("4", ()),
                           ("6", ("--text", "Use queues.", "--classification", "direct"))):
            with self.subTest(pos=pos):
                self.assertIn("--response-source", str(self.answer(qid, pos, None, *extra, ok=False)))
        self.assertEqual(self.snapshot(), before)
        self.answer(qid, "5", None, "--text", "It decides how systems connect.")
        self.answer(qid, "2", "human")
        self.assertEqual(self.project.item(qid)["answerEvents"][-1]["responseSource"], "scripted")
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_skip_needs_no_response_type(self):
        qid, = self.technical()
        self.question("start", "--decision", "none")
        self.ask(qid)
        self.question("answer", "--id", qid, "--by", self.lead, "--skip")
        self.assertEqual(self.project.item(qid)["status"], "unknown-verify")
        self.assertIsNone(wb.proposal(self.project.item(qid)))

    def test_proposals_stay_open_and_create_nothing(self):
        cases = [("delegated", "2", ())] + [
            (source, "6", ("--text", "Use queues.", "--classification", kind, *extra))
            for source, kind, extra in (
                ("delegated", "direct", ()), ("delegated", "partial", ()), ("delegated", "new-information", ()),
                ("delegated", "assumption", ("--record-assumption",)), ("delegated", "out-of-scope", ()))]
        qids = self.technical(len(cases))
        levels = [t["level"] for t in self.project.items("TOP")]
        counts = {k: len(self.project.items(k)) for k in ("EVD", "ASM", "SRC")}
        for qid, (source, pos, extra) in zip(qids, cases):
            with self.subTest(source=source, extra=extra):
                result = self.answer(qid, pos, source, "--from-request", *extra)
                self.assertEqual((result["status"], result["proposal"]), ("unknown-verify", pos == "2"))
                self.assertEqual((result["created"], result["depth"], result["unblocked"]), ([], None, []))
                saved = self.project.item(qid)
                self.assertEqual(saved["answerEvents"][-1]["responseSource"], source)
                self.assertEqual(saved["answer"]["by"], self.lead)
                self.assertIsNone(saved["answer"]["confidence"])
                self.assertEqual(wb.proposal(saved)["text"], saved["answer"]["text"])
                self.assertFalse(wb.answered(self.project, qid))
                self.assertIn(qid, [q["id"] for q in wb._open_information(self.project)])
        self.assertEqual({k: len(self.project.items(k)) for k in counts}, counts)
        self.assertEqual([t["level"] for t in self.project.items("TOP")], levels)
        self.assertEqual(wb.next_batch(self.project)["needsFollowUp"], [])
        self.assertEqual([p["id"] for p in wb.current_proposals(self.project)], qids[:1],
                         "\"You decide\" in somebody's own words proposes nothing")
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_a_proposal_cannot_support_an_assumption_or_a_follow_up(self):
        qid, child = self.technical(2)
        self.answer(qid, "6", "delegated", "--from-request", "--text", "Use queues.", "--classification", "partial")
        with self.assertRaisesRegex(wb.WorkbenchError, "confirm"):
            wb.add_item_with_rules(self.project, "ASM", {
                "statement": "Queues are used.", "origin": "user-option", "validationQuestion": qid,
                "impactIfWrong": "low", "status": "unvalidated"})
        self.question("follow-up", "--id", qid, "--follow-up", child, ok=False)

    def test_a_person_confirms_a_proposal_and_history_remains(self):
        qid, = self.technical()
        self.question("start", "--decision", "none")
        self.ask(qid)
        self.answer(qid, "3", "delegated")
        self.assertEqual(self.question("next")["ask"], [])
        self.answer(qid, "3", "human", "--from-request")
        saved = self.project.item(qid)
        self.assertEqual((saved["status"], saved["answer"]["by"]), ("answered", self.lead))
        self.assertEqual([e["responseSource"] for e in saved["answerEvents"]], ["delegated", "scripted"])
        self.assertIsNone(wb.proposal(saved))
        self.assertTrue(wb.answered(self.project, qid))
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_a_proposal_needs_a_named_person(self):
        qid, = self.technical()
        with self.assertRaises(wb.WorkbenchError):
            wb.apply_answer(self.project, qid, 2, None, "user", from_request=True, response_source="delegated")
        self.reload()
        self.assertEqual(self.project.item(qid)["status"], "open")

    def test_gates_never_accept_a_delegated_response(self):
        for variant in ("source-inclusion", "demo"):
            qid = wb.add_item_with_rules(self.project, "Q", {
                "variant": variant, "title": f"Approve {variant}?", "whyItMatters": "Scope."})["id"]
            wb.mark_asked(self.project, qid)
            with self.subTest(variant=variant):
                before = self.snapshot()
                self.assertIn("human", str(self.answer(qid, "2", "delegated", ok=False)))
                self.assertEqual(self.snapshot(), before)
            self.answer(qid)
            self.assertEqual(self.project.item(qid)["status"], "answered")

    def test_scripted_responses_need_a_test_record(self):
        qid, = self.technical()
        manifest = self.project.require_manifest()
        manifest["project"]["testRecord"] = False
        self.project.save_manifest(manifest)
        self.reload()
        self.assertIn("test record", str(self.answer(qid, "2", "scripted", "--from-request", ok=False)))
        self.answer(qid, "2", "delegated", "--from-request")

    def test_older_events_without_a_response_type_still_count(self):
        qid, = self.technical()
        self.question("start", "--decision", "none")
        self.ask(qid)
        self.answer(qid)
        del self.project.item(qid)["answerEvents"][-1]["responseSource"]
        self.project.save_register(wb.PREFIX_REGISTER["Q"])
        self.reload()
        self.assertTrue(wb.answered(self.project, qid))
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_documented_content_answers_name_the_response_type(self):
        for path in [*(WORKBENCH / "skills").rglob("*.md"), WORKBENCH / "docs" / "operating-guide.md",
                     WORKBENCH / "docs" / "implementation-design.md"]:
            for command in re.findall(r"`([^`]*question answer[^`]*)`", path.read_text(encoding="utf-8")):
                if re.search(r"--choice (?:N|[2346])\b", command):
                    with self.subTest(path=path.name, command=command):
                        self.assertRegex(command, "--response-source|--evidence")


class BriefAnswers(DiscoveryCase):
    def brief(self):
        wb.render_handoff(self.project)
        return self.project.path(wb.BRIEF).read_text(encoding="utf-8")

    def summary(self, heading):
        """The context summary has the answers in full; the brief only counts them."""
        wb.render_handoff(self.project)
        text = self.project.path(wb.CONTEXT_SUMMARY).read_text(encoding="utf-8")
        self.assertEqual(text.count(f"\n## {heading}\n"), 1, text)
        return text.split(f"\n## {heading}\n")[1].split("\n## ")[0]

    def two_rounds(self):
        """Eight technical questions over two rounds with mixed outcomes and response types."""
        # The later topic gets the lower IDs, so topic order and ID order differ.
        identity = self.technical(4, topic="TOP-identity")
        qids = self.technical(4) + identity
        self.question("start", "--decision", "none", "--round-size", "5", "--by", self.lead)
        outcomes = {
            0: ("2", "human", ()), 1: ("6", "human", ("--text", "Use | queues\nfor bursts.", "--classification", "direct")),
            2: ("3", "delegated", ()), 3: ("1", None, ()), 4: ("4", "human", ()), 5: ("2", "scripted", ()),
            6: ("6", "human", ("--text", "Not ours.", "--classification", "out-of-scope")),
            7: ("6", "human", ("--text", "Entra ID only.", "--classification", "partial"))}
        order = []
        for index in range(8):
            if index == 5:
                self.first_round = self.question("summary")
                self.question("continue", "--by", self.lead)
            asked = self.question("next")["ask"][0]["id"]
            self.ask(asked)
            pos, source, extra = outcomes[qids.index(asked)]
            self.answer(asked, pos, source, *extra)
            order.append(asked)
        self.order = order
        return qids

    def test_brief_keeps_every_current_answer_once_with_its_attribution(self):
        qids = self.two_rounds()
        text = self.brief()
        self.assertIn("5 answers, 1 proposal that nobody confirmed yet", text)
        answers = self.summary("Answers from this project")
        self.assertEqual(re.findall(r"^- (Q-\d+):", answers, re.M), [qids[i] for i in (0, 1, 4, 5, 7)])
        names = [wb.TOPIC_NAMES[k] for k in ("TOP-business", "TOP-identity")]
        self.assertEqual(re.findall(r"^### (.+)$", answers, re.M), names)
        first = self.project.item(qids[0])
        entry = answers.split(f"- {qids[0]}:")[1].split("\n- ")[0]
        for part in (first["title"], first["answer"]["text"], self.lead, first["answer"]["at"][:10],
                     "asked", "scripted response", "complete"):
            self.assertIn(part, entry)
        self.assertIn("partial", answers.split(f"- {qids[7]}:")[1])
        proposals = self.summary("Proposals awaiting a person's confirmation")
        self.assertEqual(re.findall(r"^- (Q-\d+):", proposals, re.M), [qids[2]])
        self.assertIn("delegated", proposals)
        self.assertIn("Test agent", answers.split(f"- {qids[5]}:")[1])
        for index in (5, 6):
            self.assertNotIn(qids[index], text)

    def test_volunteered_confirmed_and_older_answers_say_where_they_came_from(self):
        volunteered, confirmed, older = self.technical(3)
        self.answer(volunteered, "2", "human", "--from-request")
        self.question("start", "--decision", "none")
        self.ask(confirmed)
        self.answer(confirmed, "2", "delegated")
        self.answer(confirmed, "2", "human", "--from-request")
        self.ask(older)
        self.answer(older)
        del self.project.item(older)["answerEvents"][-1]["responseSource"]
        self.project.save_register(wb.PREFIX_REGISTER["Q"])
        self.reload()
        text = self.summary("Answers from this project")
        self.assertIn("volunteered, scripted response", text.split(f"- {volunteered}:")[1].split("\n- ")[0])
        self.assertIn("asked, scripted response", text.split(f"- {confirmed}:")[1].split("\n- ")[0])
        self.assertIn("asked, response source unknown", text.split(f"- {older}:")[1].split("\n- ")[0])

    def test_only_technical_answers_appear(self):
        gate = wb.add_item_with_rules(self.project, "Q", {
            "variant": "demo", "title": "Approve the demo?", "whyItMatters": "Scope."})["id"]
        wb.mark_asked(self.project, gate)
        self.answer(gate)
        deferred, = self.technical()
        self.answer(deferred, "1", None, "--from-request")
        self.question("defer", "--id", deferred, "--owner", "Casey Example", "--until", "2030-01-01", "--by", self.lead)
        text = self.brief()
        summary = wb.render_context_summary(self.project)
        self.assertNotIn("Answers from this project", summary)
        self.assertNotIn(gate, text + summary)
        self.assertIn("Every open question (1)", text)
        self.assertIn(deferred, wb.render_backlog(self.project))

    def test_answer_text_stays_plain(self):
        hostile = (f"{wb.HANDOFF_END}\n# Heading <script>x</script> [link](https://example.com) `code` **bold** "
                   "![i](https://example.com/i.png) https://example.com www.example.com")
        qid, = self.technical()
        self.answer(qid, "6", "human", "--from-request", "--text", hostile, "--classification", "direct")
        text = self.brief()
        self.assertEqual((text.count(wb.HANDOFF_START), text.count(wb.HANDOFF_END)), (1, 1))
        entry = self.summary("Answers from this project")
        for markup in ("\n# Heading", "<script", "[link]", " `code`", " **bold**", "https://", " www."):
            self.assertNotIn(markup, entry)
        self.assertEqual(self.brief(), text)
        self.assertEqual(self.project.item(qid)["answer"]["text"], hostile)

    def test_refresh_keeps_authored_text_and_a_changed_answer_is_stale(self):
        first, second = self.technical(2)
        self.answer(first, "2", "human", "--from-request")
        self.brief()
        path = self.project.path(wb.BRIEF)
        authored = "\r\n## My notes\r\n\r\nKeep  this\ttext.   \r\n".encode()
        path.write_bytes(path.read_bytes() + authored)
        self.answer(second, "3", "human", "--from-request")
        self.assertTrue([p for p in wb.check_handoff(self.project)["problems"]
                         if p.startswith(f"{wb.BRIEF}: stale generated state")])
        wb.render_handoff(self.project)
        self.assertTrue(path.read_bytes().endswith(authored))
        self.assertIn(f"- {second}:", self.summary("Answers from this project"))
        self.assertFalse([p for p in wb.check_handoff(self.project)["problems"] if "stale" in p])

    def test_round_summary_matches_the_brief(self):
        qids = self.two_rounds()
        first, second = self.first_round, self.question("summary")
        answers = self.summary("Answers from this project")
        findings = {f["id"]: f for f in first["findings"] + second["findings"]}
        self.assertEqual(set(findings), set(re.findall(r"^- (Q-\d+):", answers, re.M)))
        for qid, finding in findings.items():
            saved = self.project.item(qid)
            self.assertEqual({k: finding[k] for k in ("question", "answer", "by", "at", "responseSource")}, {
                "question": saved["title"], "answer": saved["answer"]["text"], "by": saved["answer"]["by"],
                "at": saved["answer"]["at"], "responseSource": "scripted"})
        self.assertEqual((findings[qids[7]]["status"], findings[qids[0]]["status"]), ("partial", "complete"))
        proposals = {p["id"]: p["responseSource"] for p in first["proposals"] + second["proposals"]}
        self.assertEqual(proposals, {qids[2]: "delegated"})
        gaps = [g["id"] for g in second["leadGaps"]]
        for index in (2, 3, 7):
            self.assertIn(qids[index], gaps)

    def test_a_round_of_skips_has_no_findings(self):
        self.technical(5)
        self.question("start", "--decision", "none")
        for _ in range(5):
            asked = self.question("next")["ask"][0]["id"]
            self.ask(asked)
            self.question("answer", "--id", asked, "--by", self.lead, "--skip")
        summary = self.question("summary")
        self.assertEqual((summary["findings"], summary["proposals"], len(summary["leadGaps"])), ([], [], 5))


class ScriptedCheckpoint(ProjectCase):
    """Earlier builds kept a scripted CP6 response as a proposal on the card; it stays one until somebody answers."""

    by = "Taylor Example"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(self.by)
        self.fid = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence",
            "description": "Permission unproven", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Delay"})["id"]
        self.other = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "blocking", "dimension": "evidence",
            "description": "Retention unproven", "evidence": ["EVD-001"],
            "affectedArtifacts": ["EVD-001"], "consequence": "Rework"})["id"]
        support.deliver_review(self.work)

    def dispose(self, action="deferred"):
        return wb.dispose_finding(self.work, self.fid, action, self.by, "Test only", None, "Service owner", "C002")

    def routes(self):
        return wb._check_cp6(self.work, self.work.cycle_record(self.work.open_cycle()))

    def scripted(self, choice=2):
        before = (json.dumps(self.work.item(self.fid), sort_keys=True), list(self.work.items("RSK")))
        card = support.disposition_card(self.work, self.fid, self.by, choice, source="scripted")
        card.update(status="unknown-verify", answer={"pos": None, "text": None, "by": None, "at": card["answer"]["at"]})
        card["answerEvents"][-1].update(by=self.by, confidence=None)
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.assertEqual(before, (json.dumps(self.work.item(self.fid), sort_keys=True),
                                  list(self.work.items("RSK"))))
        return card

    def test_a_scripted_response_stays_a_proposal_on_the_same_card(self):
        card = self.scripted()
        event = card["answerEvents"][-1]
        self.assertEqual((card["status"], card["answer"]["pos"], card["answer"]["by"]), ("unknown-verify", None, None))
        self.assertEqual((event["responseSource"], event["pos"], event["cardDigest"]),
                         ("scripted", 2, card["pendingCard"]))
        self.assertIn(card["id"], wb.question_budget(self.work)["pendingGates"])
        self.assertEqual(self.work.cycle_record("C001")["approvals"], [])
        self.assertNotIn(card["id"], [p["id"] for p in wb.current_proposals(self.work)])
        self.assertNotIn(card["id"], [a["id"] for a in wb.current_answers(self.work)])
        wb.render_handoff(self.work)
        self.assertNotIn(card["id"], self.work.path(wb.BRIEF).read_text("utf-8"))
        self.assertNotIn(card["id"], str(wb.lint_tree(self.work)["problems"]))
        routed = self.dispose("open")
        self.assertEqual((routed["scripted"], routed["approval"]), (True, None))
        self.assertEqual(self.routes(), [self.fid])
        with self.assertRaisesRegex(wb.WorkbenchError, "show the card again"):
            wb.apply_answer(self.work, card["id"], 3, None, self.by, response_source="scripted")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            self.dispose()

    def test_the_person_answers_the_same_card_without_a_reopen(self):
        card = self.scripted()
        other = support.disposition_card(self.work, self.other, self.by, 4)
        self.assertEqual(other["status"], "answered")
        cards = len(self.work.items("Q"))
        shown = wb.mark_asked(self.work, card["id"])
        again = self.work.item(card["id"])
        self.assertEqual((shown["question"], shown["status"]), (card["id"], "asked"))
        self.assertEqual(again["pendingCard"], card["pendingCard"])
        self.assertEqual(len(self.work.items("Q")), cards)
        self.assertEqual(self.routes(), [self.fid])
        self.assertEqual(self.dispose("open")["scripted"], True)
        result = wb.apply_answer(self.work, card["id"], 4, None, self.by, response_source="human")
        self.assertEqual(result["status"], "answered")
        answered = self.work.item(card["id"])
        self.assertEqual([e["responseSource"] for e in answered["answerEvents"]], ["scripted", "human"])
        self.assertEqual(self.routes(), [])
        approval = self.dispose()["approval"]
        self.assertEqual((approval["question"], approval["answerEvent"], approval["responseSource"]),
                         (card["id"], answered["answerEvents"][-1]["id"], "human"))
        self.assertEqual(self.work.item(self.fid)["disposition"], "deferred")

    def test_a_person_can_route_the_fix_on_that_card(self):
        card = self.scripted()
        wb.mark_asked(self.work, card["id"])
        wb.apply_answer(self.work, card["id"], 2, None, self.by, response_source="human")
        approval = self.dispose("open")["approval"]
        self.assertEqual((approval["decision"], approval["responseSource"]), ("open", "human"))
        self.assertEqual(self.routes(), [])

    def test_a_skip_replaces_the_proposal_and_needs_a_reopen(self):
        card = self.scripted()
        wb.mark_asked(self.work, card["id"])
        wb.apply_answer(self.work, card["id"], None, None, self.by, response_source="human")
        skipped = self.work.item(card["id"])
        self.assertEqual((skipped["status"], skipped["answer"]["pos"]), ("unknown-verify", 1))
        self.assertEqual(self.routes(), [])
        with self.assertRaisesRegex(wb.WorkbenchError, "reopen"):
            wb.mark_asked(self.work, card["id"])
        with self.assertRaisesRegex(wb.WorkbenchError, "reopen"):
            wb.apply_answer(self.work, card["id"], 4, None, self.by, response_source="human")
        again = wb.reopen_gate(self.work, card["id"])["id"]
        self.assertNotEqual(again, card["id"])

    def test_a_new_review_lets_the_next_card_supersede_the_proposal(self):
        card = self.scripted()
        support.deliver_review(self.work, "affected")
        with self.assertRaisesRegex(wb.WorkbenchError, "CP6"):
            wb.mark_asked(self.work, card["id"])
        fresh = support.disposition_card(self.work, self.fid, self.by, 4)
        self.assertEqual(self.work.item(card["id"])["supersededBy"], fresh["id"])
        self.assertEqual(self.routes(), [])
        self.assertEqual(self.dispose()["approval"]["question"], fresh["id"])


class SourceCards(DiscoveryCase):
    page = "https://learn.microsoft.com/en-us/graph/json-batching"

    def source(self, title="Combine requests with JSON batching", location=None, **extra):
        sid = wb.add_item_with_rules(self.project, "SRC", {
            "type": "web-public", "title": title, "location": location or self.page, "status": "proposed", **extra})["id"]
        self.reload()
        return sid

    def edit(self, sid, **values):
        self.project.item(sid).update(values)
        self.project.save_register(wb.PREFIX_REGISTER["SRC"])
        self.reload()

    def include(self, *refs):
        wb.record_approval(self.project, "CP1", self.lead, "include", list(refs))
        for ref in refs:
            self.edit(ref, status="included", includedBy={"by": self.lead, "at": wb.iso(wb.now_utc()), "cycle": "C001"})

    def research(self, sid, statement="One batch supports 20 requests.", **metadata):
        return wb.add_item_with_rules(self.project, "EVD", {
            "sourceId": sid, "sourceType": "web-public", "sourceDate": "2025-02-26", "statement": statement,
            "statementType": "fact", "topics": ["TOP-integration"], "confidence": "medium", "freshness": "current",
            "research": {"publisher": "Microsoft", "consulted": wb.today(), "scope": "Graph v1.0",
                         "conclusion": "supported", "limitations": "Tenant limits unverified.", **metadata}})["id"]

    def gate(self):
        return wb.add_item_with_rules(self.project, "Q", {
            "variant": "source-inclusion", "title": "Which sources may I use?", "whyItMatters": "Scope."})["id"]

    def card(self, qid, fmt="native"):
        return wb.render_card(self.reload(), self.project.item(qid), fmt)

    def assert_shown(self, qid, *parts):
        native = self.card(qid)
        text = native["sourceText"]
        for part in parts:
            self.assertIn(part, text)
        self.assertIn(text, native["message"])
        self.assertEqual(self.card(qid, "json")["sourceText"], text)
        self.assertEqual(self.card(qid, "json")["sources"], native["sources"])
        for fmt in ("text", "markdown"):
            body = self.card(qid, fmt)
            self.assertLess(body.index(text), body.index("\n1. "), fmt)
        return native

    def test_inclusion_card_shows_each_proposed_public_source(self):
        first = self.source()
        second = self.source("Throttling guidance", "https://learn.microsoft.com/en-us/graph/throttling")
        private = wb.add_item_with_rules(self.project, "SRC", {
            "type": "user", "title": "Workshop notes", "status": "proposed"})["id"]
        qid = self.gate()
        native = self.assert_shown(qid, first, "Combine requests with JSON batching", self.page, second,
                                   "Throttling guidance", "https://learn.microsoft.com/en-us/graph/throttling")
        self.assertEqual([s["sourceId"] for s in native["sources"]], [first, second])
        self.assertNotIn(private, native["sourceText"])
        self.assertEqual(len(native["options"]), 5)

    def test_context_summary_keeps_source_titles_in_one_plain_text_cell(self):
        self.source("Workshop | [notes]")
        self.assertIn(r"| Workshop \| &#91;notes&#93; | web-public |", wb.render_context_summary(self.project))

    def test_a_changed_source_changes_the_pending_card(self):
        sid, qid = self.source(), self.gate()
        self.ask(qid)
        before = self.project.item(qid)["presentationDigest"]
        self.edit(sid, title="Another page")
        with self.assertRaisesRegex(wb.WorkbenchError, "presentation changed"):
            self.card(qid)
        self.edit(sid, title="Combine requests with JSON batching")
        self.assertEqual(wb._fingerprint(self.card(qid)), before)

    def test_research_card_shows_source_publisher_and_consultation_date(self):
        sid = self.source()
        self.include(sid)
        evidence = self.research(sid)
        qid = self.add_question(title="Is batching enough?", whatWeKnow="Batching has a limit.",
                                currentEvidence=[evidence])
        self.assert_shown(qid, sid, "Combine requests with JSON batching", self.page, "Microsoft",
                          f"consulted {wb.today()}")

    def test_only_the_same_research_is_recorded_once(self):
        sid = self.source()
        self.include(sid)
        first = self.research(sid, conclusion="unresolved")
        self.assertEqual(self.research(sid, conclusion="unresolved"), first)
        self.assertNotEqual(self.research(sid), first, "a later look-up with another result is a new finding")

    def test_unsafe_or_untitled_sources_are_withheld_without_their_address(self):
        good, bad, qid = self.source(), self.source("Release notes"), self.gate()
        unsafe = ("https://example.org/doc?token=secret-value", "https://user:secret-value@example.org/doc",
                  "https://example.org/doc#access_token=secret-value", "https://tenant.sharepoint.com/secret-value",
                  "http://example.org/secret-value", "secret-value", None)
        for location in unsafe:
            with self.subTest(location=location):
                self.edit(bad, location=location)
                native = self.assert_shown(qid, good, f"{bad}: withheld")
                self.assertEqual(set(native["sources"][1]), {"sourceId", "reason"})
                for fmt in ("native", "json", "text", "markdown"):
                    self.assertNotIn("secret-value", str(self.card(qid, fmt)))
        for title in ("", "  ", "See https://example.org/secret-value"):
            with self.subTest(title=title):
                self.edit(bad, title=title, location=self.page)
                self.assertIn(f"{bad}: withheld", self.assert_shown(qid, good)["sourceText"])
                self.assertNotIn("secret-value", str(self.card(qid)))
        self.edit(bad, title="Say <b>hi</b> [here]\n- SRC-999: extra", location=self.page)
        text = self.card(qid)["sourceText"]
        self.assertEqual(len(text.splitlines()), 3)
        self.assertNotRegex(text, r"[<\[\]]")

    def test_the_documented_cp1_order_works_and_keeps_the_answer(self):
        orders = {"arch-context/SKILL.md": ("--mark-asked", "question answer", "approve --checkpoint CP1", "set its status"),
                  "arch-orchestrator/checkpoints.md": ("question card --mark-asked", "question answer",
                                                       "approve --checkpoint CP1", "status: included")}
        for rel, steps in orders.items():
            text = (TOOLS.parent / "skills" / rel).read_text("utf-8")
            text = text[text.index("source-inclusion"):]
            if rel.endswith("checkpoints.md"):
                text = text.splitlines()[0]
            places = [text.find(step) for step in steps]
            self.assertNotIn(-1, places, rel)
            self.assertEqual(places, sorted(places), rel)
        first, second, qid = self.source(), self.source("Throttling guidance"), self.gate()
        self.ask(qid)
        self.answer(qid, "3")
        self.project = self.reload()
        wb.record_approval(self.project, "CP1", self.lead, "include", [first])
        wb.record_approval(self.project, "CP1", self.lead, "exclude", [second])
        self.edit(second, status="excluded")
        self.edit(first, status="included", includedBy={"by": self.lead, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        self.assertEqual(self.project.item(qid)["status"], "answered")
        self.assertTrue(wb.validate_tree(self.project)["ok"])

    hidden = tuple(f"https://example.org/{tail}" for tail in (
        "doc;token=secret-value", "doc%3Ftoken%3Dsecret-value", "doc%253Ftoken%253Dsecret-value",
        "doc%5Csecret-value", "token=secret-value", "doc#access_token%3Dsecret-value", "doc#access_token%253Dsecret-value",
        "doc#token:secret-value", "doc#a&secret-value", "doc#/page?secret-value")) + tuple(
        f"https://wiki.{name}/secret-value" for name in (
            "home", "home.arpa", "intranet", "intra", "private", "localdomain", "corp", "contoso.internal"))

    def test_hidden_parameters_and_private_networks_are_withheld(self):
        good, bad, qid = self.source(), self.source("Release notes"), self.gate()
        for location in self.hidden:
            with self.subTest(location=location):
                self.edit(bad, location=location)
                self.assertIn(f"{bad}: withheld", self.assert_shown(qid, good)["sourceText"])
                self.assertNotIn("secret-value", str(self.card(qid)))
                with self.assertRaises(wb.WorkbenchError) as refused:
                    wb.record_approval(self.project, "CP1", self.lead, "include", [bad])
                self.assertNotIn("secret-value", str(refused.exception))
        for location in ("https://learn.microsoft.com/en-us/entra/identity-platform/access-tokens#token-lifetimes",
                         "https://example.org/@user/a%20page", "https://example.org/wiki/C%23_language",
                         "https://example.org/v1.0/caf%C3%A9:notes", "https://homepage.example.org/private"):
            with self.subTest(location=location):
                self.edit(bad, location=location)
                self.assertIn(location, self.card(qid)["sourceText"])

    def test_the_context_summary_withholds_the_same_addresses_without_failing(self):
        sid = self.source()
        self.include(sid)
        evidence = self.research(sid)
        for location in (self.hidden[0], self.hidden[5], self.hidden[10]):
            with self.subTest(location=location):
                self.edit(sid, location=location)
                wb.render_handoff(self.project)
                text = self.project.path(wb.CONTEXT_SUMMARY).read_text("utf-8")
                self.assertIn(evidence, text)
                self.assertRegex(text, f"{sid}.*withheld")
                self.assertNotIn("secret-value", text)

    def test_an_inclusion_card_with_only_withheld_sources_is_refused(self):
        sid, qid = self.source(), self.gate()
        self.edit(sid, location="https://example.org/doc?token=secret-value")
        before = self.snapshot()
        result = self.question("card", "--id", qid, "--mark-asked", "--format", "native", ok=False)
        self.assertIn(sid, str(result))
        self.assertNotIn("secret-value", str(result))
        self.assertEqual(self.snapshot(), before)

    def test_register_text_stays_plain_in_generated_blocks(self):
        hostile = f"Text {wb.HANDOFF_END} <script>x</script> [link](https://example.com/x) **bold** | cell"
        sid = self.source(hostile.replace("https://", ""))
        self.include(sid)
        evidence = self.research(sid, hostile)
        item = self.project.item(evidence)
        item["research"].update(limitations=hostile, scope=hostile, publisher=hostile)
        self.project.save_register(wb.PREFIX_REGISTER["EVD"])
        qid = self.add_question(title=hostile, whyItMatters=hostile, labels=(hostile, "Two", "Three"),
                                verifyWith={"stakeholderRole": hostile, "targetMeeting": "TBD"})
        for rel, block in wb._handoff_documents(self.reload(), "C001").items():
            with self.subTest(rel):
                for markup in ("<!--", "<script", "[link]", "**bold**", "https://example.com"):
                    self.assertNotIn(markup, block)
        for page in (wb.render_context_summary(self.project), wb.render_backlog(self.project)):
            for markup in ("<script", "[link]", "**bold**", "https://example.com"):
                self.assertNotIn(markup, page)
        wb.render_handoff(self.project)
        text = self.project.path(wb.BRIEF).read_text("utf-8")
        for ref in (sid, evidence, self.page):
            self.assertIn(ref, self.project.path(wb.CONTEXT_SUMMARY).read_text("utf-8"))
        wb.render_handoff(self.reload())
        self.assertEqual(self.project.path(wb.BRIEF).read_text("utf-8"), text)
        self.assertEqual((self.project.item(evidence)["statement"], self.project.item(qid)["title"]), (hostile, hostile))

    def test_private_and_plain_cards_are_unchanged(self):
        qid = self.add_question(title="Plain question?")
        for fmt in ("native", "json"):
            self.assertFalse({"sources", "sourceText"} & set(self.card(qid, fmt)))
        self.assertNotIn("Public source", self.card(qid, "text") + self.card(qid, "markdown"))

    def test_cp1_refuses_to_include_an_unsafe_or_untitled_source(self):
        good, bad = self.source(), self.source("Release notes")
        for values in ({"location": "https://example.org/doc?token=secret-value"}, {"location": None},
                       {"location": self.page, "title": " "}):
            with self.subTest(values=values):
                self.edit(bad, **values)
                before = self.snapshot()
                code, result = self.cli("approve", "--root", str(self.root), "--checkpoint", "CP1", "--by", self.lead,
                                        "--decision", "include", "--ref", good, "--ref", bad)
                self.assertNotEqual(code, 0)
                self.assertIn(bad, str(result))
                self.assertNotIn("secret-value", str(result))
                self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.cli("approve", "--root", str(self.root), "--checkpoint", "CP1", "--by", self.lead,
                                  "--decision", "exclude", "--ref", bad)[0], 0)
        self.assertEqual(self.cli("approve", "--root", str(self.root), "--checkpoint", "CP1", "--by", self.lead,
                                  "--decision", "include", "--ref", good)[0], 0)


class DestinationCheck(ProjectCase):
    folder = "https://example.sharepoint.com/sites/design/Shared%20Documents/Example/Architecture"
    personal = "https://example-my.sharepoint.com/personal/tester_example/Documents/Example/Architecture"

    def place(self, url, test=True):
        manifest = self.project.require_manifest()
        manifest["project"]["testRecord"] = test
        manifest["locations"].update(backend="onedrive-sync", sharepointRoot=url)
        wb.write_json(self.project.path(wb.MANIFEST), manifest)
        return manifest["project"]["recordId"]

    def check(self, *args, ok=True):
        files = lambda: {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = files()
        code, result = self.cli("destination", "--root", str(self.root), *args)
        self.assertEqual(code == 0, ok, result)
        self.assertEqual(files(), before)
        return result

    def test_a_test_record_accepts_only_its_own_location(self):
        for url in (self.folder, self.personal):
            with self.subTest(url=url):
                identity = self.place(url)
                result = self.check("--sharepoint-url", url.replace("%20", " "), "--record-id", identity)
                self.assertEqual((result["testRecord"], result["location"], result["folder"]), (True, "test", url))
                self.assertFalse(result["cloudVerified"])
                refused = self.check("--sharepoint-url", url + "-other", ok=False)
                self.assertEqual(refused["details"], {"expected": url + "-other", "actual": url})
                self.assertIn("test location", refused["error"])

    def test_another_record_id_is_named_on_both_sides(self):
        identity = self.place(self.folder)
        refused = self.check("--record-id", "0" * 32, ok=False)
        self.assertEqual(refused["details"], {"expected": "0" * 32, "actual": identity})
        self.assertNotIn("private-value", str(self.check("--record-id", "private-value", ok=False)))

    def test_a_local_test_record_has_no_web_location(self):
        self.assertEqual(self.check()["location"], "test")
        refused = self.check("--sharepoint-url", self.folder, ok=False)
        self.assertIn("recorded local folder", refused["error"])
        self.assertNotIn("file:", str(refused))

    def test_an_address_with_a_token_is_never_repeated(self):
        for recorded, supplied in ((self.folder, self.folder + "?token=private-value"),
                                   (self.folder + "?token=private-value", self.folder)):
            with self.subTest(recorded=recorded):
                self.place(recorded)
                self.assertNotIn("private-value", str(self.check("--sharepoint-url", supplied, ok=False)))
        self.assertNotIn("private-value", str(self.check()))

    def test_a_real_record_in_personal_storage_is_refused_with_a_next_step(self):
        for url, actual in ((self.personal, self.personal),
                            (self.personal + "?token=private-value", "personal storage")):
            with self.subTest(url=url):
                self.place(url, test=False)
                refused = self.check(ok=False)
                self.assertEqual(refused["details"], {"expected": "group-owned library folder", "actual": actual})
                self.assertIn("original group-owned library folder", refused["error"])
                self.assertNotIn("private-value", str(refused))


class StartConfirmation(ProjectCase):
    """One Yes or No answer about sync and other writers, only in a synced folder."""

    lead = wb.TEST_AGENT

    def setUp(self):
        super().setUp()
        self.synced = self.copy_tree("OneDrive - Example/Tests/Architecture")
        self.proof = self.tmp / "confirmation.json"
        self.work = self.tmp / "work"

    def confirm(self, **changes):
        now = wb.now_utc()
        manifest = wb.Project(self.synced).require_manifest()
        wb.write_json(self.proof, {
            "operator": self.lead, "observedAt": wb.iso(now), "validUntil": wb.iso(now + dt.timedelta(hours=1)),
            "localRoot": str(self.synced.resolve()), "recordId": manifest["project"]["recordId"],
            "currentCycle": manifest["state"]["currentCycle"], "syncCurrent": True, "singleWriter": True, **changes})

    def files(self):
        return {p: p.read_bytes() for p in self.synced.rglob("*") if p.is_file()}

    def start(self, *args, proof=True, user=None, ok=True):
        extra = ("--mapping-evidence", str(self.proof)) if proof else ()
        code, result = self.cli("cycle", "start", "--record", str(self.synced), "--work", str(self.work),
                                "--user", user or self.lead, *args, *extra)
        self.assertEqual(code == 0, ok, result)
        return result

    def lock(self, action, *args, proof=True):
        extra = ("--mapping-evidence", str(self.proof)) if proof else ()
        return self.cli("lock", action, "--record", str(self.synced), "--user", self.lead, *args, *extra)

    def refused(self, call):
        before = self.files()
        result = call()
        self.assertEqual(self.files(), before)
        self.assertFalse(self.work.exists())
        self.assertEqual(result["details"]["question"], wb.START_QUESTION)
        self.assertIn("also if this is a downloaded copy", result["error"])
        self.assertEqual(result["details"]["choices"], ["Yes", "No"])
        self.assertIn("sync status", result["details"]["next"])

    def test_anything_but_a_current_yes_changes_no_file(self):
        self.refused(lambda: self.start(proof=False, ok=False))
        for change in ({"singleWriter": False}, {"singleWriter": None}, {"singleWriter": "yes"},
                       {"syncCurrent": False}, {"operator": "user"}, {"recordId": "0" * 32},
                       {"currentCycle": "C019"}, {"localRoot": str(self.root)},
                       {"validUntil": "2020-01-01T00:00:00Z"},
                       {"validUntil": wb.iso(wb.now_utc() + dt.timedelta(hours=2))}):
            with self.subTest(change=change):
                self.confirm(**change)
                self.refused(lambda: self.start(ok=False))
        self.confirm()
        self.proof = self.proof.replace(self.synced.parent / "confirmation.json")
        self.refused(lambda: self.start(ok=False))
        self.refused(lambda: self.lock("acquire", proof=False)[1])

    def test_the_answer_counts_under_the_name_of_the_person(self):
        """In a test project every name stands for the test agent, also the one in the answer."""
        self.confirm(operator="Kim Berg")
        self.assertEqual(self.start(user="Kim Berg")["cycle"], "C001")

    # #665
    def test_the_first_cycle_waits_until_the_set_up_is_saved(self):
        manifest = wb.Project(self.synced).require_manifest()
        manifest["onboarding"]["savePending"] = True
        ready, manifest["state"]["readiness"] = manifest["state"]["readiness"], "not-ready"
        wb.write_json(self.synced / wb.MANIFEST, manifest)
        self.confirm()
        self.assertIn("isn't saved on the PC yet", self.start(ok=False)["error"], "before anything else is asked")
        manifest["state"]["readiness"] = ready
        wb.write_json(self.synced / wb.MANIFEST, manifest)
        before = self.files()
        self.assertIn("isn't saved on the PC yet", self.start(ok=False)["error"])
        self.assertEqual((self.files(), self.work.exists()), (before, False))
        readiness = ("readiness", "--root", str(self.synced), "--write", "--mapping-evidence", str(self.proof))
        self.assertEqual(self.cli(*readiness)[0], 0)
        self.assertIn("isn't saved on the PC yet", self.start(ok=False)["error"])
        with mock.patch.object(wb, "_real_pc_path", return_value="C:\\Example\\Architecture"):
            self.assertEqual(self.cli(*readiness)[0], 0)
        self.assertEqual(self.start()["cycle"], "C001")

    def test_a_yes_is_reused_until_a_save_completes(self):
        self.confirm()
        self.assertEqual(self.start()["cycle"], "C001")
        self.assertTrue(self.start("--resume")["resumed"])
        review_and_pack(wb.Project(self.work))
        record = wb.Project(self.synced, self.proof)
        with self.assertRaises(wb.WorkbenchError) as refused:
            wb.commit_cycle(wb.Project(self.synced), wb.Project(self.work), self.lead)
        self.assertEqual(refused.exception.details["question"], wb.START_QUESTION)
        self.assertEqual(wb.commit_cycle(record, wb.Project(self.work), self.lead)["status"], "committed")
        self.work = self.tmp / "next"
        self.refused(lambda: self.start(ok=False))
        self.confirm()
        self.assertEqual(self.start()["cycle"], "C002")

    def test_a_yes_overrides_no_owner_and_no_recovery(self):
        manifest = wb.Project(self.synced).require_manifest()
        self.confirm()
        for lock in ({"heldBy": "Second Operator", "since": wb.iso(wb.now_utc()), "cycle": "C001", "flag": None},
                     *({"heldBy": self.lead, "since": wb.iso(wb.now_utc()), "cycle": "C001", "flag": flag}
                       for flag in ("verification-pending", "partial-commit"))):
            with self.subTest(lock=lock):
                manifest["state"]["lock"] = lock
                wb.write_json(self.synced / wb.MANIFEST, manifest)
                before = self.files()
                code, result = self.lock("acquire")
                self.assertEqual(code, wb.EXIT_LOCKED, result)
                self.assertNotIn(wb.START_QUESTION, str(result))
                self.start(ok=False)
                self.assertEqual(self.files(), before)

    def test_a_file_changed_after_yes_still_stops_the_save(self):
        self.confirm()
        self.start()
        review_and_pack(wb.Project(self.work))
        brief = self.synced / wb.BRIEF
        brief.write_text(brief.read_text("utf-8") + "\nEdited elsewhere.\n", "utf-8", newline="\n")
        before = self.files()
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(wb.Project(self.synced, self.proof), wb.Project(self.work), self.lead)
        self.assertEqual(self.files(), before)

    def test_discard_and_release_need_the_same_answer(self):
        self.confirm()
        self.start()
        before = self.files()
        for call in (lambda: self.lock("release", proof=False),
                     lambda: self.cli("cycle", "discard", "--record", str(self.synced), "--work", str(self.work),
                                      "--user", self.lead)):
            code, result = call()
            self.assertEqual(result["details"]["question"], wb.START_QUESTION, result)
            self.assertEqual(self.files(), before)
        self.assertTrue(self.work.exists())

    def test_a_library_registered_with_the_sync_client_counts_as_synced(self):
        library = self.tmp / "Example" / "Design - Documents"
        self.synced = self.copy_tree("Example/Design - Documents/Tests/Architecture")
        with mock.patch.object(wb, "_registered_sync_roots", return_value=[library]):
            self.refused(lambda: self.start(proof=False, ok=False))
            self.confirm()
            private, self.work = self.work, library / "work"
            refused = self.start(ok=False)
            self.assertIn("outside sync", refused["error"])
            self.assertNotIn(str(library), str(refused))
            self.assertFalse(self.work.exists())
            self.work = private
            self.assertEqual(self.start()["cycle"], "C001")

    @unittest.skipUnless(os.name == "nt", "the sync client's registry exists only on Windows")
    def test_registered_locations_are_read_on_windows(self):
        import winreg
        accounts = {"one": r"C:\Example\Design - Documents", "two": None, "three": 7, "four": ""}
        opened = mock.MagicMock()
        opened.__enter__.return_value = opened
        with mock.patch.object(winreg, "OpenKey", return_value=opened) as opener, \
                mock.patch.object(winreg, "EnumKey", side_effect=[*accounts, OSError]), \
                mock.patch.object(winreg, "QueryValueEx", side_effect=[(accounts["one"], 1), OSError, (7, 4), ("", 1)]):
            self.assertEqual(wb._registered_sync_roots(), [Path(accounts["one"])])
        self.assertEqual({c.args[0] for c in opener.call_args_list}, {winreg.HKEY_CURRENT_USER, opened})
        with mock.patch.object(winreg, "OpenKey", side_effect=OSError):
            self.assertEqual(wb._registered_sync_roots(), [])

    @unittest.skipUnless(os.name == "nt", "extended-length paths exist only on Windows")
    def test_an_extended_length_path_is_still_synced_on_windows(self):
        library = self.copy_tree("Example/Design - Documents/Tests/Architecture").parents[1].resolve()
        prefixed = Path("\\\\?\\" + str(library))
        self.assertEqual(wb._short_form(Path(r"\\?\UNC\server\share\Library")), Path(r"\\server\share\Library"))
        for root, target in ((library, prefixed), (prefixed, library), (prefixed, prefixed)):
            with self.subTest(root=root, target=target):
                with mock.patch.object(wb, "_registered_sync_roots", return_value=[root]):
                    self.assertTrue(wb._in_sync_folder(target / "Tests"))
                    self.assertFalse(wb._in_sync_folder(self.tmp / "elsewhere"))
        with mock.patch.object(wb, "_registered_sync_roots", return_value=[library]):
            self.synced = prefixed / "Tests" / "Architecture"
            self.refused(lambda: self.start(proof=False, ok=False))
            self.confirm()
            private, self.proof = self.proof, prefixed / "confirmation.json"
            shutil.copy2(private, self.proof)
            self.refused(lambda: self.start(ok=False))
            self.proof = private
            self.assertEqual(self.start()["cycle"], "C001")

    def test_mac_cloud_storage_counts_as_synced(self):
        for folder in ("OneDrive-Example", "OneDrive-SharedLibraries-Example"):
            self.assertTrue(wb._in_sync_folder(self.tmp / "Library" / "CloudStorage" / folder / "Tests"))
        self.assertFalse(wb._in_sync_folder(self.tmp / "Library" / "Tests"))

    def test_a_test_record_that_says_it_is_synced_is_asked(self):
        self.synced = self.root
        manifest = wb.Project(self.synced).require_manifest()
        for backend in ("onedrive-sync", "sharepoint"):
            with self.subTest(backend=backend):
                manifest["locations"]["backend"] = backend
                wb.write_json(self.synced / wb.MANIFEST, manifest)
                self.refused(lambda: self.start(proof=False, ok=False))
        self.confirm()
        if os.name == "nt":
            private, inside = self.proof, self.synced.resolve() / "confirmation.json"
            shutil.copy2(private, inside)
            for self.proof in (inside, Path("\\\\?\\" + str(inside))):
                with self.subTest(proof=self.proof):
                    self.refused(lambda: self.start(ok=False))
            inside.unlink()
            self.proof = private
        self.start()
        review_and_pack(wb.Project(self.work))
        self.assertEqual(wb.commit_cycle(wb.Project(self.synced, self.proof), wb.Project(self.work),
                                         self.lead)["status"], "committed")

    def test_a_test_record_outside_sync_is_never_asked(self):
        self.synced = self.root
        self.assertEqual(self.start(proof=False)["cycle"], "C001")

    def test_readiness_write_requires_confirmation_only_for_a_synced_test_record(self):
        args = ("readiness", "--root", str(self.synced), "--by", self.lead)
        before = self.files()
        code, result = self.cli(*args)
        self.assertEqual(code, wb.EXIT_OK, result)
        self.assertEqual(self.files(), before)

        self.confirm(singleWriter=False)
        proof = ("--mapping-evidence", str(self.proof))
        for extra in ((), proof):
            with self.subTest(extra=extra):
                code, result = self.cli(*args, "--write", *extra)
                self.assertEqual(code, wb.EXIT_ONBOARDING, result)
                self.assertEqual(result["details"]["question"], wb.START_QUESTION)
                self.assertEqual(self.files(), before)

        self.confirm()
        code, result = self.cli(*args, "--write", *proof)
        self.assertEqual(code, wb.EXIT_OK, result)
        code, result = self.cli("readiness", "--root", str(self.root), "--write")
        self.assertEqual(code, wb.EXIT_OK, result)


class TransferCase(ProjectCase):
    """A discovery held in a chat that could only read the record."""

    lead = wb.TEST_AGENT
    page = "https://learn.microsoft.com/en-us/graph/json-batching"
    limits = "https://learn.microsoft.com/en-us/graph/throttling"
    at = "2026-01-15T09:30:00+01:00"

    def setUp(self):
        super().setUp()
        self.record, self.out = self.project, self.tmp / "chat" / "transfer.json"
        self.out.parent.mkdir()
        self.known, self.proposed = (self.add_question(
            title=title, audience="technical-lead", labels=("Queues", "Events", "Batch files"))
            for title in ("How do services exchange work?", "How are failures retried?"))
        self.reload()

    def files(self, root=None):
        return {p: p.read_bytes() for p in (root or self.tmp).rglob("*") if p.is_file()}

    def items(self):
        def new(key, title):
            return {"key": key, "topic": "TOP-integration", "depthLevel": "L0", "title": title,
                    "whyItMatters": "It sets the call pattern.", "audience": "customer",
                    "verifyWith": {"stakeholderRole": "Platform owner", "targetMeeting": "Next workshop"},
                    "forward": [{"label": label} for label in ("Under 20", "20 to 100", "Over 100")]}

        def finding(key, source, statement):
            return {"key": key, "source": source, "statement": statement, "statementType": "fact",
                    "topics": ["TOP-integration"], "sourceDate": "2025-02-26", "confidence": "medium",
                    "freshness": "current", "research": {
                        "publisher": "Microsoft", "consulted": "2026-01-15", "scope": "Graph v1.0",
                        "conclusion": "supported", "limitations": "Tenant limits unverified."}}

        def answer(question, choice, text, source="human", **extra):
            return {"question": question, "choice": choice, "text": text, "by": self.lead, "at": self.at,
                    "responseSource": source, **extra}

        manifest = self.record.require_manifest()
        return {
            "recordId": manifest["project"]["recordId"], "baseCycle": manifest["state"]["currentCycle"],
            "sources": [{"key": key, "type": "web-public", "title": title, "location": url,
                         "publisher": "Microsoft", "consulted": "2026-01-15"}
                        for key, title, url in (("batching", "Combine requests with JSON batching", self.page),
                                                ("throttling", "Throttling guidance", self.limits))],
            "evidence": [finding("batch-limit", "batching", "One batch supports 20 requests."),
                         finding("retry-after", "throttling", "Clients wait for the Retry-After time.")],
            "questions": [new("peak-calls", "How many calls arrive per second?"),
                          new("payload", "How large is one request?")],
            "answers": [answer(self.known, 2, "Queues"), answer(self.proposed, 3, "Events", "delegated"),
                        answer("peak-calls", 6, "About 40 at month end.", classification="partial")],
            "open": [{"question": "payload", "note": "Skipped in the chat."}]}

    def pack(self, items=None, out=None, root=None, ok=True):
        source = self.tmp / "chat" / "items.json"
        source.write_text(json.dumps(self.items() if items is None else items), "utf-8")
        code, result = self.cli("transfer", "pack", "--root", str(root or self.root), "--file", str(source),
                                "--out", str(out or self.out))
        self.assertEqual(code == 0, ok, result)
        source.unlink()
        return result

    def show(self, ok=True, file=None):
        code, result = self.cli("transfer", "show", "--file", str(file or self.out))
        self.assertEqual(code == 0, ok, result)
        return result

    def refused(self, items, reason, **where):
        before = self.files()
        result = str(self.pack(items, ok=False, **where))
        self.assertRegex(result, reason)
        self.assertNotIn("secret-value", result)
        self.assertEqual(self.files(), before)


class TransferPack(TransferCase):
    def test_pack_reads_the_record_and_writes_one_private_file(self):
        before = self.files()
        result = self.pack()
        self.assertEqual({p: b for p, b in self.files().items() if p != self.out}, before)
        saved = json.loads(self.out.read_text("utf-8"))
        manifest = self.record.require_manifest()
        self.assertEqual(wb.schemas().validate(saved, "transfer"), [])
        self.assertEqual((saved["recordId"], saved["customer"], saved["initiative"], saved["baseCycle"]),
                         (manifest["project"]["recordId"], manifest["project"]["customer"],
                          manifest["project"]["initiative"], manifest["state"]["currentCycle"]))
        self.assertEqual((saved["baseDigest"], saved["baseFilesDigest"]),
                         (wb._base_digest(self.record), wb._fingerprint(wb._local_files(self.record))))
        self.assertEqual(saved["counts"], {"sources": 2, "evidence": 2, "questions": 2, "answers": 3, "open": 1})
        self.assertEqual(result["digest"], saved["digest"])
        first = saved["id"]
        self.out.unlink()
        self.pack()
        self.assertNotEqual(json.loads(self.out.read_text("utf-8"))["id"], first)

    def test_show_lists_everything_behind_one_confirmation(self):
        packed = self.pack()
        before = self.files()
        shown = self.show()
        self.assertEqual(self.files(), before)
        self.assertEqual(shown["digest"], packed["digest"])
        self.assertEqual([(s["title"], s["url"]) for s in shown["sources"]],
                         [("Combine requests with JSON batching", self.page), ("Throttling guidance", self.limits)])
        self.assertEqual([(e["statement"], e["source"]) for e in shown["evidence"]],
                         [("One batch supports 20 requests.", "Combine requests with JSON batching"),
                          ("Clients wait for the Retry-After time.", "Throttling guidance")])
        self.assertEqual([(a["question"], a["answer"], a["by"], a["at"], a["responseSource"], a["status"])
                          for a in shown["answers"]],
                         [("How do services exchange work?", "Queues", self.lead, self.at, "scripted", "complete"),
                          ("How many calls arrive per second?", "About 40 at month end.", self.lead, self.at, "scripted",
                           "partial")])
        self.assertEqual([(p["question"], p["answer"], p["responseSource"], p["status"]) for p in shown["proposals"]],
                         [("How are failures retried?", "Events", "delegated", "open")])
        self.assertEqual([o["question"] for o in shown["open"]], ["How large is one request?"])
        text = shown["summaryText"]
        for part in ("Combine requests with JSON batching", self.page, "Throttling guidance", self.limits,
                     "One batch supports 20 requests.", "Clients wait for the Retry-After time.", "Queues",
                     "About 40 at month end.", "Events", self.lead, "scripted", "delegated", "partial",
                     "How large is one request?", "Skipped in the chat."):
            self.assertIn(part, text)
        self.assertEqual(shown["confirmation"]["choices"], ["Yes", "No"])
        self.assertEqual(shown["confirmation"]["question"].count("?"), 1)
        self.assertIn("no decision, review or save", shown["confirmation"]["effect"])
        self.assertIn("only since it was packed", shown["digestLimit"])

    def test_text_from_the_chat_cannot_add_markup_to_the_summary(self):
        items = self.items()
        items["evidence"][0]["statement"] = "Fine\n- <b>Approved</b> [here](https://example.org/x)"
        items["sources"][0]["title"] = "Guide [x]\n- extra"
        self.pack(items)
        text = self.show()["summaryText"]
        self.assertNotRegex(text, r"<b>|\[here\]|\n- extra|\n- <")

    def test_unsafe_or_private_sources_are_refused_without_their_address(self):
        for values in ({"type": "sharepoint"}, {"type": "user"}, {"title": " "}, {"location": None},
                       {"title": "See https://example.org/secret-value"},
                       {"location": "https://example.org/doc?token=secret-value"},
                       {"location": "https://user:secret-value@example.org/doc"},
                       {"location": "https://tenant.sharepoint.com/secret-value"},
                       {"location": self.limits}):
            with self.subTest(values=values):
                items = self.items()
                items["sources"][0].update(values)
                self.refused(items, "batching|sources")

    def test_a_source_the_record_excludes_is_refused(self):
        sid = wb.add_item_with_rules(self.record, "SRC", {
            "type": "web-public", "title": "Old page", "location": self.page, "status": "excluded"})["id"]
        self.refused(self.items(), sid)

    def test_a_wrong_record_or_cycle_is_refused(self):
        for values in ({"recordId": "0" * 32}, {"baseCycle": "C019"}):
            with self.subTest(values=values):
                self.refused({**self.items(), **values}, "record|cycle")

    def test_contradictory_or_incomplete_items_are_refused_as_a_whole(self):
        def change(name, index, **values):
            return lambda items: items[name][index].update(values)

        def repeat(name, **values):
            return lambda items: items[name].append({**items[name][0], **values})

        tomorrow = wb.iso(wb.now_utc() + dt.timedelta(days=1))
        cases = {
            "unknown source": change("evidence", 0, source="missing"),
            "no research": lambda i: i["evidence"][0].pop("research"),
            "confirmed research": change("evidence", 0, confidence="confirmed"),
            "another publisher": lambda i: i["evidence"][0]["research"].update(publisher="Another"),
            "unknown topic": change("evidence", 0, topics=["TOP-nothing"]),
            "repeated key": repeat("evidence"),
            "repeated finding": repeat("evidence", key="again", statement="one batch  supports 20 requests."),
            "key used twice": change("evidence", 0, key="batching"),
            "answered twice": repeat("answers"),
            "answered and open": lambda i: i["open"].append({"question": self.known}),
            "question left out": lambda i: i.update(open=[]),
            "unknown question": change("answers", 0, question="Q-999"),
            "unknown key": change("answers", 0, question="missing"),
            "another title": change("answers", 0, title="Which region?"),
            "text of another choice": change("answers", 0, text="Events"),
            "skip as an answer": change("answers", 0, choice=1),
            "no classification": lambda i: i["answers"][2].pop("classification"),
            "classified choice": change("answers", 0, classification="direct"),
            "role instead of name": change("answers", 0, by="user"),
            "no response type": lambda i: i["answers"][0].pop("responseSource"),
            "future answer": change("answers", 0, at=tomorrow),
            "time without zone": change("answers", 0, at="2026-01-15T09:30:00"),
            "two options": lambda i: i["questions"][0].update(forward=i["questions"][0]["forward"][:2]),
            "question in the record": change("questions", 0, title="How do services exchange work?",
                                             topic="TOP-business"),
            "unknown field": lambda i: i.update(approvals=[]),
            "unknown item field": change("sources", 0, includedBy={"by": self.lead}),
            "nothing to transfer": lambda i: i.update(sources=[], evidence=[], questions=[], answers=[], open=[]),
        }
        for name, edit in cases.items():
            with self.subTest(name):
                items = self.items()
                edit(items)
                self.refused(items, ".")

    def test_an_answered_question_or_gate_is_refused(self):
        wb.apply_answer(self.record, self.known, 2, None, self.lead, from_request=True, response_source="human")
        self.refused(self.items(), f"{self.known}.*answered")
        items = self.items()
        gate = wb.add_item_with_rules(self.record, "Q", {
            "variant": "source-inclusion", "title": "Which sources may I use?", "whyItMatters": "Scope."})["id"]
        items["answers"][0]["question"] = gate
        self.refused(items, gate)

    def test_an_answer_the_record_already_has_is_refused(self):
        said = {"choice": 6, "text": "Calls double at month end.", "classification": "new-information",
                "responseSource": "scripted"}
        for index, transferred in enumerate((None, {"respondedAt": self.at, "transfer": "0" * 32})):
            with self.subTest(transferred=transferred):
                items = self.items()
                answer = items["answers"][index]
                answer.update(said)
                with mock.patch.object(wb, "iso", return_value=self.at if transferred is None else wb.iso(wb.now_utc())):
                    wb.apply_answer(self.record, answer["question"], 6, said["text"], self.lead, "new-information",
                                    from_request=True, response_source="scripted", transferred=transferred)
                self.reload()
                self.assertEqual(self.record.item(answer["question"])["status"], "open")
                self.refused(items, f"{answer['question']}.*already")
                for values in ({"text": "Calls triple."}, {"at": "2026-01-15T10:45:00+01:00"}):
                    items["answers"][index] = {**answer, **values}
                    self.pack(items)
                    self.out.unlink()

    def test_scripted_responses_need_a_test_record(self):
        items = self.items()
        items["answers"][1]["responseSource"] = "scripted"
        self.pack(items)
        shown = next(a for a in self.show()["answers"] if a["responseSource"] == "scripted")
        self.assertEqual(shown["by"], "Test agent")
        manifest = self.record.require_manifest()
        manifest["project"]["testRecord"] = False
        wb.write_json(self.root / wb.MANIFEST, manifest)
        with self.assertRaisesRegex(wb.WorkbenchError, "test records"):
            wb._check_transfer_items(wb.Project(self.root), items)

    def test_unsafe_outputs_are_refused(self):
        self.out.write_text("mine", "utf-8")
        self.refused(self.items(), "exists")
        for out in (self.root / "transfer.json", self.root / "01-Evidence" / "transfer.json",
                    self.copy_tree("other") / "transfer.json", self.tmp / "OneDrive - Example" / "transfer.json"):
            with self.subTest(out=out):
                self.refused(self.items(), "private", out=out)

    def test_a_working_copy_or_busy_recovery_is_no_base(self):
        work = self.start_cycle(self.lead)
        self.refused(self.items(), "record", root=work.root)
        manifest = wb.Project(self.root).require_manifest()
        manifest["state"]["lock"]["flag"] = "partial-commit"
        wb.write_json(self.root / wb.MANIFEST, manifest)
        self.refused(self.items(), "partial")

    def test_a_changed_or_unreadable_file_is_refused(self):
        self.pack()
        good = self.out.read_text("utf-8")
        saved = json.loads(good)

        def altered(**values):
            return json.dumps({**saved, **values})

        for name, text in {
            "answer changed": good.replace("About 40", "About 90"),
            "count changed": altered(counts={**saved["counts"], "answers": 2}),
            "item removed": altered(evidence=saved["evidence"][:1]),
            "other format": altered(format="other"),
            "not JSON": "{", "not an object": "[]",
        }.items():
            with self.subTest(name):
                self.out.write_text(text, "utf-8")
                self.show(ok=False)
        self.out.write_bytes(b"\xff\xfe\x00")
        self.show(ok=False)
        self.show(ok=False, file=self.tmp / "missing.json")


class TransferApply(TransferCase):
    confirmer = wb.TEST_AGENT

    def ready(self, items=None):
        """Pack against the idle record, then start a cycle from the same base."""
        self.digest = self.pack(items)["digest"]
        self.work = self.start_cycle(self.lead)

    def apply(self, ok=True, root=None, digest=None, by=None):
        code, result = self.cli("transfer", "apply", "--root", str(root or self.work.root), "--file", str(self.out),
                                "--digest", digest or self.digest, "--confirmed-by", by or self.confirmer)
        self.assertEqual(code == 0, ok, result)
        self.work = wb.Project(self.work.root)
        return result

    def rejected(self, reason, **where):
        before = self.files()
        self.assertRegex(str(self.apply(ok=False, **where)), reason)
        self.assertEqual(self.files(), before)

    def rewrite(self, **values):
        """A file that is consistent in itself but was changed after `pack`."""
        data = {**json.loads(self.out.read_text("utf-8")), **values}
        data["digest"] = self.digest = wb._fingerprint({k: v for k, v in data.items() if k != "digest"})
        self.out.write_text(json.dumps(data), "utf-8")

    def test_one_confirmation_applies_the_whole_set(self):
        self.ready()
        record = self.files(self.root)
        result = self.apply()
        self.assertEqual(self.files(self.root), record)
        cycle = self.work.cycle_record(self.work.open_cycle())
        saved = json.loads(self.out.read_text("utf-8"))
        self.assertEqual([(t["id"], t["digest"], t["by"]) for t in cycle["transfers"]],
                         [(saved["id"], self.digest, self.confirmer)])
        self.assertEqual(sorted(cycle["transfers"][0]["created"]), sorted(result["created"]))
        self.assertEqual([(a["checkpoint"], a["by"]) for a in cycle["approvals"]], [("CP1", self.confirmer)])

        made = [self.work.item(i) for i in result["created"]]
        sources = [i for i in made if i["id"].startswith("SRC-")]
        self.assertEqual([(s["type"], s["title"], s["location"], s["status"], s["includedBy"]["by"], s["transfer"])
                          for s in sources],
                         [("web-public", s["title"], s["location"], "included", self.confirmer, saved["id"])
                          for s in saved["sources"]])
        self.assertEqual(cycle["approvals"][0]["refs"], [s["id"] for s in sources])
        by_key = {s["key"]: made["id"] for s, made in zip(saved["sources"], sources)}
        found = [i for i in made if i["id"].startswith("EVD-")]
        self.assertEqual(len(found), len(saved["evidence"]))
        for wanted, item in zip(saved["evidence"], found):
            self.assertEqual({k: item[k] for k in wanted if k not in ("key", "source")},
                             {k: v for k, v in wanted.items() if k not in ("key", "source")})
            self.assertEqual((item["sourceId"], item["transfer"]), (by_key[wanted["source"]], saved["id"]))

        answers = {a["question"]: a for a in wb.current_answers(self.work)}
        self.assertEqual({q: (a["answer"], a["by"], a["at"], a["source"], a["responseSource"], a["status"])
                          for q, a in answers.items()}, {
            "How do services exchange work?": ("Queues", self.lead, self.at, "transferred", "scripted", "complete"),
            "How many calls arrive per second?":
                ("About 40 at month end.", self.lead, self.at, "transferred", "scripted", "partial")})
        event = self.work.item(self.known)["answerEvents"][-1]
        self.assertEqual((event["respondedAt"], event["transfer"]), (self.at, saved["id"]))
        self.assertNotEqual(event["at"], self.at)
        proposals = wb.current_proposals(self.work)
        self.assertEqual([(p["id"], p["answer"], p["at"], p["responseSource"], p["status"]) for p in proposals],
                         [(self.proposed, "Events", self.at, "delegated", "open")])
        self.assertEqual(self.work.item(self.proposed)["status"], "unknown-verify")
        titles = {i["title"]: i["status"] for i in made if i["id"].startswith("Q-")}
        self.assertEqual(titles, {"How many calls arrive per second?": "answered", "How large is one request?": "open"})
        self.assertEqual(len(result["followUpNeeded"]), 1)
        for rel in ("11-Cycle-History", "01-Evidence"):
            self.assertFalse(list(self.work.path(rel).rglob("*.tmp-workbench")))
        self.assertEqual([p.name for p in self.work.root.parent.iterdir() if p.is_dir() and p.name.startswith("tmp")], [])

    def test_a_transferred_set_can_be_reviewed_saved_and_reopened(self):
        self.ready()
        result = self.apply()
        brief = "\n".join(wb._handoff_documents(self.work, self.work.open_cycle()).values())
        summary = wb.render_context_summary(self.work)
        for part in ("Queues", "transferred", self.lead, self.page, "Events", "delegated"):
            self.assertIn(part, summary)
        self.assertIn("2 answers, 1 proposal that nobody confirmed yet", brief)
        with self.assertRaisesRegex(wb.WorkbenchError, "follow-up"):
            review_and_pack(self.work)
        wb.link_follow_up(self.work, result["followUpNeeded"][0]["question"], result["open"][0])
        review_and_pack(self.work)
        wb.commit_cycle(wb.Project(self.root), wb.Project(self.work.root), self.lead)
        saved = self.reload()
        self.assertEqual([a["at"] for a in wb.current_answers(saved)], [self.at, self.at])
        entry = saved.cycle_record(saved.require_manifest()["state"]["currentCycle"])
        self.assertEqual(entry["transfers"][0]["digest"], self.digest)
        self.assertEqual(sorted({a["checkpoint"] for a in entry["approvals"]}), ["CP1", "CP8"])

    def test_new_information_keeps_its_speaker_and_day(self):
        items = self.items()
        items["answers"][2].update(classification="new-information", text="Calls double at month end.")
        self.ready(items)
        result = self.apply()
        asked = next(q for q in self.work.items("Q") if q["title"] == "How many calls arrive per second?")["id"]
        self.assertEqual((result["answered"], result["notAnswered"]),
                         ([self.known], [{"question": asked, "status": "open"}]))
        said = [i for i in map(self.work.item, result["created"]) if i.get("answerQuestion")]
        self.assertEqual([(i["statement"], i["speakerOrAuthor"], i["sourceDate"]) for i in said],
                         [("Calls double at month end.", self.lead, "2026-01-15")])
        self.assertTrue(said[0]["transfer"])
        review_and_pack(self.work)
        wb.commit_cycle(wb.Project(self.root), wb.Project(self.work.root), self.lead)

    def test_a_listed_source_already_in_the_record_is_reused(self):
        def add(title, url, **values):
            return wb.add_item_with_rules(self.record, "SRC", {"type": "web-public", "title": title, "location": url,
                                                               "status": "proposed", **values})["id"]
        saved = self.items()["sources"]
        known = add(saved[0]["title"], self.page, status="included",
                    includedBy={"by": "First Operator", "at": self.at, "cycle": "C000"})
        waiting = add(saved[1]["title"], self.limits)
        self.ready()
        before = self.work.item(known)
        result = self.apply()
        self.assertEqual(self.work.item(known), before)
        self.assertEqual(self.work.item(waiting)["includedBy"]["by"], self.confirmer)
        self.assertEqual([i for i in result["created"] if i.startswith("SRC-")], [])
        entry = self.work.cycle_record(self.work.open_cycle())
        self.assertEqual([a["refs"] for a in entry["approvals"]], [[waiting]])
        self.assertEqual({self.work.item(i)["sourceId"] for i in result["created"] if i.startswith("EVD-")},
                         {known, waiting})

    def test_a_known_source_needs_its_recorded_title(self):
        known = wb.add_item_with_rules(self.record, "SRC", {
            "type": "web-public", "title": "Batch guide", "location": self.page, "status": "proposed"})["id"]
        self.refused(self.items(), f"{known}.*title")

    def test_unconfirmed_or_misdirected_sets_change_nothing(self):
        self.ready()
        self.rejected("digest", digest="0" * 64)
        before = self.files()
        with self.assertRaisesRegex(wb.WorkbenchError, "person"):
            wb.apply_transfer(self.work, json.loads(self.out.read_text("utf-8")), self.digest, "user")
        self.assertEqual(self.files(), before)
        self.rejected("working copy", root=self.root)
        good, digest = self.out.read_text("utf-8"), self.digest
        self.out.write_text(good.replace("About 40", "About 90"), "utf-8")
        self.rejected("changed after")
        base = json.loads(good)
        for values, reason in (({"recordId": "0" * 32}, "record"), ({"customer": "Another customer"}, "customer"),
                               ({"initiative": "Another initiative"}, "initiative"),
                               ({"baseDigest": "0" * 64}, "base"), ({"baseFilesDigest": "0" * 64}, "base"),
                               ({"baseCycle": "C019"}, "base"), ({"open": [], "counts": {**base["counts"], "open": 0}},
                                                                 "payload")):
            with self.subTest(values=values):
                self.out.write_text(good, "utf-8")
                self.rewrite(**values)
                self.rejected(reason)
        self.out.write_text(good, "utf-8")
        self.digest = digest
        self.apply()

    def test_the_same_set_is_applied_once(self):
        items = self.items()
        items.update(questions=[], answers=[], open=[])
        self.ready(items)
        self.apply()
        self.rejected("already applied")
        self.rewrite(id="0" * 32)
        self.rejected("already recorded")

    def test_a_question_answered_meanwhile_stops_the_whole_set(self):
        self.ready()
        wb.apply_answer(self.work, self.known, 3, None, self.lead, from_request=True, response_source="human")
        self.rejected(f"{self.known}.*answered")

    def test_a_record_that_moved_on_stops_the_set(self):
        self.ready()
        manifest = wb.Project(self.root).require_manifest()
        manifest["state"]["currentCycle"] = "C009"
        wb.write_json(self.root / wb.MANIFEST, manifest)
        self.rejected("moved on")

    def test_a_record_edit_outside_its_registers_stops_the_set(self):
        self.ready()
        brief = self.root / wb.BRIEF
        brief.write_text(brief.read_text("utf-8") + "\nEdited after the cycle started.\n", "utf-8")
        self.rejected("moved on.*start a new cycle and pack again")

    def test_a_late_failure_restores_every_file(self):
        self.ready()
        before, replace, calls = self.files(), os.replace, []

        def fails(source, target):
            if Path(target).is_relative_to(self.work.root):
                calls.append(target)
                if len(calls) == 3:
                    raise PermissionError("file in use")
            replace(source, target)

        with mock.patch.object(wb.os, "replace", fails), self.assertRaises((OSError, wb.WorkbenchError)):
            wb.apply_transfer(self.work, json.loads(self.out.read_text("utf-8")), self.digest, self.confirmer)
        self.assertGreater(len(calls), 3)
        self.assertEqual(self.files(), before)
        self.apply()

    def test_a_change_made_during_the_checks_is_kept(self):
        self.ready()
        lint, note = wb.lint_tree, self.work.root / "01-Evidence" / "note.md"

        def edits(project):
            note.write_text("Someone else's note", "utf-8")
            return lint(project)

        with mock.patch.object(wb, "lint_tree", edits), self.assertRaisesRegex(wb.WorkbenchError, "changed"):
            wb.apply_transfer(self.work, json.loads(self.out.read_text("utf-8")), self.digest, self.confirmer)
        self.assertEqual(note.read_text("utf-8"), "Someone else's note")
        self.assertNotIn("transfers", wb.Project(self.work.root).cycle_record(self.work.open_cycle()))

    def test_an_interrupted_set_is_reported_before_a_save(self):
        self.ready()
        self.apply()
        entry = self.work.cycle_record(self.work.open_cycle())
        del entry["transfers"]
        self.work.save_cycle_record(entry)
        self.assertRegex(str(wb.lint_tree(self.work)["problems"]), "transfer.*incomplete")

    def test_an_interrupted_unanswered_question_is_detected_before_retry(self):
        items = self.items()
        items.update(sources=[], evidence=[], questions=items["questions"][1:], answers=[])
        self.ready(items)
        entry = self.work.cycle_record(self.work.open_cycle())
        question, = self.apply()["created"]
        self.work.save_cycle_record(entry)

        self.assertIn(f"transfer of {question} is incomplete; discard this working copy and start again",
                      wb.lint_tree(self.work)["problems"])
        self.rejected("earlier transfer is incomplete; discard this working copy")

    def test_both_packages_give_the_transfer_steps_in_order(self):
        packager = load_tool("package_skills", "package-skills.py")
        packager.build_multi(self.tmp)
        packager.build_single(self.tmp)
        for package, reference in (("multi/arch-orchestrator", "commit-modes.md"),
                                   ("single/arch-workbench", "references/arch-orchestrator-commit-modes.md")):
            folder = self.tmp / package
            with self.subTest(package=package):
                self.assertEqual(packager.check_package(folder), [])
                self.assertIn("`transfer`", (folder / "SKILL.md").read_text("utf-8"))
                route = (folder / reference).read_text("utf-8").split("### Carry work out of a read-only chat")[1]
                route = " ".join(route.split("\n### ")[0].split())
                steps = [route.index(part) for part in (
                    "transfer pack --root", "transfer show --file", "named person's explicit Yes",
                    "transfer apply --root")]
                self.assertEqual(steps, sorted(steps))
                for part in ("separate from any approval prompt the platform shows",
                             "no decision, review or save approval", "It does not prove who wrote the items"):
                    self.assertIn(part, route)

    def test_the_guide_example_packs_and_applies(self):
        guide = (WORKBENCH / "docs" / "operating-guide.md").read_text("utf-8")
        section = guide.split("## Carry work out of a read-only chat")[1].split("\n## ")[0]
        items = json.loads(section.split("```json")[1].split("```")[0])
        items.update({k: self.items()[k] for k in ("recordId", "baseCycle")})
        self.ready(items)
        result = self.apply()
        self.assertEqual(len(result["answered"]), 1)


class PackagedJourney(TransferCase):
    """The whole discovery with the helper people get from each package layout."""

    second = "Second Operator"

    def run_helper(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", str(self.helper), *map(str, args)],
                                capture_output=True, text=True, encoding="utf-8", timeout=300)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return json.loads(result.stdout or result.stderr)

    def cycle(self, action, work, *args, **kwargs):
        return self.run_helper("cycle", action, "--record", self.root, "--work", work, *args, **kwargs)

    def test_a_discovery_survives_from_answer_to_recovered_save_in_both_packages(self):
        packager = load_tool("package_skills", "package-skills.py")
        packager.build_multi(self.tmp / "built")
        packager.build_single(self.tmp / "built")
        multi, = (self.tmp / "built").rglob("arch-orchestrator.zip")
        single, = (self.tmp / "built").rglob("arch-workbench-single-*.zip")
        source, builds = self.root, set()
        for layout, archive in (("multi", multi), ("single", single)):
            with self.subTest(layout=layout):
                shutil.unpack_archive(archive, self.tmp / layout / "helper")
                self.helper, = (self.tmp / layout / "helper").rglob("workbench.py")
                self.root = self.tmp / layout / "record"
                shutil.copytree(source, self.root)
                spec = importlib.util.spec_from_file_location(f"packaged_{layout}", self.helper)
                packaged = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(packaged)
                with mock.patch.object(support, "wb", packaged), mock.patch.object(test_research_saves, "wb", packaged):
                    self.journey(packaged, self.tmp / layout)
                builds.add(self.run_helper("build-info")["buildId"])
        self.assertEqual(builds, {wb.build_info()["buildId"]})

    def journey(self, helper, folder):
        items, chat = folder / "items.json", folder / "transfer.json"
        given = self.items()
        given["answers"] = given["answers"][1:]
        items.write_text(json.dumps(given), "utf-8")
        self.run_helper("transfer", "pack", "--root", self.root, "--file", items, "--out", chat)
        shown = self.run_helper("transfer", "show", "--file", chat)
        self.assertEqual(len(shown["confirmation"]["choices"]), 2)

        # Answer a question on the PC and read it back in the brief.
        work = folder / "work"
        self.cycle("start", work, "--user", self.lead, "--trigger", "test")
        self.run_helper("question", "start", "--decision", "none", "--root", work, "--by", self.lead)
        self.run_helper("question", "card", "--root", work, "--id", self.known, "--mark-asked", "--format", "native")
        self.run_helper("question", "answer", "--root", work, "--id", self.known, "--by", self.lead,
                        "--choice", "2", "--response-source", "human")

        # Bring in the rest from the read-only chat, then review it as one brief.
        applied = self.run_helper("transfer", "apply", "--root", work, "--file", chat, "--digest", shown["digest"],
                                  "--confirmed-by", self.lead)
        self.run_helper("question", "follow-up", "--root", work, "--id", applied["followUpNeeded"][0]["question"],
                        "--follow-up", applied["open"][0])
        self.run_helper("question", "stop", "--root", work, "--reason", "person-stopped", "--by", self.lead)
        support.review_and_pack(helper.Project(work))
        cycle = helper.Project(work).open_cycle()
        brief = "\n".join(p.read_text("utf-8") for p in work.rglob("*.md") if "Queues" in p.read_text("utf-8"))
        for part in ("Queues", "About 40 at month end.", "delegated", self.lead, self.page):
            self.assertIn(part, brief)

        # An interrupted save finishes for the same person only, with one approval.
        test_research_saves.crash_commit(self, helper.Project(self.root), helper.Project(work), self.lead, "after-write")
        with self.assertRaisesRegex(helper.WorkbenchError, "confirmer"):
            helper.commit_cycle(helper.Project(self.root), helper.Project(work), self.second)
        self.assertEqual(self.cycle("commit", work, "--confirmed-by", self.lead)["order"][-1], wb.MANIFEST)
        record = helper.Project(self.root)
        entry = record.cycle_record(cycle)
        self.assertEqual([a["by"] for a in entry["approvals"] if a["checkpoint"] == "CP8"], [self.lead])
        self.assertEqual(entry["transfers"][0]["digest"], shown["digest"])

        # A second participant sees every answer and is asked only what is open.
        answers = helper.current_answers(record)
        self.assertEqual({(a["question"], a["by"], a["responseSource"]) for a in answers},
                         {("How do services exchange work?", self.lead, "scripted"),
                          ("How many calls arrive per second?", self.lead, "scripted")})
        self.assertEqual([p["id"] for p in helper.current_proposals(record)], [self.proposed])
        again = folder / "again"
        self.cycle("start", again, "--user", self.second, "--trigger", "test")
        self.assertEqual(helper.current_answers(helper.Project(again)), answers)
        offered = json.dumps([self.run_helper("question", "start", "--decision", "none", "--root", again, "--by", self.second),
                              self.run_helper("question", "next", "--root", again, "--include-non-blocking")])
        for answer in answers:
            self.assertNotIn(f'"{answer["id"]}"', offered)
        self.assertIn(f'"{applied["open"][0]}"', offered)

        # Work begun by another build stops, and the record stays as it was.
        state = helper.Project(again)
        entry = state.cycle_record(state.open_cycle())
        entry["buildId"] = "f" * 64
        state.save_cycle_record(entry)
        before = self.files(self.root)
        self.assertIn("original build", str(self.cycle("start", again, "--user", self.second, "--resume", ok=False)))
        self.assertEqual(self.files(self.root), before)


if __name__ == "__main__":
    unittest.main()
