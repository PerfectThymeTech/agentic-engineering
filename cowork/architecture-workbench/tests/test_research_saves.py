"""Synthetic coverage for opening and continuing a shared Workbench record."""

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import golden
from support import ProjectCase, deliver_review, forward, refused_renames, review_and_pack, tree, wb


FOLDER = "https://example.sharepoint.com/sites/design/Shared%20Documents/Example/Architecture"


def mapping_evidence(path, root, identity, user, access="write", **changes):
    now = wb.now_utc()
    wb.write_json(path, {"operator": user, "method": "open-online", "access": access, "syncCurrent": True,
                         "singleWriter": True, "observedAt": wb.iso(now), "validUntil": wb.iso(now + dt.timedelta(hours=1)),
                         "localRoot": str(root.resolve()), "sharepointRoot": FOLDER, "recordId": identity,
                         "currentCycle": "C000", **changes})
    return path


def draft_mode(case, record, person):
    """#642: the steps of *Draft mode* in `commit-modes.md`, on a downloaded copy of an idle project."""
    before, copy = tree(record.root), case.copy_tree("download/Architecture")
    work, output = case.tmp / "draft-work", case.tmp / "upload"
    start = ("cycle", "start", "--record", str(copy), "--work", str(work), "--user", person)
    code, result = case.cli(*start)
    case.assertNotEqual(code, 0)
    case.assertEqual(result["details"]["question"], wb.START_QUESTION)
    case.assertIn(f'also if this is a downloaded copy: "{wb.START_QUESTION}"', result["error"])
    manifest = record.require_manifest()
    proof = mapping_evidence(case.tmp / "copy.json", copy, manifest["project"]["recordId"], person,
                             currentCycle=manifest["state"]["currentCycle"])
    code, result = case.cli(*start, "--mapping-evidence", str(proof))
    case.assertEqual(code, 0, result)
    review_and_pack(wb.Project(work), wb.Project(copy, proof))
    code, result = case.cli("cycle", "handoff", "--record", str(copy), "--work", str(work), "--draft", str(output),
                            "--user", person, "--mapping-evidence", str(proof))
    case.assertEqual((code, result.get("reviewStatus")), (0, "verified"), result)
    case.assertEqual(tree(record.root), before)
    pc = wb.Project(case.tmp / "pc")
    wb.import_draft(record, output, pc, person)
    wb.summarize_cycle(record, pc)
    case.assertEqual(wb.commit_cycle(record, pc, person)["status"], "committed")


def crash_commit(case, record, work, operator, boundary, item=0):
    """Exit in a real child: neither exception handlers nor finally blocks run."""
    child = r"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import workbench as wb
record = wb.Project(sys.argv[2], Path(sys.argv[7]) if sys.argv[7] else None)
work = wb.Project(sys.argv[3])
operator, boundary, index = sys.argv[4:7]
index = int(index)
replace = os.replace
def interrupt(src, dst):
    target = Path(dst)
    if target == record.path(wb.MANIFEST):
        lock = json.loads(Path(src).read_bytes())["state"]["lock"]
        progress = lock.get("progress", {})
        if progress.get("inFlight") == index and boundary == "before-intent":
            os._exit(73)
        if progress.get("verified") == index + 1 and boundary == "before-progress":
            os._exit(73)
        if lock.get("flag") == "verification-pending" and boundary == "before-pending":
            os._exit(73)
        replace(src, dst)
        if progress.get("inFlight") == index and boundary == "after-intent":
            os._exit(73)
        if progress.get("verified") == index + 1 and boundary == "after-progress":
            os._exit(73)
        if lock.get("flag") == "verification-pending" and boundary == "pending":
            os._exit(73)
        if not lock.get("heldBy") and boundary == "final":
            os._exit(73)
        return
    replace(src, dst)
    if target.is_relative_to(record.root) and boundary == "after-write":
        os._exit(73)
