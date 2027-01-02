"""One block per save (issue #468): one command on the PC and one line back to Cowork."""
import contextlib
import datetime as dt
import io
import json
import os
import re
import shutil
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

import test_direct_upload as uploads  # The module only, so that its cases don't run twice.
from support import deliver_review, seal, tree, wb
from test_direct_upload import LIST, PERSON, files_of, upload

REMARKS = "11-Cycle-History/C001/remarks.md"  # Not a design file, so the review stays valid.
LABEL = "Copy this line into Cowork:"
SAVED = r"C001 saved, \d+ files, check [0-9a-f]{6}"
# As written in Cowork, and as OneDrive returns them with a label.
OFFICE = {"01-Evidence/sources/request.docx": (b"PK\x03\x04 text", b"\xd0\xcf\x11\xe0 protected"),
          "01-Evidence/sources/costs.xlsx": (b"PK\x03\x04 table", b"PK\x03\x04 table with a label"),
          "01-Evidence/sources/letter.pdf": (b"%PDF-1.7 text", b"%PDF-1.7 text with a label")}
NOT_COMPARED = "content of these files wasn't compared, because Microsoft 365 may change them: costs.xlsx, letter.pdf, request.docx."
NEXT = "For the {} cycle, open a new conversation in Cowork and write: {} architecture design for "


class Closed(BaseException):
    """The window was closed: nothing of the command runs any more."""


def put_office(root, version):
    for rel, contents in OFFICE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents[version])


class SaveMixin:
    def save(self, record, *answers, cycle=None, terminal=True, by=PERSON):
        answers, self.prompts, out = list(answers), [], io.StringIO()

        def answer(prompt=""):
            self.prompts.append(prompt)
            print(prompt)
            if not answers:
                raise EOFError
            reply = answers.pop(0)
            if isinstance(reply, BaseException):
                raise reply
            return reply() if callable(reply) else reply

        argv = ["save", "--root", str(record), "--by", by, *(["--cycle", cycle] if cycle else [])]
        with (mock.patch.dict(os.environ, LOCALAPPDATA=str(self.tmp / "local")),
              mock.patch("builtins.input", answer),
              mock.patch.object(sys, "stdin", mock.Mock(isatty=lambda: terminal)),
              contextlib.redirect_stdout(out), contextlib.redirect_stderr(out)):
            try:
                code = wb.main(argv)
            except SystemExit as stop:
                code = stop.code
        text = out.getvalue()
        self.assertNotIn("invalid choice: 'save'", text)
        self.assertNotRegex(text, r'^\s*[{}]|": ')
        # Every way to a saved cycle or project names the next conversation, and no other one does.
        sentence = NEXT.format("next", "Continue") if cycle else NEXT.format("first", "Run")
        self.assertEqual(text.count(sentence), int(code == wb.EXIT_OK), text)
        self.assertEqual(text.count("open a new conversation"), text.count(sentence), text)
        return code, text

    @staticmethod
    def line(text):
        return text.rstrip().splitlines()[-1]

    def assert_line(self, text, pattern):
        self.assertEqual(text.rstrip().splitlines()[-2], LABEL, text)
        self.assertRegex(self.line(text), f"^{pattern}$")


