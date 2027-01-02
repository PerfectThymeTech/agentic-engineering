"""A summary before the upload, and pages that never contradict each other (#469)."""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from unittest import mock

import golden
import test_save_block as blocks  # The module only, so that its cases don't run twice.
from support import deliver_review, wb
from test_direct_upload import UploadCase, upload
from test_final_decisions import EarlyCase
from test_technology_decisions import DecisionCase, PERSON

TARGET = "Documents/tool-library/Architecture-drafts/C001"
LABELS = ["Your sources disagree", "Still open", "Decisions", "Required", "Next"]


def points(text):
    """The labelled paragraphs of a card or summary, in their order."""
    return [(label, value) for label, colon, value in (part.partition(": ") for part in text.split("\n\n")) if colon]


def listed(text):
    """The complete list of open points, one entry per label."""
    return {label: value.strip() for label, _, value in (part.partition(":") for part in text.split("\n\n"))}


class PageCase(DecisionCase):
    """An open cycle with a decision, to which each test adds what it needs."""

    def evidence(self, statement, who, date):
        source = next(s for s in self.work.items("SRC") if s["status"] == "included")
        return wb.add_item_with_rules(self.work, "EVD", {
            "sourceId": source["id"], "sourceType": source["type"], "sourceTitle": source["title"], "sourceDate": date,
            "speakerOrAuthor": who, "statement": statement, "statementType": "fact", "topics": ["TOP-business"],
            "confidence": "medium", "freshness": "current", "supersededBy": None, "conflictsWith": []})["id"]

    def conflict(self, role="Business owner"):
        pair = [self.evidence("A loan lasts 7 days.", "Library board", "2026-11-03"),
                self.evidence("Loans last 14 days.", "Henrik Solberg", "2026-12-18")]
        question = self.question("How long does a loan last?", role, variant="conflict")
        conflict = wb.add_item_with_rules(self.work, "CFL", {
            "topics": ["TOP-business"], "evidence": pair, "description": "Two loan periods.", "status": "open",
            "question": question, "resolution": None})["id"]
        self.work.item(question)["ref"] = conflict
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        return conflict, question

    def question(self, title, role="End-user representative", audience="customer", **extra):
        if extra.get("variant") == "conflict":
            extra = {}
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "It sets the reminders.",
            "audience": audience, "verifyWith": {"stakeholderRole": role, "targetMeeting": "TBD"},
            "forward": [{"label": label} for label in ("A", "B", "C")], **extra})["id"]

    def meet(self, date="2027-01-14", title="Planning meeting"):
        wb.set_meeting(self.work, date, title)
        self.fresh()

    def summary(self, *flags, ok=True):
        code, result = self.cli("question", "summary", "--root", str(self.work.root), *flags)
        self.assertEqual(code == 0, ok, result)
        return result

    def card(self, folder=TARGET):
        return self.summary("--upload-to", folder)["card"]


class OpenPoints(PageCase):
    def test_the_points_come_in_order_with_references_last(self):
        self.conflict()
        self.question("How do members find out that a tool is back?")
        dp = self.point()
        self.decide(dp)
        self.meet()
        text = listed(wb.open_points(self.work))
        self.assertEqual(list(text), LABELS)
        self.assertEqual(text["Your sources disagree"],
                         '- Library board, 2026-11-03: "A loan lasts 7 days." / Henrik Solberg, 2026-12-18: '
                         "\"Loans last 14 days.\" (Business owner can settle it)")
        self.assertIn("How do members find out that a tool is back? (End-user representative)", text["Still open"])
        self.assertNotIn("How long does a loan last?", wb.open_points(self.work), "a contradiction is named once")
        self.assertNotRegex(wb.open_points(self.work), r"\b[A-Z]{1,4}-\d{3}", "a person reads no IDs")
        self.assertEqual(text["Decisions"], "- Runtime: Power Automate (not accepted yet)")
        must = next(d for d in self.work.items("DRV") if d["priority"] == "must")
        self.assertIn(must["statement"].rstrip("."), text["Required"])
        self.assertEqual(text["Next"], "Planning meeting, 2027-01-14.")

    def test_each_state_of_a_decision_is_named(self):
        dp = self.point()
        self.assertIn("Runtime: not decided yet", wb.open_points(self.work))
        self.advise(dp, conditional=True, conditions=[self.fact(dp)])
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertIn("Runtime: Power Automate (provisional)", wb.open_points(self.work))

    def test_the_list_is_complete_and_what_blocks_a_decision_comes_first(self):
        for question in self.work.items("Q"):
            question.update(status="obsolete")
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        for number in range(5):
            self.question(f"Which rule applies to case {number}?")
        self.fact(self.point())
        text = listed(wb.open_points(self.work))["Still open"]
        self.assertTrue(text.startswith("- Who maintains it?"), text)
        self.assertEqual([text.count(f"case {n}?") for n in range(5)], [1] * 5)

    def test_nothing_open_has_no_list(self):
        for question in self.work.items("Q"):
            question.update(status="obsolete")
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.meet("TBD")
        text = listed(wb.open_points(self.work))
        self.assertFalse({"Still open", "Your sources disagree"} & set(text))
        self.assertEqual(text["Next"], "the date of the next meeting isn't known yet.")

    def test_it_depends_on_neither_the_date_nor_the_folder(self):
        self.conflict()
        before = wb.open_points(self.work)
        with mock.patch.object(wb, "today", return_value="2031-05-05"):
            self.assertEqual(wb.open_points(self.work), before)
        self.assertNotIn(str(self.tmp), before)
        self.assertNotIn(wb.today(), before)

    def test_it_works_without_an_open_cycle(self):
        self.assertIn("Required:\n- ", wb.open_points(self.project))


