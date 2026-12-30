"""The meeting date, closed findings, open questions, risks and Skip, as seen in a live run."""

import shutil
from unittest import mock

import golden
from support import ProjectCase, deliver_review, tree, wb

PERSON = "Vera Lang"
BASE = golden.WORKBENCH_ROOT
DATE, TITLE = "2027-02-10", "Design review"
WHEN = f"{DATE} – {TITLE}"


def words(path):
    return " ".join((BASE / path).read_text("utf-8").split())


class LiveRunCase(ProjectCase):
    def command(self, *argv, ok=True):
        code, result = self.cli(*argv)
        self.assertEqual(code == 0, ok, result)
        return result

    def meeting(self, work, *args, ok=True):
        return self.command("meeting", "--root", str(work.root), *args, ok=ok)

    def write_pages(self, work, agenda="# Agenda\n\nReview the scope.\n"):
        pack = wb.meeting_pack(work)
        for name, text in (("agenda.md", agenda), ("question-sheet.md", "\n".join(q["id"] for q in work.items("Q"))),
                           ("slide-outline.md", "# Design\n")):
            wb.write_text(pack / name, text)
        return pack

    def commit(self, work):
        wb.summarize_cycle(self.project, work)
        self.assertTrue(wb.commit_cycle(self.project, work, PERSON)["localVerified"])
        self.reload()
        self.assertTrue(wb.lint_tree(self.project)["ok"], wb.lint_tree(self.project)["problems"])

    def assert_everywhere(self, date=DATE, title=TITLE):
        """The committed record shows this meeting on every page that names the next one."""
        self.assertEqual(self.project.require_manifest()["state"]["nextMeeting"], {"date": date, "title": title})
        pack = wb.latest_meeting_pack(self.project)
        saved = wb.read_json(pack / "meeting.json")
        self.assertEqual((saved["date"], saved["title"]), (date, title))
        for page in (wb.START_HERE, wb.CURRENT_STATUS):
            self.assertIn(f"{date} – {title}", self.project.path(page).read_text("utf-8"))
        for page in wb.HANDOFF_MEETING_PAGES:
            with self.subTest(page=page):
                generated = (pack / page).read_text("utf-8").split(wb.HANDOFF_END)[0]
                self.assertIn(f"{title} - {date}", generated)