class SaveCycle(SaveMixin, uploads.UploadCase):
    def setUp(self):
        super().setUp()
        slug = self.project.require_manifest()["project"]["id"].removeprefix("PRJ-")
        self.private = self.tmp / "local/ArchWorkbench" / slug
        self.work = self.private / "C001/work"

    def uploaded(self, user=PERSON):
        """A reviewed cycle in the project, and the line that Cowork expects back."""
        output, result = self.handoff(user)
        upload(output, self.target())
        return result.get("savedLine")

    def prepared(self, folder):
        """The upload of a corrected cycle."""
        seal(folder)
        result = self.command("upload", "prepare", "--folder", str(folder))
        if self.target().exists():
            shutil.rmtree(self.target())
        upload(folder, self.target())
        return result.get("savedLine")

    def replacement_handoff(self):
        work, output = wb.Project(self.tmp / "cowork"), self.tmp / "out" / "replacement"
        (work.root / REMARKS).write_text("A newer note\n", encoding="utf-8")
        result = wb.prepare_handoff(self.project, work, output, PERSON)
        return output, result["savedLine"]

    def run_save(self, *answers, **options):
        return self.save(self.project.root, *answers, cycle="C001", **options)

    def state(self):
        return self.reload().require_manifest()["state"]

    def details(self):
        return json.loads((self.private / "last-save.json").read_text(encoding="utf-8"))

    def single(self, *argv):
        with mock.patch.dict(os.environ, LOCALAPPDATA=str(self.tmp / "local")):
            return self.cli(*argv)

    def interrupt(self, name):
        """Close the window at the first call of one helper function."""
        with mock.patch.object(wb, name, side_effect=Closed), self.assertRaises(Closed):
            self.run_save("yes")

    def printed_discard(self, text):
        """The arguments of the discard command that the message prints for PowerShell."""
        command = next(line for line in text.splitlines() if " cycle discard " in line)
        return ["cycle", "discard", *(value.replace("''", "'") if value else word for value, word in re.findall(
            r"'((?:[^']|'')*)'|(\S+)", command.split(" cycle discard ", 1)[1]))]

    def test_yes_saves_and_gives_the_line_that_cowork_expects(self):
        expected = self.uploaded()
        code, text = self.run_save("yes")
        self.assertEqual(code, 0, text)
        self.assert_line(text, SAVED)
        self.assertEqual(self.line(text), expected)
        self.assertEqual((self.state()["currentCycle"], self.state()["lock"]["heldBy"]), ("C001", None))
        self.assertEqual(len(self.prompts), 1, "a local test project is only asked for the final confirmation")
        name = self.project.require_manifest()["project"]["name"]
        self.assertIn(f"Save C001 in {name} as {wb.TEST_AGENT}?", self.prompts[0])
        self.assertLess(text.index("last-save.json"), text.index(self.prompts[0]))
        self.assertEqual((self.details()["status"], self.details()["line"]), ("saved", expected))

    def test_a_finding_corrected_before_its_first_review_is_closed_and_saved(self):
        """#710: the review waited for texts that had to be corrected, and round 1 only saw the corrected state."""
        work = wb.Project(self.tmp / "cowork")
        self.command("cycle", "start", "--record", str(self.copy_tree("private-base")), "--work", str(work.root), "--user", PERSON)
        work = wb.Project(work.root)
        old, new = "Photos stay on the phone.", "Photos are deleted after a week."
        pack = self.write_pages(work, f"# Agenda\n\n{old}\n")
        wb.write_text(pack / "slide-outline.md", f"# Photos\n\n| 1 | Photos | {old} | DRV-001 |\n")
        rel = pack.relative_to(work.root).as_posix()
        source = next(s for s in work.items("SRC") if s["status"] == "included")
        fact = wb.add_item_with_rules(work, "EVD", {
            "sourceId": source["id"], "sourceType": source["type"], "sourceDate": "2026-01-15", "statement": new,
            "statementType": "fact", "topics": ["TOP-business"], "confidence": "medium", "freshness": "current"})["id"]
        agenda, slides = (wb.add_item_with_rules(work, "F", {
            "type": "CONFLICT", "severity": severity, "dimension": "consistency", "evidence": [fact], "consequence": "Delay",
            "description": f"The {name} keeps the photos.", "affectedArtifacts": [f"{rel}/{name}"]})["id"]
            for severity, name in (("major", "agenda.md"), ("blocking", "slides.pptx")))
        wrong = next(key for key in wb.reading(work)["read"] if key.startswith(f"{rel}/agenda.md"))
        wb.reading(work, {"changed": {wrong: f"{fact}: a week"}})
        wb.reading(work, {"right": list(wb.reading(work)["read"])})
        with self.assertRaisesRegex(wb.WorkbenchError, "correct what"):
            wb.write_review(work, "full", None, wb.VERSION)
        for name in ("agenda.md", "slide-outline.md"):
            wb.write_text(pack / name, (pack / name).read_text("utf-8").replace(old, new))
        self.assertLessEqual({agenda, slides}, set(deliver_review(work)["findings"]))
        wb.summarize_cycle(wb.Project(self.tmp / "private-base"), work)
        pages = (f"{rel}/agenda.md", "11-Cycle-History/C001/cycle-summary.md")
        for page in pages:
            self.assertIn("keeps the photos", work.path(page).read_text("utf-8"), page)
        card = wb.add_item_with_rules(work, "Q", {"variant": "finding-disposition", "ref": slides,
                                      "title": "Are the slides right now?", "whyItMatters": "Delay"})["id"]
        with self.assertRaisesRegex(wb.WorkbenchError, "changed since the finding was written.*--no-longer-detected"):
            wb.mark_asked(work, card)
        review = deliver_review(work, "affected", [f"{agenda}={rel}/agenda.md", f"{slides}={rel}/slides.pptx"])
        self.assertEqual(review["resolutionRefs"][slides], [f"{rel}/slide-outline.md"])
        settled = wb.settle_findings(work)
        self.assertEqual((settled["autoResolved"], settled["needsPerson"]), ([agenda], [slides]))
        wb.mark_asked(work, card)
        shown = wb.render_card(work, work.item(card), "native")["options"]
        self.assertEqual(shown[1]["label"], "Yes, it's resolved")
        wb.apply_answer(work, card, 2, None, PERSON, response_source="human")
        wb.dispose_finding(work, slides, "resolved", PERSON, "The slides are right", None, None, None)
        deliver_review(work)  # The last review checks the whole cycle first.
        with mock.patch.object(self, "reviewed_work", lambda user: work):
            self.uploaded()
        self.assertEqual(self.run_save("yes")[0], 0)
        saved = self.reload()
        self.assertEqual({saved.item(f)["disposition"] for f in (agenda, slides)}, {"resolved"})
        for page in (wb.CURRENT_STATUS, *pages):
            self.assertNotIn("keeps the photos", saved.path(page).read_text("utf-8"), page)

    def test_labelled_office_files_are_saved_and_the_next_cycle_works(self):
        office = "01-Evidence/sources/request.docx"
        pages, base = self.write_pages, self.copy_tree

        def downloaded(name):
            """Cowork reads other bytes of the same file than the PC."""
            copy = base(name)
            (copy / office).write_bytes(OFFICE[office][0])
            return copy

        def with_new_files(work):
            put_office(work.root, 0)
            return pages(work)

        (self.project.root / office).parent.mkdir(parents=True, exist_ok=True)
        (self.project.root / office).write_bytes(OFFICE[office][1])
        with (mock.patch.object(self, "copy_tree", downloaded),
              mock.patch.object(self, "write_pages", with_new_files)):
            expected = self.uploaded()
        for rel in OFFICE:
            if (self.target() / rel).exists():
                (self.target() / rel).write_bytes(OFFICE[rel][1])
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertIn(NOT_COMPARED.replace(", request.docx", ""), text)
        self.assertNotIn("Warning:", text)
        self.assertEqual((self.project.root / office).read_bytes(), OFFICE[office][1])

        work = self.start_cycle(PERSON)
        self.write_pages(work)
        deliver_review(work)
        put_office(self.project.root, 0)  # OneDrive changes them again while the cycle is open.
        (work.root / office).write_bytes(b"PK\x03\x04 Another request")
        self.assertIn(f"{office}: the project keeps its saved version", str(wb.summarize_cycle(self.project, work)))
        self.commit(work)
        self.assertEqual(self.state()["currentCycle"], "C002")
        self.assertEqual((self.project.root / office).read_bytes(), OFFICE[office][0])

    # #645
    def test_files_that_cowork_made_for_the_meeting_are_saved_in_its_folder(self):
        made = {"slides.pptx": b"PK\x03\x04 better slides", "costs-for-the-board.docx": b"PK\x03\x04 one page"}
        pages = self.write_pages

        def with_own_files(work):
            pack = pages(work)
            for name, content in made.items():
                (pack / name).write_bytes(content)
            return pack

        with mock.patch.object(self, "write_pages", with_own_files):
            expected = self.uploaded()
        for name in made:
            uploaded, = self.target().rglob(name)
            self.assertEqual(uploaded.read_bytes(), made[name])
            uploaded.write_bytes(made[name] + b" with a label")
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        pack = wb.latest_meeting_pack(wb.Project(self.project.root))
        saved = {path.name: path.read_bytes() for path in pack.iterdir() if path.suffix in (".docx", ".pptx")}
        self.assertEqual(saved, {name: content + b" with a label" for name, content in made.items()})

    def test_the_summary_names_the_changes_before_the_question(self):
        self.uploaded()
        _, text = self.run_save("no")
        self.assertRegex(text[:text.index(self.prompts[0])], r"\d+ project files? change")

    def test_internal_notes_are_no_warnings(self):
        self.uploaded()
        real = wb._save_cycle_summary
        image = ["DIA-001: source-only, no current render", "arch-visualize: renderer-unavailable: DIA-001 is stored source only",
                 "arch-visualize: no-current-render: DIA-001 is stored source only"]
        internal = ["11-Cycle-History/C001/envelopes/01-arch-context.json: duplicate-removed: EVD-005 was a duplicate",
                    "11-Cycle-History/C001/cycle.json: questions.asked is 1, but 2 were asked live; the commit records 2"]
        real_ones = ["ADR-001: its title differs", "11-Cycle-History/C001/envelopes/02-arch-adr.json: this result of arch-adr "
                     "is failed, but its latest one, 11-Cycle-History/C001/envelopes/03-arch-adr.json, is ok and counts"]
        reported = "11-Cycle-History/C001/envelopes/01-arch-context.json: source-unreadable: The contract could not be read."
        closed = [{"id": f"F-00{n}", "note": "resolved by re-review C001 (iteration 2): no longer detected"} for n in (1, 2)]

        def with_warnings(*args):
            summary, *rest = real(*args)
            return {**summary, "warnings": [*image, *internal, *real_ones, reported], "autoResolved": closed}, *rest

        with mock.patch.object(wb, "_save_cycle_summary", side_effect=with_warnings):
            _, text = self.run_save("yes")
        self.assertEqual(re.findall("Warning: (.*)", text), [*real_ones, "The contract could not be read."])
        self.assertIn("The reviews of this cycle closed 2 findings.", text)
        self.assertNotRegex(text, "F-001|re-review|iteration")
        self.assertEqual(self.details()["summary"]["warnings"][:3], image)

    def test_yes_cannot_confirm_a_summary_from_another_window(self):
        self.uploaded()

        def summarize_again():
            (self.work / REMARKS).write_text("New notes\n", encoding="utf-8")
            wb.summarize_cycle(self.reload(), wb.Project(self.work))
            return "yes"

        code, text = self.run_save(summarize_again)
        self.assertNotEqual(code, wb.EXIT_OK, text)
        self.assertIn("summary changed after it was shown", text)
        self.assertEqual(self.state()["currentCycle"], "C000")
        self.assertEqual((self.work / REMARKS).read_text(encoding="utf-8"), "New notes\n")
        self.assertEqual(self.run_save("yes")[0], wb.EXIT_OK)

    def test_no_leaves_nothing_behind_and_the_same_block_works_again(self):
        expected, before = self.uploaded(), tree(self.project.root)
        code, text = self.run_save("no")
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assert_line(text, r"C001 not saved: .+")
        self.assertNotIn("check", self.line(text))
        self.assertFalse(self.work.exists())
        self.assertEqual(self.state()["lock"]["heldBy"], None)
        self.assertEqual({k for k, v in before.items() if tree(self.project.root).get(k) != v} - {wb.MANIFEST}, set())
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)

    def test_only_yes_counts_as_confirmation(self):
        self.uploaded()
        for reply in ("", "ok", "maybe"):
            with self.subTest(reply=reply):
                code, _ = self.run_save(reply)
                self.assertEqual((code, self.state()["currentCycle"]), (wb.EXIT_ONBOARDING, "C000"))

    def test_a_corrected_upload_is_saved_after_no(self):
        draft = self.manual_draft()
        first = self.prepared(draft)
        self.assertEqual(self.run_save("no")[0], wb.EXIT_ONBOARDING)
        (draft / REMARKS).write_text("Corrected notes\n", encoding="utf-8")
        second = self.prepared(draft)
        self.assertNotEqual(first, second)
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, second), text)
        self.assertTrue((self.project.root / REMARKS).read_text(encoding="utf-8").endswith("Corrected notes\n"))

    def test_a_closed_window_at_the_question_continues_with_the_same_block(self):
        for reply, code in (("yes", 0), ("no", wb.EXIT_ONBOARDING)):
            with self.subTest(reply=reply):
                self.setUp()
                self.uploaded()
                self.assertEqual(self.run_save()[0], wb.EXIT_ONBOARDING)
                self.assertTrue(self.work.is_dir())
                self.assertEqual(self.state()["lock"]["heldBy"], wb.TEST_AGENT)
                result, text = self.run_save(reply)
                self.assertEqual(result, code, text)
                self.assertRegex(text, r"\d+ project files? change")
                self.assertEqual(self.state()["lock"]["heldBy"], None)
                self.assertEqual(self.work.exists(), reply == "yes")

    def test_a_changed_working_copy_stays_after_no(self):
        self.uploaded()
        self.run_save()
        (self.work / REMARKS).write_text("The person's own note\n", encoding="utf-8")
        code, text = self.run_save("no")
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertEqual((self.work / REMARKS).read_text(encoding="utf-8"), "The person's own note\n")
        self.assertEqual(self.state()["lock"]["heldBy"], wb.TEST_AGENT)
        code, result = self.single(*self.printed_discard(text))
        self.assertEqual(code, 0, result)
        self.assertFalse(self.work.exists())
        self.assertEqual(self.state()["lock"]["heldBy"], None)

    def test_an_unchanged_copy_of_an_older_upload_is_replaced(self):
        draft = self.manual_draft()
        self.prepared(draft)
        self.run_save()
        (draft / REMARKS).write_text("Corrected notes\n", encoding="utf-8")
        expected = self.prepared(draft)
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertTrue((self.root / REMARKS).read_text(encoding="utf-8").endswith("Corrected notes\n"))
        self.assertNotIn("Nothing was saved", text)

    def test_a_changed_copy_of_an_older_upload_stops_with_the_command_that_removes_it(self):
        draft = self.manual_draft()
        self.prepared(draft)
        self.run_save()
        (self.work / REMARKS).write_text("Written on this computer\n", encoding="utf-8")
        (draft / REMARKS).write_text("Corrected notes\n", encoding="utf-8")
        expected = self.prepared(draft)
        code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assertEqual((self.prompts, self.state()["currentCycle"]), ([], "C000"))
        self.assertEqual(self.single(*self.printed_discard(text))[0], 0)
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)

    def test_a_refused_replacement_preserves_the_older_copy_and_lock(self):
        draft = self.manual_draft()
        self.prepared(draft)
        self.run_save()
        before, lock = tree(self.work), self.state()["lock"]
        self.assertEqual(lock["heldBy"], wb.TEST_AGENT)
        path = self.target() / "11-Cycle-History/C001/cycle.json"
        original = wb.read_json(path)
        for changes, error in (({"recordId": "a" * 32, "handoffDigest": "b" * 64}, "recordId mismatch"), ({"handoffDigest": "b" * 64}, "reviewed handoff changed"),
                               ({"handoffDigest": None}, "doesn't come from `cycle handoff`")):
            with self.subTest(error=error):
                wb.write_json(path, {key: value for key, value in {**original, **changes}.items() if value is not None})
                wb._write_transfer_list(self.target(), wb._upload_digests(self.target()))
                code, text = self.run_save("yes")
                self.assertNotEqual(code, 0, text)
                self.assertIn(error, text)
                self.assertEqual(tree(self.work), before)
                self.assertEqual(self.state()["lock"], lock)

    def test_without_a_terminal_nothing_is_imported(self):
        self.uploaded()
        before = tree(self.project.root)
        code, text = self.run_save(terminal=False)
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertIn("a person has to run this block in PowerShell", text)
        self.assertEqual(tree(self.project.root), before)
        self.assertFalse(self.work.exists())

    def test_files_that_still_arrive_only_need_another_run(self):
        expected = self.uploaded()
        for name in (next(name for name in files_of(self.target()) if name.endswith(".md")), LIST):
            with self.subTest(name=name):
                path = self.target() / name
                content = path.read_bytes()
                path.unlink()
                before = tree(self.project.root)
                code, text = self.run_save("yes")
                self.assertEqual((code, self.prompts), (1, []), text)
                self.assertNotIn(LABEL, text)
                self.assertIn("run the block again", text)
                self.assertEqual(tree(self.project.root), before)
                path.write_bytes(content)
        code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)

    def test_a_draft_written_by_hand_is_refused_before_anything_is_written(self):
        draft = self.manual_draft(handoffDigest=None)
        wb._write_transfer_list(draft, wb._upload_digests(draft))
        upload(draft, self.target())
        before = tree(self.project.root)
        code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assert_line(text, r"C001 not saved: .*doesn't come from `cycle handoff`, so nothing was written.*")
        self.assertEqual((self.prompts, tree(self.project.root)), ([], before))
        self.assertFalse(self.work.exists())

    def test_a_draft_that_changed_after_its_review_is_refused(self):
        draft = self.manual_draft()
        page = next(rel for rel in files_of(draft) if re.match("0[2-5]-.*[.]md$", rel))
        report = "08-Reviews/C001/review-report.md"
        before = tree(self.project.root)
        for change in ("another review", "another report", "no receipt", "no review", "edited page", "new page"):
            with self.subTest(change=change):
                changed = self.tmp / change
                shutil.copytree(draft, changed)
                review = changed / "08-Reviews/C001/review.json"
                if change == "another review":
                    wb.write_json(review, {**wb.read_json(review), "outcome": "changes-required"})
                elif change == "no receipt":
                    shutil.rmtree(changed / "11-Cycle-History/C001/envelopes")
                elif change == "no review":
                    review.unlink()
                else:
                    added = {"another report": report, "edited page": page}.get(change, "03-Solution-Design/added.md")
                    (changed / added).parent.mkdir(exist_ok=True)
                    with open(changed / added, "a", encoding="utf-8") as text:
                        text.write("Written after the review.")
                self.prepared(changed)
                code, text = self.run_save("yes")
                self.assertNotEqual(code, 0)
                self.assert_line(text, r"C001 not saved: .+[.] Correct the cycle in Cowork[.]")
                self.assertEqual((self.prompts, tree(self.project.root)), ([], before))
                self.assertFalse(self.work.exists())

    def synced(self):
        """The same upload in a folder that OneDrive syncs, where the person's access has to be confirmed."""
        output, result = self.handoff()
        record = self.tmp / "sync/Example/Architecture"
        shutil.copytree(self.project.root, record)
        upload(output, record.parent / wb.DRAFTS_DIR / "C001")
        patcher = mock.patch.dict(os.environ, OneDriveCommercial=str(self.tmp / "sync"))
        patcher.start()
        self.addCleanup(patcher.stop)
        return record, result["savedLine"]

    def expire(self):
        path = self.private / "access.json"
        evidence, passed = wb.read_json(path), wb.now_utc() - dt.timedelta(hours=3)
        wb.write_json(path, {**evidence, "observedAt": wb.iso(passed),
                             "validUntil": wb.iso(passed + dt.timedelta(minutes=55))})

    def test_an_interrupted_write_asks_for_access_again_when_it_expired(self):
        record, expected = self.synced()
        with self.failing_write():
            code, text = self.save(record, "yes", "yes", cycle="C001")
        self.assertEqual(code, wb.EXIT_PARTIAL, text)
        self.expire()
        code, text = self.save(record, "yes", cycle="C001")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertEqual(len(self.prompts), 1)
        self.assertIn(wb.START_QUESTION, self.prompts[0])

    def test_no_with_expired_access_keeps_the_copy_until_the_next_no(self):
        record, _ = self.synced()
        with mock.patch.object(wb, "short_summary", lambda work: self.expire() or "Summary"):
            code, text = self.save(record, "yes", "no", cycle="C001")
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertIn("Run the block again and answer No", text)
        self.assertTrue(self.work.is_dir())
        code, text = self.save(record, "yes", "no", cycle="C001")
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertFalse(self.work.exists())
        self.assertIsNone(wb.Project(record).require_manifest()["state"]["lock"]["heldBy"])

    def test_an_edited_design_file_in_the_working_copy_stops_with_the_discard_command(self):
        self.uploaded()
        self.run_save()
        page = next(path for path in sorted((self.work / "02-Requirements").rglob("*.md")))
        page.write_text("The person's own text\n", encoding="utf-8")
        code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assertEqual((self.prompts, page.read_text(encoding="utf-8")), ([], "The person's own text\n"))
        self.assertEqual(self.single(*self.printed_discard(text))[0], 0)
        self.assertIsNone(self.state()["lock"]["heldBy"])

    def test_an_open_blocker_stops_before_the_question(self):
        self.uploaded()
        summarize = wb._summarize_cycle
        with mock.patch.object(wb, "_summarize_cycle", lambda *args: {
                **summarize(*args), "openBlockingFindings": ["F-999"]}):
            code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.prompts, [])
        self.assert_line(text, r"C001 not saved: .*F-999.*Cowork.*")
        self.assertEqual((self.state()["currentCycle"], self.state()["lock"]["heldBy"]), ("C000", None))

    def test_an_interrupted_import_is_finished_by_the_same_block(self):
        for name in ("_overlay", "_move_folder", "_summarize_cycle"):
            with self.subTest(step=name):
                self.setUp()
                expected = self.uploaded()
                self.interrupt(name)
                code, text = self.run_save("yes")
                self.assertEqual((code, self.line(text)), (0, expected), text)

    def stopped(self, holder=wb.TEST_AGENT, **changes):
        """What a run leaves behind when the computer stops between the lock and the working copy."""
        manifest = self.project.require_manifest()
        manifest["state"]["lock"] = {"heldBy": holder, "since": wb.iso(wb.now_utc()), "cycle": "C001", "flag": None,
                                     "workId": "a" * 32}
        self.project.save_manifest(manifest)
        marker = {"record": str(self.project.root.resolve()), "recordId": manifest["project"]["recordId"],
                  "cycle": "C001", "work": str(self.work.resolve()), "workId": "a" * 32, **changes}
        folder = self.work.parent / "tmpabc"
        folder.mkdir(parents=True)
        (folder / wb.WORK_MARKER).write_text(json.dumps(marker), encoding="utf-8")
        return folder / wb.WORK_MARKER

    def test_a_lock_of_an_own_stopped_run_is_continued(self):
        for command in ("save", "import"):
            with self.subTest(command=command):
                self.setUp()
                self.uploaded()
                self.stopped()
                if command == "save":
                    code, text = self.run_save("yes")
                else:
                    code, text = self.single("cycle", "import", "--record", str(self.project.root), "--draft",
                                             str(self.target()), "--work", str(self.work), "--user", PERSON)
                self.assertEqual(code, 0, text)

    def test_every_other_lock_stays_as_it_is(self):
        cases = {"no marker": None, "another project": {"recordId": "b" * 32}, "another folder": {"work": "C:/other"},
                 "another run": {"workId": "b" * 32}, "another cycle": {"cycle": "C002"}}
        for name, changes in cases.items():
            with self.subTest(name):
                self.setUp()
                self.uploaded()
                marker = self.stopped(**(changes or {}))
                if changes is None:
                    marker.unlink()
                before = tree(self.project.root)
                code, text = self.run_save("yes")
                self.assertNotEqual(code, 0)
                self.assert_line(text, r"C001 not saved: .+")
                self.assertEqual(tree(self.project.root), before)

    def test_the_lock_of_another_person_is_refused(self):
        self.uploaded()
        self.stopped("Ann O'Neil")
        before = tree(self.project.root)
        code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assertIn("Ann O'Neil", text)
        self.assertEqual(tree(self.project.root), before)

    def test_an_unchanged_copy_stays_if_it_lost_its_lock(self):
        for when in ("before resume", "while answering No"):
            with self.subTest(when=when):
                self.setUp()
                self.uploaded()
                self.run_save()
                project = self.reload()
                manifest = project.require_manifest()
                lock = manifest["state"]["lock"]

                def take_over():
                    lock.update(heldBy="Ann Example", workId="b" * 32)
                    project.save_manifest(manifest)
                    return "no"

                if when == "before resume":
                    take_over()
                code, text = self.run_save(take_over if when == "while answering No" else "yes")
                self.assertNotEqual(code, wb.EXIT_OK, text)
                self.assertTrue(self.work.is_dir(), text)
                self.assertEqual(self.state()["lock"], lock)

    def discard(self, by=PERSON):
        code, result = self.single("cycle", "discard", "--record", str(self.project.root), "--work", str(self.work),
                                   "--user", by)
        self.assertEqual(code, 0, result)
        return result

    def test_discard_says_what_it_removed_and_released(self):
        self.uploaded()
        self.run_save()
        result = self.discard()
        self.assertEqual((result["discarded"], result["lockReleased"]), ("C001", True))
        self.assertIn("working copy was removed", result["note"])
        self.assertIn("lock was released", result["note"])
        result = self.discard()
        self.assertEqual((result["discarded"], result["lockReleased"]), (None, False))
        self.assertIn("no working copy", result["note"])
        self.assertIn("nobody holds the lock", result["note"])

    def test_discard_releases_the_own_lock_without_a_copy(self):
        self.stopped()
        result = self.discard()
        self.assertEqual((result["discarded"], result["lockReleased"]), (None, True))
        self.assertIsNone(self.state()["lock"]["heldBy"])
        for part in ("no working copy", "lock was released", "another folder"):
            self.assertIn(part, result["note"])

    def test_discard_leaves_the_lock_of_another_person(self):
        self.uploaded()
        self.run_save()
        project = self.reload()
        manifest = project.require_manifest()
        lock = manifest["state"]["lock"]
        lock.update(heldBy="Ann Example", workId="b" * 32)
        project.save_manifest(manifest)
        for discarded, words in (("C001", "working copy was removed"), (None, "no working copy")):
            with self.subTest(discarded=discarded):
                result = self.discard()
                self.assertEqual((result["discarded"], result["lockReleased"]), (discarded, False))
                self.assertIn(words, result["note"])
                self.assertIn("Ann Example", result["note"])
                self.assertEqual(self.state()["lock"], lock)

    def test_discard_leaves_the_lock_of_an_interrupted_write(self):
        self.stopped()
        project = self.reload()
        manifest = project.require_manifest()
        manifest["state"]["lock"]["flag"] = "partial-commit"
        project.save_manifest(manifest)
        before = tree(self.root)
        code, result = self.single("cycle", "discard", "--record", str(self.root), "--work", str(self.work),
                                   "--user", PERSON)
        self.assertEqual(code, wb.EXIT_LOCKED, result)
        self.assertEqual(tree(self.root), before)

    def failing_write(self, arrives=True):
        """The first file is written, but the run fails before it notes that. Or the write itself fails."""
        write = wb._write_verified

        def fail(*args):
            if arrives:
                write(*args)
            raise OSError("synthetic write error")
        return mock.patch.object(wb, "_write_verified", side_effect=fail)

    def test_an_interrupted_write_is_finished_without_a_second_confirmation(self):
        expected = self.uploaded()
        with self.failing_write():
            code, text = self.run_save("yes")
        self.assertEqual(code, wb.EXIT_PARTIAL, text)
        self.assert_line(text, r"C001 not saved: .*run the block again.*")
        before = tree(self.project.root)
        code, text = self.run_save(terminal=False)
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertEqual(tree(self.project.root), before)
        code, text = self.run_save()
        self.assertEqual((code, self.prompts, self.line(text)), (0, [], expected), text)
        self.assertEqual(self.state()["currentCycle"], "C001")

    def assert_saved_without_matching_upload(self, code, text, draft):
        self.assertEqual(code, wb.EXIT_OK, text)
        self.assertIn("C001 is saved in", text)
        self.assertIn("could not verify the current upload", text)
        self.assertNotIn(LABEL, text)
        self.assertNotIn(f"- {draft}", text)
        self.assertEqual((self.details()["status"], self.details()["line"]), ("saved", None))

    def test_a_replacement_manual_draft_does_not_change_the_commit_result(self):
        for interrupted in (False, True):
            with self.subTest(interrupted=interrupted):
                if interrupted:
                    self.tearDown()
                    self.setUp()
                draft = self.manual_draft()
                self.prepared(draft)

                def replace_upload():
                    (draft / REMARKS).write_text("Too late\n", encoding="utf-8")
                    self.prepared(draft)
                    return "yes"

                if interrupted:
                    with self.failing_write():
                        self.assertEqual(self.run_save("yes")[0], wb.EXIT_PARTIAL)
                    replace_upload()
                    code, text = self.run_save()
                else:
                    code, text = self.run_save(replace_upload)
                self.assert_saved_without_matching_upload(code, text, self.target())
                self.assertEqual(self.state()["currentCycle"], "C001")
                self.assertEqual((self.target() / REMARKS).read_text(encoding="utf-8"),
                                 "Too late\n")

    def test_retry_rejects_an_inventory_not_bound_to_the_saved_handoff(self):
        for already_saved, complete_list in ((False, False), (True, False), (True, True)):
            with self.subTest(already_saved=already_saved, complete_list=complete_list):
                if already_saved:
                    self.tearDown()
                    self.setUp()
                expected = self.uploaded()
                replacement, newer = self.replacement_handoff()
                self.assertNotEqual(newer, expected)
                if already_saved:
                    self.assertEqual(self.run_save("yes")[0], wb.EXIT_OK)
                else:
                    with self.failing_write():
                        self.assertEqual(self.run_save("yes")[0], wb.EXIT_PARTIAL)
                if complete_list:
                    shutil.copyfile(replacement / REMARKS, self.target() / REMARKS)
                    self.command("upload", "prepare", "--folder", str(self.target()))
                else:
                    shutil.copyfile(replacement / LIST, self.target() / LIST)
                before = tree(self.target())
                code, text = self.run_save()
                if already_saved:
                    self.assertEqual(code, wb.EXIT_FAIL, text)
                    self.assertIn("already in the project", text)
                    self.assertNotRegex(text, SAVED)
                else:
                    self.assert_saved_without_matching_upload(code, text, self.target())
                self.assertEqual(tree(self.target()), before)
                self.assertEqual(self.state()["currentCycle"], "C001")

    def test_recovery_rechecks_the_upload_after_renewed_access(self):
        record, expected = self.synced()
        replacement, newer = self.replacement_handoff()
        self.assertNotEqual(newer, expected)
        draft = record.parent / wb.DRAFTS_DIR / "C001"
        with self.failing_write():
            self.assertEqual(self.save(record, "yes", "yes", cycle="C001")[0], wb.EXIT_PARTIAL)
        self.expire()

        def finish_syncing():
            shutil.copyfile(replacement / LIST, draft / LIST)
            return "yes"

        code, text = self.save(record, finish_syncing, cycle="C001")
        self.assert_saved_without_matching_upload(code, text, draft)
        self.assertEqual(wb.Project(record).require_manifest()["state"]["currentCycle"], "C001")
        self.assertEqual(len(self.prompts), 1)
        self.assertEqual((draft / LIST).read_bytes(), (replacement / LIST).read_bytes())

    def test_an_unconfirmed_first_lock_write_is_finished_by_the_same_block(self):
        self.uploaded()
        real = wb._checkpoint_publication

        def fail(*args):
            real(*args)
            raise OSError("the answer was lost")

        with mock.patch.object(wb, "_checkpoint_publication", side_effect=fail):
            code, text = self.run_save("yes")
        self.assertEqual(code, wb.EXIT_PARTIAL, text)
        self.assert_line(text, r"^C001 not saved: .*run the block again to finish it\.$")
        code, text = self.run_save()
        self.assertEqual(code, wb.EXIT_OK, text)
        self.assertEqual(self.state()["currentCycle"], "C001")

    def test_a_failed_write_that_no_run_can_finish_says_so(self):
        self.uploaded()
        with self.failing_write(arrives=False):
            first = self.run_save("yes")
        for code, text in (first, self.run_save()):
            self.assertEqual(code, wb.EXIT_PARTIAL, text)
            self.assert_line(text, r"C001 not saved: .*can't finish it.*recovery.*")
        self.assertEqual(self.prompts, [])

    def locked(self, refusals, announced=None):
        """OneDrive holds project.yaml, or the file that this save has announced, for a number of tries."""
        replace, left, manifest = os.replace, [refusals], self.project.path(wb.MANIFEST)

        def held(source, target):
            target = Path(target)
            if left[0] and target.is_relative_to(self.project.root):
                state = wb.Project(self.project.root).require_manifest()["state"]["lock"]
                progress = state.get("progress") or {}
                open_write = progress.get("inFlight") is not None
                if (open_write and target != manifest if announced else
                        progress.get("verified") == 2 and not open_write and target == manifest):
                    left[0] -= 1
                    raise PermissionError(13, "Access is denied")
            return replace(source, target)
        return mock.patch.object(wb.os, "replace", side_effect=held), left

    def held_manifest(self, *, confirmed=False, seconds=None):
        """OneDrive holds project.yaml from the first write, or from the first one after the Yes."""
        replace, manifest, since = os.replace, self.project.path(wb.MANIFEST), []

        def held(source, target):
            if Path(target) == manifest and (not confirmed or self.prompts):
                since.append(time.monotonic())
                if seconds is None or since[-1] - since[0] < seconds:
                    raise PermissionError(13, "Access is denied", str(source), 5, str(target))
            return replace(source, target)
        return mock.patch.object(wb.os, "replace", side_effect=held)

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to replace a file that is open")
    def test_a_lock_of_two_seconds_does_not_stop_a_save_on_windows(self):
        expected = self.uploaded()
        with self.held_manifest(seconds=2):
            code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)

    def test_a_lasting_lock_names_the_next_step_and_leaves_nothing_behind(self):
        for confirmed in (False, True):
            with self.subTest(confirmed=confirmed):
                self.setUp()
                expected = self.uploaded()
                before = tree(self.project.root)
                with self.held_manifest(confirmed=confirmed), mock.patch.object(wb.time, "sleep"):
                    code, text = self.run_save("yes")
                self.assertEqual(code, wb.EXIT_FAIL, text)
                self.assertEqual(len(self.prompts), int(confirmed))
                self.assert_line(text, "C001 not saved: OneDrive is holding a file of the project. " + (
                    "" if confirmed else "Nothing was changed. ") + "Wait a minute and run the same block again.")
                self.assertNotIn("Access is denied", text)
                after = tree(self.project.root)
                if confirmed:  # Only the lock of this save, from before the question.
                    self.assertIsNone(self.state()["lock"]["flag"])
                    before[wb.MANIFEST] = after[wb.MANIFEST]
                self.assertEqual(after, before)
                self.assertEqual(list(self.project.root.rglob("*.tmp-workbench")), [])
                code, text = self.run_save("yes")
                self.assertEqual((code, self.line(text)), (0, expected), text)

    def test_a_manifest_that_cannot_be_read_never_counts_as_unchanged(self):
        replace, read = os.replace, Path.open
        for confirmed, reason in (
                (False, "OneDrive is holding a file of the project. Wait a minute and run the same block again"),
                (True, "cannot confirm initial publication guard; reconcile before retrying")):
            with self.subTest(confirmed=confirmed):
                self.setUp()
                self.uploaded()
                before, manifest, held = tree(self.project.root), self.project.path(wb.MANIFEST), not confirmed

                def refuse(path, call, *args, **kwargs):
                    if held and Path(path) == manifest:
                        raise PermissionError(13, "Access is denied", str(path))
                    return call(*args, **kwargs)

                def replaced(source, target):
                    nonlocal held
                    held = held or Path(target) == manifest and bool(self.prompts)
                    return refuse(target, replace, source, target)

                with (mock.patch.object(wb.os, "replace", side_effect=replaced), mock.patch.object(wb.time, "sleep"),
                      mock.patch.object(Path, "open", lambda path, *args, **kwargs: refuse(
                          path, read, path, *args, **kwargs))):
                    code, text = self.run_save("yes")
                self.assertEqual(code, wb.EXIT_PARTIAL if confirmed else wb.EXIT_FAIL, text)
                self.assertEqual(len(self.prompts), int(confirmed))
                self.assert_line(text, f"C001 not saved: {reason}.")
                if confirmed:
                    marker, = (path for path in self.private.rglob(wb.WORK_MARKER) if "wb-publish-" not in str(path))
                    self.assertIn("expectedPublication", wb.read_json(marker))
                else:
                    self.assertEqual(tree(self.project.root), before)

    def test_an_unreadable_work_marker_keeps_the_publication_for_reconciliation(self):
        self.uploaded()
        marker, read = self.work / wb.WORK_MARKER, Path.open
        before = None

        def confirm():
            nonlocal before
            before = tree(self.project.root)
            return "yes"

        def held(path, *args, **kwargs):
            if path == marker and any(self.work.parent.glob("wb-publish-*")):
                raise PermissionError(13, "Access is denied", str(path))
            return read(path, *args, **kwargs)

        with mock.patch.object(Path, "open", held):
            code, text = self.run_save(confirm)
        self.assertEqual(code, wb.EXIT_PARTIAL, text)
        self.assert_line(text, "C001 not saved: cannot confirm initial publication guard; reconcile before retrying.")
        self.assertEqual(tree(self.project.root), before)
        self.assertNotIn("expectedPublication", wb.read_json(marker))
        prepared, = self.work.parent.glob(f"wb-publish-*/{wb.WORK_MARKER}")
        self.assertIn("expectedPublication", wb.read_json(prepared))

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to replace a file that is open")
    def test_a_short_lock_does_not_stop_a_save_on_windows(self):
        for announced in (False, True):
            with self.subTest(announced=announced):
                self.setUp()
                expected = self.uploaded()
                held, left = self.locked(2, announced)
                with held:
                    code, text = self.run_save("yes")
                self.assertEqual((code, self.line(text), left), (0, expected, [0]), text)

    def test_a_lock_before_a_write_is_announced_is_finished_by_the_same_block(self):
        expected = self.uploaded()
        with self.locked(-1)[0]:
            for answers in (("yes",), ()):
                code, text = self.run_save(*answers)
                self.assertEqual(code, wb.EXIT_PARTIAL, text)
                self.assert_line(text, r"C001 not saved: .*run the block again to finish it\.")
        self.assertIsNone(self.state()["lock"]["progress"]["inFlight"])
        code, text = self.run_save()
        self.assertEqual((code, self.prompts, self.line(text)), (0, [], expected), text)

    def test_an_announced_write_that_stays_locked_is_never_repeated(self):
        self.uploaded()
        with self.locked(-1, announced=True)[0]:
            first = self.run_save("yes")
        for code, text in (first, self.run_save()):
            self.assertEqual(code, wb.EXIT_PARTIAL, text)
            self.assert_line(text, r"C001 not saved: .*can't finish it.*recovery.*")
        self.assertEqual(self.state()["currentCycle"], "C000")

    def test_a_second_run_shows_the_line_again(self):
        expected = self.uploaded()
        self.run_save("yes")
        before = tree(self.project.root)
        code, text = self.run_save()
        self.assertEqual((code, self.prompts, self.line(text)), (0, [], expected), text)
        self.assertIn("already", text)
        self.assertEqual(tree(self.project.root), before)

    def test_a_retry_checks_the_advanced_records_inventory(self):
        self.uploaded()
        self.assertEqual(self.run_save("yes")[0], wb.EXIT_OK)
        (self.project.root / wb.CURRENT_STATUS).write_text("Incomplete synced status\n", encoding="utf-8")
        code, text = self.run_save()
        self.assertEqual(code, wb.EXIT_PARTIAL, text)
        self.assertIn("files of the project are missing or were changed since", text)
        self.assert_line(text, r"C001 not saved: .+")

    def test_another_upload_of_a_saved_cycle_is_not_called_saved(self):
        draft = self.manual_draft()
        self.prepared(draft)
        self.assertEqual(self.run_save("yes")[0], 0)
        (draft / REMARKS).write_text("Too late\n", encoding="utf-8")
        self.prepared(draft)
        code, text = self.run_save("yes")
        self.assertNotEqual(code, 0)
        self.assert_line(text, r"C001 not saved: .+")
        self.assertIn("already", text)

    def test_only_own_leftovers_are_deleted(self):
        self.uploaded()
        own = {"record": str(self.project.root.resolve()), "work": str(self.work.resolve()),
               "recordId": self.project.require_manifest()["project"]["recordId"]}
        parent = self.work.parent
        cases = {"tmpown": own, "previous-own": own, "wb-publish-own": own, "tmpother": {**own, "work": "C:/other"},
                 "tmpnone": None, "notes": own}
        for name, marker in cases.items():
            (parent / name).mkdir(parents=True)
            if marker:
                (parent / name / wb.WORK_MARKER).write_text(json.dumps(marker), encoding="utf-8")
        code, text = self.run_save("yes")
        self.assertEqual(code, 0, text)
        self.assertEqual({p.name for p in parent.iterdir()}, {"work", "tmpother", "tmpnone", "notes"})
        self.assertIn(str(parent), text)
        self.assertIn("Architecture-drafts", text)

    def test_unavailable_leftover_directory_does_not_fail_a_saved_cycle(self):
        expected = self.uploaded()
        parent = self.work.parent
        real_iterdir = type(parent).iterdir

        def iterdir(path):
            if path == parent and self.state()["currentCycle"] == "C001":
                raise PermissionError("synthetic sharing violation")
            return real_iterdir(path)

        with mock.patch.object(type(parent), "iterdir", iterdir):
            code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (wb.EXIT_OK, expected), text)
        self.assertIn(f"Warning: could not check for leftover folders in {parent}", text)
        self.assertNotIn(f"- {parent}", text)
        self.assertEqual((self.details()["status"], self.details()["line"]), ("saved", expected))

    def test_a_refresh_warning_only_tells_the_operator_to_keep_the_copies(self):
        expected = self.uploaded()
        write = wb._write_bytes

        def lock_during_refresh(target, data):
            if target == self.work / wb.MANIFEST:
                raise OSError("synthetic sharing violation")
            write(target, data)

        with mock.patch.object(wb, "_write_bytes", side_effect=lock_during_refresh):
            code, text = self.run_save("yes")
        self.assertEqual((code, self.line(text)), (wb.EXIT_OK, expected), text)
        self.assertIn(f"Keep {self.work}", text)
        self.assertNotIn("you can delete", text)
        self.assertTrue(self.work.is_dir())
        self.assertEqual(len(list(self.work.parent.glob("wb-publish-*"))), 1)

    def test_a_missing_local_folder_names_the_single_commands(self):
        self.uploaded()
        out = io.StringIO()
        with (mock.patch.dict(os.environ, LOCALAPPDATA=""), contextlib.redirect_stdout(out),
              contextlib.redirect_stderr(out)):
            code = wb.main(["save", "--root", str(self.project.root), "--by", PERSON, "--cycle", "C001"])
        self.assertNotEqual(code, 0)
        self.assertIn("cycle import", out.getvalue())


