"""A temporary folder that can't be deleted never changes the result of finished work."""

import errno
import io
import json
import os
import stat
import unittest
from contextlib import ExitStack, contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import test_discovery_answers
from support import ProjectCase, refused_renames, review_and_pack, tree, wb

OPERATOR = wb.TEST_AGENT


@contextmanager
def refused_removals(folder: Path, refusals: int | None = None):
    """Refuse to delete folders below one folder, as a network-backed mount can. Yields the refused folders."""
    remove, refused = wb.shutil.rmtree, []

    def refuse(path, *args, **kwargs):
        path = Path(path)
        if path.resolve().is_relative_to(folder.resolve()) and (refusals is None or len(refused) < refusals):
            refused.append(path)
            raise OSError(errno.ENOTEMPTY, "Directory not empty", str(path / "tree"))
        return remove(path, *args, **kwargs)

    with patch.object(wb.shutil, "rmtree", refuse), patch.object(wb.time, "sleep"):
        yield refused


@contextmanager
def refused_stats(folder: Path, refusals: int | None = None):
    read, left = os.stat, [refusals]

    def refuse(path, *args, **kwargs):
        if isinstance(path, (str, Path)) and Path(path).is_relative_to(folder) and left[0] != 0:
            if left[0] is not None:
                left[0] -= 1
            raise PermissionError(errno.EACCES, "Permission denied", str(path))
        return read(path, *args, **kwargs)

    with patch.object(os, "stat", refuse):
        yield


@contextmanager
def unreadable(folder: Path, refusals: int | None = None):
    """Simulate Python 3.14: `exists()` and `is_dir()` say False for read errors."""
    def answers(check):
        def answer(path, **kwargs):
            try:
                return check(path.stat(**kwargs).st_mode)
            except OSError:
                return False
        return answer

    with (refused_stats(folder, refusals), patch.object(Path, "exists", answers(lambda mode: True)),
          patch.object(Path, "is_dir", answers(stat.S_ISDIR))):
        yield


class WindowsRemovalRetry(unittest.TestCase):
    def test_a_junction_is_not_changed_when_removal_fails(self):
        folder = Path("synthetic-work")
        junction = str(folder / "junction")
        denied = PermissionError(errno.EACCES, "Permission denied", junction)
        tags = {"IO_REPARSE_TAG_SYMLINK": 0xA000000C, "IO_REPARSE_TAG_MOUNT_POINT": 0xA0000003}

        def refuse(_folder, **handlers):
            try:
                raise denied
            except PermissionError:
                next(iter(handlers.values()))(os.rmdir, junction, None)

        with (patch.object(os, "name", "nt"), patch.object(os.path, "islink", return_value=False),
              patch.object(os, "lstat", return_value=SimpleNamespace(st_reparse_tag=tags["IO_REPARSE_TAG_MOUNT_POINT"])),
              patch.multiple(stat, create=True, **tags), patch.object(os, "chmod") as chmod,
              patch.object(os, "rmdir") as rmdir, patch.object(wb.shutil, "rmtree", side_effect=refuse)):
            with self.assertRaises(PermissionError) as error:
                wb._remove_tree(folder)
            self.assertIs(error.exception, denied)
            chmod.assert_not_called()
            rmdir.assert_not_called()


@contextmanager
def failed_look(target: Path, number: int):
    """Fail only the n-th metadata check, listing or read of the target. Yields the number of looks."""
    looks = [0]

    def failing(check, on_failure):
        def look(path, *args, **kwargs):
            if isinstance(path, (str, Path)) and Path(path) == target:
                looks[0] += 1
                if looks[0] == number:
                    return on_failure(path)
            return check(path, *args, **kwargs)
        return look

    def refuse(path):
        raise PermissionError(errno.EACCES, "Permission denied", str(path))

    with (patch.object(os, "stat", failing(os.stat, refuse)), patch.object(Path, "iterdir", failing(Path.iterdir, refuse)),
          patch.object(Path, "read_text", failing(Path.read_text, refuse)),
          patch.object(os.path, "exists", failing(os.path.exists, lambda _path: False)),
          patch.object(os.path, "isdir", failing(os.path.isdir, lambda _path: False))):
        yield looks