class MeetingDate(LiveRunCase):
    # AC-001
    def test_a_date_set_before_the_pack_is_on_every_committed_page(self):
        work = self.start_cycle(PERSON)
        saved = self.meeting(work, "--date", DATE, "--title", "  Design \n review ")
        self.assertEqual((saved["pack"], saved["meeting"]), (None, {"date": DATE, "title": "Design review"}))
        pack = self.meeting(work)["pack"]
        self.assertTrue(pack.startswith(f"09-Meeting-Packs/{DATE}-design-review-C001-"), pack)
        work = wb.Project(work.root)
        self.write_pages(work)
        deliver_review(work)
        self.commit(work)
        self.assert_everywhere(title="Design review")

    def test_the_folder_follows_the_date_and_title_and_keeps_its_pages(self):
        work = self.start_cycle(PERSON)
        first = self.meeting(work)["pack"]
        wb.write_text(work.path(first) / "agenda.md", "# Agenda\n")
        before = tree(work.root)
        pack = self.meeting(work, "--date", DATE, "--title", "Design review")["pack"]
        self.assertEqual(pack, f"09-Meeting-Packs/{DATE}-design-review-C001-{first[-12:]}")
        after = {rel.replace(pack, first): data for rel, data in tree(work.root).items()}
        self.assertEqual(set(after), set(before))
        self.assertEqual({rel for rel in after if after[rel] != before[rel]},
                         {wb.MANIFEST, f"{first}/meeting.json", "11-Cycle-History/C001/cycle.json"})
        self.assertEqual(self.meeting(work)["pack"], pack)

    def blocked_rename(self, block):
        work = self.start_cycle(PERSON)
        self.meeting(work)
        with block:
            failed = self.meeting(work, "--date", DATE, ok=False)
        self.assertIn("run the same command again", failed["error"])
        self.assertTrue(wb.latest_meeting_pack(wb.Project(work.root)).is_dir())
        pack = self.meeting(work, "--date", DATE)["pack"]
        self.assertIn(DATE, pack)
        self.assertEqual([f"09-Meeting-Packs/{p.name}" for p in work.path("09-Meeting-Packs").iterdir() if p.is_dir()],
                         [pack])

    def test_a_folder_that_cannot_be_copied_gets_its_name_on_the_next_try(self):
        self.blocked_rename(mock.patch.object(wb.shutil, "copytree", side_effect=PermissionError(13, "in use")))

    def test_an_old_folder_that_cannot_be_removed_goes_on_the_next_try(self):
        self.blocked_rename(mock.patch.object(wb, "_discard_folder", return_value="in use"))

    def test_a_date_can_be_set_after_the_last_review(self):
        work = self.start_cycle(PERSON)
        pack = self.write_pages(work)
        for _ in range(wb.MAX_REVIEW_ITERATIONS):
            deliver_review(work)
        self.meeting(work, "--date", DATE, "--title", TITLE)
        work = wb.Project(work.root)
        self.assertEqual(wb.latest_meeting_pack(work).name, f"{DATE}-{wb.slugify(TITLE)}{pack.name[-18:]}")
        self.command("render", "handoff", "--root", str(work.root))
        self.commit(wb.Project(work.root))
        self.assert_everywhere()

    def test_a_reviewed_page_from_the_template_survives_a_late_date(self):
        work = self.start_cycle(PERSON)
        self.project, record = work, self.project
        question = self.add_question()
        self.project = record
        templates = BASE / "skills/arch-meeting/templates"
        pages = {name: (templates / f"{name}.template.md").read_text("utf-8").replace("{Q-###}", question)
                 for name in ("agenda", "slide-outline")}
        for name, text in pages.items():
            with self.subTest(template=name):
                self.assertNotRegex(text, r"\{(Meeting title|yyyy-mm-dd)\}")
        pack = self.write_pages(work, pages["agenda"])
        wb.write_text(pack / "slide-outline.md", pages["slide-outline"])
        agenda = (pack / "agenda.md").relative_to(work.root).as_posix()
        wb.add_item_with_rules(work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "major", "dimension": "evidence", "description": "Scope is unclear",
            "evidence": [question], "affectedArtifacts": [question, agenda], "consequence": "Delay"})
        for _ in range(wb.MAX_REVIEW_ITERATIONS):
            deliver_review(work)
        self.meeting(work, "--date", DATE, "--title", TITLE)
        self.command("render", "handoff", "--root", str(work.root))
        self.commit(wb.Project(work.root))
        self.assert_everywhere()
        committed = wb.latest_meeting_pack(self.project)
        for name, authored in pages.items():
            with self.subTest(page=name):
                text = (committed / f"{name}.md").read_text("utf-8")
                self.assertEqual(text.split(wb.HANDOFF_END, 1)[1].strip(), authored.strip())

    def test_a_finding_about_a_page_is_resolved_after_the_folder_got_another_name(self):
        work = self.start_cycle(PERSON)
        pack = self.write_pages(work)
        agenda = (pack / "agenda.md").relative_to(work.root).as_posix()
        finding = wb.add_item_with_rules(work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "major", "dimension": "evidence", "description": "Scope is unclear",
            "evidence": [agenda], "affectedArtifacts": [agenda], "consequence": "Delay"})["id"]
        deliver_review(work)
        renamed = self.meeting(work, "--date", DATE)["pack"] + "/agenda.md"
        self.assertNotEqual(renamed, agenda)
        work = wb.Project(work.root)
        wb.write_text(work.path(renamed), work.path(renamed).read_text("utf-8") + "\nThe scope is one site.\n")
        self.assertEqual(deliver_review(work, resolved=[f"{finding}={renamed}"])["noLongerDetected"], [finding])
        self.command("finding", "settle", "--root", str(work.root))
        self.command("render", "handoff", "--root", str(work.root))
        self.commit(wb.Project(work.root))

    def test_a_date_set_early_does_not_change_the_next_step(self):
        def resume():
            result = wb.start_cycle(self.reload(), wb.Project(self.tmp / "work"), PERSON, None, False, True, False)
            return result["phase"], result["next"]
        work = self.start_cycle(PERSON)
        before, files = resume(), set(tree(work.root))
        self.assertNotEqual(before[0], "meeting")
        self.meeting(work, "--date", DATE)
        self.assertEqual(resume(), before)
        self.assertEqual(set(tree(work.root)), files)

    def test_an_old_title_stays_when_only_the_date_is_given(self):
        old = "Design  review"
        manifest = self.project.require_manifest()
        manifest["state"]["nextMeeting"] = {"date": "TBD", "title": old}
        self.project.save_manifest(manifest)
        work = self.start_cycle(PERSON)
        self.meeting(work, "--date", DATE)
        self.assertEqual(wb._meeting(wb.Project(work.root)), {"date": DATE, "title": old})

    def test_a_value_that_is_not_given_stays(self):
        work = self.start_cycle(PERSON)
        original = wb._meeting(work)
        self.meeting(work, "--date", DATE)
        self.assertEqual(wb._meeting(wb.Project(work.root)), {**original, "date": DATE})
        self.meeting(work, "--title", TITLE)
        self.assertEqual(wb._meeting(wb.Project(work.root)), {"date": DATE, "title": TITLE})
        self.meeting(work, "--date", "TBD")
        self.assertEqual(wb._meeting(wb.Project(work.root)), {"date": "TBD", "title": TITLE})

    def test_a_null_title_stays_null_when_only_the_date_is_given(self):
        manifest = self.project.require_manifest()
        manifest["state"]["nextMeeting"]["title"] = None
        self.project.save_manifest(manifest)
        work = self.start_cycle(PERSON)
        pack = self.meeting(work)["pack"]
        saved = self.meeting(work, "--date", DATE)
        pack = f"09-Meeting-Packs/{DATE}-next-meeting{pack[-18:]}"
        self.assertEqual((saved["pack"], saved["meeting"]), (pack, {"date": DATE, "title": None}))
        self.assertEqual(work.require_manifest()["state"]["nextMeeting"], {"date": DATE, "title": None})
        self.assertEqual(wb.read_json(work.path(pack) / "meeting.json")["title"], "Next meeting")
        self.assertEqual(self.meeting(work)["pack"], pack)

    def test_a_meeting_update_cannot_race_a_publication(self):
        work = self.start_cycle(PERSON)
        self.write_pages(work)
        deliver_review(work)
        with wb._local_writer(work):
            with self.assertRaisesRegex(wb.WorkbenchError, "another local writer"):
                wb.summarize_cycle(self.project, work)
        wb.summarize_cycle(self.project, work)
        before = tree(work.root)
        preflight = wb._preflight

        def check_while_committing(*args, **kwargs):
            code, result = self.cli("meeting", "--root", str(work.root), "--date", DATE)
            self.assertEqual(code, wb.EXIT_LOCKED, result)
            self.assertIn("another local writer", result["error"])
            self.assertEqual(tree(work.root), before)
            return preflight(*args, **kwargs)

        with mock.patch.object(wb, "_preflight", check_while_committing):
            self.assertTrue(wb.commit_cycle(self.project, work, PERSON)["localVerified"])

    def test_a_failed_pack_write_preserves_the_bound_pack_on_retry(self):
        work = self.start_cycle(PERSON)
        pack = self.meeting(work)["pack"]
        before, replace = tree(work.root), wb.os.replace

        def fail_pack_update(source, target):
            if target == work.path(pack) / "meeting.json":
                raise PermissionError("meeting metadata is in use")
            return replace(source, target)

        with mock.patch.object(wb.os, "replace", fail_pack_update):
            failed = self.meeting(work, "--date", DATE, ok=False)
        self.assertIn("manifest was restored", failed["error"])
        self.assertEqual(tree(work.root), before)
        self.assertEqual(self.meeting(work)["pack"], pack)
        self.assertEqual(self.meeting(work, "--date", DATE)["pack"][-18:], pack[-18:])

    def test_a_mismatched_pack_is_not_replaced_by_a_new_pack(self):
        work = self.start_cycle(PERSON)
        pack = self.meeting(work)["pack"]
        manifest = work.require_manifest()
        manifest["state"]["nextMeeting"]["date"] = DATE
        work.save_manifest(manifest)
        before = tree(work.root)
        self.assertIn("bound meeting pack", self.meeting(work, ok=False)["error"])
        self.assertEqual(tree(work.root), before)
        self.assertEqual(self.meeting(work, "--date", DATE)["pack"][-18:], pack[-18:])

    def test_wrong_values_change_nothing(self):
        work = self.start_cycle(PERSON)
        self.meeting(work)
        before = tree(work.root)
        for args, reason in ((("--date", "10.02.2027", "--title", TITLE), "yyyy-mm-dd"),
                             (("--date", "2027-02-30"), "yyyy-mm-dd"), (("--date", ""), "yyyy-mm-dd"),
                             (("--date", DATE, "--title", "  "), "title")):
            with self.subTest(args=args):
                self.assertIn(reason, self.meeting(work, *args, ok=False)["error"])
                self.assertEqual(tree(work.root), before)

    def test_a_date_needs_an_open_cycle(self):
        before = tree(self.root)
        self.assertIn("open cycle", self.meeting(self.project, "--date", DATE, ok=False)["error"])
        self.assertEqual(tree(self.root), before)


