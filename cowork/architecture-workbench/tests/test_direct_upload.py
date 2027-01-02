"""Saving from Cowork by direct upload (issue #455): the list of files, the checks on the PC, and its commands."""

import datetime as dt
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import golden
import test_live_run_findings as live
from support import ProjectCase, deliver_review, load_tool, seal, tree, wb

PERSON = "Vera Lang"
QUOTED = "Ann O'Neil"
BASE = golden.WORKBENCH_ROOT
FOLDER = "https://example.sharepoint.com/sites/design/Shared%20Documents/Example/Architecture"
LIST = "transfer-files.json"
NOTES = "01-Evidence/sources/notes.md"
UPLOAD = "as `next` in the last result says: directly, once per file, all in one step, never from a script."

RULE = ("Call the OneDrive upload tool directly, once per file, with all {} calls in parallel in one single step. "
        "Don't call it from a script: a script needs one prompt per file. "
        "Don't create folders first: the upload creates them.")


def files_of(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


def upload(source, target):
    """An upload carries files only: the empty folders of the source don't arrive."""
    for rel in files_of(source):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, path)
    return target


class UploadCase(live.LiveRunCase):
    """A cycle prepared in Cowork, and a project folder on the PC that isn't named like the project."""

    def setUp(self):
        super().setUp()
        self.root = self.root.parent.rename(self.tmp / "Contoso project (2)") / "Architecture"
        self.reload()

    def refused(self, *argv):
        return self.command(*argv, ok=False)

    def reviewed_work(self, user=PERSON):
        work = wb.Project(self.tmp / "cowork")
        self.command("cycle", "start", "--record", str(self.copy_tree("private-base")), "--work", str(work.root),
                     "--user", user)
        work = wb.Project(work.root)
        self.write_pages(work)
        deliver_review(work)
        return work

    def handoff(self, user=PERSON):
        work, output = self.reviewed_work(user), self.tmp / "out" / "handoff"
        result = self.command("cycle", "handoff", "--record", str(self.root), "--work", str(work.root),
                              "--draft", str(output), "--user", user)
        return output, result

    def manual_draft(self, **changes):
        """A handoff whose files a test can change, with or without the values of the helper."""
        work, draft = self.reviewed_work(), self.tmp / "draft"
        seal(shutil.copytree(work.root, draft))
        path = draft / "11-Cycle-History/C001/cycle.json"
        entry = {key: value for key, value in wb.read_json(path).items() if changes.get(key, "") is not None}
        wb.write_json(path, entry)
        return draft

    def target(self):
        return self.root.parent / wb.DRAFTS_DIR / "C001"

    def transfer(self, action, *flags, ok=True):
        return self.command("cycle", action, "--record", str(self.root), "--draft", str(self.target()), "--user", PERSON,
                            *flags, ok=ok)


