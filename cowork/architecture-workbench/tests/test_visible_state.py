"""What the person sees shows the open gaps, the explanation and the real save state."""

import datetime as dt
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import golden
from support import ProjectCase, deliver_review, load_tool, tree, wb

PERSON = "Marvin Buss"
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
            f"Public sources:\n- {source}: Identity overview - {PAGE} (Microsoft, consulted {wb.today()})"])
        self.assertEqual(card["header"], "Which identity provider?")

    def test_the_dialog_has_no_line_for_a_point_without_content(self):
        qid = self.add_question(title="Which channel?", whyItMatters="It sets the scope.")
        self.assertEqual(self.ask(qid, "--person-requested")["question"], "Which channel?\n\nWhy it matters: It sets the scope.")

    # AC-002
    def test_explain_shows_the_explanation_again_after_a_restart(self):
        record, self.project = self.project, self.start_cycle(PERSON)
        self.root = self.project.root
        qid = self.add_question(title="Which channel?", audience="technical-lead")
        self.question("start")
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
        self.question("start")
        for qid in mine[:5]:
            self.ask(qid)
            self.answer(qid, "2")
        summary = self.question("summary")
        title, lead, others, saved = summary["decision"]["question"].split("\n\n")
        self.assertEqual(title, "Stop here or continue with another technical round?")
        self.assertTrue(lead.startswith(f"Open for you: Which option fits scenario 5? ({mine[5]})"), lead)
        self.assertEqual([qid in lead for qid in mine[5:]], [True] * 5 + [False] * 2)
        self.assertTrue(lead.endswith("and 2 more"), lead)
        self.assertEqual(others, f"Open for others: How long are records kept? ({theirs}, Compliance lead); "
                         f"Where are records kept? ({deferred}, Records manager, assigned to Alex Smith)")
        self.assertEqual(summary["customerGaps"][1]["owner"], "Alex Smith")
        self.assertEqual(saved, "Saved: Your answers are saved in the work folder, but not yet in the project record.")
        self.assertEqual((summary["decision"]["header"], summary["decision"]["options"]), (title, ["Stop", "Continue"]))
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
        return wb.render_current_status(self.project).split("## Checkpoints waiting for a decision")[1].split("\n## ")[0]

    def test_the_status_page_lists_open_major_findings(self):
        self.finding("minor")
        self.assertEqual(self.waiting().strip(), "None.")
        fid = self.finding("major")
        self.assertEqual(self.waiting().strip(), "None.", "nobody has to decide it at a checkpoint")
        row, = [line for line in wb.render_current_status(self.project).splitlines() if fid in line]
        self.assertNotIn("CP6", row)
        self.assertIn("Scope is unclear", row)
        title = "How should we resolve the scope gap?"
        qid = wb.add_item_with_rules(self.project, "Q", {
            "variant": "finding-disposition", "ref": fid, "title": title, "whyItMatters": "Scope."})["id"]
        row, = [line for line in self.waiting().splitlines() if qid in line or fid in line]
        for value in (qid, fid, "CP6", title):
            self.assertIn(value, row)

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
                     "CP8 was confirmed in cycle C001.", "The budget is computed; nothing is ordered."):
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
        work = self.drafted()
        path = work.path("11-Cycle-History/C001/cycle-summary.md")
        note = "Supplier example: pending: not committed to a delivery date."
        wb.write_text(path, path.read_text("utf-8") +
                      f"\n**Status:** drafted, pending: not committed (draft folder: ./drafts/C001)\n\n{note}\n")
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


def plain(text):
    return " ".join(text.split())


def section(text, heading):
    level = heading.split()[0]
    return text.split(f"\n{heading}\n", 1)[1].split(f"\n{level} ", 1)[0]