class TransferredMeeting(LiveRunCase):
    def transfer(self, action, draft, *flags):
        return self.command("cycle", action, "--record", str(self.root), "--draft", str(draft), "--user", PERSON, *flags)

    def cowork_cycle(self):
        """A cycle that is prepared in Cowork from a copy of the record."""
        base = wb.Project(self.copy_tree("private-base"))
        work = wb.Project(self.tmp / "cowork")
        wb.start_cycle(base, work, PERSON, None, False, False, False)
        return wb.Project(work.root)

    def manual_draft(self, **meeting):
        work = self.cowork_cycle()
        pack = self.write_pages(work)
        deliver_review(work)
        draft = self.tmp / "output" / self.root.parent.name / wb.DRAFTS_DIR / "C001"
        shutil.copytree(work.root, draft)
        path = draft / pack.relative_to(work.root) / "meeting.json"
        wb.write_json(path, {**wb.read_json(path), **meeting})
        return draft

    def import_and_commit(self, draft):
        checked = self.transfer("preflight", draft)
        imported = self.transfer("import", draft, "--work", str(self.tmp / "pc"))
        for key in ("draftDigest", "baseDigest"):
            self.assertEqual(imported[key], checked[key])
        self.commit(wb.Project(self.tmp / "pc"))

    # AC-002
    def test_the_record_takes_the_date_of_a_reviewed_handoff(self):
        work = self.cowork_cycle()
        self.meeting(work, "--date", DATE, "--title", TITLE)
        work = wb.Project(work.root)
        self.write_pages(work)
        deliver_review(work)
        output = self.tmp / "out" / "handoff"
        self.transfer("handoff", output, "--work", str(work.root))
        self.import_and_commit(output)
        self.assert_everywhere()

    def test_a_reviewed_handoff_keeps_an_omitted_null_value(self):
        for field, value, omitted in (("date", DATE, "title"), ("title", TITLE, "date")):
            folder = self.tmp / field
            record = shutil.copytree(self.root, folder / self.root.name)
            with self.subTest(field=field), mock.patch.multiple(self, tmp=folder, root=record,
                                                               project=wb.Project(record)):
                manifest = self.project.require_manifest()
                manifest["state"]["nextMeeting"][omitted] = None
                self.project.save_manifest(manifest)
                work = self.cowork_cycle()
                self.meeting(work, f"--{field}", value)
                self.write_pages(work)
                deliver_review(work)
                output = self.tmp / "out" / "handoff"
                self.transfer("handoff", output, "--work", str(work.root))
                self.import_and_commit(output)
                self.assertEqual(self.project.require_manifest()["state"]["nextMeeting"],
                                 {field: value, omitted: None})
                for page, label in ((wb.START_HERE, "**Next meeting:** "),
                                    (wb.CURRENT_STATUS, "## Next meeting\n\n")):
                    self.assertIn(f"{label}{value}\n", self.project.path(page).read_text("utf-8"))

    def test_a_draft_with_the_old_title_of_the_record_is_accepted(self):
        old = "Design  review"
        manifest = self.project.require_manifest()
        manifest["state"]["nextMeeting"] = {"date": "TBD", "title": old}
        self.project.save_manifest(manifest)
        self.transfer("stage", self.manual_draft(date=DATE), "--work", str(self.tmp / "pc"))
        self.assertEqual(wb._meeting(wb.Project(self.tmp / "pc")), {"date": DATE, "title": old})

    def test_the_record_takes_the_date_of_a_staged_draft(self):
        draft = self.manual_draft(date=DATE, title=TITLE)
        self.transfer("stage", draft, "--work", str(self.tmp / "pc"))
        staged = wb.Project(self.tmp / "pc")
        self.assertEqual(wb._meeting(staged), {"date": DATE, "title": TITLE})
        self.assertIsNotNone(wb.latest_meeting_pack(staged))
        deliver_review(staged)
        self.command("cycle", "start", "--record", str(self.root), "--work", str(staged.root), "--user", PERSON,
                     "--resume")
        self.commit(wb.Project(staged.root))
        self.assert_everywhere()

    def test_a_wrong_date_or_title_in_a_draft_is_refused(self):
        draft = self.manual_draft()
        path = next((draft / "09-Meeting-Packs").glob("*/meeting.json"))
        original, before = wb.read_json(path), tree(self.root)
        for number, values in enumerate(({"date": "10.02.2027"}, {"date": None}, {"title": "Review\n# Approved"},
                                         {"title": " "}, {"title": 5})):
            with self.subTest(values=values):
                wb.write_json(path, {**original, **values})
                work = self.tmp / f"pc{number}"
                code, result = self.cli("cycle", "stage", "--record", str(self.root), "--draft", str(draft),
                                        "--user", PERSON, "--work", str(work))
                self.assertNotEqual(code, 0, result)
                self.assertIn("meeting.json", result["error"])
                self.assertEqual(tree(self.root), before)
                self.assertFalse(work.exists())

    def test_a_draft_without_a_pack_keeps_the_date_of_the_record(self):
        work = self.cowork_cycle()
        draft = self.tmp / "output" / self.root.parent.name / wb.DRAFTS_DIR / "C001"
        shutil.copytree(work.root, draft)
        self.transfer("stage", draft, "--work", str(self.tmp / "pc"))
        self.assertEqual(wb._meeting(wb.Project(self.tmp / "pc")), wb._meeting(self.project))

    def test_abandoned_meeting_stage_is_not_handed_off_after_retry(self):
        work = self.cowork_cycle()
        pack = self.write_pages(work)
        original = tree(work.root)
        staged = {}

        def interrupt_before_manifest(*args, **kwargs):
            staged.update({rel: data for rel, data in tree(work.root).items() if rel not in original})
            raise wb.WorkbenchError("interrupted before updating the manifest")

        with mock.patch.object(wb.Project, "save_manifest", interrupt_before_manifest):
            self.meeting(work, "--date", DATE, ok=False)
        self.assertTrue(any(data is not None for data in staged.values()))
        # Restore the files visible at interruption, as if cleanup had not run.
        for rel, data in staged.items():
            if data is not None:
                path = work.path(rel)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        self.assertEqual(self.meeting(work)["pack"], pack.relative_to(work.root).as_posix())
        self.assertEqual(self.meeting(work, "--date", DATE)["pack"][-18:], pack.name[-18:])
        deliver_review(work)
        output = self.tmp / "out" / "handoff"
        self.transfer("handoff", output, "--work", str(work.root))
        self.assertTrue(staged.keys().isdisjoint(tree(output)))