class ListOfFiles(UploadCase):
    # AC-002
    def test_a_handoff_lists_every_file_with_its_digest(self):
        output, result = self.handoff()
        present = files_of(output)
        self.assertIn(LIST, present)
        expected = {rel: hashlib.sha256((output / rel).read_bytes()).hexdigest() for rel in present if rel != LIST}
        self.assertEqual(wb.read_json(output / LIST), {"files": expected})
        self.assertEqual((result["fileCount"], result["files"]), (len(present), present))

    def test_a_draft_gets_a_list_that_a_second_call_replaces(self):
        draft = self.manual_draft()
        first = self.command("upload", "prepare", "--folder", str(draft))
        self.assertEqual(first["files"], files_of(draft))
        (draft / NOTES).parent.mkdir(parents=True, exist_ok=True)
        (draft / NOTES).write_text("Synthetic notes.\n", "utf-8")
        second = self.command("upload", "prepare", "--folder", str(draft))
        self.assertEqual(second["fileCount"], first["fileCount"] + 1)
        self.assertEqual(set(wb.read_json(draft / LIST)["files"]), set(files_of(draft)) - {LIST})

    def test_a_draft_of_another_build_is_refused_before_the_upload(self):
        """#642: the save refuses it anyway, and then all files were uploaded for nothing."""
        draft = self.manual_draft()
        path = draft / "11-Cycle-History/C001/cycle.json"
        entry = wb.read_json(path)
        wb.write_json(path, {**entry, "buildId": "0" * 64})
        before = files_of(draft)
        self.assertIn("incompatible", self.refused("upload", "prepare", "--folder", str(draft))["error"])
        self.assertEqual(files_of(draft), before)

    def test_a_draft_without_the_mark_of_the_handoff_is_refused_before_the_upload(self):
        draft = self.manual_draft()
        path = draft / "11-Cycle-History/C001/cycle.json"
        entry = wb.read_json(path)
        for missing in (("handoffDigest",), ("buildId",), ("handoffDigest", "buildId")):
            with self.subTest(missing=missing):
                wb.write_json(path, {key: value for key, value in entry.items() if key not in missing})
                before = tree(draft)
                refused = self.refused("upload", "prepare", "--folder", str(draft))["error"]
                self.assertIn("doesn't come from `cycle handoff`, so nothing was written", refused)
                self.assertEqual(refused, self.refused("cycle", "import", "--record", str(self.root), "--draft", str(draft),
                                                       "--work", str(self.tmp / "pc"), "--user", PERSON)["error"])
                self.assertEqual(tree(draft), before)
        wb.write_json(path, entry)
        self.command("upload", "prepare", "--folder", str(seal(draft)))

    # AC-004 of #472
    def test_the_result_before_an_upload_says_how_to_upload_with_one_prompt(self):
        _, handoff = self.handoff()
        self.tmp = self.tmp / "second"
        prepare = ("upload", "prepare", "--folder", str(self.manual_draft()))
        with_path = ("--pc-path", "D:\\Work\\Example", "--user", PERSON)
        for result in (handoff, self.command(*prepare), self.command(*prepare, *with_path)):
            with self.subTest(commands=bool(result["pcCommands"])):
                rule, _, rest = result["next"].partition(" Then ")
                self.assertEqual(rule, RULE.format(result["fileCount"]))
                self.assertIn("compare the names", rest)
                self.assertIn("give pcCommands unchanged" if result["pcCommands"] else "--pc-path", rest)

    # #613
    def test_an_open_finding_stops_before_anything_is_uploaded(self):
        for severity, step in (("major", "another review is allowed"), ("blocking", "named person")):
            with self.subTest(severity=severity):
                self.setUp()
                work, output = wb.Project(self.tmp / "cowork"), self.tmp / "out" / "handoff"
                self.command("cycle", "start", "--record", str(self.copy_tree("private-base")), "--work", str(work.root),
                             "--user", PERSON)
                pack = self.write_pages(work)
                page = (pack / "slide-outline.md").relative_to(work.root).as_posix()
                finding = wb.add_item_with_rules(work, "F", {
                    "type": "MISSING_EVIDENCE", "severity": severity, "dimension": "evidence",
                    "description": "Nobody owns the backup", "evidence": [page], "affectedArtifacts": [page],
                    "consequence": "Delay"})["id"]
                deliver_review(work)
                prepare = ("cycle", "handoff", "--record", str(self.root), "--work", str(work.root), "--draft",
                           str(output), "--user", PERSON)
                refused = self.refused(*prepare)["error"]
                for part in ("still open", f"{finding}: Nobody owns the backup", step):
                    self.assertIn(part, refused)
                self.assertFalse(output.exists())
                if severity == "major":
                    for _ in range(wb.MAX_REVIEW_ITERATIONS - 1):
                        deliver_review(work)
                    self.command(*prepare)
                    self.assertTrue((output / LIST).is_file())

    def test_another_folder_is_refused_and_stays_unchanged(self):
        other = self.tmp / "other"
        (other / "notes").mkdir(parents=True)
        (other / "notes/a.txt").write_text("a", "utf-8")
        before = tree(self.tmp)
        for folder in (other, self.tmp / "nothing", self.root):
            with self.subTest(folder=folder.name):
                self.assertIn("cycle folder or", self.refused("upload", "prepare", "--folder", str(folder))["error"])
        self.assertEqual(tree(self.tmp), before)

    # AC-005
    def test_a_complete_upload_is_imported_and_committed(self):
        output, _ = self.handoff()
        upload(output, self.target())
        checked = self.transfer("preflight")
        imported = self.transfer("import", "--work", str(self.tmp / "pc"))
        self.assertEqual(imported["draftDigest"], checked["draftDigest"])
        self.commit(wb.Project(self.tmp / "pc"))
        for place in (self.root, self.tmp / "pc"):
            self.assertEqual([rel for rel in files_of(place) if rel.endswith(LIST)], [])

    def test_a_difference_stops_before_anything_is_written(self):
        output, _ = self.handoff()
        page = next(rel for rel in files_of(output) if rel.endswith("agenda.md"))
        changes = {
            "missing": (page, lambda folder: (folder / page).unlink()),
            "changed": (page, lambda folder: (folder / page).write_text("Something else.\n", "utf-8")),
            "unexpected": (page.replace("agenda", "agenda-PC"),
                           lambda folder: shutil.copyfile(folder / page, folder / page.replace("agenda", "agenda-PC"))),
        }
        work = self.tmp / "pc"
        for kind, (named, change) in changes.items():
            upload(output, self.target())
            change(self.target())
            before = tree(self.root)
            for action in ("preflight", "import"):
                with self.subTest(kind=kind, action=action):
                    refused = self.transfer(action, "--work", str(work), ok=False)
                    self.assertEqual(refused["details"][kind], [named])
                    self.assertIn(named, refused["error"])
                    self.assertEqual("wait until OneDrive" in refused["error"], kind == "missing")
                    self.assertFalse(work.exists())
                    self.assertEqual(tree(self.root), before)
            shutil.rmtree(self.target())

    def test_the_same_command_works_after_the_sync(self):
        output, _ = self.handoff()
        history = "11-Cycle-History/C001/cycle.json"
        self.target().mkdir(parents=True)
        shutil.copyfile(output / LIST, self.target() / LIST)
        refused = self.transfer("import", "--work", str(self.tmp / "pc"), ok=False)
        self.assertIn("wait until OneDrive", refused["error"])
        self.assertIn(history, refused["details"]["missing"])
        upload(output, self.target())
        self.transfer("import", "--work", str(self.tmp / "pc"))

    def test_a_missing_list_is_no_problem_if_the_digest_matches(self):
        output, _ = self.handoff()
        upload(output, self.target())
        (self.target() / LIST).unlink()
        self.transfer("preflight")
        next(self.target().rglob("agenda.md")).unlink()
        self.assertIn("wait until OneDrive", self.transfer("preflight", ok=False)["error"])

    def test_a_list_cannot_name_a_path_outside_the_folder(self):
        output, _ = self.handoff()
        upload(output, self.target())
        content, before = wb.read_json(output / LIST), tree(self.root)
        for rel in ("../Architecture/START-HERE.md", "/etc/hosts", "C:/Windows/win.ini", "a\\b.md", "a//b.md"):
            with self.subTest(rel=rel):
                wb.write_json(self.target() / LIST, {"files": {**content["files"], rel: "0" * 64}})
                self.assertIn(f"{LIST} isn't valid", self.transfer("preflight", ok=False)["error"])
        for broken in ([], {"files": {}}, {"files": {"a.md": "123"}}, {"files": ["a.md"]}):
            with self.subTest(broken=broken):
                wb.write_json(self.target() / LIST, broken)
                self.assertIn(f"{LIST} isn't valid", self.transfer("preflight", ok=False)["error"])
        self.assertEqual(tree(self.root), before)

    def test_another_project_folder_is_still_refused(self):
        output, _ = self.handoff()
        elsewhere = upload(output, self.tmp / "Other project" / wb.DRAFTS_DIR / "C001")
        refused = self.refused("cycle", "preflight", "--record", str(self.root), "--draft", str(elsewhere),
                               "--user", PERSON)
        self.assertIn("doesn't match project", refused["error"])