class UploadCard(PageCase):
    def test_the_card_has_the_summary_the_folder_and_two_choices(self):
        self.conflict()
        card = self.card()
        self.assertTrue(card["question"].startswith('Should Cowork upload cycle C001 to the folder "tool-library"? It brings '),
                        card["question"])
        self.assertTrue(card["message"].startswith(wb.short_summary(self.work)))
        self.assertEqual([label for label, _ in points(card["message"])], ["New", "Open", "Target", "Good to know"])
        self.assertIn(("Target", TARGET), points(card["message"]))
        self.assertIn("Cowork's own prompt shows only file names", card["message"])
        self.assertIn("doesn't save anything in the project record", card["descriptions"]["Upload"])
        self.assertEqual(card["options"], ["Upload", "Not now"])
        self.assertEqual(set(card["descriptions"]), {"Upload", "Not now"})

    def test_it_shows_the_state_of_now(self):
        self.assertNotIn("2027-01-14", self.summary("--upload-to", TARGET)["details"])
        self.meet()
        self.assertIn("Next: Planning meeting, 2027-01-14.", self.summary("--upload-to", TARGET)["details"])

    def test_a_round_that_ended_by_itself_gets_the_same_card(self):
        self.conflict()
        lead = self.question("Who runs it?", "Technical lead", "technical-lead")
        root = str(self.work.root)
        for argv in (("start", "--decision", "none"), ("card", "--id", lead, "--mark-asked", "--format", "native"),
                     ("answer", "--id", lead, "--by", PERSON, "--choice", "2", "--response-source", "human"),
                     ("stop", "--reason", "no-blocking-questions")):
            code, result = self.cli("question", argv[0], "--root", root, *argv[1:])
            self.assertEqual(code, 0, result)
        self.assertIsNone(self.summary()["decision"], "no Stop or Continue")
        self.fresh()
        self.assertIn("still open: 1 contradiction", self.card()["question"])

    def test_it_needs_an_open_cycle_and_a_folder(self):
        self.summary("--upload-to", " ", ok=False)
        self.assertNotEqual(self.cli("question", "summary", "--root", str(self.root), "--upload-to", TARGET)[0], 0)

    def test_stop_or_continue_names_the_contradiction_first_and_once(self):
        self.conflict()
        lead = [self.question(f"Which case is number {n}?", "Technical lead", "technical-lead") for n in range(6)]
        root = str(self.work.root)
        self.cli("question", "start", "--decision", "none", "--root", root)
        for ref in lead[:5]:
            self.cli("question", "card", "--root", root, "--id", ref, "--mark-asked", "--format", "native")
            self.cli("question", "answer", "--root", root, "--id", ref, "--by", PERSON, "--choice", "2",
                     "--response-source", "human")
        decision = self.summary()["decision"]
        self.assertIn("Also open: 1 contradiction", decision["question"])
        self.assertTrue(dict(points(decision["message"]))["Open"].startswith("your sources disagree on 1 point; "))
        self.assertNotIn("How long does a loan last?", decision["message"] + decision["details"])


class SameOnThePC(blocks.SaveMixin, UploadCase):
    def reviewed_work(self, user=PERSON):
        work = wb.Project(self.tmp / "cowork")
        wb.start_cycle(wb.Project(self.copy_tree("private-base")), work, user, None, False, False, False)
        work = wb.Project(work.root)
        pair = [e["id"] for e in work.items("EVD")][:2]
        question = wb.add_item_with_rules(work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "Which statement holds?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"},
            "forward": [{"label": label} for label in "ABC"]})["id"]
        wb.add_item_with_rules(work, "CFL", {"topics": ["TOP-business"], "evidence": pair, "description": "They differ.",
                                             "status": "open", "question": question, "resolution": None})
        wb.set_meeting(work, "2027-01-14", "Planning meeting")
        work = wb.Project(work.root)
        self.write_pages(work)
        deliver_review(work)
        self.shown, self.list = wb.short_summary(wb.Project(work.root)), wb.open_points(wb.Project(work.root))
        return work

    def test_an_import_on_another_day_shows_the_same_words(self):
        output, _ = self.handoff()
        upload(output, self.target())
        self.transfer("import", "--work", str(self.tmp / "pc"))
        with mock.patch.object(wb, "today", return_value="2031-05-05"):
            self.assertEqual(wb.short_summary(wb.Project(self.tmp / "pc")), self.shown)
            self.assertEqual(wb.open_points(wb.Project(self.tmp / "pc")), self.list)
        self.assertIn("your sources disagree on 1 point", self.shown)
        self.assertIn("2027-01-14", self.list)

    def test_the_terminal_shows_the_same_words_as_the_card(self):
        output, _ = self.handoff()
        card = wb.upload_card(wb.Project(self.tmp / "cowork"), TARGET)
        upload(output, self.target())
        code, text = self.save(self.project.root, "no", cycle="C001")
        self.assertNotEqual(code, 0)
        self.assertIn(self.shown, card["card"]["message"])
        self.assertEqual(card["details"], self.list)
        self.assertIn(f"{self.shown}\n\n{self.list}\n", text[:text.index(self.prompts[0])])


OWN_AGENDA = "# Agenda\n\n| # | Item | Minutes |\n| --- | --- | --- |\n| 1 | Loan period | 15 |\n"