class ClosedFindings(LiveRunCase):
    # AC-003
    def test_no_committed_page_lists_a_finding_closed_in_the_last_round(self):
        work = self.start_cycle(PERSON)
        self.project, record = work, self.project
        question = self.add_question()
        self.project = record
        closed, still_open = [wb.add_item_with_rules(work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "major", "dimension": "evidence", "description": text,
            "evidence": [question], "affectedArtifacts": [question], "consequence": "Delay"})["id"]
            for text in ("Scope is unclear", "The owner is missing")]
        template = (BASE / "skills/arch-meeting/templates/agenda.template.md").read_text("utf-8")
        agenda = "\n".join(row for line in template.splitlines() for row in (
            [line.replace("{F-###}", ref).replace("{blocking}", "major") for ref in (closed, still_open)]
            if "| {F-###} |" in line else [line]))
        pack = self.write_pages(work, agenda + "\n")
        for _ in range(wb.MAX_REVIEW_ITERATIONS - 1):
            deliver_review(work)
        self.assertIn(closed, (pack / "agenda.md").read_text("utf-8"))
        work.item(question)["whyItMatters"] = "It sets the agreed scope."
        work.save_register(wb.PREFIX_REGISTER["Q"])
        review = deliver_review(work, "affected", [f"{closed}={question}"])
        self.assertEqual(review["carriedForward"], [still_open])
        wb.settle_findings(work)
        self.command("render", "handoff", "--root", str(work.root))
        self.commit(wb.Project(work.root))
        self.assertEqual(self.project.item(closed)["disposition"], "resolved")
        agenda = (wb.latest_meeting_pack(self.project) / "agenda.md").read_text("utf-8")
        self.assertIn(still_open, agenda)
        for name, text in (("agenda", agenda), *((page, self.project.path(page).read_text("utf-8"))
                                                 for page in (wb.START_HERE, wb.CURRENT_STATUS))):
            with self.subTest(page=name):
                self.assertNotIn(closed, text)

    def test_the_agenda_text_names_no_finding(self):
        text = words("skills/arch-meeting/SKILL.md")
        self.assertRegex(text, r"(?i)states come only from the helper")
        self.assertRegex(text, r"(?i)the check refuses a finding \(F-###\) in it")


