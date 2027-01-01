"""Test projects (issue #472): only the test agent acts in them, and every page says that it is a test."""
import re
import unittest
from pathlib import Path
from unittest import mock

import golden
import test_direct_upload as uploads  # The modules only, so that their cases don't run twice.
import test_research_saves as research
import test_save_block as saves
from support import deliver_review, forward, wb

ASKED, OWNER = "Kim Berg", "Ada Example"
BASE = golden.WORKBENCH_ROOT


def pages(root):
    return {path.relative_to(root).as_posix(): path.read_text("utf-8") for path in root.rglob("*.md")}


class CycleCase(saves.SaveMixin, uploads.UploadCase):
    def real(self):
        """The same record as a real project, with the evidence that its commands need."""
        for path in self.root.rglob("*.json"):
            wb.write_text(path, path.read_text("utf-8").replace(wb.TEST_AGENT, ASKED))
        self.reload()
        manifest = self.project.require_manifest()
        manifest["project"]["testRecord"] = False
        manifest["locations"].update(backend="onedrive-sync", sharepointRoot=research.FOLDER)
        manifest["onboarding"]["attestations"].update(
            {key: {"by": ASKED, "result": "pass", "at": wb.iso(wb.now_utc()), "sharepointRoot": research.FOLDER,
                   "recordId": manifest["project"]["recordId"]} for key in ("R5", "R6")})
        self.project.save_manifest(manifest)
        self.reload()
        return "--mapping-evidence", str(research.mapping_evidence(
            self.tmp / "mapping.json", self.root, manifest["project"]["recordId"], ASKED))

    def started(self, *evidence):
        work = self.tmp / "work"
        self.command("cycle", "start", "--record", str(self.root), "--work", str(work), "--user", ASKED, *evidence)
        return wb.Project(work)

    def add(self, work, prefix, row):
        path = self.tmp / "row.json"
        wb.write_json(path, row)
        return self.command("add", "--root", str(work.root), "--prefix", prefix, "--file", str(path))

    def include(self, work, *sources):
        self.command("approve", "--root", str(work.root), "--checkpoint", "CP1", "--by", OWNER, "--decision",
                     "included as requested", *(part for source in sources for part in ("--ref", source)),
                     "--basis", "explicit-request", "--quote", "Use them")
        work = wb.Project(work.root)
        for source in sources:
            work.item(source).update(status="included", includedBy={
                "by": wb.TEST_AGENT, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])

    def ask(self, work, title, *answer):
        row = self.add(work, "Q", {"topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
                                   "forward": forward("A", "B", "C"),
                                   "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}})
        self.command("question", "card", "--root", str(work.root), "--id", row["id"], "--mark-asked",
                     "--person-requested")
        self.command("question", "answer", "--root", str(work.root), "--id", row["id"], "--choice", "2",
                     "--response-source", "human", *answer)
        event = wb.Project(work.root).item(row["id"])["answerEvents"][-1]
        return event["by"], event["responseSource"]


class Names(CycleCase):
    # AC-001
    def test_the_test_agent_starts_answers_and_approves(self):
        work = self.started()
        self.assertEqual(wb.lock_status(self.reload())["heldBy"], wb.TEST_AGENT)
        for title, given in (("With a name?", ("--by", ASKED)), ("Without a name?", ())):
            with self.subTest(title):
                self.assertEqual(self.ask(work, title, *given), (wb.TEST_AGENT, "scripted"))
        source = self.add(work, "SRC", {"type": "workspace", "title": "Notes", "location": uploads.NOTES,
                                        "status": "proposed"})["id"]
        self.command("approve", "--root", str(work.root), "--checkpoint", "CP1", "--by", ASKED,
                     "--decision", "included as requested", "--ref", source, "--basis", "explicit-request",
                     "--quote", "Use the notes")
        work = wb.Project(work.root)
        row = work.item(source)
        self.assertEqual(row["includedBy"]["by"], wb.TEST_AGENT)
        row["status"] = "included"
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        wb._source_permission(self.project, work, row, "C001")
        self.command("readiness", "--root", str(work.root), "--attest", "R6=pass", "--by", ASKED, "--write")
        entry = wb.Project(work.root).cycle_record("C001")
        self.assertEqual((entry["startedBy"], entry["approvals"][-1]["by"]), (wb.TEST_AGENT,)*2)
        named = [path.name for path in work.root.rglob("*.json") if ASKED in path.read_text("utf-8")]
        self.assertEqual(named, [wb.WORK_MARKER], "only the private marker knows whom the test agent replaced")

    def test_a_row_that_names_a_person_for_an_approval_gets_the_test_agent(self):
        work = self.started()
        now = {"by": ASKED, "at": wb.iso(wb.now_utc()), "cycle": "C001"}
        source = self.add(work, "SRC", {"type": "workspace", "title": "Notes", "location": uploads.NOTES,
                                        "status": "proposed", "includedBy": now})["id"]
        included = next(item["id"] for item in work.items("SRC") if item["status"] == "included")
        statement = self.add(work, "EVD", {
            "sourceId": included, "sourceType": "workspace", "sourceDate": "2026-12-01", "statement": "It is needed.",
            "statementType": "fact", "topics": ["TOP-business"], "speakerOrAuthor": ASKED, "freshness": "current",
            "confidence": "high"})["id"]
        work = wb.Project(work.root)
        self.assertEqual(work.item(source)["includedBy"]["by"], wb.TEST_AGENT)
        self.assertEqual(work.item(statement)["speakerOrAuthor"], ASKED)

    def test_the_block_confirms_as_the_test_agent(self):
        output, _ = self.handoff(ASKED)
        uploads.upload(output, self.target())
        code, text = self.save(self.root, "yes", cycle="C001", by=ASKED)
        self.assertEqual(code, 0, text)
        self.assertIn(f"as {wb.TEST_AGENT}?", self.prompts[-1])
        entry = self.reload().cycle_record("C001")
        self.assertEqual({entry["startedBy"], *(a["by"] for a in entry["approvals"])}, {wb.TEST_AGENT})
        self.assertNotIn(ASKED, text)

    def test_a_statement_typed_by_the_user_is_from_the_test_agent(self):
        def typed(work):
            return wb.Project(work.root).item(self.add(work, "EVD", {
                "sourceId": source, "sourceType": "user", "sourceDate": "2026-12-01", "statement": "It is needed.",
                "statementType": "fact", "topics": ["TOP-business"], "speakerOrAuthor": ASKED, "freshness": "current",
                "confidence": "high"})["id"])["speakerOrAuthor"]
        work = self.started()
        source = self.add(work, "SRC", {"type": "user", "title": "Statements in the chat", "status": "proposed"})["id"]
        self.include(work, source)
        self.assertEqual(typed(work), wb.TEST_AGENT)

    def test_people_in_stored_notes_keep_their_statements(self):
        """Issue #543: notes that come with a new project are `user` sources, too, but nobody typed them in the chat."""
        self.root = self.tmp / "new" / "Architecture"
        self.command("init", "--root", str(self.root), "--name", "Example", "--customer", "Contoso", "--initiative",
                     "Pilot", "--classification", "General", "--primary-owner", OWNER, "--backend", "local",
                     "--test-record")
        self.reload()
        said = {"Kim Berg, coordinator": "The mechanics want the list on paper.",
                "Toni Falk, speaker of the mechanics": "We want the list on the phone."}
        sources = []
        for number, (person, words) in enumerate(said.items(), 1):
            note = f"{wb.SOURCE_FILES}/note-{number}.md"
            wb.write_text(self.root / note, f"# Note by {person}\n\n{words}\n")
            sources.append(self.add(self.project, "SRC", {"type": "user", "title": f"Note {number}", "location": note,
                                                          "status": "proposed"})["id"])
        self.command("readiness", "--root", str(self.root), "--attest", "R5=pass", "--attest", "R6=pass", "--attest",
                     "R7=pass", "--by", OWNER, "--write")
        work = self.started()
        self.include(work, *sources)
        about = {"topics": ["TOP-business"]}
        evidence = [self.add(work, "EVD", {
            **about, "sourceId": source, "sourceType": "user", "sourceDate": "2026-12-01", "statement": words,
            "statementType": "requirement", "speakerOrAuthor": person, "freshness": "current",
            "confidence": "medium"})["id"] for source, (person, words) in zip(sources, said.items())]
        conflict = self.add(work, "CFL", {**about, "evidence": evidence, "description": "Paper or phone",
                                          "status": "open"})["id"]
        question = self.add(work, "Q", {
            "variant": "conflict", "ref": conflict, "topic": "TOP-business", "depthLevel": "L0",
            "title": "Where do the mechanics need the list?", "whyItMatters": "Test.",
            "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}})["id"]
        work = wb.Project(work.root)
        self.assertEqual([work.item(e)["speakerOrAuthor"] for e in evidence], list(said))
        card = wb.render_card(work, work.item(question), "native")
        for option, (person, words) in zip(card["options"][1:3], said.items()):
            self.assertIn(f'{person}, 2026-12-01: "{words}"', option["description"])
        self.assertNotIn(wb.TEST_AGENT, card["message"])
        # The answer to the contradiction is typed in the chat.
        self.command("question", "card", "--root", str(work.root), "--id", question, "--mark-asked",
                     "--person-requested")
        self.command("question", "answer", "--root", str(work.root), "--id", question, "--choice", "3",
                     "--response-source", "human", "--by", "Kim Berg")
        self.assertEqual(wb.Project(work.root).item(question)["answer"]["by"], wb.TEST_AGENT)

    # AC-002
    def test_a_real_project_keeps_every_name(self):
        work = self.started(*self.real())
        self.assertEqual(wb.lock_status(self.reload())["heldBy"], ASKED)
        self.assertEqual(self.ask(work, "With a name?", "--by", ASKED), (ASKED, "human"))
        entry = wb.Project(work.root).cycle_record("C001")
        self.assertEqual(entry["startedBy"], ASKED)


class NamesOnPages(CycleCase):
    """Issue #513: the pages of a live run named the signed-in person as the approver of a spike and a storyboard."""
    ACCOUNT = "Robin Vale"  # Signed in, but nothing in a test project mentions this person.

    def project_with_gates(self, by):
        """The project with an answered gate question and an approved storyboard."""
        self.approve_storyboard(by)
        gate = self.add_question()
        register = self.project.register(wb.PREFIX_REGISTER["Q"])
        next(q for q in register["items"] if q["id"] == gate).update(variant="spike", answer={"by": by, "choice": 3})
        wb.write_json(self.root / wb.PREFIX_REGISTER["Q"], register)
        self.set_kind(test=by == wb.TEST_AGENT)
        return wb.Project(self.root), gate

    def set_kind(self, test):
        manifest = wb.read_json(self.root / wb.MANIFEST)
        manifest["project"]["testRecord"] = test
        manifest["people"]["reviewers"] = [] if test else [self.ACCOUNT]
        wb.write_json(self.root / wb.MANIFEST, manifest)
        wb.write_json(self.root / wb.WORK_MARKER, {"signedIn": [self.ACCOUNT] if test else []})

    def approve_storyboard(self, by):
        entry = self.project.cycle_record("C000")
        entry["approvals"].append({"checkpoint": "CP7a", "by": by, "at": wb.iso(wb.now_utc()), "refs": [],
                                   "decision": "approved"})
        self.project.save_cycle_record(entry)

    def found(self, project, line, rel="10-Demonstrations/DEM-001-finder/storyboard.md"):
        return wb._Names(project).problems(rel, f"# Page\n\n{line}\n")

    def test_the_lines_of_the_live_run_are_wrong_in_both_kinds_of_project(self):
        for by in (wb.TEST_AGENT, ASKED):
            self.set_kind(test=True)
            self.reload()
            project, gate = self.project_with_gates(by)
            for line in ("**Storyboard:** revision 2, approved by {} on 2026-12-30 (CP7a)",
                         "The storyboard is approved by {} (CP7a).",
                         "one standalone HTML file; requested by {} at CP7a)",
                         "**Requested by:** {} (GATE, 2026-12-30)",
                         '**Gate question:** GATE (choice 3, "Run a short technical spike", by {})',
                         "stored in the project at {}'s request at CP7a so that others can open it",
                         "Spike question GATE asked as a gate (no information round); {} chose 3, run a spike."):
                with self.subTest(by=by, line=line):
                    line = line.replace("GATE", gate)
                    problems = self.found(project, line.format(self.ACCOUNT))
                    self.assertEqual(len(problems), 1, problems)
                    self.assertIn("storyboard.md line 3: names Robin Vale", problems[0])
                    self.assertIn(by, problems[0])
                    self.assertEqual(self.found(project, line.format(by)), [])

    def test_ordinary_mentions_of_a_person_stay(self):
        for by in (wb.TEST_AGENT, ASKED):
            self.set_kind(test=True)
            self.reload()
            project, gate = self.project_with_gates(by)
            for line in ("Prototype in the OneDrive of Robin Vale (Robin Vale's OneDrive, Documents/finder)",
                         "Robin Vale runs the clinic and answers questions about it.",
                         "**Sources:** interview with Robin Vale, 2026-12-01 (EVD-001)",
                         "| Robin Vale | Stakeholder | Wants fewer calls |",
                         "Spike Plan approved (CP7a)",
                         "Ask Robin Vale to confirm the volumes",
                         "Approved by the Data Protection Officer (CP7a)", "Approved by Azure Policy (CP7a)"):
                with self.subTest(by=by, line=line):
                    self.assertEqual(self.found(project, line), [])
        for line in ("To be approved by Robin Vale (CP7a)", "Approval by Robin Vale is still pending (CP7a)",
                     "Not yet approved by Robin Vale (CP7a)", "Changes are approved by Robin Vale (DEM-001)"):
            with self.subTest(line):  # Still to come. In a test project nobody else will approve anything.
                self.assertEqual(self.found(project, line), [])

    def test_only_a_known_person_can_be_wrong(self):
        """Issues #557 and #601: a correct sentence of a design stopped the save. Nobody can list all design terms."""
        lines = ("Messages accepted by {} are kept for seven days (DP-001).", "Reports requested by {} are sent (DP-001).",
                 "Each request by {} is logged (DP-001).", "{}'s approval takes a minute (DP-001).",
                 "{} selected the nearest region (DP-001).", "Option 2 by {} (DP-001).", "Option 2 (by {}, DP-001)",
                 "Answer 2, given by {} (DP-001)", "{} chose option 2 (DP-001).", "Decided by {} (DP-001).")
        dp = {"id": "DP-001", "status": "decided", "selection": {"by": ASKED, "option": "OPT-001"}}
        for test in (True, False):
            self.set_kind(test)
            names = wb._Names(wb.Project(self.root))
            with mock.patch.object(names.project, "item", {"DP-001": dp}.get):
                for line in lines:
                    wrong = "line 1: names {} for DP-001, but the record says Kim Berg"
                    with self.subTest(line, test=test):
                        for name in ("Queue Storage", "Business Owners", "Agent Framework", "Strangler Fig",
                                     "Azure Functions"):
                            names.unsure.clear()
                            self.assertEqual(names.problems(wb.BRIEF, line.format(name)), [])
                            self.assertIn(wrong.format(name), str(names.unsure))
                        self.assertIn(wrong.format(self.ACCOUNT), str(names.problems(wb.BRIEF, line.format(self.ACCOUNT))))

    def test_a_real_project_may_name_any_owner_and_a_test_project_only_known_people(self):
        self.set_kind(test=True)
        table = "| Action | Owner | Due |\n|---|---|---|\n| Delete the spike | {} | TBD |"
        for line in (table, "**Owner:** {}"):
            with self.subTest(line):
                self.assertIn("names Robin Vale for owner, but the record says Test agent", self.found(
                    wb.Project(self.root), line.format(self.ACCOUNT))[0])
                for name in (wb.TEST_AGENT, "Platform / infrastructure owner", "TBD"):
                    self.assertEqual(self.found(self.project, line.format(name)), [])
        self.set_kind(test=False)
        project = wb.Project(self.root)
        for line in (table, "**Owner:** {}"):
            self.assertEqual(self.found(project, line.format(self.ACCOUNT)), [])
        self.assertIn("this is a real project", self.found(project, "Approved by Test agent")[0])

    def test_somebody_else_in_the_record_is_not_the_approver(self):
        """Several people work on a real project: a decider, somebody consulted, the approver of the last cycle."""
        self.set_kind(test=False)
        adr = {"id": "ADR-001", "status": "accepted", "deciders": ["Kim Berg", self.ACCOUNT],
               "acceptedBy": {"by": "Kim Berg"}}
        approvals = [("C001", {"checkpoint": "CP7a", "by": self.ACCOUNT, "refs": ["DEM-001"]}),
                     ("C001", {"checkpoint": "CP7a", "by": "Vera Lang", "refs": ["DEM-002"]}),
                     ("C002", {"checkpoint": "CP7a", "by": "Ada Example", "refs": ["DEM-001"]})]
        names = wb._Names(wb.Project(self.root))
        names.approvals = approvals
        page = "02-Current/architecture-brief.md"
        with mock.patch.object(names.project, "item", {"ADR-001": adr}.get):
            for line, by in (("Accepted by {} (ADR-001)", "Kim Berg"),
                             ("Storyboard approved by {} (CP7a)", "Ada Example"),
                             ("Storyboard approved by {} (CP7a, DEM-001)", "Ada Example"),
                             ("C002: storyboard approved by {} (CP7a)", "Ada Example")):
                with self.subTest(line):
                    self.assertIn("but the record says", names.problems(page, line.format(self.ACCOUNT))[0])
                    self.assertEqual(names.problems(page, line.format(by)), [])
            for line, old in (("Decided by Robin Vale and Kim Berg (ADR-001)", ""),
                              ("Storyboard approved by Vera Lang (CP7a)", ""),
                              ("Storyboard approved by Vera Lang (CP7a) and ADR-001 accepted by Kim Berg", ""),
                              ("C001: storyboard approved by Robin Vale (CP7a)", ""),
                              ("Storyboard approved by Robin Vale (CP7a)", "Storyboard approved by Robin Vale (CP7a)")):
                with self.subTest(line, old=old):
                    self.assertEqual(names.problems(page, line, old), [])
            adr["context"] = "Robin Vale gave the go for the budget."
            self.assertEqual(names.problems(page, "Budget approved by Robin Vale (ADR-001)"), [])

    def test_an_approver_known_only_from_cycle_history_can_be_wrong(self):
        self.approve_storyboard(wb.TEST_AGENT)
        entry = self.project.cycle_record("C000")
        entry["approvals"].append({**entry["approvals"][-1], "checkpoint": "CP7b", "by": self.ACCOUNT})
        self.project.save_cycle_record(entry)
        problems = self.found(wb.Project(self.root), f"Storyboard approved by {self.ACCOUNT} (CP7a)")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(f"names {self.ACCOUNT} for CP7a, but the record says {wb.TEST_AGENT}", problems[0])

    def test_default_work_copy_remembers_the_signed_in_person(self):
        self.approve_storyboard(wb.TEST_AGENT)
        self.command("cycle", "start", "--record", str(self.root), "--user", self.ACCOUNT)
        work = wb.Project(self.root.with_name(f"{self.root.name}-work"))
        self.assertEqual(self.found(work, f"Storyboard approved by {self.ACCOUNT} (CP7a)", wb.BRIEF), [
            f"{wb.BRIEF} line 3: names {self.ACCOUNT} for CP7a, but the record says {wb.TEST_AGENT}"])

    def stopped(self, by):
        self.approve_storyboard(by)
        if by == ASKED:
            manifest = self.project.require_manifest()
            manifest["people"]["reviewers"] = [self.ACCOUNT]
            self.project.save_manifest(manifest)
        evidence = self.real() if by == ASKED else ()
        work = self.started(*evidence)
        if not evidence:  # Whoever is signed in did something.
            self.command("readiness", "--root", str(work.root), "--attest", "R6=pass", "--by", self.ACCOUNT, "--write")
        page = self.write_pages(work) / "agenda.md"
        wb.write_text(page, page.read_text("utf-8").replace(wb.TEST_RECORD_BANNER, "")
                      + f"\nStoryboard approved by {self.ACCOUNT} (CP7a)\n")
        before, draft = pages(self.root), page.read_bytes()
        with self.assertRaisesRegex(wb.WorkbenchError, "names the wrong person"):
            wb.write_review(work, "full", None, wb.VERSION, base=self.project)
        self.assertEqual(page.read_bytes(), draft)  # A refused review changes nothing.
        for step in (lambda: deliver_review(work), lambda: wb._check_names(self.project, work)):
            with self.assertRaisesRegex(wb.WorkbenchError, "names the wrong person") as failed:
                step()
            line = next(n for n, text in enumerate(page.read_text("utf-8").splitlines(), 1) if self.ACCOUNT in text)
            self.assertEqual(failed.exception.details, [
                f"{page.relative_to(work.root).as_posix()} line {line}: names Robin Vale for CP7a, but the record says {by}"])
        wb.write_text(page, page.read_text("utf-8").replace(self.ACCOUNT, by))
        deliver_review(work)
        self.assertEqual(pages(self.root), before)
        # Somebody changes the page after the review: the save stops, too.
        wb.write_text(page, page.read_text("utf-8").replace(f"approved by {by}", f"approved by {self.ACCOUNT}"))
        record = wb.Project(self.root, Path(evidence[1]) if evidence else None)
        with mock.patch.object(wb, "review_changes", return_value=[]):
            with self.assertRaisesRegex(wb.WorkbenchError, "names the wrong person"):
                wb._preflight(record, work, "C001")

    def test_a_step_result_with_a_wrong_name_is_not_stored(self):
        self.approve_storyboard(wb.TEST_AGENT)
        work, path = self.started(), self.tmp / "result.json"
        self.command("readiness", "--root", str(work.root), "--attest", "R6=pass", "--by", self.ACCOUNT, "--write")
        for name in (self.ACCOUNT, wb.TEST_AGENT):
            wb.write_json(path, {"skill": "arch-context", "version": wb.VERSION, "cycle": "C001", "status": "ok",
                                 "summary": f"Storyboard approved by {name} (CP7a)", "writes": [], "stateChanges": [],
                                 "routes": [], "userPrompts": [], "errors": []})
            check = ("envelope", "check", "--root", str(work.root), str(path), "--record")
            if name == self.ACCOUNT:
                self.assertIn("names Robin Vale", str(self.refused(*check)))
                self.assertFalse(work.path("11-Cycle-History/C001/envelopes").exists())
            else:
                self.command(*check)

    def test_unknown_names_warn_in_lint_save_preview_and_envelope(self):
        self.approve_storyboard(wb.TEST_AGENT)
        work, path = self.started(), self.tmp / "result.json"
        sentence = "Messages accepted by Queue Storage are kept for seven days (CP7a)."
        page = self.write_pages(work, f"# Agenda\n\n{sentence}\n") / "agenda.md"
        deliver_review(work)
        line = next(n for n, text in enumerate(page.read_text("utf-8").splitlines(), 1) if text == sentence)
        warning = f"names Queue Storage for CP7a, but the record says {wb.TEST_AGENT}"
        lint = self.command("lint", "--root", str(work.root))
        preview = self.command("cycle", "summary", "--record", str(self.root), "--work", str(work.root))
        for result in (lint, preview):
            self.assertIn(f"{page.relative_to(work.root).as_posix()} line {line}: {warning}", result["warnings"])

        wb.write_json(path, {"skill": "arch-context", "version": wb.VERSION, "cycle": "C001", "status": "ok",
                             "summary": sentence, "writes": [], "stateChanges": [], "routes": [], "userPrompts": [],
                             "errors": []})
        envelope = self.command("envelope", "check", "--root", str(work.root), str(path), "--record")
        self.assertIn(f"summary line 1: {warning}", envelope["warnings"])
        self.assertTrue(envelope["recorded"])

    def test_a_wrong_name_stops_the_review_and_the_save_of_a_test_project(self):
        self.stopped(wb.TEST_AGENT)

    def test_a_wrong_name_stops_the_review_and_the_save_of_a_real_project(self):
        self.stopped(ASKED)


class NewProject(uploads.NewProjectCase):
    def init(self, name, *place):
        root = self.tmp / name / "Architecture"
        self.command("init", "--root", str(root), "--name", "Example", "--customer", "Contoso", "--initiative", "Pilot",
                     "--classification", "General", "--primary-owner", OWNER, *place)
        return wb.Project(root)

    # AC-001, AC-002
    def test_only_a_test_project_is_started_by_the_test_agent(self):
        for name, starter, place in (
                ("test", wb.TEST_AGENT, ("--backend", "local", "--test-record")),
                ("real", OWNER, ("--sharepoint-url", uploads.FOLDER, "--backend", "onedrive-sync"))):
            with self.subTest(name):
                project = self.init(name, *place)
                self.assertEqual(project.cycle_record("C000")["startedBy"], starter)
                people = project.require_manifest()["people"]
                self.assertEqual((people["primaryOwner"], people["deciders"]), (starter, [starter]))

    # AC-009
    def test_every_page_of_a_new_test_project_has_the_note(self):
        test = pages(self.init("test", "--backend", "local", "--test-record").root)
        real = pages(self.init("real", "--sharepoint-url", uploads.FOLDER, "--backend", "onedrive-sync").root)
        self.assertEqual({name: text.count(wb.TEST_RECORD_BANNER) for name, text in test.items()}, dict.fromkeys(test, 1))
        self.assertEqual({name for name, text in real.items() if wb.TEST_RECORD_BANNER in text}, set())


class InventedPeople(unittest.TestCase):
    # AC-003
    def test_the_author_of_the_design_is_in_no_example_and_no_test(self):
        author = re.search(r'^owner: "(.+)"$', (BASE / "docs/implementation-design.md").read_text("utf-8"), re.M)[1]
        words = [word.casefold() for word in author.split()]
        found = [path.relative_to(BASE).as_posix() for path in (BASE / "tests").rglob("*")
                 if path.suffix in (".py", ".json", ".md") and any(
                     re.search(rf"\b{re.escape(word)}\b", path.read_text("utf-8").casefold()) for word in words)]
        self.assertEqual(found, [])


class TestNote(CycleCase):
    COPY = "01-Evidence/snapshots/notes.md"
    TYPED = "> **Test record:** not a system of record."

    @staticmethod
    def notes(text):
        return len(re.findall(r"^> \*\*Test record:\*\*", text, re.M))

    typed = False

    def write_pages(self, work, *args, **kwargs):
        """The skill typed its own note on the agenda, and the helper's note twice on the brief."""
        pack = super().write_pages(work, *args, **kwargs)
        if self.typed:
            for path, note in (pack / "agenda.md", self.TYPED), (work.path(wb.BRIEF), wb.TEST_RECORD_BANNER):
                heading, _, rest = path.read_text("utf-8").partition("\n")
                wb.write_text(path, f"{heading}\n\n{note}\n\n{self.TYPED}\n{rest}")
        return pack

    def finished(self):
        work, output = self.reviewed_work(ASKED), self.tmp / "out" / "handoff"
        self.assertEqual(wb.review_changes(work), [])
        self.command("cycle", "handoff", "--record", str(self.root), "--work", str(work.root), "--draft", str(output),
                     "--user", ASKED)
        uploads.upload(output, self.target())
        code, text = self.save(self.root, "yes", cycle="C001", by=ASKED)
        self.assertEqual(code, 0, text)
        return pages(output), pages(self.root)

    # AC-009
    def test_every_page_of_a_finished_test_cycle_has_the_note_once(self):
        before = pages(self.root)
        old = {name for name in before if name.startswith(("08-Reviews/C000", "11-Cycle-History/C000"))}
        self.assertTrue(old)
        for name in old:  # An earlier version didn't write the note there.
            wb.write_text(self.root / name, before[name].replace(wb.TEST_RECORD_BANNER, "").rstrip() + "\n")
        wb.write_text(self.root / self.COPY, "# Notes\n\nA copy of a source.\n")
        before = pages(self.root)
        self.typed = True
        for place, found in zip(("upload", "project"), self.finished()):
            with self.subTest(place):
                kept = {*old, *(name for name in before if name.startswith(("01-Evidence/snapshots/",
                                                                            wb.SOURCE_FILES + "/")))}
                self.assertEqual({name: found[name] for name in kept & set(found)},
                                 {name: before[name] for name in kept & set(found)})
                current = {name: text for name, text in found.items() if name not in kept}
                self.assertEqual({name for name, text in current.items()
                                  if self.notes(text) != 1 or wb.TEST_RECORD_BANNER not in text}, set())

    def test_a_real_project_has_no_note(self):
        work = self.started(*self.real())
        before = {name for name, text in pages(work.root).items() if wb.TEST_RECORD_BANNER in text}
        self.write_pages(work)
        deliver_review(work)
        after = {name for name, text in pages(work.root).items() if wb.TEST_RECORD_BANNER in text}
        self.assertEqual(after - before, set())

    def test_a_page_without_a_heading_gets_the_note_at_the_top(self):
        work = self.started()
        page = wb.meeting_pack(work) / "agenda.md"
        wb.write_text(page, "Review the scope.\n")
        for name in ("question-sheet.md", "slide-outline.md"):
            wb.write_text(page.parent / name, "# Page\n")
        deliver_review(work)
        text = page.read_text("utf-8")
        self.assertEqual(text.count(wb.TEST_RECORD_BANNER), 1, text)
        self.assertLess(text.index(wb.TEST_RECORD_BANNER), text.index("Review the scope."))

    def test_upload_prepare_marks_unreviewed_pages_and_preserves_review_proof(self):
        draft = self.manual_draft()
        prepare = ("upload", "prepare", "--folder", str(draft))
        note = draft / "11-Cycle-History/C001/remarks.md"
        wb.write_text(note, "# Remarks\n\nNotes for handoff.\n")
        summary = draft / wb.CONTEXT_SUMMARY
        wb.write_text(summary, "# Context summary\n\nNotes from the skill.\n")
        sources = (draft / self.COPY, draft / uploads.NOTES)
        for source in sources:
            wb.write_text(source, "# Original source\n")
        self.command(*prepare)
        for page in (note, summary):
            self.assertEqual(page.read_text("utf-8").count(wb.TEST_RECORD_BANNER), 1)
            rel = page.relative_to(draft).as_posix()
            self.assertEqual(wb.read_json(draft / wb.TRANSFER_LIST)["files"][rel], wb._digest(page))
        for source in sources:
            self.assertEqual(source.read_text("utf-8"), "# Original source\n")
        report = draft / wb.REVIEWS_DIR / "C001" / "review.json"
        reviewed = next(draft / rel for rel in wb.read_json(report)["reviewedInputs"]
                        if rel.endswith(".md") and not rel.startswith("01-") and (draft / rel).is_file())
        unmarked = reviewed.read_text("utf-8").replace(wb.TEST_RECORD_BANNER + "\n\n", "")
        wb.write_text(reviewed, unmarked)
        self.assertIn("review", self.refused(*prepare)["error"])
        self.assertEqual(reviewed.read_text("utf-8"), unmarked)


if __name__ == "__main__":
    unittest.main()