class LongCycle(UploadCase):
    """AC of #511: 82 uploads in one step stopped Cowork without a message; most were step and review results."""

    BUNDLE = "11-Cycle-History/C001/review-history.json"

    def reviewed_work(self, user=PERSON):
        work = super().reviewed_work(user)
        folder = work.path("11-Cycle-History/C001/envelopes")
        envelope = {"skill": "arch-visualize", "version": wb.skill_versions()["arch-visualize"], "cycle": "C001", "status": "ok",
                    "summary": "Größe geprüft", "routes": [], "userPrompts": [], "errors": [], "stateChanges": [],
                    "writes": []}
        first = work.path(wb.record_envelope(work, envelope, wb.check_envelope(work, envelope))["stored"])
        number = int(first.name.partition("-")[0])
        for extra in range(number + 1, number + 61):
            shutil.copyfile(first, folder / f"{extra:02d}-arch-visualize.json")
        deliver_review(work)
        self.history = {path.relative_to(work.root).as_posix(): path.read_bytes() for name in ("envelopes", "reviews")
                        for path in work.path(f"11-Cycle-History/C001/{name}").rglob("*") if path.is_file()}
        self.assertGreater(len(self.history), 60)
        return work

    def card(self):
        return self.command("question", "summary", "--root", str(self.tmp / "cowork"), "--upload-to",
                            FOLDER)["card"]

    def test_it_is_uploaded_in_one_step_and_the_record_keeps_every_result(self):
        output, result = self.handoff()
        self.assertLessEqual(result["fileCount"], wb.UPLOAD_MAX)
        self.assertEqual(set(self.history) & set(result["files"]), set())
        self.assertTrue(result["next"].startswith(RULE.format(result["fileCount"])))
        self.assertNotIn("approvals", str(self.card()))
        self.assertIn("upload the missing files", self.card()["message"])
        upload(output, self.target())
        (self.target() / self.BUNDLE).unlink()
        refused = self.transfer("import", "--work", str(self.tmp / "pc"), ok=False)
        self.assertEqual(refused["details"]["missing"], [self.BUNDLE])
        upload(output, self.target())
        self.transfer("import", "--work", str(self.tmp / "pc"))
        self.commit(wb.Project(self.tmp / "pc"))
        for rel, content in self.history.items():
            self.assertEqual((self.root / rel).read_bytes(), content, rel)
        self.assertFalse((self.root / self.BUNDLE).exists())

    def test_a_changed_bundle_is_refused(self):
        output, _ = self.handoff()
        good = wb.read_json(output / self.BUNDLE)["files"]
        name, before = next(iter(good)), tree(self.root)
        folder = "11-Cycle-History/C001/envelopes/"
        cases = {"changed": {**good, name: "{}"}, "missing": {k: v for k, v in good.items() if k != name},
                 "other file": {**good, "02-Architecture/architecture-brief.md": "x"},
                 "other folder": {**good, folder + "../../../project.yaml": "x"}, "other cycle": {
                     **good, "11-Cycle-History/C000/envelopes/01-arch-review.json": "{}"},
                 "no text": {**good, name: 1}, "a list": [name]}
        for case, files in cases.items():
            with self.subTest(case=case):
                upload(output, self.target())
                (self.target() / LIST).unlink()
                wb.write_json(self.target() / self.BUNDLE, {"files": files})
                refused = self.transfer("import", "--work", str(self.tmp / "pc"), ok=False)
                self.assertRegex(refused["error"], "isn't valid|handoff changed")
                self.assertFalse((self.tmp / "pc").exists())
                self.assertEqual(tree(self.root), before)

    def test_more_files_go_in_steps_and_the_card_names_the_number_of_approvals(self):
        with mock.patch.object(wb, "UPLOAD_MAX", 10):
            _, result = self.handoff()
            count = result["fileCount"]
            steps = (count + 9) // 10
            self.assertGreater(steps, 1)
            self.assertIn(f"Upload the {count} files in {steps} steps, one after the other, with at most 10 files each",
                          result["next"])
            self.assertNotIn("one single step", result["next"])
            self.assertIn(f"{count} files need {steps} approvals", self.card()["descriptions"]["Upload"])
            self.assertIn(f"Say on the card that the upload needs {steps} approvals", wb._next_upload(count, {}, True))


class NewProjectCase(ProjectCase):
    """A new project made in Cowork."""

    def command(self, *argv, code=0):
        actual, result = self.cli(*argv)
        self.assertEqual(actual, code, result)
        return result

    def create(self, case, shared=True, sources=True):
        copy = case / "cowork" / "Architecture"
        self.command("init", "--root", str(copy), "--name", "Example", "--customer", "Contoso", "--initiative", "Pilot",
                     "--classification", "General", "--primary-owner", PERSON,
                     *(("--sharepoint-url", FOLDER, "--backend", "onedrive-sync") if shared
                       else ("--backend", "local", "--test-record")))
        (copy / NOTES).parent.mkdir(parents=True, exist_ok=True)
        (copy / NOTES).write_text("Synthetic notes.\n", "utf-8")
        wb.write_json(copy.parent / "sources.json", [
            {"type": "workspace", "title": "Notes", "location": NOTES, "status": "proposed"}] if sources else [])
        return copy.parent

    def evidence(self, record):
        manifest, now = wb.Project(record).require_manifest(), wb.now_utc() - dt.timedelta(seconds=30)
        path = record.parent.parent / "mapping.json"
        wb.write_json(path, {
            "operator": PERSON, "method": "open-online", "access": "write", "syncCurrent": True, "singleWriter": True,
            "observedAt": wb.iso(now), "validUntil": wb.iso(now + dt.timedelta(minutes=30)),
            "localRoot": str(record.resolve()), "sharepointRoot": manifest["locations"]["sharepointRoot"],
            "recordId": manifest["project"]["recordId"], "currentCycle": "C000"})
        return ("--mapping-evidence", str(path))


