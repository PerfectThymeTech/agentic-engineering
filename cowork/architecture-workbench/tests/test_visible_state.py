"""What the person sees shows the open gaps, the explanation and the real save state."""

import re
import unittest
from unittest.mock import patch

import golden
from support import ProjectCase, deliver_review, tree, wb

PERSON = "Vera Lang"
SKILLS = golden.WORKBENCH_ROOT / "skills"
PAGE = "https://learn.microsoft.com/entra/identity/"


class VisibleState(ProjectCase):
    def command(self, *argv, ok=True):
        code, result = self.cli(*argv)
        self.assertEqual(code == 0, ok, result)
        return result

    def question(self, action, *args, ok=True):
        return self.command("question", action, "--root", str(self.project.root), *args, ok=ok)

    def ask(self, qid, *args):
        return self.question("card", "--id", qid, "--mark-asked", "--format", "native", *args)

    def answer(self, qid, choice, *args, ok=True):
        return self.question("answer", "--id", qid, "--by", PERSON, "--choice", choice, "--response-source", "human",
                             *args, ok=ok)

    def item(self, ref):
        return self.reload().item(ref)

    # AC-001
    def test_the_dialog_shows_why_known_facts_and_sources(self):
        self.project = self.start_cycle(PERSON)
        source = wb.add_item_with_rules(self.project, "SRC", {
            "type": "web-public", "title": "Identity overview", "location": PAGE, "status": "proposed"})["id"]
        wb.record_approval(self.project, "CP1", PERSON, "include", [source])
        self.project.item(source).update(status="included", includedBy={
            "by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": self.project.current_cycle()})
        evidence = wb.add_item_with_rules(self.project, "EVD", {
            "sourceId": source, "sourceType": "web-public", "sourceDate": "2025-02-26", "statement": "Guests can sign in.",
            "statementType": "fact", "topics": ["TOP-business"], "confidence": "medium", "freshness": "current",
            "research": {"publisher": "Microsoft", "consulted": wb.today(), "scope": "Entra ID",
                         "conclusion": "supported", "limitations": "Tenant settings unverified."}})["id"]
        qid = self.add_question(title="Which identity provider?", whyItMatters="It sets who can use\nthe pilot.",
                                whatWeKnow="All staff have an account.", currentEvidence=[evidence])
        card = self.ask(qid, "--person-requested")
        self.assertEqual(card["question"].split("\n\n"), [
            "Which identity provider?", "Why it matters: It sets who can use the pilot.",
            "What we know: All staff have an account.",
            "Public sources: Identity overview (learn.microsoft.com)"])
        self.assertIn(f"Identity overview - {PAGE} (Microsoft, consulted {wb.today()})", card["message"])
        self.assertEqual(card["header"], "Which identity provider?")

    def test_the_dialog_has_no_line_for_a_point_without_content(self):
        qid = self.add_question(title="Which channel?", whyItMatters="It sets the scope.")
        self.assertEqual(self.ask(qid, "--person-requested")["question"], "Which channel?\n\nWhy it matters: It sets the scope.")

    # AC-002
    def test_explain_shows_the_explanation_again_after_a_restart(self):
        record, self.project = self.project, self.start_cycle(PERSON)
        self.root = self.project.root
        qid = self.add_question(title="Which channel?", audience="technical-lead")
        self.question("start", "--decision", "none")
        first = self.ask(qid)
        for text in ("Example: with A, guests need an invitation.", "A channel is where people open the assistant."):
            card = self.answer(qid, "5", "--text", text)["card"]
            self.assertEqual(card["question"].split("\n\n")[:2], ["Which channel?", f"Explanation: {text}"])
            self.assertEqual(card["question"].count("Explanation:"), 1)
            self.assertEqual([card[key] for key in ("header", "options")], [first[key] for key in ("header", "options")])
        resumed = wb.start_cycle(record, wb.Project(self.root), PERSON, None, False, True, False)
        self.assertEqual(resumed["nativeCard"], card)
        for fmt in ("json", "text", "markdown"):
            shown = self.question("card", "--id", qid, "--format", fmt)
            self.assertIn(text, shown["explanation"] if fmt == "json" else shown)
        self.answer(qid, "2")
        self.assertEqual((self.item(qid)["status"], self.item(qid)["explainCount"]), ("answered", 2))

    # AC-003
    def test_explain_without_an_explanation_changes_nothing(self):
        qid = self.add_question()
        self.ask(qid, "--person-requested")
        before = tree(self.root)
        for extra in ((), ("--text", "  ")):
            code, message = self.cli("question", "answer", "--root", str(self.root), "--id", qid, "--by", PERSON,
                                     "--choice", "5", *extra)
            self.assertEqual(code, 2, message)
            self.assertIn("--text", message["error"])
            self.assertIn("don't ask the person again", message["error"])
            self.assertEqual(tree(self.root), before)
        self.assertEqual(self.item(qid)["status"], "asked")

    # AC-004
    def test_stop_or_continue_names_the_open_points_and_the_save_state(self):
        self.project = self.start_cycle(PERSON)
        self.root = self.project.root
        mine = [self.add_question(title=f"Which option fits scenario {n}?", audience="technical-lead") for n in range(12)]
        theirs = self.add_question(title="How long are records kept?", audience="customer",
                                   verifyWith={"stakeholderRole": "Compliance lead", "targetMeeting": "TBD"})
        deferred = self.add_question(title="Where are records kept?", audience="customer",
                                     verifyWith={"stakeholderRole": "Records manager", "targetMeeting": "TBD"})
        self.project.item(deferred).update(status="deferred", deferral={"owner": "Alex Smith", "until": "C002"})
        self.project.save_register(wb.PREFIX_REGISTER["Q"])
        self.question("start", "--decision", "none")
        for qid in mine[:5]:
            self.ask(qid)
            self.answer(qid, "2")
        summary = self.question("summary")
        self.assertRegex(summary["decision"]["question"], r"^Stop here, or continue with the next 5 of 7 questions for you\? "
                                                          r"Also open: .*2 other questions\.$")
        opened, _, saved = summary["decision"]["message"].split("\n\n")
        self.assertTrue(opened.endswith("7 questions for you, 2 for others."), opened)
        listed = summary["decision"]["details"]
        self.assertEqual([listed.count(f"scenario {n}?") for n in range(5, 12)], [1] * 7)
        self.assertIn("- How long are records kept? (Compliance lead)\n"
                      "- Where are records kept? (Records manager, assigned to Alex Smith)", listed)
        self.assertEqual(summary["customerGaps"][1]["owner"], "Alex Smith")
        self.assertEqual(saved, "Saved: Your answers are saved in the work folder, but not yet in the project record.")
        self.assertEqual(summary["decision"]["options"], ["Stop", "Continue"])
        self.assertIn("not yet in the project record", summary["saveStatus"])

    # AC-005
    def test_the_skills_name_the_target_path_before_cowork_asks(self):
        for name in ("arch-onboarding/SKILL.md", "arch-orchestrator/SKILL.md", "arch-orchestrator/commit-modes.md"):
            with self.subTest(name=name):
                text = " ".join((SKILLS / name).read_text("utf-8").split())
                self.assertRegex(text, r"(?i)post the full target path")

    # AC-006
    def finding(self, severity, **extra):
        qid = self.add_question()
        return wb.add_item_with_rules(self.project, "F", {
            "type": "MISSING_EVIDENCE", "severity": severity, "dimension": "evidence", "description": "Scope is unclear",
            "evidence": [qid], "affectedArtifacts": [qid], "consequence": "Delay", **extra})["id"]

    def waiting(self):
        return wb.render_current_status(self.project).split("## What is open")[1].split("\n## ")[0]

    def test_the_status_page_lists_open_major_findings(self):
        self.finding("minor")
        self.assertIn("Nothing waits for a decision.", self.waiting())
        fid = self.finding("major")
        row, = [line for line in wb.render_current_status(self.project).splitlines() if fid in line]
        self.assertNotIn("CP6", row)
        self.assertIn("Scope is unclear", row)
        title = "How should we resolve the scope gap?"
        qid = wb.add_item_with_rules(self.project, "Q", {
            "variant": "finding-disposition", "ref": fid, "title": title, "whyItMatters": "Scope."})["id"]
        row, = [line for line in self.waiting().splitlines() if qid in line or fid in line]
        for value in (qid, fid, "CP6", title):
            self.assertIn(value, row)

    def test_an_open_point_names_things_by_their_title(self):
        """#689"""
        short, long = self.add_question(title="Which list counts?"), self.add_question(title="Which of the lists " + "counts " * 20)
        self.finding("major", description=f"Two views say that {short} is open. {long} and EVD-999 stay as they are.")
        self.assertIn(f"Two views say that 'Which list counts?' is open. {long} and EVD-999 stay", self.waiting())

    # AC-007
    def drafted(self):
        """A work copy with a question, a brief and a meeting pack that pass the page check."""
        work = self.start_cycle(PERSON)
        self.record, self.project = self.project, work
        self.add_question(title="Which channel?")
        self.pages = wb.meeting_pack(work)
        for name, text in (("agenda.md", "# Agenda\n\nThe customer has not committed to a date.\n"),
                           ("question-sheet.md", "\n".join(q["id"] for q in work.items("Q"))),
                           ("slide-outline.md", "# Design\n")):
            wb.write_text(self.pages / name, text)
        deliver_review(work)
        return work

    def test_pages_refuse_a_save_status_and_a_cp8_request(self):
        work = self.drafted()
        self.assertEqual(wb.check_handoff(work)["problems"], [])
        summary = work.path("11-Cycle-History/C001/cycle-summary.md")
        pages = {"brief": work.path(wb.BRIEF), "summary": summary,
                 **{name: self.pages / f"{name}.md" for name in ("agenda", "question-sheet", "slide-outline")}}
        status, request = "**Maturity:** M1 (computed; not committed)", "CP8: confirm this summary after the import."
        lines = [(name, line) for name in pages for line in (status, request)]
        for name, line in [*lines, ("agenda", "| CP8 | pending |"), ("brief", "**Status:** pending: not committed"),
                           ("brief", "**Status:** drafted, not saved yet."),
                           ("summary", "Notes: pending: not committed")]:
            with self.subTest(page=name, line=line):
                original = pages[name].read_bytes()
                pages[name].write_bytes(original + f"\n{line}\n".encode())
                problems = wb.check_handoff(work)["problems"]
                pages[name].write_bytes(original)
                self.assertEqual(len(problems), 1, problems)
                problem, = problems
                self.assertTrue(problem.startswith(pages[name].relative_to(work.root).as_posix()), problem)
                self.assertIn(line, problem)
        agenda = pages["agenda"]
        for line in ("The customer has not committed to a date.", "Status: not committed to a supplier.",
                     "CP8 was confirmed in cycle C001.", "Drafts are not saved yet by the app.", "The budget is computed; nothing is ordered."):
            with self.subTest(allowed=line):
                original = agenda.read_bytes()
                agenda.write_bytes(original + f"\n{line}\n".encode())
                problems = wb.check_handoff(work)["problems"]
                agenda.write_bytes(original)
                self.assertEqual(problems, [])

    def test_non_meeting_decision_pages_allow_save_and_checkpoint_notes(self):
        work = self.drafted()
        option_page = "03-Options/DP-001-assessment.md"
        options = [wb._add_item(work, "OPT", {"decisionPoint": "DP-001", "name": name, "reversibility": "easy",
                                              "status": "candidate"}) for name in ("A", "B", "C")]
        wb._add_item(work, "DP", {"id": "DP-001", "title": "Hosting", "criteria": ["cost"], "options": options,
                                  "blockedBy": [], "status": "open", "file": option_page})
        adr = "05-Decisions/ADR-001-hosting.md"
        wb.add_item_with_rules(work, "ADR", {"title": "Hosting", "file": adr, "decisionPoint": "DP-001"})
        note = "Publication requires CP8.\n\n**Status:** pending: not committed\n"
        wb.write_text(work.path(adr), "# Hosting\n\n" + note)
        wb.render_handoff(work)
        with work.path(option_page).open("a", encoding="utf-8") as page:
            page.write("\n## Process notes\n\n" + note)
        self.assertEqual(wb.check_handoff(work)["problems"], [])

    def test_a_commit_confirms_cp8_only_in_the_summary(self):
        for status in ("drafted, not saved yet.", "drafted, pending: not committed"):  # The second is from earlier builds.
            with self.subTest(status):
                self.setUp()
                self.committed(status)

    def committed(self, status):
        work = self.drafted()
        path = work.path("11-Cycle-History/C001/cycle-summary.md")
        note = "Supplier example: pending: not committed to a delivery date."
        self.assertIn("# C001 - not saved yet\n", path.read_text("utf-8"))
        wb.write_text(path, path.read_text("utf-8") +
                      f"\n**Status:** {status} (draft folder: ./drafts/C001)\n\n{note}\n")
        wb.summarize_cycle(self.record, work)
        paths = [wb.BRIEF, *(page.relative_to(work.root).as_posix() for page in self.pages.glob("*.md"))]
        shown = {rel: work.path(rel).read_bytes() for rel in paths}
        self.assertTrue(wb.commit_cycle(self.record, work, PERSON)["localVerified"])
        record = wb.Project(self.record.root)
        self.assertEqual({rel: record.path(rel).read_bytes() for rel in paths}, shown)
        summary = record.path("11-Cycle-History/C001/cycle-summary.md").read_text("utf-8")
        date = record.require_manifest()["lastPublication"]["cp8"]["at"][:10]
        self.assertIn("# C001 - committed\n", summary)
        self.assertIn("**Status:** committed (draft folder: ./drafts/C001)\n", summary)
        self.assertIn(note, summary)
        self.assertEqual(re.findall(r"(?m)^CP8.*$", summary), [f"CP8: commit summary confirmed by {PERSON} on {date}"])
        self.assertTrue(wb.lint_tree(record)["ok"], wb.lint_tree(record)["problems"])

    # AC-008
    def test_a_corrected_agenda_of_this_pack_closes_its_finding(self):
        work = self.drafted()
        agenda = self.pages / "agenda.md"
        rel = agenda.relative_to(work.root).as_posix()
        fid = self.finding("major", type="QUESTION_QUALITY", dimension="question", affectedArtifacts=[rel])
        wb.write_text(self.pages / "question-sheet.md", "\n".join(q["id"] for q in work.items("Q")))
        deliver_review(work)
        wb.write_text(agenda, agenda.read_text("utf-8").replace("not committed to a date", "agreed on a date"))
        for other in ("09-Meeting-Packs/other/agenda.md", rel.replace("agenda.md", "slide-outline.md")):
            with self.subTest(refused=other), self.assertRaises(wb.WorkbenchError):
                deliver_review(work, "affected", [f"{fid}={other}"])
        deliver_review(work, "affected", [f"{fid}={rel}"])
        self.assertEqual(wb.settle_findings(work)["autoResolved"], [fid])

    # AC-009
    def option(self, project):
        return wb.add_item_with_rules(project, "OPT", {"decisionPoint": "DP-001", "name": "A", "reversibility": "easy",
                                                       "status": "candidate"})

    def refusals(self, project):
        """The reasons for refusing an option and its decision point, and that neither is written."""
        reasons = []
        before = tree(project.root)
        for add in (lambda: self.option(project), lambda: wb.add_item_with_rules(project, "DP", {
                "id": "DP-001", "title": "Hosting", "criteria": ["cost"], "options": [], "blockedBy": [],
                "status": "open"})):
            with self.assertRaises(wb.WorkbenchError) as refused:
                add()
            reasons.append(str(refused.exception))
            self.assertEqual(tree(project.root), before)
        return reasons

    def evidence_state(self, **values):
        return patch.object(wb, "select_mode", return_value={"mode": "candidate-design", "sparse": False, **values})

    def test_an_option_is_refused_like_its_decision_point(self):
        work = self.start_cycle(PERSON)
        for state in ({"mode": "discovery", "sparse": True}, {}):
            with self.subTest(state=state), self.evidence_state(**state):
                option, decision = self.refusals(work)
                self.assertEqual(option, decision)

    def test_an_option_of_an_existing_decision_point_is_accepted(self):
        work = self.start_cycle(PERSON)
        options = [wb._add_item(work, "OPT", {"decisionPoint": "DP-001", "name": name, "reversibility": "easy",
                                              "status": "candidate"}) for name in ("B", "C", "D")]
        wb._add_item(work, "DP", {"id": "DP-001", "title": "Hosting", "criteria": ["cost"], "options": options,
                                  "blockedBy": [], "status": "open"})
        with self.evidence_state(mode="discovery", sparse=True):
            self.assertTrue(self.option(work)["id"].startswith("OPT-"))

    # AC-010
    def test_a_draft_names_the_fields_of_its_cycle_record(self):
        work = self.start_cycle(PERSON)
        decision = {"id": "DP-001", "title": "Hosting", "criteria": ["cost"], "options": [], "blockedBy": [],
                    "status": "open"}
        with self.evidence_state(), self.assertRaisesRegex(wb.WorkbenchError, "assess --root <work> --handoff"):
            wb.add_item_with_rules(work, "DP", decision)
        work.path(wb.WORK_MARKER).unlink()
        draft = wb.Project(work.root)
        outdated = {"mode": "candidate-design", "sparse": True, "handoff": True, "handoffAt": wb.iso(wb.now_utc())}
        for recorded, reason in (({}, "record the post-discovery handoff"), (outdated, "no longer match the evidence")):
            with self.subTest(reason=reason), self.evidence_state():
                entry = draft.cycle_record("C001")
                entry.update(recorded)
                draft.save_cycle_record(entry)
                with self.assertRaisesRegex(wb.WorkbenchError, reason) as refused:
                    wb.add_item_with_rules(draft, "DP", decision)
                self.assertIn("11-Cycle-History/C001/cycle.json", str(refused.exception))
                self.assertIn("`handoff: true` and `handoffAt`", str(refused.exception))
                self.assertNotIn("--handoff", str(refused.exception))


if __name__ == "__main__":
    unittest.main()