class SavedPages(PageCase):
    """A cycle with a meeting pack that can be reviewed and saved."""

    def prepare(self):
        self.pack = wb.meeting_pack(self.work)
        self.fresh()
        wb.write_text(self.pack / "agenda.md", OWN_AGENDA)
        wb.write_text(self.pack / "slide-outline.md", "# Slides\n")

    def review(self):
        result = deliver_review(self.work)
        self.fresh()
        return result

    def page(self, name):
        path = self.work.path(name) if "/" in name else wb.latest_meeting_pack(self.work) / name
        return path.read_text("utf-8")

    def section(self, text, heading):
        found = re.search(rf"(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text)
        return found[1] if found else None

    @property
    def summary_page(self):
        return f"11-Cycle-History/{self.work.current_cycle()}/cycle-summary.md"

    def commit(self):
        cycle = self.work.current_cycle()
        wb.summarize_cycle(self.project, self.work)
        wb.commit_cycle(self.project, self.work, PERSON)
        self.project = self.work = wb.Project(self.root)
        return self.page(f"11-Cycle-History/{cycle}/cycle-summary.md")


class GeneratedPages(SavedPages):
    """The summary and the question sheet come from the registers alone."""

    def test_all_pages_of_a_saved_cycle_agree_after_late_changes(self):
        self.decide(self.point())
        conflict, _ = self.conflict()
        late = self.question("Who empties the box?")
        added = wb.add_item_with_rules(self.work, "SRC", {"type": "user", "title": "Lending rules",
                                       "location": "Lending rules, paper", "status": "proposed"})["id"]
        wb.record_approval(self.work, "CP1", PERSON, "exclude", [added])
        self.work.item(added)["status"] = "excluded"
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])
        unowned = self.question("Who may lend?")
        self.work.item(unowned)["verifyWith"] = {}
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.prepare()
        self.review()
        closed = next(f["id"] for f in self.work.items("F") if unowned in f["evidence"])
        self.assertIn(closed, self.page("agenda.md"))
        self.work.item(unowned)["verifyWith"] = {"stakeholderRole": "Library lead", "targetMeeting": "TBD"}
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        wb.apply_answer(self.work, late, 2, None, PERSON, from_request=True, response_source="human")
        self.assertIn(closed, self.review()["noLongerDetected"])
        wb.settle_findings(self.work)
        self.meet("2027-01-14", "Planning meeting")
        wb.render_handoff(self.work)
        summary = self.commit()
        pages = {name: self.page(name) for name in ("agenda.md", "question-sheet.md", "slide-outline.md", wb.BRIEF,
                                                    wb.CURRENT_STATUS, wb.START_HERE, wb.BACKLOG)}
        pages["summary"] = summary
        for name, text in pages.items():
            with self.subTest(name):
                for line in text.splitlines():
                    if closed in line:
                        self.assertIn("resolved", line)
                if name not in (wb.BACKLOG, wb.BRIEF):
                    self.assertIn("2027-01-14", text)
                self.assertNotIn("TBD", text)
        self.assertNotIn(late, pages["question-sheet.md"] + pages[wb.BACKLOG])
        self.assertIn("2027-01-14", next(l for l in pages[wb.BACKLOG].splitlines() if unowned in l))
        self.assertIn(conflict, self.section(summary, "Contradictions"))
        self.assertIn("Lending rules", self.section(summary, "New sources"))
        self.assertIn(f"CP1: exclude, by {PERSON}", self.section(summary, "Approvals"))
        self.assertIn(f"CP8: commit summary confirmed by {PERSON}", summary)
        self.assertEqual(self.section(summary, "Blocking findings").strip(), "None.")
        entry = self.work.cycle_record("C001")
        self.assertEqual(entry["inputs"]["newSources"], [added])
        manifest = self.work.require_manifest()
        checks = {c["id"]: c for c in manifest["onboarding"]["readinessChecks"]}
        self.assertEqual(checks["R12"]["result"], "pass")
        self.assertEqual(manifest["state"]["readiness"], wb.evaluate_readiness(self.work, manifest)["readiness"])

    def test_the_summary_separates_what_blocks_from_the_rest(self):
        self.prepare()
        wb.add_item_with_rules(self.work, "F", {
            "checkId": "CP-01", "type": "COVERAGE_GAP", "severity": "blocking", "dimension": "completeness",
            "description": "Nobody can sign in.", "evidence": [], "affectedArtifacts": [wb.BRIEF],
            "consequence": "The pilot can't start.", "suggestedRoute": "arch-options"})
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include the rules?",
                                                       "whyItMatters": "Test.", "ref": self.work.items("SRC")[0]["id"]})["id"]
        self.question("Who may lend?", None)
        wb.record_checks(self.work, wb.deterministic_checks(self.work))
        wb.render_handoff(self.work)
        text = self.page(self.summary_page)
        self.assertIn("Include the rules?", self.section(text, "Decisions needed"))
        self.assertIn(gate, self.section(text, "Decisions needed"))
        self.assertIn("The pilot can't start.", self.section(text, "Blocking findings"))
        self.assertNotIn("The pilot can't start.", self.section(text, "Other findings"))
        self.assertNotEqual(self.section(text, "Other findings").strip(), "")

    def test_the_summary_is_complete_without_own_text(self):
        self.decide(self.point())
        self.prepare()
        wb.render_handoff(self.work)
        text = self.page(self.summary_page)
        self.assertEqual(wb._authored_text(text).strip(), "")
        self.review()
        summary = self.commit()
        for line in ("# C001 - committed", f"CP8: commit summary confirmed by {PERSON}"):
            self.assertEqual(summary.count(line), 1, line)
        self.assertNotIn("not saved yet", summary)
        self.assertNotIn("Unresolved findings, not acceptance", summary)

    def test_the_question_sheet_is_for_the_people_who_are_asked(self):
        lead = self.question("Who maintains it?", "Technical lead", "technical-lead")
        mine = self.question("How do members find out?")
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include the rules?",
                                                       "whyItMatters": "Test.", "ref": self.work.items("SRC")[0]["id"]})["id"]
        self.prepare()
        wb.render_handoff(self.work)
        sheet = self.page("question-sheet.md")
        self.assertTrue(wb._authored_text(sheet).strip() == "" and "# Question sheet" in sheet)
        block = sheet.split("## For: End-user representative")[1].split("## For:")[0]
        self.assertRegex(block, rf"- \*\*How do members find out\?\*\*\n  - Why it matters: .*\n  - Options: A / B / C\n"
                                rf"  - Reference: {mine}")
        for hidden in (lead, gate, "asked live", "for the meeting", "mandatory", "open question"):
            self.assertNotIn(hidden, sheet)

    def test_a_person_s_text_below_a_generated_part_stays(self):
        self.prepare()
        note = "Please bring the paper binder.\r\n"
        (self.pack / "question-sheet.md").write_bytes(note.encode())
        wb.render_handoff(self.work)
        wb.render_handoff(self.work)
        self.assertEqual((self.pack / "question-sheet.md").read_bytes().decode().count(note), 1)

    def test_a_page_written_without_the_helper_is_replaced_and_not_kept_twice(self):
        self.prepare()
        written = f"{wb.HANDOFF_START}\n# Question sheet\n\n- Written by hand (Q-001)\n{wb.HANDOFF_END}\n"
        wb.write_text(self.pack / "question-sheet.md", written)
        wb.write_text(self.work.path(self.summary_page), written)
        self.assertEqual([p for p in wb.lint_tree(self.work, before_review=True)["problems"] if "sheet" in p], [])
        wb.render_handoff(self.work)
        for name in ("question-sheet.md", self.summary_page):
            self.assertNotIn("Written by hand", self.page(name))
            self.assertEqual(self.page(name).count(wb.HANDOFF_START), 1)

    def test_a_finding_in_own_text_is_reported_with_its_line(self):
        self.prepare()
        self.question("Who may lend?", None)
        wb.record_checks(self.work, wb.deterministic_checks(self.work))
        wb.render_handoff(self.work)
        self.assertTrue(wb.check_handoff(self.work)["ok"], wb.check_handoff(self.work))
        line = "| Item 6 | " + "Bring the paper binder. " * 8 + "See [F-001](#finding) and F-002. |"
        for path in (self.pack / "agenda.md", self.pack / "slide-outline.md", self.work.path(wb.BRIEF)):
            with self.subTest(path.name):
                before = path.read_bytes()
                path.write_bytes(before + f"\r\n{line}\r\n{line}\r\n".encode())
                rel = path.relative_to(self.work.root).as_posix()
                lines = [n for n, text in enumerate(path.read_text("utf-8").splitlines(), 1) if text == line]
                problems = [p for p in wb.check_handoff(self.work)["problems"]
                            if p.startswith(rel + ":") and "own text names a finding" in p]
                self.assertEqual(len(problems), 2, problems)
                for number, problem in zip(lines, problems):
                    self.assertTrue(problem.startswith(f"{rel}:{number}:"), problem)
                    self.assertIn("F-001, F-002", problem)
                path.write_bytes(before)

    def test_backlog_keeps_the_target_meeting_separate_from_a_deferral(self):
        self.meet()
        for title, date, until, target in (("Who may lend?", "2027-02-01", None, "2027-02-01"),
                                           ("Who may borrow?", "TBD", None, "2027-01-14"),
                                           ("Who may renew?", "2027-02-01", "2027-01-20", "2027-02-01"),
                                           ("Who may collect?", "TBD", "C002", "2027-01-14")):
            with self.subTest(date=date, until=until):
                ref = self.question(title, verifyWith={"stakeholderRole": "Business owner", "targetMeeting": date})
                if until:
                    self.work.item(ref)["status"] = "unknown-verify"
                    wb.defer_question(self.work, ref, "Tom Becker", until, PERSON)
                row = next(line for line in wb.render_backlog(self.work).splitlines() if line.startswith(f"| {ref} |"))
                cells = [cell.strip() for cell in row.split("|")[1:-1]]
                self.assertEqual(cells[-1], target)
                self.assertEqual(cells[3], f"deferred: Tom Becker by {until}" if until else "not asked yet")