class SaveWithOneZip(unittest.TestCase):
    """Issue #430: one zip, one confirmation, and one step on the PC."""

    HEADING = "### Save with one zip"

    @classmethod
    def setUpClass(cls):
        packager = load_tool("package_skills", "package-skills.py")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        built = Path(tmp.name)
        packager.build_multi(built)
        packager.build_single(built)
        references = built / "single/arch-workbench/references"
        pairs = {"source": (SKILLS / "arch-onboarding/SKILL.md", SKILLS / "arch-orchestrator/commit-modes.md"),
                 "multi": (built / "multi/arch-onboarding/SKILL.md", built / "multi/arch-orchestrator/commit-modes.md"),
                 "single": (references / "arch-onboarding.md", references / "arch-orchestrator-commit-modes.md")}
        cls.texts = {name: tuple(path.read_text("utf-8") for path in pair) for name, pair in pairs.items()}
        cls.guide = (golden.WORKBENCH_ROOT / "docs/operating-guide.md").read_text("utf-8")

    def rules(self, modes):
        self.assertIn(f"\n{self.HEADING}\n", modes)
        return section(modes, self.HEADING)

    def guide_section(self):
        self.assertIn("\n## Save with one zip\n", self.guide)
        return section(self.guide, "## Save with one zip")

    def assert_in_order(self, text, *parts):
        places = [text.find(part) for part in parts]
        self.assertNotIn(-1, places, dict(zip(parts, places)))
        self.assertEqual(places, sorted(places), dict(zip(parts, places)))

    # AC-001
    def test_one_zip_is_the_only_way_to_upload_several_files(self):
        for name, (onboarding, modes) in self.texts.items():
            with self.subTest(text=name):
                rules = plain(self.rules(modes))
                for part in ("**one zip**", "a new project, a draft and a finished cycle",
                             "Never upload or create the files one by one"):
                    self.assertIn(part, rules)
                self.assertIn("next to the record only if the helper can write that folder directly", plain(modes))
                self.assertIn("Never upload or create the files one by one", plain(onboarding))
                self.assertNotIn("ask the person to upload it to the library", plain(onboarding))
                fallback = next(line for line in onboarding.splitlines() if line.startswith("| A4 "))
                self.assertIn("one zip", fallback)

    # AC-002
    def test_one_message_comes_before_the_save(self):
        for name, (onboarding, modes) in self.texts.items():
            with self.subTest(text=name):
                rules = self.rules(modes)
                message = plain(rules.split("```text\n", 1)[1].split("```", 1)[0])
                self.assert_in_order(message, "Save as one zip", "1. Here: Cowork asks for one confirmation", ".zip",
                                     "full path of the project folder", "2. On your PC", "final confirmation",
                                     "only a transfer. Nothing is saved in the project record yet")
                self.assert_in_order(plain(rules), "Directly before the upload call, post this message", "Upload the zip once")
                step = "Directly before the upload call, post the message of *Save with one zip*"
                for text in (onboarding, modes.split("**One reviewed handoff.**", 1)[1]):
                    self.assertIn(step, plain(text))
                self.assertIn("with the message of *Save with one zip* directly before the upload call", plain(modes))

    # AC-003
    def test_a_new_project_is_zipped_after_everything_is_collected(self):
        for name, (onboarding, _) in self.texts.items():
            with self.subTest(text=name):
                steps = plain(section(onboarding, "## Procedure"))
                self.assert_in_order(steps, "new folder under `/tmp`", "5. **Workspace", "`sources.json`", "8. **Optional",
                                     "Zip `Architecture`, with its empty folders, and `sources.json`", "9. **Readiness",
                                     "Stop if the project folder holds anything besides the zip",
                                     "one more folder level", "ends with exit code 1",
                                     "--prefix SRC --file", "10. **Report")
                self.assertIn("R9 is still open. That is expected", steps)
                source_step = steps.split("6. **Initial sources", 1)[1].split("7. **Governance", 1)[0]
                self.assertIn("If there's no material, write `[]` to `sources.json`", source_step)

    def test_onboarding_gives_complete_pc_commands(self):
        for name, (onboarding, _) in self.texts.items():
            with self.subTest(text=name):
                pc_steps = onboarding.split("**After one zip**", 1)[1].split("10. **Report", 1)[0]
                commands = re.findall(r"^ +workbench\.py ((?:readiness|add) .+)$", pc_steps, re.MULTILINE)
                self.assertEqual(len(commands), 4)
                for command in commands:
                    self.assertIn(r'--root "<project folder>\Architecture"', command)
                    self.assertIn('--mapping-evidence "<private evidence file>"', command)
                self.assert_in_order(commands[0], "readiness", "--attest R5=pass", "--attest R6=pass", "--by", "--write")
                self.assertIn(r'add --prefix SRC --file "<project folder>\sources.json"', commands[1])
                self.assert_in_order(commands[2], "readiness", "--write")
                self.assertIn("Without material, run one readiness command instead of steps 2 and 3", plain(pc_steps))
                self.assert_in_order(commands[3], "readiness", "--no-material-yet", "--attest R5=pass", "--attest R6=pass",
                                     "--by", "--write")

    def test_onboarding_checks_the_transfer_before_reporting_ready(self):
        for name, (onboarding, _) in self.texts.items():
            with self.subTest(text=name):
                steps = plain(section(onboarding, "## Procedure")).split("**One zip for a copy under `/tmp`.**", 1)[1]
                self.assert_in_order(steps, "expected file inventory", "upload the zip once",
                                     "compare the unpacked files with the expected inventory", "stop on any mismatch")
                with_sources = steps.split("3. With sources:", 1)[1]
                self.assert_in_order(with_sources, "workbench.py add", "workbench.py lint --root",
                                     "do not run final readiness", "workbench.py readiness", "can delete the zip")
        self.assert_in_order(plain(self.guide_section()), "Compare the unpacked files with the inventory",
                             "run `lint` afterwards and stop if it fails", "final readiness succeed", "you can delete it")

    # AC-004
    def test_an_uploaded_zip_is_a_transfer_until_the_step_on_the_pc(self):
        for name, (onboarding, modes) in self.texts.items():
            with self.subTest(text=name):
                rules = plain(self.rules(modes))
                self.assertIn("An uploaded zip is a **transfer**, never a save", rules)
                self.assertIn("a new project after the named person's readiness step on the PC, a cycle after `cycle commit`",
                              rules)
                self.assertIn("The project is saved only after the named person's step 9 on the PC", plain(onboarding))
        self.assertIn("An uploaded zip is a transfer, never a save", plain(self.guide_section()))

    # AC-005
    def test_one_confirmation_for_several_files_follows_the_existing_rule(self):
        for name, (_, modes) in self.texts.items():
            with self.subTest(text=name):
                choose = plain(section(modes, "### Choose a mode"))
                self.assert_in_order(choose, "**Approve All**", "one confirmation for several files", "the same rule applies",
                                     "exact wording", "`docs/platform-verification.md`")

    # AC-006
    def test_the_commands_name_the_folder_to_unpack_in(self):
        for name, (onboarding, modes) in self.texts.items():
            with self.subTest(text=name):
                rules = plain(self.rules(modes))
                self.assert_in_order(rules, "Upload the zip once", "full path of the folder to unpack in",
                                     "a new project in the project folder",
                                     "a private folder outside OneDrive and outside the record", "ask for it and don't guess",
                                     "everybody with access to the project folder can open the zip until it is deleted",
                                     "After the final confirmation on the PC", "can delete it")
                self.assertIn("can delete the zip and `sources.json`", plain(onboarding))
                self.assertIn("<folder where the zip was unpacked>", modes)

    # AC-001 to AC-006
    def test_the_guide_has_one_section_and_links_to_it(self):
        text = plain(self.guide_section())
        for part in ("one confirmation", "On your PC", "full path", "holds nothing but the zip",
                     "one more folder level", "a private folder outside OneDrive and outside the record", "exit code 1", "can delete"):
            self.assertIn(part, text)
        for heading in ("## Start a project", "### One reviewed transfer, one local commit"):
            self.assertIn("(#save-with-one-zip)", section(self.guide, heading))

    def test_the_guide_routes_drafts_by_helper_receipt(self):
        text = plain(self.guide_section()).split("**Draft or finished cycle:**", 1)[1]
        self.assert_in_order(text, "private folder outside OneDrive and outside the record", "from that folder",
                             "verified handoff", "`cycle import`", "(#one-reviewed-transfer-one-local-commit)",
                             "draft without a helper receipt", "`cycle stage`", "fresh independent review",
                             "(#preparing-the-reviewed-work)", "`cycle commit`")