class ProjectUpload(NewProjectCase):
    """A new project is uploaded into its final folder and finished on the PC."""

    # AC-006
    def test_the_check_names_every_difference_and_writes_nothing(self):
        folder = self.create(self.tmp)
        prepared = self.command("upload", "prepare", "--folder", str(folder))
        self.assertEqual(prepared["files"], files_of(folder))
        self.assertIn("sources.json", prepared["files"])
        target = upload(folder, self.tmp / "pc" / "Contoso project (2)")
        (target / "Meeting invitation.txt").write_text("Not part of the project record.\n", "utf-8")
        check = ("upload", "check", "--folder", str(target))
        same = {"complete": True, "missing": [], "changed": [], "unexpected": []}
        before = tree(target)
        self.assertEqual({key: self.command(*check)[key] for key in same}, same)
        self.assertEqual(tree(target), before)
        shutil.move(target / "sources.json", self.tmp / "sources.json")
        (target / "Architecture" / NOTES).write_text("Something else.\n", "utf-8")
        (target / "Architecture/START-HERE-PC.md").write_text("A conflict copy.\n", "utf-8")
        before = tree(target)
        result = self.command(*check, code=1)
        self.assertEqual({key: result[key] for key in same}, {
            "complete": False, "missing": ["sources.json"], "changed": [f"Architecture/{NOTES}"],
            "unexpected": ["Architecture/START-HERE-PC.md"]})
        self.assertIn("wait until OneDrive", result["next"])
        self.assertEqual(tree(target), before)
        (target / LIST).unlink()
        self.assertIn("wait until OneDrive", self.command(*check, code=1)["error"])

    def test_the_check_refuses_a_link_to_an_uploaded_folder(self):
        folder = self.create(self.tmp)
        self.command("upload", "prepare", "--folder", str(folder))
        link = self.tmp / "linked-upload"
        try:
            link.symlink_to(folder, target_is_directory=True)
        except (NotImplementedError, OSError):
            if os.name == "nt":
                self.skipTest("creating directory symlinks requires Windows Developer Mode or administrator rights")
            raise
        before = tree(folder)
        result = self.command("upload", "check", "--folder", str(link), code=1)
        self.assertIn("must not be a symlink or junction", result["error"])
        self.assertEqual(tree(folder), before)

        # A linked root must be rejected before project content is opened.
        with mock.patch.object(wb, "_upload_content", side_effect=AssertionError("opened linked root")):
            result = self.command("upload", "prepare", "--folder", str(link), "--pc-path",
                                  "D:\\Work\\Example", "--user", PERSON, code=1)
        self.assertIn("must not be a symlink or junction", result["error"])
        self.assertEqual(tree(folder), before)

    def test_a_project_without_the_list_of_sources_is_not_ready_for_the_upload(self):
        folder = self.create(self.tmp)
        (folder / "sources.json").unlink()
        self.assertIn("sources.json", self.command("upload", "prepare", "--folder", str(folder), code=2)["error"])
        self.assertFalse((folder / LIST).exists())

    def test_readiness_allows_a_local_cycle_but_cannot_replace_the_shared_setup_save(self):
        for shared in (True, False):
            with self.subTest(shared=shared):
                case = self.tmp / str(shared)
                folder = self.create(case, shared)
                if shared:
                    code, refused = self.cli("add", "--root", str(folder / "Architecture"), "--prefix", "SRC",
                                             "--file", str(folder / "sources.json"))
                    self.assertEqual(code, wb.EXIT_ONBOARDING, refused)
                self.command("upload", "prepare", "--folder", str(folder))
                target = upload(folder, case / "pc" / "Example")
                self.command("upload", "check", "--folder", str(target))
                record, work = target / "Architecture", case / "work"
                root = ("--root", str(record), *(self.evidence(record) if shared else ()))
                if shared:
                    first = self.command("readiness", *root, "--attest", "R5=pass", "--attest", "R6=pass",
                                         "--by", PERSON, "--write", code=1)
                    self.assertEqual([check["id"] for check in first["checks"] if check["result"] == "fail"], ["R9"])
                self.command("add", *root, "--prefix", "SRC", "--file", str(target / "sources.json"))
                self.command("lint", *root)
                self.command("readiness", *root, "--write")
                started = self.command("cycle", "start", "--record", str(record), "--work", str(work), "--user", PERSON,
                                       *root[2:], code=wb.EXIT_ONBOARDING if shared else wb.EXIT_OK)
                if shared:
                    self.assertIn("Save it first (upload, then the block)", started["error"])
                    self.assertFalse(work.exists())
                for place in (record,) if shared else (record, work):
                    self.assertTrue((place / NOTES).is_file())
                    self.assertEqual([item["title"] for item in wb.Project(place).items("SRC")], ["Notes"])

    def test_lint_reports_a_missing_attachment_even_if_readiness_passes(self):
        target = upload(self.create(self.tmp, shared=False), self.tmp / "pc" / "Example")
        (target / "Architecture" / NOTES).unlink()
        root = ("--root", str(target / "Architecture"))
        self.command("add", *root, "--prefix", "SRC", "--file", str(target / "sources.json"))
        self.command("readiness", *root)
        result = self.command("lint", *root, code=1)
        self.assertTrue(any(f"location {NOTES} doesn't exist" in problem for problem in result["problems"]), result)

    def test_a_list_with_a_wrong_source_adds_nothing(self):
        target = upload(self.create(self.tmp, shared=False), self.tmp / "pc" / "Example")
        record, sources = target / "Architecture", target / "sources.json"
        args = ("add", "--root", str(record), "--prefix", "SRC", "--file", str(sources))
        first = wb.read_json(sources)[0]
        second = {"type": "outlook", "title": "Kickoff", "location": "Mail: Kickoff", "status": "proposed"}
        before = tree(record)
        wb.write_json(sources, [first, {**second, "type": "unknown"}])
        self.command(*args, code=wb.EXIT_USAGE)
        self.assertEqual(tree(record), before)
        wb.write_json(sources, [first, second])
        added = self.command(*args)
        saved = wb.Project(record)
        self.assertEqual([saved.item(item["id"])["title"] for item in added], ["Notes", "Kickoff"])

    def test_the_pc_path_can_be_added_after_the_upload(self):
        copy = self.create(self.tmp)
        prepare = ("upload", "prepare", "--folder", str(copy))
        self.command(*prepare)
        target = upload(copy, self.tmp / "pc" / "Example")
        self.command(*prepare, "--pc-path", "D:\\Work\\Example", "--user", PERSON)
        self.assertTrue(self.command("upload", "check", "--folder", str(target))["complete"])

    # AC-008
    def test_the_pc_path_is_stored_without_the_profile(self):
        folder = self.create(self.tmp)
        manifest = folder / "Architecture" / wb.MANIFEST
        for typed, stored in (
                ("C:\\Users\\ann\\Team - Example", "%USERPROFILE%\\Team - Example\\Architecture"),
                ("c:/users/ann/Team - Example/", "%USERPROFILE%\\Team - Example\\Architecture"),
                ("%USERPROFILE%\\Example\\Architecture\\", "%USERPROFILE%\\Example\\Architecture"),
                ("D:\\Work\\Example\\architecture", "D:\\Work\\Example\\architecture")):
            with self.subTest(typed=typed):
                result = self.command("upload", "prepare", "--folder", str(folder), "--pc-path", typed, "--user", PERSON)
                self.assertEqual(wb.read_json(manifest)["locations"]["localPath"], stored)
                self.assertEqual(wb.read_json(folder / LIST)["files"][f"Architecture/{wb.MANIFEST}"],
                                 hashlib.sha256(manifest.read_bytes()).hexdigest())
                self.assertEqual(set(result["pcCommands"]), {"save"})

    def test_a_wrong_path_or_name_changes_nothing(self):
        folder = self.create(self.tmp)
        self.command("upload", "prepare", "--folder", str(folder))
        before = tree(folder)
        for path, person in (("Example", PERSON), ("\\\\server\\share\\Example", PERSON), ("C:\\", PERSON),
                             ("C:\\Work\\..\\Example", PERSON), ("C:\\Work\\Exa\"mple", PERSON),
                             ("C:\\Work\\Exa\nmple", PERSON), ("C:\\Work\\<folder>", PERSON), ("C:\\Work\\Example", ""),
                             ("C:\\Work\\Example", "Ann\" O'Neil"), ("C:\\Work\\Example", "Ann\nO'Neil")):
            with self.subTest(path=path, person=person):
                self.command("upload", "prepare", "--folder", str(folder), "--pc-path", path, "--user", person,
                             code=wb.EXIT_USAGE)
        self.assertEqual(tree(folder), before)

    def test_a_path_in_a_temporary_folder_is_not_stored(self):
        folder = self.create(self.tmp)
        self.assertIsNone(wb.Project(folder / "Architecture").require_manifest()["locations"]["localPath"])

    def test_without_a_path_there_are_no_commands(self):
        folder = self.create(self.tmp)
        result = self.command("upload", "prepare", "--folder", str(folder))
        self.assertEqual(result["pcCommands"], {})
        self.assertIn("--pc-path", result["next"])
        self.assertIn(RULE.format(result["fileCount"]), result["next"])