class SaveProject(SaveMixin, uploads.NewProjectCase):
    def uploaded(self, case="one", *, shared=False, sources=True):
        folder = self.create(self.tmp / case, shared, sources)
        result = self.command("upload", "prepare", "--folder", str(folder))
        target = self.tmp / "pc" / case / "Example"
        upload(folder, target)
        return folder, target, result.get("savedLine")

    def registered(self, target):
        return [item["title"] for item in wb.Project(target / "Architecture").items("SRC")]

    def test_a_new_project_is_finished_in_one_run(self):
        for shared in (False, True):
            with self.subTest(shared=shared):
                folder, target, expected = self.uploaded(f"case{shared}", shared=shared)
                pending = wb.Project(folder / "Architecture").require_manifest()["onboarding"].get("savePending")
                self.assertEqual(pending, True if shared else None)
                rows = json.loads((target / "sources.json").read_text(encoding="utf-8"))
                code, text = self.save(target / "Architecture", "yes", "yes", "yes")
                self.assertEqual(code, 0, text)
                self.assert_line(text, r"Project saved, \d+ files, check [0-9a-f]{6}")
                self.assertEqual(self.line(text), expected)
                self.assertLessEqual(len(self.prompts), 3)
                self.assertFalse([prompt for prompt in self.prompts if prompt.startswith("Save ")])
                self.assertEqual(self.registered(target), [row["title"] for row in rows])
                manifest = wb.Project(target / "Architecture").require_manifest()
                self.assertNotIn("savePending", manifest["onboarding"])
                self.assertTrue(manifest["state"]["readiness"].startswith("ready"), text)
                self.assertTrue((target / "sources.json").is_file())
                before = tree(target)
                code, text = self.save(target / "Architecture")
                self.assertEqual((code, self.prompts, self.line(text)), (0, [], expected), text)
                self.assertEqual(tree(target), before)

    def test_a_new_project_with_labelled_office_files_is_finished(self):
        folder = self.create(self.tmp / "office", False)
        put_office(folder / "Architecture", 0)
        wb.write_json(folder / "sources.json", [
            {"type": "workspace", "title": Path(rel).name, "location": rel, "status": "proposed"} for rel in OFFICE])
        expected = self.command("upload", "prepare", "--folder", str(folder))["savedLine"]
        target = upload(folder, self.tmp / "pc/office/Example")
        root = target / "Architecture"
        put_office(root, 1)
        before, name = tree(target), "01-Evidence/sources/request.docx"
        for change in (lambda: (root / name).unlink(), lambda: (root / name).write_bytes(b""),
                       lambda: (root / name).write_text("Only text", encoding="utf-8"),
                       lambda: (root / uploads.NOTES).write_text("Other notes.\n", encoding="utf-8")):
            change()
            code, text = self.save(root, "yes", "yes")
            self.assertEqual((code, self.prompts), (wb.EXIT_FAIL, []), text)
            put_office(root, 1)
            (root / uploads.NOTES).write_bytes(before[f"Architecture/{uploads.NOTES}"])
        self.assertEqual(tree(target), before)
        code, text = self.save(root, "yes", "yes", "yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertIn(NOT_COMPARED, text)
        self.assertEqual(sorted(self.registered(target)), ["costs.xlsx", "letter.pdf", "request.docx"])
        self.assertEqual((root / name).read_bytes(), OFFICE[name][1])

    def test_a_project_without_material_is_finished_too(self):
        _, target, expected = self.uploaded(sources=False)
        code, text = self.save(target / "Architecture", "yes", "yes", "yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertEqual(self.registered(target), [])

    def test_a_local_project_cannot_be_saved_without_a_terminal(self):
        _, target, _ = self.uploaded()
        before = tree(target)
        code, text = self.save(target / "Architecture", terminal=False)
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assertIn("a person has to run this block in PowerShell", text)
        self.assertEqual(tree(target), before)

    def test_a_project_rechecks_the_upload_after_the_access_questions(self):
        for refresh_list in (False, True):
            with self.subTest(refresh_list=refresh_list):
                self.setUp()
                _, target, _ = self.uploaded(shared=True)
                root = target / "Architecture"
                before = tree(root)

                def finish_syncing():
                    rows = wb.read_json(target / "sources.json")
                    rows[0]["title"] = "Updated synthetic source"
                    wb.write_json(target / "sources.json", rows)
                    if refresh_list:
                        wb._write_transfer_list(target, wb._upload_digests(target))
                    return "yes"

                code, text = self.save(root, "yes", finish_syncing)
                self.assertNotEqual(code, wb.EXIT_OK, text)
                self.assertIn("upload changed while waiting for confirmation", text)
                self.assertEqual(tree(root), before)

    def test_a_missing_file_stops_before_every_question(self):
        _, target, _ = self.uploaded()
        (target / "Architecture" / wb.START_HERE).unlink()
        before = tree(target)
        code, text = self.save(target / "Architecture", "yes", "yes")
        self.assertEqual((code, self.prompts), (1, []), text)
        self.assertNotIn(LABEL, text)
        self.assertIn("run the block again", text)
        self.assertEqual(tree(target), before)

    def test_a_run_that_stopped_after_the_sources_continues(self):
        _, target, expected = self.uploaded()
        with mock.patch.object(wb, "lint_tree", side_effect=Closed), self.assertRaises(Closed):
            self.save(target / "Architecture", "yes", "yes")
        titles = self.registered(target)
        self.assertTrue(titles)
        code, text = self.save(target / "Architecture", "yes", "yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertEqual(self.registered(target), titles)

    def test_failed_setup_lint_keeps_the_first_cycle_blocked_until_save_succeeds(self):
        _, target, expected = self.uploaded(shared=True)
        record = wb.Project(target / "Architecture")
        with mock.patch.object(wb, "lint_tree", return_value={"ok": False, "problems": ["Invalid setup file"]}):
            code, text = self.save(record.root, "yes", "yes", "yes")
        self.assertNotEqual(code, wb.EXIT_OK, text)
        self.assertIn("Invalid setup file", text)
        self.assertTrue(record.require_manifest()["onboarding"]["savePending"])
        titles = self.registered(target)
        self.assertTrue(titles)
        code, text = self.save(record.root, "yes", "yes", "yes")
        self.assertEqual((code, self.line(text)), (0, expected), text)
        self.assertNotIn("savePending", record.require_manifest()["onboarding"])
        self.assertEqual(self.registered(target), titles)

    def test_partly_registered_sources_stop_with_their_names(self):
        folder = self.create(self.tmp / "part", False, True)
        rows = json.loads((folder / "sources.json").read_text(encoding="utf-8"))
        rows.append({**rows[0], "title": "Second synthetic source", "location": "https://example.com/second"})
        (folder / "sources.json").write_text(json.dumps(rows), encoding="utf-8")
        self.command("upload", "prepare", "--folder", str(folder))
        target = upload(folder, self.tmp / "pc/part/Example")
        project = wb.Project(target / "Architecture")
        wb.add_item_with_rules(project, "SRC", rows[0])
        before = self.registered(target)
        same = {"missing": [], "changed": [], "unexpected": []}
        with mock.patch.object(wb, "_compare_upload", return_value=same):
            code, text = self.save(target / "Architecture", "yes", "yes")
        self.assertNotEqual(code, 0)
        self.assert_line(text, r"Project not saved: .+")
        self.assertIn("Second synthetic source", text)
        self.assertEqual(self.registered(target), before)

    def test_a_first_problem_stops_before_the_sources(self):
        _, target, _ = self.uploaded()
        blocked = {"readiness": "not-ready", "blocking": [
            {"id": "R1", "result": "fail", "note": "Missing project identity"}]}
        with mock.patch.object(wb, "_evaluate_readiness", return_value=blocked):
            code, text = self.save(target / "Architecture", "yes", "yes")
        self.assertNotEqual(code, 0)
        self.assert_line(text, r"Project not saved: .*Missing project identity.*")
        self.assertEqual(self.registered(target), [])

    def test_no_to_the_access_question_writes_nothing(self):
        _, target, _ = self.uploaded(shared=True)
        before = tree(target)
        code, text = self.save(target / "Architecture", "no")
        self.assertEqual(code, wb.EXIT_ONBOARDING, text)
        self.assert_line(text, r"Project not saved: .+")
        self.assertEqual(tree(target), before)

    def test_a_pc_path_that_is_added_later_keeps_the_line(self):
        folder, _, first = self.uploaded()
        result = self.command("upload", "prepare", "--folder", str(folder), "--pc-path", r"C:\Synced\Example",
                              "--user", PERSON)
        self.assertTrue(first)
        self.assertEqual(result["savedLine"], first)


if __name__ == "__main__":
    unittest.main()