class NewProjectAsZip(ProjectCase):
    """AC-003: a new project made in Cowork works after unpacking on the PC."""

    FOLDER = "https://example.sharepoint.com/sites/design/Shared%20Documents/Example/Architecture"

    def command(self, *argv, code=0):
        actual, result = self.cli(*argv)
        self.assertEqual(actual, code, result)
        return result

    def evidence(self, record):
        manifest, now = wb.Project(record).require_manifest(), wb.now_utc() - dt.timedelta(seconds=30)
        path = record.parent.parent / "mapping.json"
        wb.write_json(path, {
            "operator": PERSON, "method": "open-online", "access": "write", "syncCurrent": True, "singleWriter": True,
            "observedAt": wb.iso(now), "validUntil": wb.iso(now + dt.timedelta(minutes=30)),
            "localRoot": str(record.resolve()), "sharepointRoot": manifest["locations"]["sharepointRoot"],
            "recordId": manifest["project"]["recordId"], "currentCycle": "C000"})
        return ("--mapping-evidence", str(path))

    def packed(self, case, shared, empty_folders):
        """What Cowork does: create, collect, and zip."""
        copy = case / "tmp" / "Architecture"
        self.command("init", "--root", str(copy), "--name", "Example", "--customer", "Contoso", "--initiative", "Pilot",
                     "--classification", "General", "--primary-owner", PERSON,
                     *(("--sharepoint-url", self.FOLDER, "--backend", "onedrive-sync") if shared
                       else ("--backend", "local", "--test-record")))
        (copy / "01-Evidence/sources").mkdir(parents=True, exist_ok=True)
        (copy / "01-Evidence/sources/notes.md").write_text("Synthetic notes.\n", "utf-8")
        sources = copy.parent / "sources.json"
        wb.write_json(sources, [{"type": "workspace", "title": "Notes", "location": "01-Evidence/sources/notes.md",
                                 "status": "proposed"}])
        if shared:
            code, refused = self.cli("add", "--root", str(copy), "--prefix", "SRC", "--file", str(sources))
            self.assertEqual(code, wb.EXIT_ONBOARDING, refused)
        target = case / "contoso-pilot-C000.zip"
        with zipfile.ZipFile(target, "w") as archive:
            for path in sorted(copy.parent.rglob("*")):
                if path.is_file() or empty_folders:
                    archive.write(path, path.relative_to(copy.parent))
        return target

    def test_the_unpacked_project_passes_readiness_and_starts_a_cycle(self):
        for shared in (True, False):
            for empty_folders in (True, False):
                with self.subTest(shared=shared, empty_folders=empty_folders):
                    case = self.tmp / f"{shared}-{empty_folders}"
                    folder = case / "pc" / "Example"
                    with zipfile.ZipFile(self.packed(case, shared, empty_folders)) as archive:
                        archive.extractall(folder)
                    record, work = folder / "Architecture", case / "work"
                    self.assertTrue((record / "00-Start-Here/project-manifest.json").is_file())
                    root = ("--root", str(record), *(self.evidence(record) if shared else ()))
                    if shared:
                        first = self.command("readiness", *root, "--attest", "R5=pass", "--attest", "R6=pass",
                                             "--by", PERSON, "--write", code=1)
                        failed = [check["id"] for check in first["checks"] if check["result"] == "fail"]
                        self.assertEqual(failed, ["R9"])
                    self.command("add", *root, "--prefix", "SRC", "--file", str(folder / "sources.json"))
                    self.command("lint", *root)
                    self.command("readiness", *root, "--write")
                    self.command("cycle", "start", "--record", str(record), "--work", str(work), "--user", PERSON,
                                 *root[2:])
                    for place in (record, work):
                        self.assertTrue((place / "01-Evidence/sources/notes.md").is_file())
                        self.assertEqual([item["title"] for item in wb.Project(place).items("SRC")], ["Notes"])

    def test_lint_reports_a_missing_attachment_even_if_readiness_passes(self):
        attachment = "01-Evidence/sources/notes.md"
        folder = self.tmp / "pc" / "Example"
        with zipfile.ZipFile(self.packed(self.tmp, shared=False, empty_folders=False)) as archive:
            archive.extractall(folder, [name for name in archive.namelist() if name != f"Architecture/{attachment}"])
        root = ("--root", str(folder / "Architecture"))
        self.command("add", *root, "--prefix", "SRC", "--file", str(folder / "sources.json"))
        self.command("readiness", *root)
        result = self.command("lint", *root, code=1)
        self.assertTrue(any(f"location {attachment} doesn't exist" in problem for problem in result["problems"]), result)


if __name__ == "__main__":
    unittest.main()