class ContextSummary(SavedPages):
    def test_it_shows_the_registers(self):
        conflict, _ = self.conflict()
        old = self.evidence("Tools are listed on paper.", "Library board", "2026-10-01")
        self.work.item(old).update(freshness="superseded", supersededBy=self.work.items("EVD")[0]["id"])
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        code, result = self.cli("render", "context-summary", "--root", str(self.work.root))
        self.assertEqual((code, result["written"]), (0, [wb.CONTEXT_SUMMARY]), result)
        text = self.page(wb.CONTEXT_SUMMARY)
        items = self.work.items("EVD")
        self.assertIn(f"{len(self.work.items('SRC'))} sources, {len(items)} statements, 1 of them replaced", text)
        self.assertIn("changes in this page are overwritten", text)
        business = self.section(text, "What we know")
        self.assertIn("### Business context", business)
        self.assertRegex(business, r"- A loan lasts 7 days\. \(Library board, 2026-11-03; medium confidence; EVD-\d+\)")
        self.assertNotIn("Tools are listed on paper.", business)
        self.assertIn("Tools are listed on paper.", self.section(text, "Replaced statements"))
        self.assertIn(conflict, self.section(text, "Contradictions"))
        self.assertIsNotNone(self.section(text, "Topics with little evidence"))
        for source in self.work.items("SRC"):
            self.assertIn(source["id"], self.section(text, "Sources"))
        self.assertNotIn(wb.today(), text)

    def test_it_is_refreshed_after_the_last_review_and_replaces_an_earlier_one(self):
        self.prepare()
        self.work.path(wb.CONTEXT_SUMMARY).write_text("# Context summary\n\n3 sources, 17 items.\n", "utf-8")
        for _ in range(3):
            self.review()
        path = self.work.path(wb.CONTEXT_SUMMARY)
        self.assertNotIn("17 items", path.read_text("utf-8"))
        current = path.read_bytes()
        path.write_text("# Context summary\n\nOld.\n", "utf-8")
        self.assertIn(wb.CONTEXT_SUMMARY, " ".join(wb.check_handoff(self.work)["problems"]))
        self.assertEqual(wb.render_handoff(self.work)["written"], [wb.CONTEXT_SUMMARY])
        self.assertEqual(path.read_bytes(), current)
        self.assertEqual(wb.review_changes(self.work), [])

    def test_a_new_project_says_that_there_is_nothing_yet(self):
        new = golden.build("bike-library", self.tmp / "new", "onboarded")
        self.assertIn("No evidence collected yet.", (new / wb.CONTEXT_SUMMARY).read_text("utf-8"))


class SmallContradictions(PageCase):
    def test_a_skipped_question_is_named(self):
        root = str(self.work.root)
        asked = [self.question(f"Who does part {n}?", "Technical lead", "technical-lead") for n in range(2)]
        self.cli("question", "start", "--decision", "none", "--root", root)
        for ref, reply in zip(asked, (("--choice", "2", "--response-source", "human"), ("--skip",))):
            self.cli("question", "card", "--root", root, "--id", ref, "--mark-asked", "--format", "native")
            code, result = self.cli("question", "answer", "--root", root, "--id", ref, "--by", PERSON, *reply)
            self.assertEqual(code, 0, result)
        code, budget = self.cli("question", "stop", "--root", root, "--reason", "no-blocking-questions")
        self.assertEqual(code, 0, budget)
        self.assertIn("no further question could be asked now", budget["statement"])
        self.assertIn("1 skipped question stays open.", budget["statement"])

    def test_no_page_asks_to_check_a_workspace_that_nobody_set_up(self):
        manifest = self.work.require_manifest()
        for name, expected in ((None, "not-applicable"), ("Tool library", "exception")):
            with self.subTest(name):
                manifest["locations"]["workspace"] = name
                self.work.save_manifest(manifest)
                checks = {c["id"]: c for c in wb.evaluate_readiness(self.work, manifest)["checks"]}
                self.assertEqual(checks["R8"]["result"], expected)
                for page in (wb.render_start_here(self.work), wb.render_current_status(self.work)):
                    self.assertEqual("Workspace" in page, bool(name))

    def test_the_meeting_result_says_that_nothing_is_saved_yet(self):
        code, result = self.cli("meeting", "--root", str(self.work.root), "--date", "2027-01-14")
        self.assertEqual(code, 0, result)
        self.assertIn("not yet in the project record", result["saveStatus"])

    def test_meeting_details_require_an_open_cycle(self):
        code, result = self.cli("meeting", "--root", str(self.root), "--details", "10:00, room 4")
        self.assertNotEqual(code, 0, result)
        self.assertIn("date, title or details only in an open cycle", str(result))

    def test_takeover_rejects_invalid_meeting_details(self):
        metadata = wb.meeting_pack(self.work) / "meeting.json"
        meeting = wb.read_json(metadata)
        manifest = self.work.require_manifest()
        manifest["state"]["nextMeeting"] = None
        for details in ("10:00\nRoom 4", []):
            with self.subTest(details=details):
                wb.write_json(metadata, {**meeting, "details": details})
                with self.assertRaisesRegex(wb.WorkbenchError, r"meeting\.json: meeting details must be one line"):
                    wb._take_over_meeting(self.work, manifest)
                self.assertIsNone(manifest["state"]["nextMeeting"])

    def test_time_and_place_stand_on_the_agenda_until_the_day_changes(self):
        """#693"""
        root, details = str(self.work.root), "10:00 to 11:30, room 4, no longer because of the shift change"
        self.assertEqual(self.cli("meeting", "--root", root, "--date", "2027-01-14", "--details", details)[0], 0)
        self.fresh()
        pack = wb.meeting_pack(self.work)
        for name in wb.HANDOFF_MEETING_PAGES:
            wb.write_text(pack / name, "# Page\n")
        wb.render_handoff(self.work)
        self.assertIn(f"2027-01-14 - {details}", (pack / "agenda.md").read_text("utf-8"))
        manifest = self.work.require_manifest()  # A draft carries the meeting only in its pack.
        manifest["state"]["nextMeeting"] = None
        wb._take_over_meeting(self.work, manifest)
        self.assertEqual(manifest["state"]["nextMeeting"]["details"], details)
        self.assertEqual(self.cli("meeting", "--root", root, "--date", "2027-01-21")[0], 0)
        self.fresh()
        self.assertNotIn("details", wb._meeting(self.work))


DATAVERSE = "Azure SQL is ruled out; standalone Dataverse needs a licence beyond Microsoft 365 ({})."