@unittest.skipUnless(os.name == "nt", "a PC path is stored only on Windows")
class PcPathOnWindows(UploadCase):
    def setUp(self):
        super().setUp()
        (self.tmp / "temp").mkdir()
        patcher = mock.patch.object(tempfile, "tempdir", str(self.tmp / "temp"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def expected(self, path):
        return re.sub(r"^[A-Za-z]:\\Users\\[^\\]+\\", lambda _: "%USERPROFILE%\\", str(path.resolve()), flags=re.I)

    # AC-008
    def test_init_stores_the_real_folder(self):
        root = self.tmp / "Example" / "Architecture"
        self.command("init", "--root", str(root), "--name", "Example", "--customer", "Contoso", "--initiative", "Pilot",
                     "--classification", "General", "--primary-owner", PERSON, "--backend", "local", "--test-record")
        self.assertEqual(wb.Project(root).require_manifest()["locations"]["localPath"], self.expected(root))

    def test_the_import_stores_the_real_folder_of_the_record(self):
        output, result = self.handoff()
        self.assertEqual(result["pcCommands"], {})
        self.assertIn("--pc-path", result["next"])
        upload(output, self.target())
        self.transfer("import", "--work", str(self.tmp / "pc"))
        self.commit(wb.Project(self.tmp / "pc"))
        self.assertEqual(self.project.require_manifest()["locations"]["localPath"], self.expected(self.root))


class ConfirmAccess(NewProjectCase):
    """AC-007: only a person's own Yes in a terminal writes the evidence file."""

    def setUp(self):
        super().setUp()
        self.out = self.tmp / "private" / "access.json"
        self.asked = []

    def confirm(self, record, *answers, terminal=True, by=PERSON, out=None):
        replies = iter(answers)

        def answer(prompt=""):
            self.asked.append(prompt)
            try:
                return next(replies)
            except StopIteration:
                raise EOFError from None

        self.asked = []
        with mock.patch("builtins.input", answer), mock.patch.object(sys, "stdin", mock.Mock(isatty=lambda: terminal)):
            return self.cli("confirm-access", "--root", str(record), "--by", by, "--out", str(out or self.out))

    def shared(self):
        return self.create(self.tmp) / "Architecture"

    def synced_test(self):
        record = self.tmp / "sync" / "Example" / "Architecture"
        shutil.copytree(self.root, record)
        patcher = mock.patch.dict(os.environ, {"OneDriveCommercial": str(self.tmp / "sync")})
        patcher.start()
        self.addCleanup(patcher.stop)
        return record

    def accepted(self, record, user=PERSON, **flags):
        project = wb.Project(record, self.out)
        return wb._mapping_access(project, project.require_manifest(), user=user, write=True, **flags)

    def test_yes_for_a_shared_project_passes_the_existing_check(self):
        record = self.shared()
        with self.assertRaises(wb.WorkbenchError):
            self.accepted(record, onboarding=True)
        code, result = self.confirm(record, "Yes", "yes")
        self.assertEqual(code, 0, result)
        self.assertEqual(self.accepted(record, onboarding=True), "write")
        self.assertIn(wb.START_QUESTION, self.asked[0])
        self.assertIn(FOLDER, self.asked[1])
        saved = wb.read_json(self.out)
        length = dt.datetime.fromisoformat(saved["validUntil"].replace("Z", "+00:00")) - dt.datetime.fromisoformat(
            saved["observedAt"].replace("Z", "+00:00"))
        self.assertEqual(length, dt.timedelta(minutes=55))

    def test_yes_for_a_synced_test_record_passes_the_existing_check(self):
        record = self.synced_test()
        with self.assertRaises(wb.WorkbenchError):
            self.accepted(record)
        code, result = self.confirm(record, "y")
        self.assertEqual(code, 0, result)
        self.assertEqual(len(self.asked), 1)
        self.assertEqual(self.accepted(record, wb.TEST_AGENT), "test")
        self.assertFalse({"method", "access", "sharepointRoot"} & set(wb.read_json(self.out)))

    def test_anything_but_yes_writes_nothing(self):
        record = self.shared()
        before = tree(self.tmp)
        for answers in (["No"], ["Yes", "No"], [""], ["Skip"], ["Yes", ""]):
            with self.subTest(answers=answers):
                code, result = self.confirm(record, *answers)
                self.assertEqual(code, wb.EXIT_ONBOARDING, result)
                self.assertIn("nothing was written", result["error"])
        self.assertEqual(tree(self.tmp), before)

    def test_without_a_terminal_a_person_is_named(self):
        record = self.shared()
        before = tree(self.tmp)
        for terminal, answers in ((False, ["Yes", "Yes"]), (True, [])):
            with self.subTest(terminal=terminal):
                code, result = self.confirm(record, *answers, terminal=terminal)
                self.assertEqual(code, wb.EXIT_ONBOARDING, result)
                self.assertIn("a person has to run this command in PowerShell", result["error"])
        self.assertEqual(tree(self.tmp), before)

    def test_a_valid_file_is_reused_for_the_same_person_only(self):
        record = self.shared()
        self.assertEqual(self.confirm(record, "Yes", "Yes")[0], 0)
        saved = self.out.read_bytes()
        self.assertEqual(self.confirm(record, terminal=False)[0], 0)
        self.assertEqual((self.asked, self.out.read_bytes()), ([], saved))
        self.assertEqual(self.confirm(record, "No", by="Ann Example")[0], wb.EXIT_ONBOARDING)
        self.assertEqual(len(self.asked), 1)
        evidence = wb.read_json(self.out)
        past = wb.now_utc() - dt.timedelta(hours=2)
        wb.write_json(self.out, {**evidence, "observedAt": wb.iso(past),
                                 "validUntil": wb.iso(past + dt.timedelta(minutes=55))})
        self.assertEqual(self.confirm(record, "Yes", "Yes")[0], 0)
        self.assertEqual(len(self.asked), 2)

    def test_the_file_stays_out_of_the_record_and_of_sync(self):
        record = self.synced_test()
        before = tree(self.tmp)
        for out in (record / "access.json", self.tmp / "sync" / "access.json"):
            with self.subTest(out=out.parent.name):
                code, result = self.confirm(record, "Yes", out=out)
                self.assertEqual((code, self.asked), (wb.EXIT_USAGE, []), result)
        self.assertEqual(tree(self.tmp), before)


class CommandsCase(UploadCase):
    create = NewProjectCase.create

    def command(self, *argv, ok=True, code=None):
        return super().command(*argv, ok=ok if code is None else code == 0)

    def known_path(self, path="%USERPROFILE%\\Contoso's project\\Architecture"):
        manifest = self.project.require_manifest()
        manifest["locations"]["localPath"] = path
        self.project.save_manifest(manifest)


class PrintedCommands(CommandsCase):
    def assert_complete(self, commands, *, cycle=None):
        self.assertEqual(set(commands), {"save"})
        block = commands["save"]
        self.assertTrue(block.startswith("& {\n") and block.endswith("\n}"), block)
        self.assertIsNone(re.search(r"<[^>]*>|\.\.\.|…", block), block)
        self.assertEqual(re.findall(r"^  python (.*)$", block, re.M),
                         ["$wb save --root $record --by $who" + (f" --cycle {cycle}" if cycle else "")])
        return block

    # AC-001
    def test_a_reviewed_cycle_gets_one_block(self):
        self.known_path()
        result = wb.prepare_handoff(self.project, self.reviewed_work(), self.tmp / "out" / "handoff", QUOTED)
        block = self.assert_complete(result["pcCommands"], cycle="C001")
        self.assertIn("$env:USERPROFILE + '\\Contoso''s project\\Architecture'", block)
        self.assertIn("'Ann O''Neil'", block)

    def test_a_handoff_gets_the_same_block_from_upload_prepare(self):
        draft, _ = self.handoff()
        self.known_path()
        saved = self.project.require_manifest()["locations"]["localPath"]
        prepare = ("upload", "prepare", "--folder", str(draft), "--pc-path", saved, "--user", PERSON)
        block = self.assert_complete(self.command(*prepare)["pcCommands"], cycle="C001")
        self.assertIn("$record = $env:USERPROFILE + '\\Contoso''s project\\Architecture'", block)

    def test_the_helper_is_found_in_the_skill_folder_or_at_the_given_path(self):
        folder = self.create(self.tmp)
        prepare = ("upload", "prepare", "--folder", str(folder), "--pc-path", "D:\\Work\\Example", "--user", PERSON)
        block = self.assert_complete(self.command(*prepare)["pcCommands"])
        self.assertIn('"$env:OneDriveCommercial\\Documents\\Cowork\\skills\\arch-orchestrator\\scripts\\workbench.py"', block)
        block = self.command(*prepare, "--helper-path", "C:\\Users\\ann\\Tools\\workbench.py")["pcCommands"]["save"]
        self.assertIn("$wb = $env:USERPROFILE + '\\Tools\\workbench.py'", block)

    def test_every_kind_of_apostrophe_stays_inside_the_quotes(self):
        folder = self.create(self.tmp)
        for mark in "'‘’‚‛":
            with self.subTest(mark=mark):
                block = self.command("upload", "prepare", "--folder", str(folder), "--pc-path", f"D:\\Ann{mark}s",
                                     "--user", f"Ann O{mark}Neil")["pcCommands"]["save"]
                self.assertIn(f"'Ann O{mark * 2}Neil'", block)
                self.assertIn(f"'D:\\Ann{mark * 2}s\\Architecture'", block)


@unittest.skipUnless(os.name == "nt" and shutil.which("powershell"), "needs Windows PowerShell")
class RunCommandsOnWindows(CommandsCase):
    """The printed block runs unchanged. Only the terminal and the profile are replaced."""

    def setUp(self):
        super().setUp()
        self.profile = self.tmp / "profile"
        self.folder = self.profile / "Contoso's project"
        self.helper = self.tmp / "cloud/Documents/Cowork/skills/arch-orchestrator/scripts/workbench.py"
        self.helper.parent.mkdir(parents=True)
        self.answer("Yes")

    def answer(self, reply, *, block_readiness=False):
        blocker = (
            "evaluate = workbench.evaluate_readiness\n"
            "def evaluate_with_blocker(project, manifest):\n"
            "    report = evaluate(project, manifest)\n"
            "    check = next(c for c in report['checks'] if c['id'] == 'R1')\n"
            "    check.update(result='fail', note='Missing project identity')\n"
            "    report['blocking'].append(check)\n"
            "    return report\n"
            "workbench.evaluate_readiness = evaluate_with_blocker\n"
        ) if block_readiness else ""
        self.helper.write_text(
            "import builtins, sys, types\n"
            f"sys.path.insert(0, {str(BASE / 'tools')!r})\n"
            "import workbench\n"
            "sys.stdin = types.SimpleNamespace(isatty=lambda: True)\n"
            f"builtins.input = lambda prompt='': (print(prompt), {reply!r})[1]\n"
            f"{blocker}"
            "sys.exit(workbench.main())\n", "utf-8")

    def run_block(self, block):
        script = self.tmp / "block.ps1"
        script.write_text(block + "\n", "utf-8-sig")
        env = {**os.environ, "USERPROFILE": str(self.profile), "LOCALAPPDATA": str(self.tmp / "local"),
               "OneDriveCommercial": str(self.tmp / "cloud"), "OneDrive": str(self.profile), "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
               "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                               str(script)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=300)
        return done.stdout + done.stderr

    def test_the_block_of_a_cycle_saves_it(self):
        self.known_path()
        self.folder.parent.mkdir(parents=True)
        output, result = self.handoff(QUOTED)
        self.root = self.root.parent.rename(self.folder) / "Architecture"
        upload(output, self.target())
        block = result["pcCommands"]["save"]
        page = next(self.target().rglob("agenda.md"))
        content = page.read_bytes()
        page.unlink()
        self.assertIn("wait until OneDrive", self.run_block(block))
        self.assertFalse(list((self.tmp / "local").rglob("work")))
        page.write_bytes(content)
        self.answer("No")
        shown = self.run_block(block)
        self.assertEqual(self.reload().require_manifest()["state"]["currentCycle"], "C000", shown)
        self.assertFalse(list((self.tmp / "local").rglob("work")))
        self.answer("Yes")
        shown = self.run_block(block)
        self.assertEqual(shown.rstrip().splitlines()[-1], result["savedLine"], shown)
        manifest = self.reload().require_manifest()
        self.assertEqual(manifest["state"]["currentCycle"], "C001")
        self.assertEqual(manifest["locations"]["localPath"], "%USERPROFILE%\\Contoso's project\\Architecture")

    def new_project(self, copy):
        result = self.command("upload", "prepare", "--folder", str(copy), "--pc-path",
                              "C:\\Users\\ann\\Contoso's project", "--user", QUOTED)
        upload(copy, self.folder)
        return result["pcCommands"]["save"], result["savedLine"]

    def test_the_block_of_a_new_project_finishes_it_once(self):
        for shared, sources in ((True, True), (True, False), (False, True)):
            with self.subTest(shared=shared, sources=sources):
                shutil.rmtree(self.profile, ignore_errors=True)
                shutil.rmtree(self.tmp / "local", ignore_errors=True)
                block, line = self.new_project(self.create(self.tmp / f"{shared}-{sources}", shared, sources))
                for _ in range(2):
                    shown = self.run_block(block)
                    project = wb.Project(self.folder / "Architecture")
                    self.assertEqual(shown.rstrip().splitlines()[-1], line, shown)
                    self.assertTrue(project.require_manifest()["state"]["readiness"].startswith("ready"), shown)
                    self.assertEqual([item["title"] for item in project.items("SRC")], ["Notes"] if sources else [])
                self.assertTrue((self.folder / "sources.json").exists())

    def test_a_wrong_source_leaves_nothing_behind(self):
        copy = self.create(self.tmp)
        first = wb.read_json(copy / "sources.json")[0]
        mail = {"type": "outlook", "title": "Kickoff", "location": "Mail: Kickoff", "status": "proposed"}
        wb.write_json(copy / "sources.json", [first, {**mail, "type": "unknown"}])
        block, _ = self.new_project(copy)
        for sources, titles in (([first, {**mail, "type": "unknown"}], []),
                                ([{**first, "title": "Notes of Monday"}, mail], ["Notes of Monday", "Kickoff"])):
            with self.subTest(sources=sources):
                wb.write_json(self.folder / "sources.json", sources)
                shown = self.run_block(block)
                saved = [item["title"] for item in wb.Project(self.folder / "Architecture").items("SRC")]
                self.assertEqual(saved, titles, shown)

    def test_a_missing_helper_is_named_and_nothing_runs(self):
        block, _ = self.new_project(self.create(self.tmp))
        self.helper.unlink()
        before = tree(self.folder)
        self.assertIn("workbench.py", self.run_block(block))
        self.assertEqual(tree(self.folder), before)
        self.assertFalse((self.tmp / "local").exists())

    def test_onboarding_does_not_register_sources_when_readiness_has_another_blocker(self):
        block, _ = self.new_project(self.create(self.tmp))
        self.answer("Yes", block_readiness=True)
        shown = self.run_block(block)
        self.assertIn("Missing project identity", shown)
        self.assertEqual(wb.Project(self.folder / "Architecture").items("SRC"), [])


def plain(text):
    return " ".join(text.split())


def section(text, heading):
    level = heading.split()[0]
    return text.split(f"\n{heading}\n", 1)[1].split(f"\n{level} ", 1)[0]


class SaveTexts(unittest.TestCase):
    """The skills in both package layouts and the guide describe the same upload."""

    HEADING = "### Upload the files"

    @classmethod
    def setUpClass(cls):
        packager = load_tool("package_skills", "package-skills.py")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        built = Path(tmp.name)
        packager.build_multi(built)
        packager.build_single(built)
        references, skills = built / "single/arch-workbench/references", BASE / "skills"
        pairs = {"source": (skills / "arch-onboarding/SKILL.md", skills / "arch-orchestrator/commit-modes.md"),
                 "multi": (built / "multi/arch-onboarding/SKILL.md", built / "multi/arch-orchestrator/commit-modes.md"),
                 "single": (references / "arch-onboarding.md", references / "arch-orchestrator-commit-modes.md")}
        cls.texts = {name: tuple(path.read_text("utf-8") for path in pair) for name, pair in pairs.items()}
        cls.guide = (BASE / "docs/operating-guide.md").read_text("utf-8")

    def each(self):
        for name, (onboarding, modes) in self.texts.items():
            with self.subTest(text=name):
                self.assertIn(f"\n{self.HEADING}\n", modes)
                yield onboarding, modes, plain(section(modes, self.HEADING))

    def save_section(self):
        self.assertIn("\n## Save from Cowork\n", self.guide)
        return plain(section(self.guide, "## Save from Cowork"))

    def assert_in_order(self, text, *parts):
        places = [text.find(part) for part in parts]
        self.assertNotIn(-1, places, dict(zip(parts, places)))
        self.assertEqual(places, sorted(places), dict(zip(parts, places)))

    # AC-001
    def test_files_are_uploaded_in_one_step_and_never_as_a_zip(self):
        for onboarding, modes, rules in self.each():
            self.assertIn(UPLOAD, rules)
            self.assertIn("Never overwrite", rules)
            for text in (onboarding, modes):
                self.assertNotRegex(text, r"(?i)\bzip")
            self.assertIn("*Upload the files*", plain(section(onboarding, "## Procedure")))
            fallback = next(line for line in onboarding.splitlines() if line.startswith("| A4 "))
            self.assertIn("*Upload the files*", fallback)
        for heading in ("## Start a project", "### One reviewed transfer, one local commit"):
            text = section(self.guide, heading)
            self.assertIn("(#save-from-cowork)", text)
            self.assertNotRegex(text, r"(?i)\bzip")
        self.assertNotRegex(self.save_section(), r"(?i)\bzip")

    # AC-002, AC-004
    def test_the_helper_counts_and_missing_files_are_offered_again(self):
        for _, _, rules in self.each():
            self.assert_in_order(rules, "upload prepare", "`fileCount`", UPLOAD, "compare the names",
                                 "only the missing files", "Don't guess why", "Never name a number of prompts",
                                 "Name the full target folder again")

    # AC-003
    def test_the_last_card_names_the_target_folder(self):
        for onboarding, _, rules in self.each():
            self.assert_in_order(rules, "Directly before each upload of a cycle, show the card",
                                 '--upload-to "<full target folder>"', "Upload only after **Upload**", UPLOAD)
            steps = plain(section(onboarding, "## Procedure"))
            self.assertIn("A new project has only the card of `arch-onboarding`, step 8", rules)
            self.assert_in_order(steps, "8. **Optional", "upload prepare", "Begin its `question` with: \"Cowork now uploads <fileCount> files to "
                                 "<full target folder>. The prompt shows only file names.", "I don't know yet",
                                 "9. **Readiness")

    def test_the_folder_is_looked_up_for_the_card_the_upload_and_the_manifest(self):
        for onboarding, _, rules in self.each():
            self.assert_in_order(
                rules, "`<project folder>/Architecture-drafts/<cycle>`",
                "Look up the full target with the OneDrive or SharePoint tools",
                "look up its nearest existing parent and add the rest",
                "exactly this path on the card and for the upload", "Never leave out or add a first folder",
                "A new manifest needs the web address that the lookup returns, plus only the missing folders",
                "Never build it from the path: it also names the library, such as `Shared Documents`",
                "If you find no folder, or only the drive itself, ask; don't upload",
                "3. **Ask on a card", "5. **Compare.** Read the folder from the card")
            self.assert_in_order(plain(section(onboarding, "## Procedure")), "First look the folder up (*Upload the files*, step 2)",
                                 "the web address from this lookup in `--sharepoint-url`", "8. **Optional", "Then upload to exactly this folder")

    # AC-001 of #468
    def test_the_skills_give_the_returned_block_unchanged(self):
        for onboarding, modes, rules in self.each():
            self.assert_in_order(rules, "Give the returned `pcCommands` unchanged", "one block", "in PowerShell",
                                 "Never write a command with a placeholder")
            for text in (onboarding, modes):
                self.assertNotRegex(plain(text), "`(first|second)`|(first|second) block")
            after = plain(onboarding).split("**After the upload**", 1)[1].split("10. **Report", 1)[0]
            self.assert_in_order(after, "one block", "`savedLine`", "`transfer-files.json`")
            self.assertNotIn("<private evidence file>", onboarding)
            self.assertIn("`confirm-access`", modes)
            source_step = plain(onboarding).split("6. **Initial sources", 1)[1].split("7. **Governance", 1)[0]
            self.assertIn("If there's no material, write `[]` to `sources.json`", source_step)

    # AC-005 of #468
    def test_the_line_from_the_pc_is_a_report_and_the_project_is_the_proof(self):
        for onboarding, _, rules in self.each():
            self.assert_in_order(rules, "block requires `transfer-files.json`", "require an exact match",
                                 "ask for the line again on any difference", "compare only the cycle (or new project) "
                                 "and file count", "ask again if either differs", "Only the project itself is proof")
            self.assert_in_order(plain(onboarding), "as a report, not proof", "Match `savedLine` exactly",
                                 "compare the project and file count", "Ask again on any mismatch",
                                 "The block needs `transfer-files.json`")

    # AC-011 of #468
    def test_the_final_confirmation_of_an_uploaded_cycle_has_no_card(self):
        checkpoints = (BASE / "skills/arch-orchestrator/checkpoints.md").read_text("utf-8")
        self.assertIn("in the terminal", next(line for line in checkpoints.splitlines() if line.startswith("| CP8")))
        for _, _, rules in self.each():
            self.assertIn("Show no card for the final confirmation", rules)

    def test_the_draft_instructions_use_the_saved_path_before_asking(self):
        for _, _, rules in self.each():
            self.assert_in_order(rules, "existing project draft", "`cycle handoff`", "saved `locations.localPath`",
                                 "Give the returned `pcCommands` unchanged", "If the saved path is missing or unsuitable",
                                 "ask for the full path", "`--pc-path")

    # AC-009
    def test_an_upload_is_a_transfer_until_the_step_on_the_pc(self):
        for onboarding, _, rules in self.each():
            self.assertIn("An upload is a **transfer**, never a save", rules)
            self.assertIn("only when the block on the PC says so", rules)
            self.assert_in_order(rules, "Delete only what the terminal says can go",
                                 "everybody with access to the project can read")
            self.assertIn("The project is saved only after the named person's step 9 on the PC", plain(onboarding))
        self.assertIn("An upload is a transfer, never a save", self.save_section())

    # AC-005 of #430
    def test_one_confirmation_for_several_files_follows_the_existing_rule(self):
        for name, (_, modes) in self.texts.items():
            with self.subTest(text=name):
                self.assert_in_order(plain(section(modes, "### Choose a mode")), "**Approve All**",
                                     "one confirmation for several files", "the same rule applies",
                                     "Quote its exact wording in the chat", "`docs/platform-verification.md`")

    def test_the_guide_explains_the_steps_on_the_pc(self):
        text = self.save_section()
        for part in ("one prompt", "`confirm-access`", "wait until OneDrive", "one block", "one line", "can delete"):
            self.assertIn(part, text)
        self.assert_in_order(text.split("**Draft or finished cycle:**", 1)[1], "`cycle handoff`",
                             "verified handoff", "(#one-reviewed-transfer-one-local-commit)")
        self.assertNotIn("`cycle stage`", self.guide)
        for text in (self.guide, (BASE / "docs/implementation-design.md").read_text("utf-8")):
            self.assertNotRegex(plain(text), "(?i)(first|second) block")

    # AC-010
    def test_the_observed_prompts_and_their_limits_are_recorded(self):
        text = plain((BASE / "docs/platform-verification.md").read_text("utf-8"))
        for part in ("56 files", "once per target folder", "Create folder", "Not tested"):
            self.assertIn(part, text)
        self.assertNotIn("One zip stays the standard", text)


if __name__ == "__main__":
    unittest.main()
