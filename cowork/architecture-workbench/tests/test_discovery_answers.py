"""Regressions for issue #274: answers, sources, folders and transfers survive a discovery."""
from __future__ import annotations

import json
import re
import unittest

from support import TOOLS, ProjectCase, wb

WORKBENCH = TOOLS.parent


class DiscoveryCase(ProjectCase):
    """A synthetic test record with one open private working copy."""

    lead = "Test Architect"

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
        self.question("start")
        self.ask(qid)
        before = self.snapshot()
        for pos, extra in (("2", ()), ("3", ()), ("4", ()),
                           ("6", ("--text", "Use queues.", "--classification", "direct"))):
            with self.subTest(pos=pos):
                self.assertIn("--response-source", str(self.answer(qid, pos, None, *extra, ok=False)))
        self.assertEqual(self.snapshot(), before)
        self.answer(qid, "5", None)
        self.answer(qid, "2", "human")
        self.assertEqual(self.project.item(qid)["answerEvents"][-1]["responseSource"], "human")
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_skip_needs_no_response_type(self):
        qid, = self.technical()
        self.question("start")
        self.ask(qid)
        self.question("answer", "--id", qid, "--by", self.lead, "--skip")
        self.assertEqual(self.project.item(qid)["status"], "unknown-verify")
        self.assertIsNone(wb.proposal(self.project.item(qid)))

    def test_proposals_stay_open_and_create_nothing(self):
        cases = [("delegated", "2", ())] + [
            (source, "6", ("--text", "Use queues.", "--classification", kind, *extra))
            for source, kind, extra in (
                ("delegated", "direct", ()), ("scripted", "partial", ()), ("delegated", "new-information", ()),
                ("scripted", "assumption", ("--record-assumption",)), ("delegated", "out-of-scope", ()))]
        qids = self.technical(len(cases))
        levels = [t["level"] for t in self.project.items("TOP")]
        counts = {k: len(self.project.items(k)) for k in ("EVD", "ASM", "SRC")}
        for qid, (source, pos, extra) in zip(qids, cases):
            with self.subTest(source=source, extra=extra):
                result = self.answer(qid, pos, source, "--from-request", *extra)
                self.assertEqual((result["status"], result["proposal"]), ("unknown-verify", True))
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
        self.question("start")
        self.ask(qid)
        self.answer(qid, "3", "delegated")
        self.assertEqual(self.question("next")["ask"], [])
        other = "Casey Example"
        self.answer(qid, "3", "human", "--from-request", by=other)
        saved = self.project.item(qid)
        self.assertEqual((saved["status"], saved["answer"]["by"]), ("answered", other))
        self.assertEqual([e["responseSource"] for e in saved["answerEvents"]], ["delegated", "human"])
        self.assertIsNone(wb.proposal(saved))
        self.assertTrue(wb.answered(self.project, qid))
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def test_a_proposal_needs_a_named_person(self):
        qid, = self.technical()
        self.answer(qid, "2", "delegated", "--from-request", by="user", ok=False)
        self.assertEqual(self.project.item(qid)["status"], "open")

    def test_gates_accept_only_human_responses(self):
        for variant in ("source-inclusion", "demo"):
            qid = wb.add_item_with_rules(self.project, "Q", {
                "variant": variant, "title": f"Approve {variant}?", "whyItMatters": "Scope."})["id"]
            wb.mark_asked(self.project, qid)
            for source in ("delegated", "scripted"):
                with self.subTest(variant=variant, source=source):
                    before = self.snapshot()
                    self.assertIn("human", str(self.answer(qid, "2", source, ok=False)))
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
        self.question("start")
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
                        self.assertIn("--response-source", command)


if __name__ == "__main__":
    unittest.main()