os.replace = interrupt
wb.commit_cycle(record, work, operator)
"""
    result = subprocess.run([sys.executable, "-c", child, str(Path(wb.__file__).parent),
                             str(record.root), str(work.root), operator, boundary, str(item),
                             str(record.mapping_evidence or "")],
                            capture_output=True, text=True, timeout=300)
    case.assertEqual(result.returncode, 73, result.stderr)


class CrashRecovery(ProjectCase):
    operator = "Test Operator"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(self.operator)
        review_and_pack(self.work)

    def restart(self, operator=None):
        return wb.commit_cycle(wb.Project(self.root), wb.Project(self.work.root), operator or self.operator)

    def test_reverted_verified_item_after_process_exit_is_not_replayed(self):
        prior = self.project.path(wb.BRIEF).read_bytes()
        crash_commit(self, self.project, self.work, self.operator, "after-progress")
        self.assertNotEqual(prior, self.project.path(wb.BRIEF).read_bytes())
        self.project.path(wb.BRIEF).write_bytes(prior)
        with self.assertRaises(wb.WorkbenchError):
            self.restart()
        self.assertEqual(self.project.path(wb.BRIEF).read_bytes(), prior)
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_reverted_inflight_item_after_process_exit_is_not_replayed(self):
        path = self.project.path(wb.BRIEF)
        prior = path.read_bytes()
        crash_commit(self, self.project, self.work, self.operator, "after-write")
        self.assertNotEqual(prior, path.read_bytes())
        path.write_bytes(prior)
        with self.assertRaises(wb.WorkbenchError):
            self.restart()
        self.assertEqual(path.read_bytes(), prior)

    def test_exit_after_intent_before_dispatch_requires_reconciliation(self):
        crash_commit(self, self.project, self.work, self.operator, "after-intent")
        before = wb._local_files(self.project)
        with self.assertRaisesRegex(wb.WorkbenchError, "reconcile"):
            self.restart()
        self.assertEqual(wb._local_files(self.project), before)

    def test_exit_before_intent_allows_untouched_item(self):
        crash_commit(self, self.project, self.work, self.operator, "before-intent")
        self.assertIn(wb.BRIEF, self.restart()["order"])

    def test_exit_after_dispatch_preserves_exact_bytes_without_second_approval(self):
        crash_commit(self, self.project, self.work, self.operator, "after-write")
        with self.assertRaisesRegex(wb.WorkbenchError, "confirmer"):
            self.restart("Other Person")
        result = self.restart()
        self.assertNotIn(wb.BRIEF, result["order"])
        self.assertEqual(result["order"][-1], wb.MANIFEST)
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)

    def test_exit_after_readback_before_progress_acknowledges_but_never_rewrites(self):
        crash_commit(self, self.project, self.work, self.operator, "before-progress")
        self.assertNotIn(wb.BRIEF, self.restart()["order"])

    def test_missing_attempted_addition_blocks_retry(self):
        original = wb._local_files(self.project)
        def disappear(path, data):
            wb._write_bytes(path, data)
            if path.relative_to(self.root).as_posix() not in original:
                path.unlink()
                raise OSError("lost write")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator, disappear)
        with self.assertRaises(wb.WorkbenchError):
            self.restart()

    def test_missing_or_regressed_journal_never_starts_over(self):
        crash_commit(self, self.project, self.work, self.operator, "after-progress")
        manifest = self.project.require_manifest()
        lock = manifest["state"]["lock"]
        lock.pop("progress")
        wb.write_json(self.project.path(wb.MANIFEST), manifest)
        with self.assertRaises(wb.WorkbenchError):
            self.restart()
        lock["progress"] = wb._journal_progress(wb._fingerprint(manifest), 0)
        wb.write_json(self.project.path(wb.MANIFEST), manifest)
        with self.assertRaisesRegex(wb.WorkbenchError, "inventory or lock"):
            self.restart()

    def test_later_ordinal_crash_reverted_earlier_item_is_blocked(self):
        wb.write_text(self.work.path(wb.BRIEF), "later brief")
        wb.write_text(self.work.path(wb.CURRENT_STATUS), "later status")
        wb.write_text(self.work.path(wb.BACKLOG), "later backlog")
        review_and_pack(self.work)
        prior = self.project.path(wb.BRIEF).read_bytes()
        crash_commit(self, self.project, self.work, self.operator, "after-progress", item=2)
        brief = self.project.path(wb.BRIEF)
        self.assertNotEqual(brief.read_bytes(), prior)
        brief.write_bytes(prior)
        with self.assertRaises(wb.WorkbenchError):
            self.restart()
        self.assertEqual(brief.read_bytes(), prior)

    def test_failed_intent_checkpoint_does_not_dispatch_or_spend_another_approval(self):
        original = wb._durable_replace

        def fail_intent(path, data):
            if path == self.project.path(wb.MANIFEST) and json.loads(data)["state"]["lock"]["progress"]["inFlight"] == 0:
                raise OSError("journal unavailable")
            original(path, data)

        before = wb._local_files(self.project)
        with patch.object(wb, "_durable_replace", fail_intent), self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator, lambda *_: self.fail("payload dispatched"))
        self.assertEqual(wb._local_files(self.project), before)
        self.assertTrue(self.restart()["localVerified"])
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)


class LocalVerification(ProjectCase):
    operator = "Test Operator"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(self.operator)
        review_and_pack(self.work)

    def test_local_commit_verifies_every_item_without_claiming_sync(self):
        result = wb.commit_cycle(self.project, self.work, self.operator)
        self.assertTrue(result["localVerified"])
        self.assertFalse(result["cloudVerified"])
        self.assertGreaterEqual(len(result["order"]), 3)
        self.assertEqual(result["order"][-1], wb.MANIFEST)
        self.assertEqual(result["verifiedFiles"], len(result["order"]))
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)

    def test_nested_work_marker_is_never_published(self):
        nested = "02-Context/" + wb.WORK_MARKER
        wb.write_text(self.work.path(nested), '{"record": "private path"}')
        review_and_pack(self.work)
        summary = wb.summarize_cycle(self.project, self.work)
        self.assertNotIn(nested, [f for group in summary["changedFiles"].values() for f in group])
        result = wb.commit_cycle(self.project, self.work, self.operator)
        self.assertNotIn(nested, result["order"])
        self.assertFalse(self.project.path(nested).exists())

    def test_concurrent_edit_to_nonregister_before_confirmation_is_preserved(self):
        wb.write_text(self.project.path(wb.BRIEF), "another operator")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(self.project.path(wb.BRIEF).read_text("utf-8"), "another operator")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")
        self.assertIsNone(wb.lock_status(self.project)["flag"])

    def test_later_target_changes_mid_commit_and_stays_protected_on_retry(self):
        target = self.project.path(wb.CURRENT_STATUS)

        def intervene(path, data):
            wb._write_bytes(path, data)
            if path == self.project.path(wb.BRIEF):
                wb.write_text(target, "concurrent change")

        with self.assertRaises(wb.WorkbenchError) as failed:
            wb.commit_cycle(self.project, self.work, self.operator, intervene)
        self.assertEqual(failed.exception.code, wb.EXIT_PARTIAL)
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(target.read_text("utf-8"), "concurrent change")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_wrong_readback_blocks_marker_and_is_not_overwritten_by_retry(self):
        written = []

        def corrupt(path, data):
            written.append(path)
            wb._write_bytes(path, b"wrong bytes")

        with self.assertRaises(wb.WorkbenchError) as failed:
            wb.commit_cycle(self.project, self.work, self.operator, corrupt)
        self.assertEqual(failed.exception.code, wb.EXIT_PARTIAL)
        self.assertEqual(len(written), 1)
        self.assertNotIn(self.project.path(wb.MANIFEST), written)
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(written[0].read_bytes(), b"wrong bytes")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_already_verified_item_changes_before_marker(self):
        first = []

        def change_earlier(path, data):
            wb._write_bytes(path, data)
            if not first:
                first.append(path)
            if path == self.project.path(wb.CURRENT_STATUS):
                wb.write_text(first[0], "later edit")

        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator, change_earlier)
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")
        self.assertEqual(first[0].read_text("utf-8"), "later edit")

    def test_change_during_manifest_write_is_not_reported_as_success_on_restart(self):
        def change_after_marker(path, data):
            wb._write_bytes(path, data)
            if path == self.project.path(wb.MANIFEST):
                wb.write_text(self.project.path(wb.BRIEF), "late conflicting edit")

        with self.assertRaisesRegex(wb.WorkbenchError, "inventory"):
            wb.commit_cycle(self.project, self.work, self.operator, change_after_marker)
        with self.assertRaises(wb.WorkbenchError):
            wb.start_cycle(wb.Project(self.root), wb.Project(self.tmp / "other"), "Second Operator",
                           None, True, False, False)
        self.assertEqual(wb.lock_status(self.project)["flag"], "verification-pending")
        with self.assertRaisesRegex(wb.WorkbenchError, "reconcile"):
            wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(self.project.path(wb.BRIEF).read_text("utf-8"), "late conflicting edit")

    def test_retry_cannot_replay_a_verified_file_reverted_by_someone_else(self):
        first = self.project.path(wb.BRIEF)
        old = first.read_bytes()

        def fail_status(path, data):
            if path == self.project.path(wb.CURRENT_STATUS):
                raise OSError("unavailable")
            wb._write_bytes(path, data)

        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator, fail_status)
        self.assertNotEqual(first.read_bytes(), old)
        first.write_bytes(old)
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(first.read_bytes(), old)


class SharedVerification(ProjectCase):
    operator = "First Operator"

    def setUp(self):
        super().setUp()
        manifest = self.project.require_manifest()
        manifest["people"]["primaryOwner"] = "Vera Lang"
        self.project.save_manifest(manifest)
        self.backup = self.copy_tree("backup")
        self.work = self.start_cycle(self.operator)
        review_and_pack(self.work)

    def assert_blocked(self, phase):
        root, other = str(self.root), str(self.tmp / "unrelated")
        before = wb._snapshot(self.project, "C000")
        for args in (("destination", "--root", root, "--access", "write"), ("diagnose", "--root", root),
                     ("cycle", "status", "--record", root), ("lock", "status", "--record", root)):
            code, status = self.cli(*args)
            self.assertEqual(code, 0, status)
            self.assertIn(phase, str(status))
            self.assertIn("next", status)
            self.assertNotIn("local-write-candidate", str(status))
        for args in (("cycle", "start", "--record", root, "--work", other, "--take-over", "--user", "Other Operator"),
                     ("cycle", "start", "--record", root, "--work", str(self.work.root), "--resume", "--user", self.operator),
                     ("cycle", "discard", "--record", root, "--work", str(self.work.root), "--user", self.operator),
                     ("cycle", "import", "--record", root, "--draft", str(self.work.root), "--work", other,
                      "--user", self.operator),
                     ("lock", "acquire", "--record", root, "--user", self.operator, "--take-over"),
                     ("lock", "release", "--record", root, "--user", self.operator, "--force"),
                     ("readiness", "--root", root, "--write"), ("render", "all", "--root", root),
                     ("depth", "--root", root, "--topic", "TOP-data", "--level", "L0")):
            code, status = self.cli(*args)
            self.assertEqual(code, wb.EXIT_LOCKED, (args, status))
        self.assertEqual(wb._snapshot(self.project, "C000"), before)
        self.assertTrue(self.work.root.exists())
        self.assertFalse(Path(other).exists())
        with self.assertRaises(wb.WorkbenchError):
            self.project.save_manifest(self.project.require_manifest())

    def test_second_writer_is_blocked_until_pending_result_is_verified(self):
        crash_commit(self, self.project, self.work, self.operator, "pending")
        self.assert_blocked("verification-pending")
        result = wb.commit_cycle(self.project, self.work, self.operator)
        self.assertEqual(result["order"], [wb.MANIFEST])
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C001")
        self.assertEqual(wb.start_cycle(self.project, wb.Project(self.tmp / "next"), "Second Operator",
                                        None, False, False, False)["cycle"], "C002")

    def test_legacy_partial_cannot_be_forced_or_assumed_empty(self):
        manifest = self.project.require_manifest()
        manifest["state"]["lock"]["flag"] = "partial-commit"
        wb.write_json(self.project.path(wb.MANIFEST), manifest)
        self.assert_blocked("partial-commit")
        with self.assertRaisesRegex(wb.WorkbenchError, "legacy"):
            wb.commit_cycle(self.project, self.work, self.operator)

    def test_lost_terminal_reply_never_republishes(self):
        crash_commit(self, self.project, self.work, self.operator, "final")
        result = wb.commit_cycle(self.project, self.work, self.operator, lambda *_: self.fail("duplicate write"))
        self.assertTrue(result["alreadyCommitted"])
        self.assertFalse(result["cloudVerified"])
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in self.project.cycle_record("C001")["approvals"]), 1)

    def test_terminal_receipt_mismatch_blocks_every_writer_but_allows_readonly_status(self):
        result = wb.commit_cycle(self.project, self.work, self.operator)
        self.assertTrue(result["localVerified"])
        manifest = self.project.require_manifest()
        manifest["project"]["testRecord"] = False
        wb.write_json(self.project.path(wb.MANIFEST), manifest)
        wb.write_text(self.project.path(wb.BRIEF), "tampered after terminal publication")
        manifest = self.project.require_manifest()
        status = wb._terminal_publication_status(self.project, manifest)
        self.assertEqual(status["state"], "terminal-verification-pending")
        code, rendered = self.cli("render", "current-status", "--root", str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("terminal-verification-pending", rendered)
        other = str(self.tmp / "other")
        code, status = self.cli("cycle", "start", "--record", str(self.root),
                                "--work", other, "--user", "Second Operator")
        self.assertNotEqual(code, 0)

    def test_only_owner_can_finalize_a_fully_restored_base(self):
        crash_commit(self, self.project, self.work, self.operator, "after-write")
        self.assert_blocked("partial-commit")
        owner = self.project.require_manifest()["people"]["primaryOwner"]
        args = ["cycle", "reconcile", "--record", str(self.root), "--backup", str(self.backup), "--user"]
        self.assertNotEqual(self.cli(*args, owner)[0], 0)
        shutil.copyfile(self.backup / wb.BRIEF, self.project.path(wb.BRIEF))
        self.assertNotEqual(self.cli(*args, "Unknown Operator")[0], 0)
        self.assertEqual(self.cli(*args, owner)[1]["status"], "base-restored")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")
        self.assertEqual(wb.start_cycle(self.project, wb.Project(self.tmp / "next"), "Second Operator",
                                        None, False, False, False)["cycle"], "C001")


class RestoredTestProject(ProjectCase):
    def test_anybody_named_can_finalize_it_because_the_test_agent_owns_it(self):
        backup = self.copy_tree("backup")
        work = self.start_cycle("First Operator")
        review_and_pack(work)
        crash_commit(self, self.project, work, "First Operator", "after-write")
        shutil.copyfile(backup / wb.BRIEF, self.project.path(wb.BRIEF))
        args = ["cycle", "reconcile", "--record", str(self.root), "--backup", str(backup), "--user"]
        self.assertEqual(self.cli(*args, "Second Operator")[1]["status"], "base-restored")


class ReviewedHandoff(ProjectCase):
    operator = "Test Operator"

    def setUp(self):
        super().setUp()
        self.private = wb.Project(self.copy_tree("private-base"))
        self.work = wb.Project(self.tmp / "private-work")
        wb.start_cycle(self.private, self.work, self.operator, None, False, False, False)
        self.output = self.tmp / "transfer"
        self.pc = wb.Project(self.tmp / "pc")

    def export(self, target=None, *extra):
        return self.cli("cycle", "handoff", "--record", str(self.root), "--work", str(self.work.root),
                        "--draft", str(target or self.output), "--user", self.operator, *extra)

    def test_a_downloaded_copy_of_a_test_project_runs_the_whole_draft_mode(self):
        manifest = self.project.require_manifest()
        manifest["locations"]["backend"] = "onedrive-sync"
        self.project.save_manifest(manifest)
        self.project.mapping_evidence = mapping_evidence(
            self.tmp / "original.json", self.root, manifest["project"]["recordId"], wb.TEST_AGENT)
        draft_mode(self, self.project, wb.TEST_AGENT)

    def test_a_handoff_refuses_the_lock_of_another_person_or_of_the_synced_project(self):
        review_and_pack(self.work)
        def export():
            return wb.prepare_handoff(self.private, self.work, self.output, self.operator)
        manifest = self.private.require_manifest()
        with patch.object(wb, "_in_sync_folder", lambda path: path == self.private.root.resolve()):
            with self.assertRaisesRegex(wb.WorkbenchError, "busy"):
                export()
        manifest["state"]["lock"]["heldBy"] = "Second Operator"
        self.private.save_manifest(manifest)
        with self.assertRaisesRegex(wb.WorkbenchError, "busy"):
            export()
        manifest["state"]["lock"]["heldBy"] = self.operator
        self.private.save_manifest(manifest)
        self.assertEqual(export()["reviewStatus"], "verified")

    def test_handoff_and_import_stop_cleanly_when_a_folder_refuses_renames(self):
        review_and_pack(self.work)
        session, safe = self.tmp / "session", self.tmp / "safe"
        safe.mkdir()
        before = tree(self.tmp)
        with refused_renames(session), patch.object(wb.tempfile, "gettempdir", return_value=str(safe)):
            code, result = self.export(session / "transfer")
            self.assertNotEqual(code, 0)
            for text in ("nothing was handed off", "--draft", str(safe.resolve())):
                self.assertIn(text, result["error"])
            self.assertEqual(before, tree(self.tmp))
            self.assertEqual(self.export()[0], 0)
            before = tree(self.tmp)
            code, result = self.cli("cycle", "import", "--record", str(self.root), "--draft", str(self.output),
                                    "--work", str(session / "work"), "--user", self.operator)
            self.assertNotEqual(code, 0)
            self.assertIn("--work", result["error"])
            self.assertEqual(before, tree(self.tmp))

    def test_one_reviewed_folder_passes_real_preflight_and_import_not_confirmation(self):
        review_and_pack(self.work)
        before = wb._snapshot(self.project, "C000")
        wb.write_text(self.work.root / ".scratch", "private")
        code, result = self.export()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["reviewStatus"], "verified")
        self.assertFalse(result["cloudVerified"])
        self.assertIn("not saved yet", result["status"])
        self.assertEqual(before, wb._snapshot(self.project, "C000"))
        for rel in (*wb.DRAFT_SKIP, wb.WORK_MARKER, ".scratch", "11-Cycle-History/C000", wb.PREFIX_REGISTER["TOP"]):
            self.assertFalse((self.output / rel).exists(), rel)
        entry = wb.Project(self.output).cycle_record("C001")
        self.assertNotIn("lockHolder", entry)
        self.assertNotIn("CP8", [a["checkpoint"] for a in entry["approvals"]])
        self.assertNotIn(str(self.tmp), str(entry))
        self.assertNotEqual(self.export()[0], 0)
        check = wb.import_draft(self.project, self.output, self.pc, self.operator, preview=True)
        self.assertEqual(check["draftDigest"], result["draftDigest"])
        self.assertFalse(self.pc.root.exists())
        imported = wb.import_draft(self.project, self.output, self.pc, self.operator)
        self.assertEqual(imported["draftDigest"], check["draftDigest"])
        self.assertEqual(self.pc.open_cycle(), "C001")
        with self.assertRaisesRegex(wb.WorkbenchError, "summary"):
            wb.commit_cycle(self.project, self.pc, self.operator)
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_refuses_missing_review_overlap_stale_base_and_ambiguous_modes(self):
        self.assertNotEqual(self.export()[0], 0)
        self.assertFalse(self.output.exists())
        review_and_pack(self.work)
        for target in (self.root / "output", self.work.root / "output", self.tmp / "OneDrive" / "handoff"):
            self.assertNotEqual(self.export(target)[0], 0)
            self.assertFalse(target.exists())
        for flags in (["--draft-only"], ["--confirmed-by", self.operator], ["--take-over"]):
            self.assertNotEqual(self.export(None, *flags)[0], 0)
        manifest = self.project.require_manifest()
        manifest["project"]["recordId"] = "0" * 32
        self.project.save_manifest(manifest)
        self.assertNotEqual(self.export()[0], 0)
        self.assertFalse(self.output.exists())
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_changed_payload_is_not_the_reviewed_transfer(self):
        review_and_pack(self.work)
        self.assertEqual(self.export()[0], 0)
        moved = self.tmp / "received"
        shutil.copytree(self.output, moved)
        (moved / wb.TRANSFER_LIST).unlink()
        wb.write_text(next(moved.rglob("meeting-outcome.md")), "Not the reviewed draft")
        with self.assertRaisesRegex(wb.WorkbenchError, "handoff"):
            wb.import_draft(self.project, moved, self.pc, self.operator)
        self.assertFalse(self.pc.root.exists())
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])

    def test_verified_draft_binds_files_from_draft_creation_not_import(self):
        code, start = self.cli("cycle", "start", "--draft-only", "--record", str(self.root))
        self.assertEqual(code, 0, start)
        review_and_pack(self.work)
        self.assertEqual(self.export()[0], 0)
        cycle = self.output / "11-Cycle-History/C001/cycle.json"
        entry = wb.read_json(cycle)
        self.assertEqual(entry["baseFilesDigest"], start["baseFilesDigest"])
        wb.write_text(self.project.path(wb.BRIEF), "colleague edit after draft creation")
        with self.assertRaisesRegex(wb.WorkbenchError, "base files changed"):
            wb.import_draft(self.project, self.output, self.pc, self.operator)
        del entry["baseFilesDigest"]
        wb.write_json(cycle, entry)
        (self.output / wb.TRANSFER_LIST).unlink()
        with self.assertRaisesRegex(wb.WorkbenchError, "baseFilesDigest"):
            wb.import_draft(self.project, self.output, self.pc, self.operator)
        self.assertFalse(self.pc.root.exists())
        self.assertIsNone(wb.lock_status(self.project)["heldBy"])
        self.assertEqual(self.project.path(wb.BRIEF).read_text("utf-8"), "colleague edit after draft creation")


class Destinations(ProjectCase):
    def setUp(self):
        super().setUp()
        manifest = self.project.require_manifest()
        self.identity = manifest["project"]["recordId"]
        manifest["project"]["testRecord"] = False
        manifest["locations"].update(backend="onedrive-sync", sharepointRoot=FOLDER,
                                     localPath=r"C:\OtherOperator\Example\Design")
        manifest["onboarding"]["attestations"].update(
            {key: {"by": "First Operator", "result": "pass", "at": wb.iso(wb.now_utc()),
                   "recordId": self.identity, "sharepointRoot": FOLDER} for key in ("R5", "R6")})
        self.project.save_manifest(manifest)
        self.project.mapping_evidence = mapping_evidence(self.tmp / "original.json", self.root, self.identity,
                                                         "First Operator")

    def shortcut(self):
        code, status = self.cli("readiness", "--root", str(self.root), "--attest", "R5=pass",
                                "--attest", "R6=pass", "--by", "First Operator", "--write",
                                "--mapping-evidence", str(self.project.mapping_evidence))
        self.assertEqual(code, 0, status)
        mapping = self.copy_tree("OneDrive - Example/Group Library/Architecture")
        return mapping, mapping_evidence(self.tmp / "mapping.json", mapping, self.identity, "Second Operator")

    def test_verified_group_shortcut_requires_current_access_and_bound_attestations(self):
        mapping, proof = self.shortcut()
        args = ["destination", "--root", str(mapping), "--record-id", self.identity, "--sharepoint-url", FOLDER,
                "--access", "write", "--mapping-evidence", str(proof)]
        code, status = self.cli(*args)
        self.assertEqual(code, 0, status)
        self.assertEqual(status["access"], "local-write-candidate")
        self.assertNotIn(str(mapping), str(status))
        self.assertEqual(self.cli("readiness", "--root", str(mapping), "--mapping-evidence", str(proof))[0], 0)
        work = self.tmp / "private"
        start = ["cycle", "start", "--record", str(mapping), "--work", str(work), "--user", "Second Operator"]
        self.assertNotEqual(self.cli(*start)[0], 0)
        mapping_evidence(proof, mapping, self.identity, "Second Operator", "read")
        self.assertEqual(self.cli(*args)[1]["access"], "read-only")
        self.assertNotEqual(self.cli(*start, "--mapping-evidence", str(proof))[0], 0)
        self.assertFalse(work.exists())
        mapping_evidence(proof, mapping, self.identity, "Second Operator", singleWriter=False)
        self.assertEqual(self.cli(*args)[0], 0)
        self.assertEqual(self.cli(*start, "--mapping-evidence", str(proof))[1]["details"]["question"],
                         wb.START_QUESTION)
        self.assertFalse(work.exists())
        mapping_evidence(proof, mapping, self.identity, "Second Operator")
        self.assertEqual(self.cli(*start, "--mapping-evidence", str(proof))[0], 0)
        mapping_evidence(proof, mapping, self.identity, "Second Operator", "read")
        self.assertNotEqual(self.cli(*start, "--resume", "--mapping-evidence", str(proof))[0], 0)
        self.assertNotEqual(self.cli("lock", "release", "--record", str(mapping), "--user", "Second Operator",
                                     "--force", "--mapping-evidence", str(proof))[0], 0)
        self.assertEqual(wb.lock_status(wb.Project(mapping))["heldBy"], "Second Operator")

    def test_route_and_question_add_run_from_the_command_line(self):
        item = self.tmp / "question.json"
        wb.write_json(item, {"topic": "TOP-business", "depthLevel": "L0", "title": "Who owns this?",
                             "whyItMatters": "Test.", "forward": forward("A", "B", "C"),
                             "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}})
        commands = (("route",), ("question", "add", "--file", str(item)))
        private = golden.build(self.golden_name, self.tmp / "private-record", self.stage)
        mapping, proof = self.shortcut()
        for command in commands:
            with self.subTest(command=command[0], record="private"):
                code, result = self.cli(*command, "--root", str(private))
                self.assertEqual(code, 0, result)
            with self.subTest(command=command[0], record="shared"):
                code, result = self.cli(*command, "--root", str(mapping), "--mapping-evidence", str(proof))
                self.assertEqual(code, 0, result)
            with self.subTest(command=command[0], record="shared without evidence"):
                before = wb._snapshot(wb.Project(mapping), "C000")
                code, result = self.cli(*command, "--root", str(mapping))
                self.assertNotEqual(code, 0)
                self.assertIn("mapping", result["error"])
                self.assertEqual(before, wb._snapshot(wb.Project(mapping), "C000"))

    def test_shortcut_rejects_stale_copied_foreign_and_unbound_evidence(self):
        mapping, proof = self.shortcut()
        record = wb.Project(mapping)
        args = ["destination", "--root", str(mapping), "--record-id", self.identity, "--sharepoint-url", FOLDER,
                "--access", "write"]
        original = wb.read_json(proof)
        self.assertNotEqual(self.cli(*args)[0], 0)
        for difference in ({"syncCurrent": False}, {"currentCycle": "C019"}, {"localRoot": str(self.root)},
                           {"sharepointRoot": FOLDER + "-other"}, {"recordId": "0" * 32}, {"operator": "user"},
                           {"method": "guess"}, {"access": "none"}, {"validUntil": "2020-01-01T00:00:00Z"}):
            with self.subTest(difference=difference):
                wb.write_json(proof, {**original, **difference})
                self.assertNotEqual(self.cli(*args, "--mapping-evidence", str(proof))[0], 0)
        wb.write_json(proof, original)
        manifest = record.require_manifest()
        for key in ("R5", "R6"):
            for attr, value in (("result", "exception"), ("by", "unknown"), ("recordId", "0" * 32),
                                ("sharepointRoot", FOLDER + "-other")):
                changed = record.require_manifest()
                changed["onboarding"]["attestations"][key][attr] = value
                wb.write_json(record.path(wb.MANIFEST), changed)
                self.assertNotEqual(self.cli(*args, "--mapping-evidence", str(proof))[0], 0)
                wb.write_json(record.path(wb.MANIFEST), manifest)
        self.assertFalse(wb.lock_status(record)["heldBy"])

    def test_personal_or_unverified_paths_cannot_be_written_by_skipping_the_picker(self):
        for folder in ("OneDrive", "OneDrive - Personal", "OneDrive - Example"):
            root = self.copy_tree(folder + "/Untrusted/Architecture")
            before = wb._snapshot(wb.Project(root), "C000")
            for args in (("readiness", "--root", str(root), "--write"),
                         ("lock", "acquire", "--record", str(root), "--user", "Test Operator"),
                         ("render", "all", "--root", str(root))):
                self.assertNotEqual(self.cli(*args)[0], 0)
            self.assertEqual(wb._snapshot(wb.Project(root), "C000"), before)

    def test_linked_content_or_wrong_operator_blocks_verified_mapping(self):
        root, proof = self.shortcut()
        record = wb.Project(root, proof)
        with self.assertRaises(wb.WorkbenchError):
            wb.acquire_lock(record, "Other Operator")
        os.link(record.path(wb.BRIEF), root / "alias.md")
        self.assertNotEqual(self.cli("destination", "--root", str(root), "--mapping-evidence", str(proof))[0], 0)
        with self.assertRaises(wb.WorkbenchError):
            wb.acquire_lock(record, "Second Operator")
        self.assertIsNone(wb.lock_status(record)["heldBy"])

    def test_new_participant_reads_context_without_inheriting_writer_access(self):
        mapping = self.copy_tree("Second mapping")
        before = wb.Project(mapping).path(wb.MANIFEST).read_bytes()
        args = ["destination", "--root", str(mapping), "--record-id", self.identity,
                "--sharepoint-url", FOLDER.replace("%20", " ")]
        self.assertNotEqual(self.cli(*args, "--mapping-evidence", str(self.project.mapping_evidence))[0], 0)
        proof = mapping_evidence(self.tmp / "other.json", mapping, self.identity, "Second Operator")
        args += ["--mapping-evidence", str(proof)]
        code, status = self.cli(*args)
        self.assertEqual(code, 0, status)
        self.assertEqual(status["access"], "read-only")
        self.assertEqual(status["recordId"], self.identity)
        self.assertEqual(status["currentCycle"], "C000")
        self.assertIn(wb.BRIEF, status["context"])
        self.assertNotIn("OtherOperator", json.dumps(status))
        self.assertEqual(self.cli(*args, "--access", "write")[1]["access"], "local-write-candidate")
        with patch.object(wb.os, "access", return_value=False):
            self.assertEqual(self.cli(*args, "--access", "write")[1]["access"], "read-only")
        self.assertEqual(wb.Project(mapping).path(wb.MANIFEST).read_bytes(), before)

    def test_foreign_or_unresolved_destination_never_initializes(self):
        missing = self.tmp / "missing"
        for path, extra in [(missing, []), (self.root.parent, []),
                            (self.root, ["--record-id", "0" * 32]),
                            (self.root, ["--sharepoint-url", FOLDER + "-other"]),
                            (self.root, ["--sharepoint-url", FOLDER + "?key=private-value"])]:
            code, result = self.cli("destination", "--root", str(path), *extra, "--mapping-evidence",
                                    str(self.project.mapping_evidence))
            self.assertNotEqual(code, 0, result)
            self.assertNotIn("private-value", str(result))
        self.assertFalse(missing.exists())
        self.assertFalse((self.root.parent / wb.MANIFEST).exists())

    def test_locked_or_unconfirmed_mapping_is_not_a_write_choice(self):
        args = ["destination", "--root", str(self.root), "--access", "write",
                "--mapping-evidence", str(self.project.mapping_evidence)]
        self.assertEqual(self.cli(*args)[1]["access"], "read-only")
        self.start_cycle("First Operator")
        code, result = self.cli(*args, "--sharepoint-url", FOLDER)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["access"], "read-only")
        self.assertIn("lock", result["next"].lower())

    def test_personal_or_ambiguous_url_is_not_a_shared_project(self):
        manifest = self.project.require_manifest()
        for url in ("https://example-my.sharepoint.com/personal/user/Documents/Architecture",
                    "https://example-my.sharepoint.us/sites/design/Documents/Architecture",
                    "https://example.sharepoint.com/%70ersonal/user/Documents/Architecture",
                    "https://example.sharepoint.com/sites/design", FOLDER + "?key=private-value",
                    FOLDER + "/%2e%2e", "https://example.sharepoint.com/:f:/s/design/ref",
                    FOLDER.replace("sharepoint.com", "sharepoint.com.example.org")):
            manifest["locations"]["sharepointRoot"] = url
            wb.write_json(self.project.path(wb.MANIFEST), manifest)
            code, result = self.cli("destination", "--root", str(self.root), "--access", "write",
                                    "--mapping-evidence", str(self.project.mapping_evidence))
            self.assertNotEqual(code, 0, result)
            self.assertNotIn("private-value", str(result))

    def test_signed_link_is_not_persisted_by_onboarding(self):
        new = self.tmp / "empty"
        code, result = self.cli("init", "--root", str(new), "--name", "Test", "--customer", "Example",
                                "--initiative", "Trial", "--classification", "Internal",
                                "--primary-owner", "First Operator", "--sharepoint-url", FOLDER + "?key=private-value")
        self.assertNotEqual(code, 0, result)
        self.assertFalse(new.exists())


class TechnicalRounds(ProjectCase):
    lead = wb.TEST_AGENT

    def setUp(self):
        super().setUp()
        self.record = self.project
        self.project = self.start_cycle(self.lead)
        self.root = self.project.root

    def questions(self, count):
        return [self.add_question(title=f"Which technical approach fits scenario {i}?", audience="technical-lead",
                                  verifyWith={"stakeholderRole": "Technical lead", "targetMeeting": "TBD"})
                for i in range(count)]

    def command(self, action, *args, ok=True):
        code, result = self.cli("question", action, "--root", str(self.root), *args)
        self.assertEqual(code == 0, ok, result)
        return result

    def resume(self):
        return wb.start_cycle(self.record, wb.Project(self.root), self.lead, None, False, True, False)

    def ask(self, qid):
        return self.command("card", "--id", qid, "--mark-asked", "--format", "native")

    def answer(self, qid, pos="2", *args):
        return self.command("answer", "--id", qid, "--by", self.lead, "--choice", pos, "--response-source", "human", *args)

    def test_a_list_keeps_questions_added_before_an_invalid_item(self):
        listed = self.tmp / "questions.json"
        question = {"topic": "TOP-business", "depthLevel": "L0", "title": "Who owns this?", "whyItMatters": "Test.",
                    "forward": forward("A", "B", "C"),
                    "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}}
        wb.write_json(listed, [question, {**question, "title": "Who pays?", "depthLevel": "L9"}])
        self.command("add", "--file", str(listed), ok=False)
        saved = wb.Project(self.root)
        self.assertEqual([item["title"] for item in saved.items("Q")], ["Who owns this?"])
        entry = saved.cycle_record("C001")
        self.assertEqual(entry["questions"], wb._question_counts(saved, "C001", entry=entry))

    def test_two_rounds_with_pending_card_and_decision_restored(self):
        ids = self.questions(11)
        self.command("start", "--decision", "none")
        self.command("continue", "--by", self.lead, ok=False)
        for qid in ids[:5]:
            self.assertEqual(self.command("next")["ask"][0]["id"], qid)
            card = self.ask(qid)
            if qid == ids[4]:
                explained = self.answer(qid, "5", "--text", "An example.")["card"]
                self.assertEqual({**explained, "question": card["question"]}, card)
                self.assertEqual(self.resume()["nativeCard"], explained)
                self.assertEqual(self.command("next")["ask"][0]["id"], qid)
                self.command("continue", "--by", self.lead, ok=False)
            self.answer(qid)
        self.assertEqual(self.resume()["phase"], "round-decision")
        summary = self.command("summary", "--access", "read-only")
        self.assertEqual(list(summary)[:4], ["destination", "access", "cycle", "round"])
        self.assertEqual(summary["access"], "read-only")
        self.assertEqual(summary["decision"]["options"], ["Stop", "Continue"])
        self.assertEqual([x["id"] for x in summary["findings"]], ids[:5])
        self.assertEqual([x["id"] for x in summary["leadGaps"]], ids[5:])
        self.assertIn("pending", summary["saveStatus"])
        self.assertNotIn("localPath", json.dumps(summary))
        self.assertEqual(self.command("next", "--include-non-blocking")["ask"], [])
        self.command("card", "--id", ids[5], "--mark-asked", "--person-requested", ok=False)
        self.command("answer", "--id", ids[5], "--choice", "2", "--by", self.lead,
                     "--response-source", "human", ok=False)
        self.command("start", "--decision", "none", ok=False)
        with self.assertRaises(wb.WorkbenchError):
            wb.technical_round(wb.Project(self.root), "continue", "user", None)
        budget = self.command("continue", "--by", self.lead)
        self.assertEqual((budget["round"], budget["roundAsked"], budget["asked"]), (2, 0, 5))
        for qid in ids[5:10]:
            self.ask(qid)
            self.answer(qid)
        budget = self.command("stop", "--reason", "person-stopped", "--by", self.lead)
        self.assertEqual((budget["asked"], budget["answered"], budget["explainRepeats"]), (10, 10, 1))
        self.assertEqual(self.command("next")["ask"], [])
        self.command("continue", "--by", self.lead, ok=False)
        current = self.reload()
        self.assertTrue(wb.lint_tree(current)["ok"], wb.lint_tree(current)["problems"])
        self.assertEqual(current.item(ids[0])["answer"]["by"], self.lead)
        self.assertEqual(current.item(ids[-1])["status"], "open")
        entry = current.cycle_record("C001")
        self.assertEqual(entry["technicalRounds"]["boundaries"][0]["by"], self.lead)
        entry["technicalRounds"]["boundaries"].clear()
        current.save_cycle_record(entry)
        self.assertFalse(wb.lint_tree(current)["ok"])

    def test_ten_is_the_maximum_and_no_filler_is_needed(self):
        ids = self.questions(10)
        for size in ("4", "11"):
            self.command("start", "--decision", "none", "--round-size", size, ok=False)
        self.command("start", "--decision", "none", "--round-size", "10")
        for qid in ids:
            self.ask(qid)
            self.answer(qid)
        result = self.command("next")
        self.assertEqual((result["ask"], result["roundState"]), ([], "complete"))
        self.command("continue", "--by", self.lead, ok=False)
        self.assertEqual(self.command("stop", "--reason", "no-blocking-questions")["asked"], 10)

    def test_continue_offers_what_is_left(self):
        ids = self.questions(8)
        self.command("start", "--decision", "none", "--round-size", "7")
        for qid in ids[:7]:
            self.ask(qid)
            self.answer(qid)
        summary = self.command("summary")
        self.assertIn("continue with 1 more question for you?", summary["decision"]["question"])
        saved = "Your answers are saved in the work folder, but not yet in the project record."
        self.assertTrue(summary["decision"]["message"].endswith(f"Saved: {saved}"), summary)
        self.assertEqual(summary["saveStatus"], f"pending: {saved}")

    def test_skip_early_stop_volunteered_fact_and_checkpoint_are_distinct(self):
        qid, volunteered, remaining = self.questions(3)
        gate = self.add_question(variant="demo", title="Which demo?", topic="TOP-process")
        self.command("start", "--decision", "none")
        self.ask(gate)
        self.answer(gate, "1")
        self.command("answer", "--id", volunteered, "--by", self.lead, "--choice", "3", "--from-request",
                     "--response-source", "human")
        self.ask(qid)
        self.command("answer", "--id", qid, "--by", self.lead, "--skip")
        budget = self.command("stop", "--reason", "person-stopped", "--by", self.lead)
        self.assertEqual((budget["roundAsked"], budget["answeredFromRequest"], budget["checkpointPrompts"],
                          budget["unknown"], budget["remaining"]), (1, 1, 1, 1, 4))
        self.command("card", "--id", remaining, "--person-requested", "--mark-asked", ok=False)
        self.assertEqual(self.command("next")["roundState"], "stopped")
        self.assertEqual(self.reload().item(qid)["status"], "unknown-verify")

    def test_new_information_keeps_the_same_lead_card_pending(self):
        qid = self.questions(1)[0]
        self.command("start", "--decision", "none")
        self.ask(qid)
        result = self.command("answer", "--id", qid, "--by", self.lead, "--choice", "6", "--response-source", "human",
                              "--text", "We already run Azure API Management.", "--classification", "new-information")
        self.assertEqual(result["status"], "asked")
        self.assertIn("Azure API Management", result["card"]["message"])
        self.assertEqual(self.command("next")["roundState"], "pending")
        self.assertEqual(self.ask(qid), result["card"])
        self.answer(qid)
        self.assertEqual(self.command("next")["roundState"], "complete")
        current = self.reload()
        self.assertEqual(current.item(qid)["status"], "answered")
        self.assertEqual(wb.question_budget(current)["roundAsked"], 1)
        self.assertTrue(wb.lint_tree(current)["ok"], wb.lint_tree(current)["problems"])

    def test_volunteered_non_answer_keeps_an_unasked_lead_question_eligible(self):
        qid = self.questions(1)[0]
        self.command("start", "--decision", "none")
        self.command("answer", "--id", qid, "--by", self.lead, "--choice", "6", "--response-source", "human", "--from-request",
                     "--text", "We already run Azure API Management.", "--classification", "new-information")
        result = self.command("next")
        self.assertEqual((result["roundState"], [q["id"] for q in result["ask"]]), ("active", [qid]))
        self.ask(qid)
        self.answer(qid)
        current = self.reload()
        budget = wb.question_budget(current)
        self.assertEqual((budget["roundAsked"], budget["roundState"]), (1, "complete"))
        self.assertTrue(wb.lint_tree(current)["ok"], wb.lint_tree(current)["problems"])

    def test_new_information_survives_resume_alongside_existing_context(self):
        known = "Existing delivery constraints apply."
        fact = "The pilot uses API Management."
        qid = self.add_question(title="Which pattern fits?", audience="technical-lead", whatWeKnow=known)
        self.command("start", "--decision", "none")
        original = self.ask(qid)
        result = self.command("answer", "--id", qid, "--by", self.lead, "--choice", "6", "--response-source", "human",
                              "--text", fact, "--classification", "new-information")
        resumed = self.resume()
        self.assertEqual(resumed["pendingCard"], qid)
        self.assertEqual(resumed["nativeCard"], result["card"])
        self.assertEqual(resumed["nativeCard"]["options"], original["options"])
        self.assertIn(known, resumed["nativeCard"]["message"])
        self.assertEqual(resumed["nativeCard"]["message"].count(fact), 1)
        explained = self.answer(qid, "5", "--text", "An example.")["card"]
        self.assertEqual({**explained, "question": result["card"]["question"]}, result["card"])
        self.assertEqual(self.resume()["nativeCard"], explained)
        self.answer(qid)
        current = self.reload()
        self.assertEqual(wb.question_budget(current)["roundAsked"], 1)
        self.assertTrue(wb._attributed_statement(current, current.item(result["created"][0])))
        self.assertEqual(current.item(qid)["answer"]["pos"], 2)

    def test_customer_requirements_stay_off_lead_cards_and_vice_versa(self):
        need = self.add_question(title="Which residency restrictions apply?", audience="customer",
                                 verifyWith={"stakeholderRole": "Data protection officer", "targetMeeting": "TBD"})
        advice = self.add_question(title="Which Microsoft integration pattern fits?", audience="technical-lead")
        self.command("card", "--id", need, "--person-requested", "--mark-asked", ok=False)
        self.command("start", "--decision", "none")
        self.assertEqual(self.command("next")["ask"][0]["id"], advice)
        self.ask(advice)
        self.command("answer", "--id", advice, "--by", self.lead, "--skip")
        self.command("stop", "--reason", "no-blocking-questions")
        result = self.command("summary")
        self.assertIsNone(result["decision"])
        self.assertEqual(result["leadGaps"][0]["id"], advice)
        self.assertEqual(result["customerGaps"][0]["id"], need)
        current = self.reload()
        pack = wb.meeting_pack(current)
        wb.render_handoff(current)
        sheet = (pack / "question-sheet.md").read_text("utf-8")
        self.assertIn(need, sheet)
        self.assertNotIn(advice, sheet)
        self.assertIn(advice, current.path(wb.BACKLOG).read_text("utf-8"))
        self.assertEqual(current.item(advice)["verifyWith"]["stakeholderRole"], "Technical lead")
        self.assertNotIn(advice, wb.meeting_gaps(current, pack))
        self.assertTrue(wb.check_handoff(current)["ok"])

    def test_no_repeated_known_question_or_empty_round_prompt(self):
        qid = self.questions(1)[0]
        self.command("answer", "--id", qid, "--by", self.lead, "--choice", "2", "--from-request",
                     "--response-source", "human")
        self.command("start", "--decision", "none")
        self.assertEqual(self.command("next")["ask"], [])
        self.assertIsNone(self.command("summary")["decision"])
        self.reload()
        with self.assertRaisesRegex(wb.WorkbenchError, qid):
            self.add_question(title=" WHICH technical approach fits  scenario 0? ", audience="technical-lead")


class PublicResearch(ProjectCase):
    def test_public_query_excludes_customer_material_and_respects_policy(self):
        args = ["research", "--root", str(self.root), "--product", "Microsoft Graph", "--capability"]
        code, result = self.cli(*args, "JSON batching limits")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["query"], "Microsoft Graph JSON batching limits")
        self.assertEqual(self.project.require_manifest()["people"]["primaryOwner"], wb.TEST_AGENT)
        self.assertEqual(self.cli(*args, "agent test limits")[0], 0)
        manifest = self.project.require_manifest()
        manifest["people"]["primaryOwner"] = "Vera Lang"
        self.project.save_manifest(manifest)
        for unsafe in ("Contoso Bank", "Contoso", "Vera Lang", "https://private.example", "user@example.org",
                       "JSON\nhidden", "secret=private", "C:\\Projects\\Private"):
            code, result = self.cli(*args, unsafe)
            self.assertNotEqual(code, 0)
            self.assertNotIn(unsafe, str(result))
            self.assertNotIn("query", result)
        manifest = self.project.require_manifest()
        manifest["governance"]["allowedSourceTypes"].remove("web-public")
        self.project.save_manifest(manifest)
        self.assertNotEqual(self.cli(*args, "JSON batching limits")[0], 0)

    def test_product_claim_needs_permission_scope_and_a_citation_not_customer_depth(self):
        work = self.start_cycle("Test Operator")
        source = wb.add_item_with_rules(work, "SRC", {"type": "web-public", "title": "Graph JSON batching",
                    "location": "https://learn.microsoft.com/en-us/graph/json-batching", "status": "proposed"})
        ref = source["id"]
        claim = {"sourceId": ref, "sourceType": "web-public", "sourceDate": "2025-02-26",
                 "statement": "One JSON batch supports up to 20 requests.", "statementType": "fact",
                 "topics": ["TOP-integration"], "confidence": "medium", "freshness": "current",
                 "research": {"publisher": "Microsoft", "consulted": wb.today(), "scope": "Graph v1.0 JSON batch",
                              "conclusion": "supported", "limitations": "Cowork upload support unverified."}}
        with self.assertRaisesRegex(wb.WorkbenchError, "CP1"):
            wb.add_item_with_rules(work, "EVD", claim)
        work.item(ref).update(status="included", includedBy={
            "by": "Test Operator", "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        with self.assertRaisesRegex(wb.WorkbenchError, "CP1"):
            wb.add_item_with_rules(work, "EVD", claim)
        wb.record_approval(work, "CP1", "Test Operator", "include", [ref])
        work.item(ref).update(status="included", includedBy={
            "by": "Test Operator", "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        for invalid in (None, {}, {**claim["research"], "scope": " "},
                        {**claim["research"], "conclusion": "tenant-verified"},
                        {**claim["research"], "consulted": "2999-01-01"}):
            with self.assertRaises(wb.WorkbenchError):
                wb.add_item_with_rules(work, "EVD", {**claim, "research": invalid})
        before = wb.evidence_per_core_topic(work)
        evidence = wb.add_item_with_rules(work, "EVD", claim)["id"]
        unresolved = {**claim, "statement": "The supported edition is disputed.",
                      "research": {**claim["research"], "conclusion": "unresolved"}}
        wb.add_item_with_rules(work, "EVD", unresolved)
        self.assertEqual(wb.evidence_per_core_topic(work), before)
        with self.assertRaisesRegex(wb.WorkbenchError, "depth"):
            wb.set_depth(work, "TOP-integration", "L1", True, [evidence], None)
        wb.render_handoff(work)
        summary = work.path(wb.CONTEXT_SUMMARY).read_text("utf-8")
        for detail in (work.item(ref)["location"], "Microsoft", "Graph v1.0", "20 requests",
                       "unresolved", "not deployment verification", wb.today()):
            self.assertIn(detail, summary)
        self.assertIn("Cowork upload support unverified.", summary)
        work.item(evidence).pop("research")
        work.save_register(wb.PREFIX_REGISTER["EVD"])
        with self.assertRaisesRegex(wb.WorkbenchError, "research"):
            wb.summarize_cycle(self.project, work)

    def test_conflicting_public_references_stay_unresolved_with_both_citations(self):
        work = self.start_cycle("Test Operator")
        refs = []
        for title, page in (("Graph JSON batching", "graph/json-batching"), ("Graph throttling", "graph/throttling")):
            refs.append(wb.add_item_with_rules(work, "SRC", {"type": "web-public", "title": title, "status": "proposed",
                        "location": f"https://learn.microsoft.com/en-us/{page}"})["id"])
        wb.record_approval(work, "CP1", "Test Operator", "include", refs)
        for ref in refs:
            work.item(ref).update(status="included", includedBy={
                "by": "Test Operator", "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])

        def claim(ref, statement, conclusion, conflicts=()):
            return {"sourceId": ref, "sourceType": "web-public", "sourceDate": "2025-02-26", "statement": statement,
                    "statementType": "fact", "topics": ["TOP-integration"], "confidence": "medium",
                    "freshness": "current", "conflictsWith": list(conflicts),
                    "research": {"publisher": "Microsoft", "consulted": wb.today(), "scope": "Graph v1.0",
                                 "conclusion": conclusion, "limitations": "Tenant limits unverified."}}

        first = wb.add_item_with_rules(work, "EVD", claim(refs[0], "One batch supports 20 requests.",
                                                          "unresolved"))["id"]
        second = wb.add_item_with_rules(work, "EVD", claim(refs[1], "One batch supports 10 requests.",
                                                           "unresolved"))["id"]
        conflict = wb.add_item_with_rules(work, "CFL", {"topics": ["TOP-integration"], "evidence": [first, second],
                                                        "description": "Batch size differs", "status": "open"})["id"]
        for evidence in (first, second):
            work.item(evidence)["conflictsWith"] = [conflict]
        work.save_register(wb.PREFIX_REGISTER["EVD"])
        with self.assertRaisesRegex(wb.WorkbenchError, "unresolved"):
            wb.add_item_with_rules(work, "EVD", claim(refs[0], "One batch supports 20 requests.", "supported",
                                                      [conflict]))
        wb.render_handoff(work)
        brief = work.path(wb.BRIEF).read_text("utf-8")
        self.assertRegex(brief, rf"Two sources disagree: .*{conflict}")
        summary = work.path(wb.CONTEXT_SUMMARY).read_text("utf-8")
        for detail in ("20 requests", "10 requests", *(work.item(ref)["location"] for ref in refs)):
            self.assertIn(detail, summary)
        self.assertNotIn(": supported", summary)
        work.item(first)["research"]["conclusion"] = "supported"
        work.save_register(wb.PREFIX_REGISTER["EVD"])
        with self.assertRaisesRegex(wb.WorkbenchError, "unresolved"):
            wb.render_handoff(work)

    def test_invalid_public_references_and_research_writes_are_rejected(self):
        work = self.start_cycle("Test Operator")
        for location in ("file:///private", "https://tenant.sharepoint.com/sites/team",
                         "https://example.org/doc?token=private", "https://user:pass@example.org/doc",
                         "https://localhost/private", "https://127.0.0.1/internal"):
            with self.assertRaises(wb.WorkbenchError):
                wb.add_item_with_rules(work, "SRC", {"type": "web-public", "title": "Reference",
                                                     "location": location, "status": "proposed"})
        envelope = {"skill": "arch-research", "version": wb.VERSION, "cycle": "C001", "status": "ok",
                    "summary": "No web access; capability unresolved.", "routes": [], "userPrompts": [],
                    "stateChanges": [], "writes": [], "errors": [], "warnings": []}
        self.assertTrue(wb.check_envelope(work, envelope)["ok"])
        envelope["writes"] = [{"path": wb.PREFIX_REGISTER["DP"], "op": "update"}]
        self.assertFalse(wb.check_envelope(work, envelope)["ok"])


class ProvisionalBrief(ProjectCase):
    statement = "We want to shorten the time spent routing requests."

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "early" / "Architecture"
        with patch.object(wb, "_real_pc_path", return_value=r"C:\Projects\Routing\Architecture"):
            code, result = self.cli("init", "--root", str(self.root), "--name", "Routing", "--customer", "Example",
                                    "--initiative", "Discovery", "--classification", "Internal",
                                    "--primary-owner", "First Operator", "--secondary-owner", "Second Operator",
                                    "--no-material-yet", "--backend", "onedrive-sync", "--sharepoint-url", FOLDER)
        self.assertEqual(code, 0, result)
        self.identity = wb.Project(self.root).require_manifest()["project"]["recordId"]
        proof = mapping_evidence(self.tmp / "primary.json", self.root, self.identity, "First Operator")
        code, result = self.cli("readiness", "--root", str(self.root), "--by", "First Operator",
                                "--attest", "R5=pass", "--attest", "R6=pass", "--write",
                                "--mapping-evidence", str(proof))
        self.assertEqual(code, 0, result)
        self.reload()
        self.project.mapping_evidence = proof
        self.shared = wb.Project(self.copy_tree("idle-team-folder"))
        self.shared.mapping_evidence = mapping_evidence(self.tmp / "shared.json", self.shared.root, self.identity,
                                                        "First Operator")
        self.work = work = self.start_cycle("First Operator")
        self.args = ["--record", str(self.root), "--work", str(work.root), "--mapping-evidence", str(proof)]
        source = wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "Initial brief", "status": "proposed"})
        wb.record_approval(work, "CP1", "First Operator", "included as requested", [source["id"]],
                           "explicit-request", self.statement)
        work.item(source["id"]).update(status="included", includedBy={
            "by": "First Operator", "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        wb.add_item_with_rules(work, "EVD", {"sourceId": source["id"], "sourceType": "user", "sourceDate": wb.today(),
                                            "speakerOrAuthor": "First Operator", "statement": self.statement,
                                            "statementType": "preference", "topics": ["TOP-business"],
                                            "confidence": "low", "freshness": "current"})
        self.assertEqual(self.cli("assess", "--root", str(work.root), "--handoff")[0], 0)

    def prepare(self):
        code, result = self.cli("cycle", "provisional", *self.args, "--evidence", "EVD-001")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "pending")
        self.work = wb.Project(self.work.root)

    def recover_save(self, record, work):
        operator = "First Operator"
        before = wb._local_files(record)
        other = self.tmp / "unrelated-work"
        proof = mapping_evidence(self.tmp / "colleague.json", record.root, self.identity, "Second Operator")
        for boundary in ("after-write", "before-pending", "pending"):
            crash_commit(self, record, work, operator, boundary)
            manifest = record.require_manifest()
            self.assertEqual(manifest["state"]["currentCycle"], "C000")
            flag = "verification-pending" if boundary == "pending" else "partial-commit"
            self.assertEqual(manifest["state"]["lock"]["flag"], flag)
            code, status = self.cli("destination", "--root", str(record.root), "--mapping-evidence", str(proof))
            self.assertEqual((code, status["state"], status["access"]), (0, flag, "read-only"))
            code, _ = self.cli("cycle", "start", "--record", str(record.root), "--work", str(other),
                               "--user", "Second Operator", "--take-over", "--mapping-evidence", str(proof))
            self.assertEqual(code, wb.EXIT_LOCKED)
            self.assertFalse(other.exists())
            if boundary == "after-write":
                first = record.path(wb.BRIEF).stat().st_mtime_ns
                self.assertNotEqual(wb._digest(record.path(wb.BRIEF)), before[wb.BRIEF])
                mapping_evidence(record.mapping_evidence, record.root, self.identity, operator, "read")
                with self.assertRaisesRegex(wb.WorkbenchError, "read-only"):
                    wb.commit_cycle(record, work, operator)
                mapping_evidence(record.mapping_evidence, record.root, self.identity, operator)
        saved = wb.commit_cycle(record, work, operator)
        self.assertEqual(saved["order"], [wb.MANIFEST])
        self.assertEqual(record.path(wb.BRIEF).stat().st_mtime_ns, first)
        after = wb._local_files(record)
        self.assertTrue(after.keys() - before.keys())
        self.assertGreaterEqual(sum(before.get(path) != digest for path, digest in after.items()), 3)
        self.assertEqual(before[wb.RACI], after[wb.RACI])
        self.assertFalse(list(record.root.rglob(wb.WORK_MARKER)))
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in record.cycle_record("C001")["approvals"]), 1)
        self.assertEqual((saved["localVerified"], saved["cloudVerified"]), (True, False))
        return saved

    def test_integrated_research_rounds_transfer_and_reopen(self):
        work, lead = self.work, "First Operator"
        code, location = self.cli("destination", "--root", str(self.shared.root), "--sharepoint-url", FOLDER,
                                  "--mapping-evidence", str(self.shared.mapping_evidence))
        self.assertEqual((code, location["currentCycle"], location["access"]), (0, "C000", "read-only"))
        code, query = self.cli("research", "--root", str(work.root), "--product", "Microsoft Graph",
                               "--capability", "JSON batching limits")
        self.assertEqual((code, query["query"], query["searched"]), (0, "Microsoft Graph JSON batching limits", False))
        url = "https://learn.microsoft.com/en-us/graph/json-batching"
        source = wb.add_item_with_rules(work, "SRC", {"type": "web-public", "title": "Graph JSON batching",
                                                     "location": url, "status": "proposed"})["id"]
        wb.record_approval(work, "CP1", lead, "include", [source])
        work.item(source).update(status="included", includedBy={"by": lead, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        evidence = wb.add_item_with_rules(work, "EVD", {
            "sourceId": source, "sourceType": "web-public", "sourceDate": "2025-02-26",
            "statement": "One batch supports up to 20 requests.", "statementType": "fact",
            "topics": ["TOP-integration"], "confidence": "medium", "freshness": "current",
            "research": {"publisher": "Microsoft", "consulted": wb.today(), "scope": "Microsoft Graph v1.0 JSON",
                         "conclusion": "supported", "limitations": "Tenant access remains unverified."}})["id"]
        envelope = {"skill": "arch-research", "version": wb.VERSION, "cycle": "C001", "status": "ok",
                    "summary": f"Check the batch limit in {evidence}; tenant access remains unverified.",
                    "writes": [{"path": wb.PREFIX_REGISTER["EVD"], "op": "update"}],
                    "stateChanges": [{"entity": evidence, "op": "create"}], "routes": [], "userPrompts": [],
                    "errors": [], "warnings": []}
        wb.record_envelope(work, envelope, wb.check_envelope(work, envelope))
        questions = []
        for topic in ("orders", "updates", "alerts", "exports", "search", "imports", "reports"):
            questions.append(wb.add_item_with_rules(work, "Q", {
                "topic": "TOP-integration", "depthLevel": "L0", "audience": "technical-lead",
                "title": f"Which integration pattern fits {topic}?", "whyItMatters": "Select the delivery model.",
                "forward": forward("Queue", "Events", "Direct call")})["id"])
        customer = wb.add_item_with_rules(work, "Q", {
            "topic": "TOP-data", "depthLevel": "L0", "audience": "customer",
            "title": "Where can data be stored?", "whyItMatters": "Determine allowed regions.",
            "verifyWith": {"stakeholderRole": "Data protection officer", "targetMeeting": "TBD"},
            "forward": forward("National", "Regional", "Global")})["id"]
        wb.technical_round(work, "start", lead, None)
        for qid in questions[:5]:
            wb.mark_asked(work, qid)
            wb.apply_answer(work, qid, 2, None, lead)
        resume = wb.start_cycle(self.project, work, lead, None, False, True, False)
        self.assertEqual(resume["phase"], "round-decision")
        summary = wb.round_summary(work, location["access"])
        self.assertEqual((summary["destination"], summary["decision"]["options"]), (FOLDER, ["Stop", "Continue"]))
        wb.technical_round(work, "continue", lead, None)
        wb.mark_asked(work, questions[5])
        wb.apply_answer(work, questions[5], None, None, lead)
        wb.stop_clarification(work, "person-stopped", lead)
        self.prepare()
        deliver_review(self.work, prepare=False)
        wb.render_handoff(self.work)
        output = self.tmp / "one-transfer"
        sent = wb.prepare_handoff(self.shared, self.work, output, lead)
        pc = wb.Project(self.tmp / "pc")
        preview = wb.import_draft(self.shared, output, pc, lead, preview=True)
        imported = wb.import_draft(self.shared, output, pc, lead)
        for key in ("cycle", "buildId", "baseDigest", "draftDigest"):
            self.assertEqual((preview[key], imported[key]), (sent[key], sent[key]))
        confirmed = wb.summarize_cycle(self.shared, pc)
        self.assertEqual(confirmed["questions"]["asked"], 6)
        self.assertEqual(confirmed["clarification"]["stopReason"], "person-stopped")
        self.recover_save(self.shared, pc)
        mapping = self.tmp / "OneDrive - Example" / "Team library" / "Architecture"
        shutil.copytree(self.shared.root, mapping)
        proof = mapping_evidence(self.tmp / "second.json", mapping, self.identity, "Second Operator",
                                 currentCycle="C001")
        code, status = self.cli("destination", "--root", str(mapping), "--record-id", location["recordId"],
                                "--sharepoint-url", FOLDER, "--access", "write", "--mapping-evidence", str(proof))
        self.assertEqual((code, status["currentCycle"], status["access"]), (0, "C001", "local-write-candidate"))
        resumed = wb.Project(self.tmp / "second-work")
        wb.start_cycle(wb.Project(mapping, proof), resumed, "Second Operator", None, False, False, False)
        self.assertEqual(resumed.open_cycle(), "C002")
        brief = resumed.path(wb.BRIEF).read_text("utf-8")
        for text in (self.statement, "Provisional discovery"):
            self.assertIn(text, brief)
        for text in (url, "Tenant access remains unverified."):
            self.assertIn(text, resumed.path(wb.CONTEXT_SUMMARY).read_text("utf-8"))
        previous = resumed.cycle_record("C001")
        self.assertEqual(sum(a["checkpoint"] == "CP8" for a in previous["approvals"]), 1)
        self.assertEqual(previous["technicalRounds"]["boundaries"][0]["after"], 5)
        self.assertEqual(resumed.item(questions[0])["answer"]["text"], "Queue")
        self.assertEqual(resumed.item(questions[5])["status"], "unknown-verify")
        self.assertEqual(resumed.item(questions[6])["status"], "open")
        sheet = resumed.path(previous["nextMeetingPack"] + "/question-sheet.md").read_text("utf-8")
        self.assertIn(customer, sheet)
        self.assertNotIn(questions[6], sheet)
        self.assertFalse(resumed.items("SPK") or resumed.items("DIA") or resumed.items("DP"))

    def test_sparse_commit_and_second_operator_resume_without_fake_design(self):
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
        self.prepare()
        self.assertTrue(wb.check_diagrams(self.work)["ok"])
        code, status = self.cli("cycle", "start", *self.args, "--user", "First Operator", "--resume")
        self.assertEqual(code, 0, status)
        self.assertEqual(status["phase"], "review")
        with self.assertRaisesRegex(wb.WorkbenchError, "review required"):
            wb.summarize_cycle(self.project, self.work)
        deliver_review(self.work, prepare=False)
        wb.render_handoff(self.work)
        summary = wb.summarize_cycle(self.project, self.work)
        self.assertEqual(summary["provisionalEvidence"], "EVD-001")
        with self.assertRaisesRegex(wb.WorkbenchError, "named person"):
            wb.commit_cycle(self.project, self.work, "")
        self.recover_save(self.project, self.work)
        mapping = self.copy_tree("another mapping")
        proof = mapping_evidence(self.tmp / "another.json", mapping, self.identity, "Second Operator",
                                 currentCycle="C001")
        code, status = self.cli("destination", "--root", str(mapping), "--sharepoint-url", FOLDER,
                                "--record-id", self.project.require_manifest()["project"]["recordId"],
                                "--mapping-evidence", str(proof))
        self.assertEqual(code, 0, status)
        self.assertEqual(status["currentCycle"], "C001")
        self.assertEqual(status["provisionalEvidence"], "EVD-001")
        resumed = wb.Project(self.tmp / "second")
        wb.start_cycle(wb.Project(mapping, proof), resumed, "Second Operator", None, False, False, False)
        self.assertEqual(resumed.open_cycle(), "C002")
        self.assertIn(self.statement, resumed.path(wb.BRIEF).read_text("utf-8"))
        self.assertIn("Provisional", resumed.path(wb.CURRENT_STATUS).read_text("utf-8"))
        self.assertIn("First Operator", resumed.path(wb.BRIEF).read_text("utf-8"))
        self.assertEqual(resumed.cycle_record("C001")["commit"]["status"], "committed")
        for prefix in ("DP", "OPT", "ADR", "DIA", "COMP", "FLW"):
            self.assertFalse(resumed.items(prefix))

    def test_provisional_does_not_authorize_a_changed_snapshot(self):
        self.prepare()
        deliver_review(self.work, prepare=False)
        wb.render_handoff(self.work)
        wb.summarize_cycle(self.project, self.work)
        wb.write_text(wb.latest_meeting_pack(self.work) / "meeting-outcome.md", "Later change")
        with self.assertRaisesRegex(wb.WorkbenchError, "summary"):
            wb.commit_cycle(self.project, self.work, "First Operator")
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C000")

    def test_ineligible_or_unattributed_work_does_not_suppress_required_views(self):
        for evidence in ("EVD-999", "SRC-001"):
            self.assertNotEqual(self.cli("cycle", "provisional", *self.args, "--evidence", evidence)[0], 0)
        self.assertFalse(wb.latest_meeting_pack(self.work))
        with patch.object(wb, "select_mode", return_value={"mode": "candidate-design", "sparse": False}):
            self.assertNotEqual(self.cli("cycle", "provisional", *self.args, "--evidence", "EVD-001")[0], 0)
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
        self.prepare()
        self.work.register(wb.PREFIX_REGISTER["COMP"])["items"].append({"id": "COMP-001"})
        self.assertFalse(wb.check_diagrams(self.work)["ok"])