class TemporaryFolders(ProjectCase):
    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(OPERATOR)
        self.output = self.tmp / "out" / "handoff"

    def reviewed_private_cycle(self):
        """A handoff needs a record without a lock, so the cycle runs against a private copy of it."""
        self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root, "--user", OPERATOR)
        private = wb.Project(self.copy_tree("private-base"))
        wb.start_cycle(private, wb.Project(self.work.root), OPERATOR, None, False, False, False)
        review_and_pack(wb.Project(self.work.root))

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = wb.main([str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()

    def handoff(self):
        return self.run_cli("cycle", "handoff", "--record", self.root, "--work", self.work.root,
                            "--draft", self.output, "--user", OPERATOR)

    def commit(self):
        return wb.commit_cycle(self.project, wb.Project(self.work.root), OPERATOR)

    def test_cleanup_distinguishes_inaccessible_and_missing_folders(self):
        folder = self.tmp / "inaccessible"
        folder.mkdir()
        denied = PermissionError(errno.EACCES, "Permission denied")
        with patch.object(wb, "_remove_tree", side_effect=denied), patch.object(wb.time, "sleep"):
            with patch.object(Path, "lstat", side_effect=denied), patch.object(Path, "exists", return_value=False):
                self.assertEqual(wb._discard_folder(folder), "Permission denied")
            self.assertIsNone(wb._discard_folder(self.tmp / "missing"))

    def test_inaccessible_cleanup_preserves_the_caller_result(self):
        review_and_pack(self.work)

        def deny_cleanup(operation):
            def checked(path, *args, **kwargs):
                if path.parent == self.work.root.parent and path.name.startswith(("wb-publish-", "previous-")):
                    raise PermissionError(errno.EACCES, "Permission denied", str(path))
                return operation(path, *args, **kwargs)
            return checked

        with (patch.object(Path, "exists", deny_cleanup(Path.exists)),
              patch.object(Path, "is_dir", deny_cleanup(Path.is_dir)), patch.object(Path, "lstat", deny_cleanup(Path.lstat)),
              patch.object(wb, "_remove_tree", deny_cleanup(wb._remove_tree)), patch.object(wb.time, "sleep")):
            with self.subTest(cleanup="failed preparation"):
                with (patch.object(wb, "_question_counts", side_effect=wb.WorkbenchError("the real error")),
                      redirect_stderr(io.StringIO()) as err, self.assertRaisesRegex(wb.WorkbenchError, "the real error")):
                    self.commit()
                self.assertRegex(err.getvalue(),
                                 r"The unused copy .*wb-publish-.* could not be deleted \(Permission denied\)")
                self.assertEqual(wb.Project(self.work.root).cycle_record("C001")["commit"]["status"], "failed")

            with self.subTest(cleanup="replaced working copy"):
                wb.release_lock(wb.Project(self.root), OPERATOR)
                with redirect_stderr(io.StringIO()) as err:
                    with wb._stage(self.project, self.work, OPERATOR, False, "C001") as staged:
                        staged.path("replacement.txt").write_text("ready", encoding="utf-8")
                self.assertEqual(self.work.path("replacement.txt").read_text(encoding="utf-8"), "ready")
                self.assertRegex(err.getvalue(),
                                 r"the earlier one in .*previous-.* could not be deleted \(Permission denied\)")

    def test_a_finished_handoff_survives_a_failed_cleanup(self):
        self.reviewed_private_cycle()
        with refused_removals(self.tmp) as refused:
            code, out, err = self.handoff()
        self.assertEqual((code, bool(refused)), (0, True), err)
        self.assertEqual(json.loads(out)["reviewStatus"], "verified")
        for folder in set(refused):
            self.assertIn(str(folder), err)
        checked = wb.import_draft(self.project, self.output, wb.Project(self.tmp / "pc"), OPERATOR, preview=True)
        self.assertEqual(checked["draftDigest"], json.loads(out)["draftDigest"])

    def test_a_brief_refusal_is_retried_without_a_warning(self):
        self.reviewed_private_cycle()
        with refused_removals(self.tmp, refusals=1) as refused:
            code, _, err = self.handoff()
        self.assertEqual((code, len(refused), err), (0, 1, ""))
        self.assertEqual([p.name for p in self.output.parent.iterdir()], ["handoff"])

    def test_a_failed_cleanup_does_not_hide_the_real_error(self):
        self.reviewed_private_cycle()
        with refused_renames(self.tmp), refused_removals(self.tmp):
            code, out, err = self.handoff()
        self.assertNotEqual(code, 0)
        self.assertIn("nothing was handed off", out + err)
        self.assertFalse(self.output.exists())

    def test_a_cycle_starts_when_its_temporary_folder_stays(self):
        self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root, "--user", OPERATOR)
        target = self.tmp / "next" / "work"
        with refused_removals(self.tmp / "next") as refused:
            code, _, err = self.run_cli("cycle", "start", "--record", self.root, "--work", target, "--user", OPERATOR)
        self.assertEqual(code, 0, err)
        self.assertIsNotNone(wb.Project(target).open_cycle())
        self.assertIn(str(refused[0]), err)

    def test_a_commit_stays_successful_and_names_the_copy_to_delete(self):
        review_and_pack(self.work)
        with refused_removals(self.tmp) as refused:
            result = self.commit()
        self.assertEqual((result["status"], self.reload().require_manifest()["state"]["currentCycle"]),
                         ("committed", "C001"))
        self.assertEqual(len(result["warnings"]), 1, result["warnings"])
        self.assertIn(f"{refused[0]} could not be deleted", result["warnings"][0])
        self.assertNotIn("for comparison", result["warnings"][0])

    def test_a_failed_commit_is_recorded_when_its_copy_stays(self):
        review_and_pack(self.work)
        with (patch.object(wb, "_question_counts", side_effect=wb.WorkbenchError("the real error")),
              refused_removals(self.tmp), redirect_stderr(io.StringIO()) as err,
              self.assertRaisesRegex(wb.WorkbenchError, "the real error")):
            self.commit()
        self.assertIn("could not be deleted", err.getvalue())
        self.assertEqual(wb.Project(self.work.root).cycle_record("C001")["commit"]["status"], "failed")

    def test_a_partial_copy_that_stays_is_named(self):
        review_and_pack(self.work)

        def stop_partway(_source, target, **_options):
            Path(target).mkdir()
            (Path(target) / "partial.md").write_text("private", encoding="utf-8")
            raise OSError(errno.ENOSPC, "No space left on device")

        with (refused_removals(self.tmp), patch.object(wb.shutil, "copytree", stop_partway),
              redirect_stderr(io.StringIO()) as err, self.assertRaisesRegex(OSError, "No space left on device")):
            self.commit()
        left, = self.work.root.parent.glob("wb-publish-*")
        self.assertIn(f"The unused copy {left} could not be deleted", err.getvalue())
        self.assertEqual(wb.Project(self.work.root).cycle_record("C001")["commit"]["status"], "failed")

    def test_discarding_a_cycle_still_fails_when_its_copy_stays(self):
        with refused_removals(self.tmp), self.assertRaisesRegex(OSError, "Directory not empty"):
            self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root, "--user", OPERATOR)

    def test_discard_does_not_report_an_unreadable_copy_as_removed(self):
        before = tree(self.root), tree(self.work.root)
        with unreadable(self.work.root):
            code, out, err = self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root,
                                          "--user", OPERATOR)
        self.assertEqual((code, out), (wb.EXIT_FAIL, ""))
        self.assertIn("Permission denied", err)
        self.assertIn(self.work.root.as_posix(), json.loads(err)["error"])
        self.assertIn("it may still be there", err)
        self.assertEqual((tree(self.root), tree(self.work.root)), before)

    def test_discard_stops_when_the_removability_check_fails(self):
        before = tree(self.root), tree(self.work.root)
        require_removable = wb._require_removable

        def deny_during_removability_check(record, work):
            with unreadable(work.root, refusals=1):
                require_removable(record, work)

        with patch.object(wb, "_require_removable", deny_during_removability_check):
            code, out, err = self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root,
                                          "--user", OPERATOR)
        self.assertEqual((code, out), (wb.EXIT_FAIL, ""), err)
        error = json.loads(err)["error"]
        self.assertIn(self.work.root.as_posix(), error)
        self.assertIn("Permission denied", error)
        self.assertIn("it may still be there", error)
        self.assertEqual((tree(self.root), tree(self.work.root)), before)

    def test_discard_stops_when_the_final_folder_check_fails(self):
        before = tree(self.root), tree(self.work.root)
        require_removable = wb._require_removable

        def deny_after_removability_check(record, work):
            require_removable(record, work)
            stack.enter_context(unreadable(work.root, refusals=1))

        with ExitStack() as stack, patch.object(wb, "_require_removable", deny_after_removability_check):
            code, out, err = self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root,
                                          "--user", OPERATOR)
        self.assertEqual((code, out), (wb.EXIT_FAIL, ""), err)
        error = json.loads(err)["error"]
        self.assertIn(self.work.root.as_posix(), error)
        self.assertIn("Permission denied", error)
        self.assertIn("it may still be there", error)
        self.assertEqual((tree(self.root), tree(self.work.root)), before)

    def test_one_failed_check_never_hides_an_open_cycle(self):
        before = tree(self.root), tree(self.work.root)
        folders = "--record", self.root, "--work", self.work.root, "--user", OPERATOR
        for command in (("discard",), ("start",), ("start", "--discard"), ("status",)):
            with self.subTest(command=command), unreadable(self.work.root, refusals=1):
                code, out, err = self.run_cli("cycle", *command, *folders)
                self.assertEqual((code, out), (wb.EXIT_FAIL, ""))
                self.assertIn("it may still be there", err)
            self.assertEqual((tree(self.root), tree(self.work.root)), before)

    def test_discard_keeps_a_partly_written_commit_it_cannot_read(self):
        entry = self.work.cycle_record("C001")
        entry["commit"]["status"] = "partial"
        self.work.save_cycle_record(entry)
        before = tree(self.root), tree(self.work.root)
        for path in self.cycle_paths():
            with self.subTest(path=path.name, command="status"), unreadable(path, refusals=1):
                code, out, err = self.run_cli("cycle", "status", "--record", self.root, "--work", self.work.root,
                                              "--user", OPERATOR)
                self.assertEqual((code, out), (wb.EXIT_FAIL, ""))
                self.assertIn(f"{path.as_posix()} can't be checked (Permission denied)", err)
            self.assertEqual((tree(self.root), tree(self.work.root)), before)
        self.assert_every_failed_look_at_the_cycle_warns("discard")

    def test_start_keeps_a_copy_whose_cycle_it_cannot_read(self):
        self.reviewed_private_cycle()
        self.assertEqual(self.handoff()[0], 0)
        wb.shutil.rmtree(self.work.root)
        self.work = self.start_cycle(OPERATOR)
        wb.release_lock(wb.Project(self.root), OPERATOR)
        for command in (("start",), ("start", "--discard"), ("import", "--draft", self.output)):
            self.assert_every_failed_look_at_the_cycle_warns(*command)

    def cycle_paths(self):
        history = self.work.path("11-Cycle-History")
        return history, history / "C001", history / "C001" / "cycle.json"

    def test_next_cycle_id_preserves_errors_from_non_cycle_entries(self):
        entry = self.project.path("11-Cycle-History/notes.txt")
        entry.touch()
        is_dir = Path.is_dir

        def refuse_entry(path):
            if path == entry:
                # Python 3.13 propagates this stat error from is_dir().
                raise PermissionError(errno.EACCES, "Permission denied", str(path))
            return is_dir(path)

        with patch.object(Path, "is_dir", refuse_entry), self.assertRaises(PermissionError) as error:
            wb.next_id(self.project, "C")
        self.assertEqual(error.exception.filename, str(entry))

    def assert_every_failed_look_at_the_cycle_warns(self, *command):
        roots = {self.root: self.tmp / "saved-record", self.work.root: self.tmp / "saved-work"}
        for path in self.cycle_paths():
            for root, saved in roots.items():
                wb.shutil.copytree(root, saved)
            self.assert_every_failed_look_warns(path, *command, work=self.work.root)
            for root, saved in roots.items():
                wb.shutil.rmtree(root, ignore_errors=True)
                saved.rename(root)

    def test_a_draft_is_not_taken_into_an_unreadable_working_folder(self):
        self.reviewed_private_cycle()
        code, _, err = self.handoff()
        self.assertEqual(code, wb.EXIT_OK, err)
        for command in ("import", "preflight"):
            with self.subTest(command=command):
                target = (self.tmp / command).resolve()
                target.mkdir()
                before = tree(self.tmp)
                with refused_stats(target, refusals=1):
                    code, out, err = self.run_cli("cycle", command, "--record", self.root, "--work", target,
                                                  "--draft", self.output, "--user", OPERATOR)
                self.assertEqual((code, out), (wb.EXIT_FAIL, ""), err)
                error = json.loads(err)["error"]
                self.assertIn(target.as_posix(), error)
                self.assertIn("Permission denied", error)
                self.assertIn("it may still be there", error)
                self.assertEqual(tree(self.tmp), before)

    def assert_every_failed_look_warns(self, folder: Path, *command, work: Path | None = None):
        for number in range(1, 30):
            before = tree(self.tmp)
            with self.subTest(command=command, path=folder.name, look=number), failed_look(folder, number) as looks:
                code, out, err = self.run_cli("cycle", *command, "--record", self.root, "--work", work or folder,
                                              "--user", OPERATOR)
                if looks[0] < number:
                    self.assertGreater(number, 1)
                    return
                self.assertEqual((code, out), (wb.EXIT_FAIL, ""), err)
                error = json.loads(err)["error"]
                self.assertIn(f"{folder.as_posix()} can't be checked (Permission denied)", error)
                self.assertIn("it may still be there", error)
                self.assertEqual(tree(self.tmp), before)
        self.fail(f"{command} never finished")

    def test_every_failed_look_at_the_working_folder_gives_the_same_warning(self):
        for command in ("status", "start", "discard"):
            self.assert_every_failed_look_warns(self.work.root, command)

    def test_every_failed_look_at_a_new_working_folder_gives_the_same_warning(self):
        self.reviewed_private_cycle()
        code, _, err = self.handoff()
        self.assertEqual(code, wb.EXIT_OK, err)
        draft = "--draft", self.output
        for command in (("start",), ("import", *draft), ("preflight", *draft)):
            folder = (self.tmp / f"new-{command[0]}").resolve()
            folder.mkdir()
            self.assert_every_failed_look_warns(folder, *command)
            code, _, err = self.run_cli("cycle", "discard", "--record", self.root, "--work", folder,
                                        "--user", OPERATOR)
            self.assertEqual(code, wb.EXIT_OK, err)

    def test_discarding_a_missing_copy_still_succeeds(self):
        wb.shutil.rmtree(self.work.root)
        code, out, _ = self.run_cli("cycle", "discard", "--record", self.root, "--work", self.work.root,
                                    "--user", OPERATOR)
        result = json.loads(out)
        self.assertEqual((code, result["discarded"], result["lockReleased"]), (wb.EXIT_OK, None, True), result)

    @unittest.skipUnless(os.name == "nt", "only Windows refuses to delete a read-only folder")
    def test_a_copy_of_a_read_only_folder_is_deleted_on_windows(self):
        review_and_pack(self.work)
        os.chmod(self.work.root / "01-Evidence", stat.S_IREAD)
        before = {p.name for p in self.tmp.iterdir()}
        self.assertEqual(self.commit()["warnings"], [])
        self.assertEqual({p.name for p in self.tmp.iterdir()}, before)


class AppliedTransfer(test_discovery_answers.TransferCase):
    def test_an_applied_transfer_survives_a_failed_cleanup(self):
        digest = self.pack()["digest"]
        work = self.start_cycle(self.lead)
        before = tree(work.root)
        with refused_removals(self.tmp), redirect_stderr(io.StringIO()) as err:
            wb.apply_transfer(work, json.loads(self.out.read_text("utf-8")), digest, OPERATOR)
        self.assertIn("could not be deleted", err.getvalue())
        self.assertNotEqual(tree(work.root), before)


if __name__ == "__main__":
    unittest.main()