class CheckBeforeReview(LiveRunCase):
    # AC-004
    def test_the_check_before_the_review_is_only_for_a_draft_folder(self):
        for page in ("skills/arch-orchestrator/commit-modes.md", "docs/operating-guide.md"):
            with self.subTest(page=page):
                self.assertRegex(words(page), r"(?i)private working copy[^.]*the last review runs the same check itself")
        self.assertRegex(words("skills/arch-orchestrator/SKILL.md"), r"(?i)draft folder[^.]*--before-review|"
                                                                     r"--before-review[^.]*draft folder")

    def test_the_error_without_a_draft_says_what_to_do(self):
        work = self.start_cycle(PERSON)
        code, result = self.cli("cycle", "preflight", "--record", str(self.root), "--work", str(work.root),
                                "--user", PERSON, "--before-review")
        self.assertNotEqual(code, 0)
        self.assertIn("--draft", result["error"])
        self.assertIn("the last review runs the same check itself", result["error"])


class ShownAsTheyAre(LiveRunCase):
    # AC-005
    def test_the_brief_lists_the_open_risks_of_the_record(self):
        step = words("skills/arch-discovery/SKILL.md").split("7. **Brief.**")[1].split("8. **")[0]
        for part in ("Register risks (RSK-###)", "the helper fills section 11"):
            with self.subTest(part=part):
                self.assertIn(part, step)

    # AC-006
    def test_questions_without_any_answer_come_first(self):
        self.project = self.start_cycle(PERSON)
        root = str(self.project.root)
        mine = [self.add_question(title=f"Which option fits scenario {n}?", audience="technical-lead") for n in range(9)]
        deferred, theirs = [self.add_question(title=title, audience="customer") for title in ("Where?", "How long?")]
        self.project.item(deferred).update(status="deferred", deferral={"owner": "Alex Smith", "until": "C002"})
        self.project.save_register(wb.PREFIX_REGISTER["Q"])
        self.command("question", "start", "--decision", "none", "--root", root)
        for qid, answer in zip(mine, (("--choice", "1"), ("--skip",), ("--choice", "2", "--response-source", "delegated"),
                                      ("--choice", "2", "--response-source", "human"), ("--choice", "1"))):
            self.command("question", "card", "--root", root, "--id", qid, "--mark-asked", "--format", "native")
            self.command("question", "answer", "--root", root, "--id", qid, "--by", PERSON, *answer)
        summary = self.command("question", "summary", "--root", root)
        self.assertEqual([gap["id"] for gap in summary["leadGaps"]], [*mine[5:], *mine[:3], mine[4]])
        shown = summary["decision"]["details"]
        self.assertTrue(all(f"scenario {n}?" in shown for n in range(5, 9)), shown)
        others = [gap["id"] for gap in summary["customerGaps"]]
        self.assertLessEqual(len(others), 5)
        self.assertEqual(others[-2:], [deferred, theirs], "all of them are named, so the order stays")
        more = [self.add_question(title=f"Who owns part {n}?", audience="customer") for n in range(5)]
        summary = self.command("question", "summary", "--root", root)
        self.assertEqual([gap["id"] for gap in summary["customerGaps"]], [*others[:-2], theirs, *more, deferred])

    # AC-007
    def test_a_card_that_comes_back_without_a_choice_is_skip(self):
        pages = ("skills/_shared/interaction-standard.md", "skills/arch-clarify/SKILL.md",
                 "skills/arch-clarify/question-contract.md", "tests/contract-tests/default-unknown.test.md",
                 "docs/operating-guide.md")
        for page in pages:
            with self.subTest(page=page):
                text = words(page)
                self.assertRegex(text, r"(?i)comes back[^.]* without a choice")
                self.assertNotRegex(text, r"(?i)couldn't tell whether|empty result alone|missing result alone|"
                                          r"returned ambiguously|If Cowork returns no signal|empty return with no action")
        rule = words(pages[0])
        for case in ("error", "cancellation", "interruption", "still open"):
            with self.subTest(case=case):
                self.assertRegex(rule, rf"(?i)[^.]*\b{case}[^.]*(no answer|not an answer)")
        self.assertRegex(rule, r"(?i)skipped gate (approves|grants) nothing")
        self.assertRegex(rule, r"(?i)list of open questions")