class CitedSources(SavedPages):
    """A sentence that names a product is only as good as the evidence it cites (EV-06)."""

    def setUp(self):
        super().setUp()
        self.automate = self.evidence("Power Automate is part of the Microsoft 365 licence.", "Licence page", "2026-12-01")
        self.work.item(self.automate)["quote"] = "Power Automate for Microsoft 365. Azure SQL Database is billed apart."
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])

    def hits(self):
        self.fresh()
        return [f for f in wb.deterministic_checks(self.work) if f["checkId"] == "EV-06" and f["severity"] == "major"]

    def write_brief(self, *sentences):
        path = self.work.path(wb.BRIEF)
        text = path.read_text("utf-8")
        heading = "## 4. Solution strategy\n"
        self.assertIn(heading, text)
        self.before = getattr(self, "before", text)
        wb.write_text(path, self.before.replace(heading, heading + "\n" + "\n".join(sentences) + "\n"))

    def test_the_sentence_of_the_live_test_is_reported(self):
        self.write_brief("The choice follows from the facts. " + DATAVERSE.format(self.automate))
        found = self.hits()
        self.assertEqual(len(found), 1, found)
        self.assertEqual((found[0]["evidence"], found[0]["affectedArtifacts"], found[0]["type"]),
                         ([self.automate], [wb.BRIEF], "MISSING_EVIDENCE"))
        self.assertIn("Dataverse", found[0]["description"])
        self.assertIn("standalone Dataverse needs a licence", found[0]["description"])
        self.assertNotIn("Azure SQL,", found[0]["description"], "the quoted text names it")

    def test_what_the_evidence_says_is_not_reported(self):
        copilot = self.evidence("Staff have M365 Copilot and use SharePoint list items.", "Kim Berg", "2026-12-02")
        for sentence in (f"Power Automate is included ({self.automate}).", f"Microsoft 365 Copilot is there ({copilot}).",
                         f"They keep SharePoint lists ({copilot}).", "Dataverse might need a licence.",
                         f"Dataverse is open. Staff know the office ({copilot}).",
                         f"The team works without AI ({copilot})."):
            with self.subTest(sentence):
                self.write_brief(sentence)
                self.assertEqual(self.hits(), [])

    def test_wrapped_citations_respect_markdown_boundaries(self):
        citation = f"({self.automate})"
        for statement, found in ((f"Dataverse needs a licence\n{citation}.", True),
                                 (f"- Dataverse needs a licence.\n  {citation}", True),
                                 (f"> Dataverse needs a licence\n> {citation}.", True),
                                 (f"Dataverse needs a licence\n\n{citation}.", False),
                                 (f"> Dataverse needs a licence\n>\n> {citation}.", False),
                                 (f"- Dataverse needs a licence\n- {citation}.", False),
                                 (f"1. Dataverse needs a licence\n2. {citation}.", False),
                                 (f"### Dataverse notes\n{citation}.", False),
                                 (f"| Dataverse | Licence |\n| Source | {citation} |", False)):
            with self.subTest(statement=statement):
                self.write_brief(statement)
                self.assertEqual([hit["affectedArtifacts"] for hit in self.hits()], [[wb.BRIEF]] if found else [])

    def test_each_place_has_its_own_finding(self):
        dp = self.point()
        option = self.work.item(dp)["options"][1]
        self.work.item(option)["disadvantages"] = [f"Dataverse needs a licence\n({self.automate})."]
        self.work.save_register(wb.PREFIX_REGISTER["OPT"])
        wb.write_text(self.work.path(wb.BRIEF), self.work.path(wb.BRIEF).read_text("utf-8").replace(
            "## 1.", f"{DATAVERSE.format(self.automate)}\n\nDataverse is slow ({self.automate}).\n\n## 1.", 1))
        code, result = self.decide(dp, 0, f"Why: Dataverse costs more\n({self.automate}).\n\nThis would change it: nothing.")
        self.assertEqual(code, 0, result)
        wb.render_handoff(self.work)
        places = {tuple(f["affectedArtifacts"]): f for f in self.hits()}
        self.assertEqual(set(places), {(option,), (dp,), (wb.BRIEF,)})
        self.assertEqual(len(self.hits()), 3, "two sentences with the same evidence in one place are one finding")
        candidate = wb._candidate_id(places[(option,)])
        wb.record_checks(self.work, wb.deterministic_checks(self.work), [f"{candidate}=Checked on the page"])
        kept = [f["affectedArtifacts"] for f in self.work.items("F") if f["checkId"] == "EV-06" and f["severity"] == "major"]
        self.assertCountEqual(kept, [[dp], [wb.BRIEF]])

    def test_generated_lines_and_earlier_text_are_not_read(self):
        self.write_brief(DATAVERSE.format(self.automate))
        self.assertEqual(self.decide(self.point())[0], 0)
        wb.render_handoff(self.work)
        brief = self.work.path(wb.BRIEF).read_text("utf-8")
        self.assertIn(wb.EARLIER, brief)
        self.assertIn("Dataverse", brief)
        self.assertEqual(self.hits(), [])

    def test_a_corrected_sentence_settles_the_finding(self):
        self.decide(self.point())
        path = self.work.path(wb.BRIEF)
        text = path.read_text("utf-8")
        wb.write_text(path, text.replace("## 3.", f"Dataverse needs a licence ({self.automate}).\n\n## 3.", 1))
        self.prepare()
        self.review()
        fid = next(f["id"] for f in self.work.items("F") if f["checkId"] == "EV-06" and f["affectedArtifacts"] == [wb.BRIEF])
        wb.write_text(path, path.read_text("utf-8").replace(f"Dataverse needs a licence ({self.automate}).",
                                                            "To check: whether Dataverse needs a licence."))
        self.assertIn(fid, self.review()["noLongerDetected"])
        self.assertIn(fid, wb.settle_findings(self.work)["autoResolved"])


IDENTIFIER = re.compile(r"\b(?:TOP|SRC|EVD|CFL|DRV|QAS|DP|OPT|ADR|COMP|DIA|Q|F)-\d{3,}\b|\bCP\d\b")


def status_rows(project):
    """The table of what is open: one tuple of cells per row."""
    part = wb.render_current_status(project).split("## What is open")[1].split("\n## ")[0]
    rows = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]] for line in part.splitlines() if line.startswith("|")]
    return rows[2:], part


