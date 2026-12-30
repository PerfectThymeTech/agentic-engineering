"""Test projects (issue #472): only the test agent acts in them, and every page says that it is a test."""
import re
import unittest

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
        named = [path for path in work.root.rglob("*.json") if ASKED in path.read_text("utf-8")]
        self.assertEqual(named, [])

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

    # AC-002
    def test_a_real_project_keeps_every_name(self):
        work = self.started(*self.real())
        self.assertEqual(wb.lock_status(self.reload())["heldBy"], ASKED)
        self.assertEqual(self.ask(work, "With a name?", "--by", ASKED), (ASKED, "human"))
        entry = wb.Project(work.root).cycle_record("C001")
        self.assertEqual(entry["startedBy"], ASKED)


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
                self.assertEqual(project.require_manifest()["people"]["primaryOwner"], OWNER)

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
        for place, found in zip(("upload", "project"), self.finished()):
            with self.subTest(place):
                kept = {*old, *(name for name in before if name.startswith(("01-Evidence/snapshots/",
                                                                            wb.SOURCE_FILES + "/")))}
                self.assertEqual({name: found[name] for name in kept & set(found)},
                                 {name: before[name] for name in kept & set(found)})
                current = {name: text for name, text in found.items() if name not in kept}
                self.assertEqual({name for name, text in current.items() if text.count(wb.TEST_RECORD_BANNER) != 1},
                                 set())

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