class PlainWords(SavedPages):
    def test_the_first_pages_name_no_mode_maturity_or_check(self):
        for page in (wb.render_start_here(self.work), wb.render_current_status(self.work)):
            self.assertNotRegex(page, r"Maturity|Mode:|Readiness:|\(R\d+\)")

    def test_the_question_sheet_names_both_people_of_a_contradiction(self):
        conflict, question = self.conflict()
        item = self.work.item(question)
        item.update(wb.normalize_question({**item, "variant": "conflict"}))
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.prepare()
        wb.render_handoff(self.work)
        sheet = self.page("question-sheet.md")
        self.assertIn('  - Options: Library board, 2026-11-03: "A loan lasts 7 days." / '
                      'Henrik Solberg, 2026-12-18: "Loans last 14 days." / ', sheet)
        self.assertNotIn("Source A", sheet)
        self.assertNotIn("What we heard differently", sheet, "the question says it")
        self.work.item(question)["ref"] = None
        self.work.item(conflict)["question"] = None
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.work.save_register(wb.PREFIX_REGISTER["CFL"])
        wb.render_handoff(self.work)
        sheet = self.page("question-sheet.md")
        self.assertIn("  - Options: A / B / C\n", sheet, "no statements: only the labels")
        self.assertIn("What we heard differently", sheet, "no question settles it")

    def test_the_option_page_does_not_ask_for_evidence(self):
        dp = self.point()
        for option in self.work.item(dp)["options"]:
            self.work.item(option).update(summary="A list with a flow.", evidenceNeeded=["Licence price"])
        self.work.save_register(wb.PREFIX_REGISTER["OPT"])
        self.assertEqual(self.decide(dp)[0], 0)
        wb.render_handoff(self.work)
        page = self.page(self.work.item(dp)["file"])
        self.assertIn("- summary: A list with a flow.", page)
        self.assertNotIn("Licence price", page)

    def add_finding(self, severity, description, **extra):
        return wb.add_item_with_rules(self.work, "F", {
            "checkId": "CP-01", "type": "COVERAGE_GAP", "severity": severity, "dimension": "completeness",
            "description": description, "evidence": [], "affectedArtifacts": [wb.BRIEF], "consequence": "The pilot waits.",
            "suggestedRoute": "arch-options", **extra})["id"]

    def test_the_status_page_says_what_is_open_who_can_settle_it_and_what_it_means(self):
        conflict, settles = self.conflict()
        blocking = self.add_finding("blocking", "Nobody can sign in.")
        major = self.add_finding("major", "Nobody owns the backup.", owner="Kim Berg")
        gate = wb.add_item_with_rules(self.work, "Q", {"variant": "source-inclusion", "title": "Include the rules?",
                                                       "whyItMatters": "They set the loan period.",
                                                       "ref": self.work.items("SRC")[0]["id"]})["id"]
        rows, part = status_rows(self.work)
        owner = self.work.require_manifest()["people"]["primaryOwner"]
        self.assertEqual([row[3] for row in rows], [
            f"{conflict}, {settles}, [both statements](../01-Evidence/context-summary.md#contradictions)",
            f"{gate}, CP1", f"{blocking}, CP6", major])
        self.assertNotIn("A loan lasts 7 days.", part)
        self.assertIn("A loan lasts 7 days.", wb.render_context_summary(self.work))
        self.assertEqual([row[1] for row in rows], ["Business owner", "Project owner", owner, "Kim Berg"])
        self.assertEqual([row[2] for row in rows[1:]], ["They set the loan period.", "The pilot waits.", "The pilot waits."])
        for row in rows:
            self.assertTrue(all(row), row)
            self.assertNotRegex(" ".join(row[:3]), IDENTIFIER)
        self.assertRegex(part, r"1 question is open: see the \[backlog\]\(")

    def test_one_line_each_without_losing_what_blocks(self):
        conflict, settles = self.conflict()
        blocking = self.add_finding("blocking", "Nobody can sign in.")
        dp = self.point()
        question = self.fact(dp)
        source = wb._add_item(self.work, "SRC", {
            "type": "web-public", "title": "Limits", "location": "https://learn.microsoft.com/x/limits",
            "status": "included", "includedBy": {"by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})
        product = wb._add_item(self.work, "EVD", {
            "sourceId": source, "sourceType": "web-public", "sourceDate": "2026-12-31", "speakerOrAuthor": None,
            "statement": "Whether the list can hold 90 days", "statementType": "fact", "topics": ["TOP-business"],
            "confidence": "medium", "freshness": "current", "supersededBy": None, "conflictsWith": [], "research": {
                "publisher": "Microsoft", "consulted": "2026-12-31", "scope": "size of a list", "conclusion": "unresolved",
                "limitations": "The page names no limit."}})
        self.advise(dp, conditional=True, conditions=[question, product])
        self.assertEqual(self.decide(dp)[0], 0)
        self.prepare()
        wb.render_handoff(self.work)
        wb.render_all(self.work)
        pages = {path.relative_to(self.work.root).as_posix(): path.read_text("utf-8") for path in self.work.root.rglob("*.md")}
        for rel, text in pages.items():
            with self.subTest(rel):
                self.assertNotRegex(text, r"\bNone\b(?!\.| yet\.)")
        agenda = self.page("agenda.md")
        for ref in (conflict, settles, blocking, question, product):
            self.assertIn(ref, agenda)
        sheet = self.page("question-sheet.md")
        for ref in (settles, question):
            self.assertIn(f"Reference: {ref}", sheet)
        self.assertNotIn("Two sources disagree", sheet)
        short = [agenda, self.page(self.summary_page), pages[wb.BRIEF], pages[wb.CURRENT_STATUS]]
        for text in short:
            self.assertEqual(len(re.findall(r"(?m)^.*Two sources disagree: How long does a loan last\?.*$", text)), 1, text)
            self.assertNotIn("A loan lasts 7 days.", text)
            self.assertNotIn("Deciding facts", text)
        self.assertIn("The page names no limit.", pages[wb.CONTEXT_SUMMARY])

    def test_the_brief_does_not_deny_a_view_that_it_lists(self):
        self.prepare()
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8") + "\nNo context view is drawn yet.\n")
        wb.render_handoff(self.work)

        def denied():
            return [p for p in wb.check_handoff(self.work)["problems"] if "no context view" in p]

        self.assertEqual(denied(), [])
        wb._add_item(self.work, "DIA", {"type": "c4-context", "source": "04-Diagrams/context.mmd", "title": "Context",
                                        "provisional": True, "cycle": "C001", "elements": []})
        self.assertEqual(len(denied()), 1)

    def test_a_page_without_open_points_says_so(self):
        rows, part = status_rows(self.work)
        self.assertEqual(rows, [])
        self.assertIn("Nothing waits for a decision.", part)

    def test_no_text_of_the_checks_starts_with_an_id_or_uses_the_old_words(self):
        self.point()
        self.question("Who may lend?")
        self.conflict()
        self.prepare()
        broken = {"DRV": {"sourceRefs": []}, "QAS": {"sourceRefs": []}, "DP": {"criteria": []},
                  "Q": {"verifyWith": {}}, "EVD": {"statement": "Contoso Zebra said it."}}
        for conflict in self.work.items("CFL"):
            conflict["question"] = None
        for prefix, change in broken.items():
            self.work.items(prefix)[-1].update(change)
        wb.add_item_with_rules(self.work, "COMP", {"name": "Booking list", "kind": "container", "status": "proposed"})
        found = wb.deterministic_checks(self.work)
        self.assertGreaterEqual({f["checkId"] for f in found},
                                {"EV-01", "EV-04", "EV-05", "EV-06", "CV-01", "DQ-01", "QQ-01"})
        for finding in found:
            with self.subTest(finding["checkId"]):
                self.assertRegex(finding["description"], r"^The \w+[^']*'.+' \(|^The record of cycle|^The brief")
                self.assertNotRegex(finding["description"] + finding["consequence"],
                                    r"(?i)traces to|must-driver|\bCP\d|no component or ADR|stakeholderRole")

    def test_known_findings_get_the_new_words_but_not_after_a_decision(self):
        unowned, decided = self.question("Who may lend?"), self.question("Who may borrow?")
        for ref in (unowned, decided):
            self.work.item(ref)["verifyWith"] = {}
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        wb.record_checks(self.work, wb.deterministic_checks(self.work))
        ids = {f["evidence"][0]: f["id"] for f in self.work.items("F") if f["checkId"] == "QQ-01"}
        for ref in ids.values():
            self.work.item(ref)["description"] = "Q has no stakeholderRole."
        self.work.item(ids[decided])["disposition"] = "accepted-risk"
        result = wb.record_checks(self.work, wb.deterministic_checks(self.work))
        self.assertEqual(result["created"], [])
        self.assertIn("The question 'Who may lend?'", self.work.item(ids[unowned])["description"])
        self.assertEqual(self.work.item(ids[decided])["description"], "Q has no stakeholderRole.")
        self.assertEqual(self.work.item(ids[decided])["disposition"], "accepted-risk")

    def test_readiness_notes_are_sentences(self):
        manifest = self.work.require_manifest()
        manifest["people"]["secondaryOwner"] = None
        manifest["onboarding"]["attestations"] = {}
        manifest["state"]["nextMeeting"] = {"date": "TBD", "title": None}
        notes = [c["note"] for c in wb.evaluate_readiness(self.work, manifest)["checks"] if c["note"]]
        self.assertGreater(len(notes), 3)
        for note in notes:
            self.assertRegex(note, r"^[A-Z].*\.$")


class NoSolutionYet(EarlyCase):
    """A mandatory requirement without a part of the solution matters only once somebody designs parts (CV-01)."""
    LINE = "The parts of the solution haven't been designed yet; 2 mandatory requirements wait for that."

    def setUp(self):
        super().setUp()
        for text in ("Member data is deleted after 12 months.", "Petrol tools need a briefing."):
            wb.add_item_with_rules(self.work, "DRV", {
                "type": "constraint", "statement": text, "priority": "must", "status": "confirmed",
                "topics": ["TOP-business"], "sourceRefs": ["EVD-001"]})
        for driver in self.work.items("DRV")[:-2]:
            driver["priority"] = "should"
        self.work.save_register(wb.PREFIX_REGISTER["DRV"])
        for name, kind in (("Member", "person"), ("Mailbox", "external-system"), ("Lending", "software-system")):
            wb.add_item_with_rules(self.work, "COMP", {"name": name, "kind": kind, "status": "proposed"})

    def uncovered(self):
        self.fresh()
        return [f for f in wb.deterministic_checks(self.work) if f["checkId"] == "CV-01"]

    def status(self):
        return wb.render_current_status(self.work)

    def test_a_first_conversation_has_neither_findings_nor_the_line(self):
        self.assertEqual(self.uncovered(), [])
        self.assertNotIn("haven't been designed yet", self.status())

    def test_a_final_technology_decision_without_parts_gives_one_line(self):
        dp = self.add(self.item([self.answered_fact()]))
        self.assertEqual(self.uncovered(), [])
        self.assertEqual(self.status().count(self.LINE), 1)
        self.accept(dp)
        self.assertEqual(self.uncovered(), [])
        self.assertEqual(self.status().count(self.LINE), 1)

    def test_a_designed_part_brings_the_findings_back(self):
        self.add(self.item([self.answered_fact()]))
        wb.add_item_with_rules(self.work, "COMP", {"name": "Booking list", "kind": "container", "status": "proposed"})
        self.assertEqual(len(self.uncovered()), 2)
        self.assertIn("The requirement 'Petrol tools need a briefing.'", self.uncovered()[1]["description"])
        self.assertNotIn("haven't been designed yet", self.status())

    def test_an_old_finding_of_a_saved_project_is_settled_in_the_next_cycle(self):
        self.save()
        driver = self.project.items("DRV")[-1]["id"]
        wb._add_item(self.project, "F", {
            "checkId": "CV-01", "type": "COVERAGE_GAP", "severity": "major", "dimension": "coverage",
            "description": f"Must-driver {driver} traces to no component or ADR.", "evidence": [driver],
            "affectedArtifacts": [driver], "consequence": "A mandatory requirement has no architectural response.",
            "suggestedRoute": "arch-options", "suggestedQuestion": None, "origin": "deterministic", "cycle": "C001",
            "disposition": "open", "dispositionBy": None, "dispositionNote": None, "firstSeen": "C001",
            "lastSeen": "C001"}, "C001")
        self.project.save_register(wb.PREFIX_REGISTER["F"])
        old = self.project.items("F")[-1]["id"]
        wb.start_cycle(self.project, self.work, PERSON, "test", False, False, False)
        self.fresh()
        pack = wb.meeting_pack(self.work)
        wb.write_text(pack / "agenda.md", OWN_AGENDA)
        wb.write_text(pack / "slide-outline.md", "# Slides\n")
        self.assertIn(old, deliver_review(self.work)["findings"])
        self.assertIn(old, deliver_review(self.work)["noLongerDetected"])
        self.assertIn(old, wb.settle_findings(self.work)["autoResolved"])
        wb.render_handoff(self.work)
        wb.summarize_cycle(self.project, self.work)
        wb.commit_cycle(self.project, self.work, PERSON)
        self.assertEqual(wb.Project(self.root).item(old)["disposition"], "resolved")


class SourceLocation(unittest.TestCase):
    def test_a_long_location_without_an_extension_is_checked_at_once(self):
        code = "import workbench as wb; print([wb.is_project_path(text) for text in ('a/' * 5000, 'a/b.' * 2000 + ' ')])"
        done = subprocess.run([sys.executable, "-c", code], cwd=golden.WORKBENCH_ROOT / "tools", capture_output=True,
                              text=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "[False, False]"), done.stderr)

    def test_the_same_texts_are_project_paths_as_before(self):
        for text, expected in (("01-Evidence/sources/notes.md", True), ("01-Evidence\\sources\\notes.md", True),
                               ("sources//my notes (2).final.docx", True), ("notes.md", False), ("Notes/today", False),
                               ("https://example.com/a/b.html", False), ("C:/project/notes.md", False),
                               ("/etc/notes.md", False), ("../other/notes.md", False), ("Teams: #arch/notes.md", False),
                               ("my folder/notes.md", False), ("folder/my notes.md", True), ("a/b.toolongending", False),
                               ("", False)):
            with self.subTest(text):
                self.assertEqual(wb.is_project_path(text), expected)


class SkillTexts(unittest.TestCase):
    ROOT = golden.WORKBENCH_ROOT / "skills"

    def words(self, name):
        return " ".join((self.ROOT / name).read_text("utf-8").split())

    def test_no_text_asks_to_write_a_generated_page(self):
        self.assertEqual([p.name for p in self.ROOT.rglob("*.template.md") if p.name.startswith(
            ("cycle-summary", "question-sheet", "context-summary"))], [])
        every = {p.relative_to(self.ROOT).as_posix(): " ".join(p.read_text("utf-8").split()) for p in self.ROOT.rglob("*.md")}
        for pattern in (r"(?i)cycle summary draft", r"(?i)complete it with the review outcome", r"(?i)repeat its status",
                        r"Checkpoints waiting", r"At the end, Cowork uploads", r"(?i)must-driver"):
            self.assertEqual([name for name, text in every.items() if re.search(pattern, text)], [], pattern)
        marks = [name for name, text in every.items() if wb.HANDOFF_START in text and wb.HANDOFF_END in text]
        self.assertEqual(marks, [])

    def test_no_text_offers_a_way_without_the_helper(self):
        """#642: Cowork took it when `cycle start` asked for something, and skipped every question and approval."""
        every = {p.relative_to(self.ROOT).as_posix(): " ".join(p.read_text("utf-8").split()) for p in self.ROOT.rglob("*.md")}
        for pattern in (r"can't run Python", r"(?i)manual drafts?\b", r"(?i)without (the |a )?(helper|python)\b", r"\bA8\b",
                        r"helper (is unavailable|can't run)", r"(?i)with helper access", r"cycle stage", r"cycle preflight"):
            self.assertEqual([name for name, text in every.items() if re.search(pattern, text)], [], pattern)
        rule = "Never write registers, cycle files or a draft by hand"
        self.assertEqual([name for name, text in every.items() if rule in text], ["arch-orchestrator/SKILL.md"])
        start = every["arch-orchestrator/SKILL.md"].split("2. **Lock and start the cycle**")[1].split("3. **Collect")[0]
        self.assertIn("also if you work on a downloaded copy", start)

    def test_the_step_before_the_upload_shows_the_returned_card(self):
        step = self.words("arch-orchestrator/commit-modes.md").split("3. **Ask on a card.**")[1].split("4. **Upload.**")[0]
        self.assertRegex(step, r'Directly before each upload of a cycle, show the card from `question summary --root <work> '
                               r'--upload-to "<full target folder>"`: post its `message` directly above it, both unchanged')

    def test_the_reviewer_compares_cited_statements(self):
        self.assertIn("| EV-07 |", self.words("arch-review/review-checklist.md"))
        self.assertIn("EV-07", self.words("arch-review/SKILL.md"))

    def test_the_lists_are_nested(self):
        clarify = (self.ROOT / "arch-clarify/SKILL.md").read_text("utf-8")
        self.assertIn("\n   - **Who answered:**", clarify)
        self.assertIn("\n   Add items with `workbench.py add", (self.ROOT / "arch-context/SKILL.md").read_text("utf-8"))


class IndependentReview(CitedSources):
    """Defects that the review of the implementation found."""
    test_the_sentence_of_the_live_test_is_reported = test_what_the_evidence_says_is_not_reported = None
    test_each_place_has_its_own_finding = test_generated_lines_and_earlier_text_are_not_read = None
    test_a_corrected_sentence_settles_the_finding = test_wrapped_citations_respect_markdown_boundaries = None

    def rule(self, **extra):
        return self.point(names=("Keep 12 months", "Keep 24 months", "Keep for ever"), kind="rule", title="Retention", **extra)

    def test_a_record_and_a_rule_that_wait_for_a_person_are_named(self):
        dp = self.point()
        self.decide(dp)
        adr = self.adr(dp)
        rule = self.rule()
        self.prepare()
        wb.render_handoff(self.work)
        due = self.section(self.page(self.summary_page), "Decisions needed")
        rows, part = status_rows(self.work)
        self.assertNotIn("Nothing waits", part)
        for ref, name in ((adr, "CP5"), (rule, "CP3")):
            with self.subTest(name):
                self.assertRegex(due, rf"\({ref}, {name}\)")
                self.assertIn(f"{ref}, {name}", [row[3] for row in rows])
        self.assertIn(self.work.require_manifest()["people"]["deciders"][0], next(r[1] for r in rows if adr in r[3]))
        wb.accept_adr(self.work, adr, PERSON)
        self.assertNotIn(adr, " ".join(row[3] for row in status_rows(self.work)[0]))

    def test_a_decision_that_waits_for_facts_or_has_a_card_is_not_named_twice(self):
        rule = self.rule()
        waiting = self.fact(rule)
        self.assertNotIn(rule, " ".join(row[3] for row in status_rows(self.work)[0]), "its question comes first")
        wb.apply_answer(self.work, waiting, 2, None, PERSON, from_request=True, response_source="human")
        card = wb.add_item_with_rules(self.work, "Q", {
            "purpose": "CP3", "ref": rule, "blocks": [rule], "topic": "TOP-business", "depthLevel": "L0",
            "title": "How long is data kept?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Project owner", "targetMeeting": "TBD"}})["id"]
        rows = [row[3] for row in status_rows(self.work)[0]]
        self.assertEqual((sum(card in r for r in rows), sum(rule in r for r in rows)), (1, 0), rows)

    def test_a_proposed_record_does_not_hide_the_open_questions(self):
        dp = self.point()
        self.decide(dp)
        self.adr(dp)
        question = self.fact(self.rule(), "How long must loans be kept?")
        self.prepare()
        wb.render_handoff(self.work)
        section = self.section(self.page(self.summary_page), "Open questions that a decision waits for")
        self.assertRegex(section, rf"(?m)^- {question} .*How long must loans be kept\?")
        self.assertIn("How long must loans be kept?", self.page("agenda.md"))

    def test_other_common_names_are_not_reported(self):
        for said, sentence in (("We all have Copilot licences.", "Microsoft 365 Copilot is available"),
                               ("Logic Apps runs in one team.", "Azure Logic Apps is in use"),
                               ("API Management is in use.", "APIM is in use"),
                               ("We use Azure Functions.", "The Function App runs every night"),
                               ("They keep Microsoft Lists.", "They keep SharePoint lists")):
            with self.subTest(sentence):
                self.write_brief(f"{sentence} ({self.evidence(said, 'Kim Berg', '2026-12-02')}).")
                self.assertEqual(self.hits(), [])

    def test_a_citation_after_the_full_stop_belongs_to_its_sentence(self):
        self.write_brief(f"Dataverse needs a licence. ({self.automate})")
        self.assertEqual(len(self.hits()), 1)

    def test_ids_in_a_quoted_sentence_stay_out_of_the_first_columns(self):
        """A statement inside the sentence has no title, so its ID stays readable there (#689)."""
        for sentence in (f"Dataverse needs a licence [{self.automate}].", f"According to {self.automate}, Dataverse is apart."):
            with self.subTest(sentence):
                self.write_brief(sentence)
                found = self.hits()
                wb.record_checks(self.work, found)
                row = next(row for row in status_rows(self.work)[0] if "Dataverse" in row[0])
                self.assertEqual(re.findall(IDENTIFIER, " ".join(row[:3])), [self.automate] if "According" in sentence else [])
                self.assertIn(self.automate, row[3])


if __name__ == "__main__":
    unittest.main()
