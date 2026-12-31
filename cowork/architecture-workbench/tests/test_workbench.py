"""Unit tests for tools/workbench.py and the packaging tools (stdlib only)."""

from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import golden
from support import (ProjectCase, deliver_review, forward, load_tool, refused_renames, review_and_pack,
                     tree, wb)


class SchemaValidator(unittest.TestCase):
    def test_self_check_resolves_every_ref_and_accepts_the_design_examples(self):
        validator = load_tool("validate_schemas", "validate-schemas.py")
        with patch("sys.stdout"):
            self.assertEqual(validator.self_check(validator.load_workbench()), 0)

    def test_fourteen_entity_schemas_plus_transfer_and_shared_definitions(self):
        names = sorted(p.name for p in (golden.WORKBENCH_ROOT / "schemas").glob("*.schema.json"))
        self.assertEqual(len(names), 16)
        self.assertIn("common.schema.json", names)

    def test_rejects_wrong_types_enums_patterns_and_unknown_envelope_fields(self):
        store = wb.schemas()
        self.assertTrue(store.validate({"id": "EVD-1"}, "evidence"))
        bad = {"skill": "arch-review", "version": "1.0", "cycle": "C1", "status": "done", "summary": "",
               "writes": [], "stateChanges": [], "routes": [], "userPrompts": [], "errors": [], "extra": 1}
        errors = " ".join(store.validate(bad, "result-envelope"))
        for fragment in ("$.version", "$.cycle", "$.status", "unknown field `extra`"):
            self.assertIn(fragment, errors)

    def test_accepted_adr_requires_a_named_acceptance(self):
        adr = {"id": "ADR-001", "title": "x", "status": "accepted", "file": "05-Decisions/ADR-001-x.md",
               "cycle": "C001", "deciders": []}
        self.assertTrue(wb.validate_item(adr, wb.PREFIX_REGISTER["ADR"]))
        adr.update(deciders=["Raj"], acceptedBy={"by": "Raj", "at": "2026-12-08T10:00:00Z"})
        self.assertEqual(wb.validate_item(adr, wb.PREFIX_REGISTER["ADR"]), [])

    def test_paths_must_stay_inside_the_project(self):
        for path in ("../outside.md", "/etc/passwd", "C:/x.md", "08-Reviews/../../x"):
            with self.subTest(path=path):
                self.assertTrue(wb.schemas().validate(path, "common", "relativePath"))
        self.assertEqual(wb.schemas().validate("08-Reviews/C001/review.json", "common", "relativePath"), [])


class Onboarding(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def init(self, *extra: str) -> tuple[int, dict]:
        argv = ["init", "--root", str(self.tmp / "p" / "Architecture"), "--name", "Test Project", "--customer", "C",
                "--initiative", "I", "--classification", "Confidential", "--primary-owner", "Vera Lang", *extra]
        with patch("sys.stdout") as out, patch("sys.stderr") as err:
            code = wb.main(argv)
        stream = err if code else out
        return code, json.loads("".join(call.args[0] for call in stream.write.call_args_list))

    def test_init_creates_the_tree_registers_and_c000(self):
        code, result = self.init()
        project = wb.Project(self.tmp / "p" / "Architecture")
        self.assertEqual(code, 0)
        for folder in wb.FOLDERS:
            self.assertTrue(project.path(folder).is_dir(), folder)
        for rel in wb.REGISTERS:
            self.assertTrue(project.exists(rel), rel)
        self.assertEqual(len(project.items("TOP")), 14)
        self.assertEqual(project.cycle_dirs(), ["C000"])
        summary = project.path("11-Cycle-History/C000/cycle-summary.md").read_text(encoding="utf-8")
        self.assertIn("# Cycle C000 summary", summary)
        self.assertNotRegex(summary, r"Mode:|Maturity:")
        self.assertTrue(wb.validate_tree(project)["ok"])
        self.assertTrue(wb.lint_tree(project)["ok"], wb.lint_tree(project)["problems"])
        self.assertEqual(result["readiness"]["readiness"], "not-ready")
        self.assertEqual({c["id"] for c in result["readiness"]["blocking"]}, {"R9"})

    def test_init_refuses_to_overwrite(self):
        self.init()
        with patch("sys.stderr"):
            code = wb.main(["init", "--root", str(self.tmp / "p" / "Architecture"), "--name", "x", "--customer", "c",
                            "--initiative", "i", "--classification", "c", "--primary-owner", "m"])
        self.assertEqual(code, wb.EXIT_FAIL)

    def test_personal_onedrive_is_never_the_record(self):
        personal = "https://contoso-my.sharepoint.com/personal/m_contoso_com/Documents/x"
        code, _ = self.init("--sharepoint-url", personal, "--backend", "sharepoint", "--no-material-yet")
        self.assertEqual(code, wb.EXIT_ONBOARDING)
        self.assertFalse((self.tmp / "p").exists())
        self.init("--no-material-yet")
        project = wb.Project(self.tmp / "p" / "Architecture")
        manifest = project.require_manifest()
        manifest["project"]["testRecord"] = False
        manifest["locations"].update(backend="sharepoint", sharepointRoot=personal)
        manifest["onboarding"]["attestations"]["R5"] = {"result": "pass", "by": "Vera Lang"}
        result = wb.evaluate_readiness(project, manifest)
        self.assertEqual(result["readiness"], "not-ready")
        self.assertIn("R5", {c["id"] for c in result["blocking"]})

    def test_a_test_record_in_personal_onedrive_is_an_exception_with_a_banner(self):
        self.assertTrue(wb.is_personal_onedrive_path(r"C:\Users\m\OneDrive - Contoso\Cowork\p\Architecture"))
        self.assertTrue(wb.is_personal_onedrive_path("/home/m/OneDrive/p"))
        self.assertFalse(wb.is_personal_onedrive_path(r"C:\Users\m\Contoso\Engineering - Documents\p"))
        root = self.tmp / "OneDrive - Contoso" / "p" / "Architecture"
        argv = ["init", "--root", str(root), "--name", "Test Project", "--customer", "C", "--initiative", "I",
                "--classification", "Confidential", "--primary-owner", "Vera Lang", "--backend", "onedrive-sync",
                "--no-material-yet"]
        with patch("sys.stdout"):
            with patch("sys.stderr"):
                self.assertNotEqual(wb.main(argv), 0)
            self.assertFalse(root.exists())
            self.assertEqual(wb.main([*argv, "--test-record"]), 0)
        project = wb.Project(root)
        manifest = project.require_manifest()
        manifest["project"]["testRecord"] = False
        r5 = next(c for c in wb.evaluate_readiness(project, manifest)["checks"] if c["id"] == "R5")
        self.assertEqual(r5["result"], "fail", "personal OneDrive without --test-record is never the record")
        manifest = project.require_manifest()
        r5 = next(c for c in wb.evaluate_readiness(project, manifest)["checks"] if c["id"] == "R5")
        self.assertEqual(r5["result"], "exception")
        wb.render_all(project)
        for rel in (wb.START_HERE, wb.CURRENT_STATUS):
            self.assertIn("Test record", project.path(rel).read_text(encoding="utf-8"))

    def test_init_test_record_flag_is_stored(self):
        code, _ = self.init("--test-record", "--no-material-yet")
        manifest = wb.Project(self.tmp / "p" / "Architecture").require_manifest()
        self.assertEqual((code, manifest["project"]["testRecord"]), (0, True))

    def test_group_owned_sharepoint_with_attestations_is_ready(self):
        self.init("--sharepoint-url", "https://contoso.sharepoint.com/sites/eng/Shared Documents/p/Architecture",
                  "--backend", "sharepoint", "--secondary-owner", "Ana Lopez", "--workspace", "W",
                  "--next-meeting-date", "2027-01-14", "--no-material-yet")
        root = self.tmp / "p" / "Architecture"
        manifest = wb.Project(root).require_manifest()
        proof = self.tmp / "mapping.json"
        wb.write_json(proof, {"operator": "Vera Lang", "method": "host-resolution", "access": "write",
                              "syncCurrent": True, "singleWriter": True, "observedAt": wb.iso(wb.now_utc()),
                              "validUntil": wb.iso(wb.now_utc() + dt.timedelta(minutes=30)),
                              "localRoot": str(root.resolve()), "sharepointRoot": manifest["locations"]["sharepointRoot"],
                              "recordId": manifest["project"]["recordId"], "currentCycle": "C000"})
        with patch("sys.stdout"):
            code = wb.main(["readiness", "--root", str(root), "--attest", "R5=pass", "--attest", "R6=pass",
                            "--mapping-evidence", str(proof),
                            "--attest", "R7=pass", "--attest", "R8=pass:verified private folder", "--by", "Vera Lang", "--write"])
        self.assertEqual(code, 0)
        self.assertEqual(wb.Project(root).require_manifest()["state"]["readiness"], "ready")

    def test_single_owner_becomes_a_risk(self):
        self.init("--no-material-yet")
        root = self.tmp / "p" / "Architecture"
        with patch("sys.stdout"):
            wb.main(["readiness", "--root", str(root), "--write"])
        risks = wb.Project(root).items("RSK")
        self.assertEqual(len(risks), 1)
        self.assertIn("Single owner", risks[0]["description"])

    def test_cycle_start_refuses_a_not_ready_project(self):
        self.init()
        record = wb.Project(self.tmp / "p" / "Architecture")
        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.start_cycle(record, wb.Project(self.tmp / "work"), "Vera Lang", None, False, False, False)
        self.assertEqual(ctx.exception.code, wb.EXIT_ONBOARDING)


class IdsAndRegisters(ProjectCase):
    def test_next_id_never_reuses_an_id_and_allows_forward_references(self):
        self.assertEqual(wb.next_id(self.project, "Q"), "Q-001")
        wb.write_text(self.project.path("09-Meeting-Packs/2026-12-15-x/agenda.md"), "Discuss Q-007.\n")
        self.assertEqual(wb.next_id(self.reload(), "Q"), "Q-001", "a mention doesn't reserve an ID")
        wb.write_text(self.project.path("05-Decisions/ADR-004-hosting.md"), "# ADR-004\n")
        self.assertEqual(wb.next_id(self.reload(), "ADR"), "ADR-005", "file names do")
        self.assertEqual(wb.next_id(self.project, "EVD"), "EVD-005")
        self.assertEqual(wb.next_id(self.project, "C"), "C001")

    def test_add_refuses_duplicates_and_foreign_prefixes(self):
        with self.assertRaises(wb.WorkbenchError):
            wb._add_item(self.project, "EVD", {**self.project.item("EVD-001"), "id": "EVD-001"})
        with self.assertRaises(wb.WorkbenchError):
            wb._add_item(self.project, "EVD", {**self.project.item("EVD-001"), "id": "DRV-001"})

    def test_inferred_evidence_becomes_a_low_confidence_opinion(self):
        item = {**self.project.item("EVD-001"), "statement": "They probably use Entra ID.", "inferred": True,
                "confidence": "high", "statementType": "fact"}
        item.pop("id")
        added = self.project.item(wb.add_item_with_rules(self.project, "EVD", item)["id"])
        self.assertEqual((added["statementType"], added["confidence"]), ("opinion", "low"))

    def test_excluded_sources_are_skipped(self):
        manifest = self.project.require_manifest()
        manifest["governance"]["excludedSources"] = ["SRC-002"]
        self.project.save_manifest(manifest)
        item = {**self.project.item("EVD-004")}
        item.pop("id")
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.reload(), "EVD", item)

    def test_a_new_adr_is_always_proposed(self):
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "ADR", {"title": "x", "status": "accepted",
                                                         "file": "05-Decisions/ADR-001-x.md"})
        adr = wb.add_item_with_rules(self.project, "ADR", {"title": "x", "file": "05-Decisions/ADR-001-x.md"})
        self.assertEqual(self.project.item(adr["id"])["status"], "proposed")

    def test_only_a_named_person_accepts_an_adr(self):
        adr = wb.add_item_with_rules(self.project, "ADR", {"title": "x", "file": "05-Decisions/ADR-001-x.md"})["id"]
        for name in ("Copilot", "agent", "arch-adr", "TBD", ""):
            with self.subTest(name=name), self.assertRaises(wb.WorkbenchError):
                wb.accept_adr(self.project, adr, name)
        with self.assertRaisesRegex(wb.WorkbenchError, "CP3"):
            wb.accept_adr(self.project, adr, "Vera Lang")

    def test_accepting_a_superseding_adr_marks_the_old_one(self):
        self.project = wb.Project(golden.build("review-regression", self.tmp / "decided"))
        work = self.start_cycle()
        new = wb.add_item_with_rules(work, "ADR", {"title": "b", "file": "05-Decisions/ADR-002-b.md",
                                                  "decisionPoint": "DP-001", "chosenOption": "OPT-002",
                                                  "supersedes": "ADR-001"})["id"]
        with self.assertRaisesRegex(wb.WorkbenchError, "CP3"):
            wb.accept_adr(work, new, "Vera Lang")
        wb.decide_technology(work, "DP-001", "OPT-002", "Azure Container Apps: still the best fit after the new facts.",
                             facts=["EVD-001"])
        document = work.path(work.item(new)["file"])
        wb.write_text(document, "# New\n")
        with self.assertRaisesRegex(wb.WorkbenchError, "status line marked proposed"):
            wb.accept_adr(work, new, "Vera Lang")
        self.assertEqual(document.read_text("utf-8"), "# New\n")
        wb.write_text(document, "# New\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        wb.accept_adr(work, new, "Vera Lang")
        wb._preserve_history(self.project, work)
        self.assertEqual(work.item("ADR-001")["status"], "superseded")
        self.assertEqual(work.item("ADR-001")["supersededBy"], new)


class Questions(ProjectCase):
    def test_priority_formula(self):
        qid = self.add_question(blocks=["DP-001", "DP-002", "DP-003", "DP-004"], dependentTopics=["TOP-data"],
                                raisedBy="F-001", customerAnswerable=False)
        score = wb.priority(self.project, self.project.item(qid), "C003", sparse=True)
        # 3×3 (capped) + 2×1 + 2×1 + 1×0 + 1×3 (age C000→C003) − 2×0
        self.assertEqual(score["score"], 16)
        self.assertEqual(score["blocksDecision"], 3)

    def test_one_question_at_a_time_and_the_ranking_is_highest_first(self):
        low = self.add_question()
        high = self.add_question(blocks=["DP-001"])
        for _ in range(3):
            self.add_question()
        self.assertEqual([q["id"] for q in wb.next_batch(self.reload())["batch"]], [high], "one at a time")
        batch = wb.next_batch(self.project, 10)
        self.assertEqual(len(batch["batch"]), wb.MAX_BATCH)
        self.assertEqual(batch["batch"][0]["id"], high)
        self.assertIn(low, [q["id"] for q in batch["batch"]])

    def test_answer_raises_depth_and_lists_unblocked_decision_points(self):
        qid = self.add_question(blocks=["DP-001"])
        result = wb.apply_answer(self.project, qid, 3, None, "Vera Lang")
        self.assertEqual(result["depth"], {"topic": "TOP-business", "from": None, "to": "L0"})
        self.assertEqual(self.reload().depth_map()["TOP-business"]["level"], "L0")

    def test_answering_twice_is_refused(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, 2, None, "Vera Lang")
        with self.assertRaises(wb.WorkbenchError):
            wb.apply_answer(self.reload(), qid, 3, None, "Vera Lang")

    def test_free_text_classes(self):
        cases = {"direct": "answered", "partial": "answered", "new-information": "open", "out-of-scope": "obsolete"}
        for classification, status in cases.items():
            with self.subTest(classification=classification):
                qid = self.add_question()
                result = wb.apply_answer(self.reload(), qid, 6, "Our own words", "Vera Lang", classification)
                self.assertEqual(result["status"], status)
        evidence = [e for e in self.reload().items("EVD") if e["sourceType"] == "user"]
        self.assertEqual(len(evidence), 1)
        with self.assertRaises(wb.WorkbenchError):
            wb.apply_answer(self.project, self.add_question(), 6, "x", "Vera Lang", None)

    def test_deferral_needs_an_owner_and_date_and_lands_in_the_backlog(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, None, None, "Vera Lang", deferral=("Tom Becker", "C003"))
        self.assertEqual(self.reload().item(qid)["status"], "deferred")
        backlog = wb.render_backlog(self.project)
        self.assertIn(qid, backlog)
        self.assertIn("deferred: Tom Becker by C003", backlog)

    def test_backlog_groups_by_role_and_flags_unassigned(self):
        a = self.add_question(verifyWith={"stakeholderRole": "Security / compliance officer", "targetMeeting": "TBD"})
        b = self.add_question(verifyWith={"stakeholderRole": None, "targetMeeting": None})
        for qid in (a, b):
            wb.apply_answer(self.reload(), qid, None, None, "Vera Lang")
        backlog = wb.render_backlog(self.reload())
        self.assertIn("## For: Security / compliance officer", backlog)
        self.assertIn(f"## For: {wb.UNASSIGNED_ROLE}", backlog)

    def test_text_card_has_the_numbered_fallback(self):
        card = wb.render_card(self.project, self.project.item(self.add_question()), "text")
        self.assertIn("Reply with a number from 1 to 6. Skip means 1. Without a reply this stays pending.", card)
        self.assertIn("1. I don't know yet – mark for verification (default)", card)
        self.assertNotIn("◉", card, "the fallback is plain text for screen readers")
        self.assertEqual(len(card.splitlines()), 11, "question, why, the six choices, and one reply line")


class ModesAndMaturity(unittest.TestCase):
    def test_golden_projects_hit_each_mode_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            modes = {name: wb.select_mode(wb.Project(golden.build(name, Path(tmp) / name)))["mode"]
                     for name in golden.NAMES}
        self.assertEqual(modes, {"sparse-first-call": "discovery", "rich-context": "candidate-design",
                                 "conflicting-sources": "discovery", "review-regression": "follow-up",
                                 "handbook-helper": "candidate-design", "service-desk": "candidate-design",
                                 "claims-check": "candidate-design", "bike-library": "follow-up"})

    def test_blocking_findings_decision_points_and_spikes_change_the_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = wb.Project(golden.build("rich-context", Path(tmp)))
            for i in range(1, 4):
                wb._add_item(project, "OPT", {"id": f"OPT-00{i}", "decisionPoint": "DP-001", "name": str(i),
                                              "reversibility": "easy", "status": "candidate"})
            qid = wb.add_item_with_rules(project, "Q", {"topic": "TOP-reliability", "depthLevel": "L3",
                                                        "title": "RPO?", "whyItMatters": "x",
                                                        "forward": forward("A", "B", "C")})["id"]
            wb._add_item(project, "DP", {"id": "DP-001", "title": "Hosting", "criteria": ["cost"],
                                         "options": ["OPT-001", "OPT-002", "OPT-003"], "blockedBy": [qid],
                                         "status": "open"})
            self.assertEqual(wb.select_mode(project)["mode"], "follow-up")
            wb.apply_answer(project, qid, 2, None, "Raj Patel")
            self.assertEqual(wb.select_mode(wb.Project(project.root))["mode"], "decision-review")
            project = wb.Project(project.root)
            wb.add_item_with_rules(project, "F", {"type": "STALE_DECISION", "severity": "blocking",
                                                  "dimension": "decision", "description": "x", "evidence": ["DP-001"],
                                                  "affectedArtifacts": ["DP-001"], "consequence": "x"})
            self.assertEqual(wb.select_mode(project)["mode"], "review")
            self.assertEqual(wb.compute_maturity(project)["maturity"], "M2")


class LockAndCycle(ProjectCase):
    def test_lock_blocks_a_second_user_until_stale_then_needs_confirmation(self):
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T08:00:00Z"}):
            wb.acquire_lock(self.project, "Vera Lang")
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T12:00:00Z"}):
            with self.assertRaises(wb.WorkbenchError) as ctx:
                wb.acquire_lock(self.reload(), "Ana Lopez")
            self.assertEqual(ctx.exception.code, wb.EXIT_LOCKED)
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T17:00:00Z"}):
            with self.assertRaises(wb.WorkbenchError):
                wb.acquire_lock(self.reload(), "Ana Lopez")
            result = wb.acquire_lock(self.reload(), "Ana Lopez", take_over=True)
        self.assertEqual(result["tookOverFrom"], "Vera Lang")

    def test_start_detects_an_uncommitted_cycle_and_resumes_or_discards(self):
        work = self.start_cycle()
        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.start_cycle(self.project, work, "Vera Lang", None, False, False, False)
        self.assertEqual(ctx.exception.code, wb.EXIT_UNCOMMITTED)
        resumed = wb.start_cycle(self.project, work, "Vera Lang", None, False, True, False)
        self.assertEqual((resumed["cycle"], resumed["resumed"]), ("C001", True))
        discarded = wb.discard_cycle(self.project, work, "Vera Lang")
        self.assertEqual(discarded["discarded"], "C001")
        self.assertFalse(work.root.exists())
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"])

    def test_a_folder_that_refuses_renames_is_named_with_one_that_works(self):
        session, safe = self.tmp / "session", self.tmp / "safe"
        session.mkdir()
        safe.mkdir()
        start = ["cycle", "start", "--record", str(self.root), "--user", "Vera Lang", "--work"]
        before = tree(self.tmp)
        with refused_renames(session), patch.object(wb.tempfile, "gettempdir", return_value=str(safe)):
            code, result = self.cli(*start, str(session / "work-C001" / "Architecture"))
            self.assertEqual(code, wb.EXIT_USAGE, result)
            for text in (str(session), "nothing was started", "--work", str(safe.resolve())):
                self.assertIn(text, result["error"])
            self.assertEqual(before, tree(self.tmp))
            code, result = self.cli(*start, str(safe / "work-C001"))
            self.assertEqual(code, 0, result)
        self.assertEqual(wb.Project(safe / "work-C001").open_cycle(), "C001")

    def finished_work(self):
        work = self.start_cycle()
        review_and_pack(work)
        wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        work.path("notes.md").write_text("keep", encoding="utf-8")
        return work.root

    def restart(self, work):
        return self.cli("cycle", "start", "--record", str(self.root), "--work", str(work), "--user", "Vera Lang")

    def test_a_refused_rename_keeps_the_earlier_working_copy(self):
        work = self.finished_work()
        before = tree(self.tmp)
        for name, only in (("every rename", {}), ("only the final one", {"to": work, "unless": "previous-"})):
            with self.subTest(name), refused_renames(self.tmp, **only):
                code, result = self.restart(work)
                self.assertEqual(code, wb.EXIT_USAGE, result)
                self.assertNotIn("previous-", result["error"])
                self.assertEqual(before, tree(self.tmp))

    def test_an_earlier_copy_that_cannot_get_its_name_back_is_kept_and_named(self):
        work = self.finished_work()
        earlier, record = tree(work), tree(self.root)
        with refused_renames(self.tmp, to=work):
            code, result = self.restart(work)
        self.assertEqual(code, wb.EXIT_USAGE, result)
        kept = list(work.parent.glob("previous-*"))
        self.assertEqual(([tree(p) for p in kept], tree(self.root)), ([earlier], record))
        self.assertIn(str(kept[0]), result["error"])
        self.assertFalse(work.exists())

    def test_a_cycle_still_starts_when_the_earlier_copy_cannot_be_deleted(self):
        work = self.finished_work()
        remove = shutil.rmtree

        def refuse(path, *args, **kwargs):
            if Path(path).name.startswith("previous-"):
                raise OSError(5, "Input/output error", str(path))
            return remove(path, *args, **kwargs)

        errors = io.StringIO()
        with patch.object(wb.shutil, "rmtree", refuse), patch("sys.stderr", errors):
            wb.start_cycle(self.project, wb.Project(work), "Vera Lang", None, False, False, False)
        self.assertEqual(wb.Project(work).open_cycle(), "C002")
        self.assertIn(str(next(work.parent.glob("previous-*"))), errors.getvalue())

    def test_only_a_checked_folder_outside_sync_is_suggested(self):
        session, safe = self.tmp / "session", self.tmp / "safe"
        safe.mkdir()
        inside = safe / "inside"
        cases = (("refuses renames", self.tmp, session, {}), ("target already there", inside, inside, {}),
                 ("synced", session, session, {"OneDrive": str(safe)}))
        for name, refused, target, env in cases:
            with (self.subTest(name), refused_renames(refused), patch.dict(os.environ, env),
                  patch.object(wb.tempfile, "gettempdir", return_value=str(safe))):
                code, result = self.cli("cycle", "start", "--record", str(self.root), "--work",
                                        str(target / "work"), "--user", "Vera Lang")
                self.assertEqual(code, wb.EXIT_USAGE, result)
                self.assertIn("outside sync", result["error"])
                self.assertNotIn(f"under {safe.resolve()}", result["error"])

    @unittest.skipUnless(os.name == "nt", "only Windows briefly holds a new folder open")
    def test_a_briefly_blocked_rename_is_retried_on_windows(self):
        with refused_renames(self.tmp, refusals=2, error=PermissionError(13, "Access is denied")):
            self.assertEqual(self.start_cycle().open_cycle(), "C001")

    def test_summary_lists_new_ids_and_status_changes(self):
        work = self.start_cycle()
        qid = wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "q?",
                                                 "whyItMatters": "x", "forward": forward("A", "B", "C")})["id"]
        review_and_pack(work)
        summary = wb.summarize_cycle(self.project, wb.Project(work.root))
        self.assertIn(qid, summary["newIds"])
        self.assertIn("confirm", summary)
        self.assertIn(wb.PREFIX_REGISTER["Q"], summary["changedFiles"]["registers"])

    def test_commit_writes_delta_cycle_log_and_releases_the_lock(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "x", "status": "proposed"})
        review_and_pack(work)
        wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        record = self.reload()
        self.assertIn("Added SRC-003", record.path("11-Cycle-History/C001/delta.md").read_text(encoding="utf-8"))
        self.assertEqual([c["id"] for c in record.items("C")], ["C000", "C001"])
        self.assertIsNone(record.require_manifest()["state"]["lock"]["heldBy"])
        approvals = record.cycle_record("C001")["approvals"]
        self.assertEqual(approvals[-1]["checkpoint"], "CP8")
        self.assertEqual(record.cycle_record("C001")["commit"]["status"], "committed")
        self.assertEqual(wb.Project(work.root).cycle_record("C001")["commit"]["status"], "committed")
        self.assertTrue(wb.validate_tree(record)["ok"])
        self.assertTrue(wb.lint_tree(record)["ok"], wb.lint_tree(record)["problems"])

    def test_a_failed_commit_keeps_the_cycle_open_and_retryable(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "keep me", "status": "proposed"})
        review_and_pack(work)
        components = work.path("04-Diagrams/components.json")
        good = components.read_bytes()
        components.write_text("{ broken", encoding="utf-8")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        reopened = wb.Project(work.root)
        self.assertEqual(reopened.open_cycle(), "C001")
        self.assertEqual(reopened.cycle_record("C001")["commit"]["status"], "failed")
        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.start_cycle(self.project, reopened, "Vera Lang", None, False, False, False)
        self.assertEqual(ctx.exception.code, wb.EXIT_UNCOMMITTED, "never discarded silently")
        components.write_bytes(good)
        wb.summarize_cycle(self.project, wb.Project(work.root))
        self.assertEqual(wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")["status"], "committed")
        self.assertTrue(any(s.get("title") == "keep me" for s in self.reload().items("SRC")))

    def test_a_taken_over_cycle_can_no_longer_commit(self):
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T08:00:00Z"}):
            alice = wb.Project(self.tmp / "alice")
            wb.start_cycle(self.project, alice, "Alice Example", None, False, False, False)
            wb.add_item_with_rules(wb.Project(alice.root), "SRC", {"type": "user", "title": "Alice", "status": "proposed"})
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T18:00:00Z"}):
            bob = wb.Project(self.tmp / "bob")
            wb.start_cycle(self.reload(), bob, "Bob Example", None, True, False, False)
            wb.add_item_with_rules(wb.Project(bob.root), "SRC", {"type": "user", "title": "Bob", "status": "proposed"})
            review_and_pack(wb.Project(bob.root))
            with self.assertRaises(wb.WorkbenchError) as ctx:
                wb.commit_cycle(self.reload(), wb.Project(alice.root), "Alice Example")
            self.assertEqual(ctx.exception.code, wb.EXIT_LOCKED)
            self.assertEqual(wb.commit_cycle(self.reload(), wb.Project(bob.root), "Bob Example")["status"],
                             "committed")
            with self.assertRaises(wb.WorkbenchError):
                wb.commit_cycle(self.reload(), wb.Project(alice.root), "Alice Example")
            with self.assertRaises(wb.WorkbenchError) as ctx:
                wb.start_cycle(self.reload(), wb.Project(alice.root), "Alice Example", None, False, True, False)
            self.assertEqual(ctx.exception.code, wb.EXIT_LOCKED, "the record moved on")
        titles = [s["title"] for s in self.reload().items("SRC")]
        self.assertIn("Bob", titles)
        self.assertNotIn("Alice", titles)

    def test_resume_takes_a_free_lock_again(self):
        work = self.start_cycle()
        wb.release_lock(self.project, "Vera Lang")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.reload(), wb.Project(work.root), "Vera Lang")
        wb.start_cycle(self.reload(), wb.Project(work.root), "Vera Lang", None, False, True, False)
        review_and_pack(wb.Project(work.root))
        self.assertEqual(self.reload().require_manifest()["state"]["lock"]["cycle"], "C001")
        self.assertEqual(wb.commit_cycle(self.reload(), wb.Project(work.root), "Vera Lang")["status"], "committed")

    def test_the_working_copy_never_replaces_the_record_or_unrelated_files(self):
        for work in (self.root, self.root.parent, self.root / "00-Start-Here"):
            with self.subTest(work=work), self.assertRaises(wb.WorkbenchError):
                wb.start_cycle(self.project, wb.Project(work), "Vera Lang", None, False, False, False)
            with self.subTest(discard=work), self.assertRaises(wb.WorkbenchError):
                wb.discard_cycle(self.project, wb.Project(work), "Vera Lang")
        unrelated = self.tmp / "my-documents"
        unrelated.mkdir()
        (unrelated / "notes.txt").write_text("keep", encoding="utf-8")
        other = golden.build("conflicting-sources", self.tmp / "other")
        for work in (unrelated, other):
            with self.subTest(work=work), self.assertRaises(wb.WorkbenchError):
                wb.start_cycle(self.project, wb.Project(work), "Vera Lang", None, False, False, False)
            with self.subTest(discard=work), self.assertRaises(wb.WorkbenchError):
                wb.discard_cycle(self.project, wb.Project(work), "Vera Lang")
        self.assertTrue((unrelated / "notes.txt").exists())
        self.assertTrue((other / wb.MANIFEST).exists(), "another project's record is never removed")
        self.assertTrue(self.project.path(wb.MANIFEST).exists())
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"], "refused before locking")

    def test_a_working_copy_is_committed_only_into_its_own_record(self):
        work = self.start_cycle()
        other = wb.Project(golden.build("conflicting-sources", self.tmp / "other"))
        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.start_cycle(other, wb.Project(work.root), "Vera Lang", None, False, True, False)
        self.assertEqual(ctx.exception.code, wb.EXIT_USAGE)
        for action in (lambda: wb.commit_cycle(other, wb.Project(work.root), "Vera Lang"),
                       lambda: wb.summarize_cycle(other, wb.Project(work.root))):
            with self.assertRaises(wb.WorkbenchError):
                action()
        self.assertEqual(other.require_manifest()["project"]["id"], "PRJ-fabrikam-claims-assistant")
        self.assertIsNone(other.require_manifest()["state"]["lock"]["heldBy"])
        (work.root / wb.WORK_MARKER).unlink()
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")

    def test_the_marker_is_never_committed_and_lets_the_next_cycle_reuse_the_folder(self):
        work = self.start_cycle()
        self.assertTrue((work.root / wb.WORK_MARKER).exists())
        review_and_pack(work)
        wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")
        self.assertFalse(self.project.path(wb.WORK_MARKER).exists())
        nxt = wb.start_cycle(self.reload(), wb.Project(work.root), "Vera Lang", None, False, False, False)
        self.assertEqual(nxt["cycle"], "C002")

    def test_a_partial_commit_cant_be_taken_over_and_stale_copies_can_be_discarded(self):
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T08:00:00Z"}):
            alice = wb.Project(self.tmp / "alice")
            wb.start_cycle(self.project, alice, "Alice Example", None, False, False, False)
            wb.add_item_with_rules(wb.Project(alice.root), "SRC", {"type": "user", "title": "A", "status": "proposed"})
            review_and_pack(wb.Project(alice.root))

            def failing(target: Path, data: bytes) -> None:
                wb._write_bytes(target, data)
                if target.name == "START-HERE.md":
                    raise wb.WorkbenchError("interrupted after dispatch, before read-back")

            with self.assertRaises(wb.WorkbenchError):
                wb.commit_cycle(self.reload(), wb.Project(alice.root), "Alice Example", failing)
        with patch.dict(os.environ, {"WORKBENCH_NOW": "2026-12-10T20:00:00Z"}):
            bob = wb.Project(self.tmp / "bob")
            with self.assertRaises(wb.WorkbenchError) as ctx:
                wb.start_cycle(self.reload(), bob, "Bob Example", None, True, False, False)
            self.assertEqual(ctx.exception.code, wb.EXIT_LOCKED)
            self.assertIn("partly written", str(ctx.exception))
            wb.commit_cycle(self.reload(), wb.Project(alice.root), "Alice Example")
            started = wb.start_cycle(self.reload(), bob, "Bob Example", None, False, False, False)
            self.assertEqual(started["cycle"], "C002")
            self.assertIsNone(self.reload().open_cycle())

    def test_only_valid_envelopes_are_stored_under_a_known_skill_name(self):
        work = self.start_cycle()
        bad = {"skill": "x/../../../outside", "version": "1.0.0", "cycle": "C001", "status": "ok", "summary": "x",
               "writes": [], "stateChanges": [], "routes": [], "userPrompts": []}
        path = self.tmp / "bad.json"
        path.write_text(json.dumps(bad), encoding="utf-8")
        with patch("sys.stdout"):
            code = wb.main(["envelope", "check", "--root", str(work.root), str(path), "--record"])
        self.assertEqual(code, wb.EXIT_FAIL)
        self.assertFalse(work.path("11-Cycle-History/C001/envelopes").exists())
        self.assertFalse(list(self.tmp.glob("outside*")))
        good = {**bad, "skill": "arch-context", "errors": []}
        path.write_text(json.dumps(good), encoding="utf-8")
        with patch("sys.stdout"):
            self.assertEqual(wb.main(["envelope", "check", "--root", str(work.root), str(path), "--record"]), 0)
        self.assertEqual([p.name for p in work.path("11-Cycle-History/C001/envelopes").glob("*.json")],
                         ["01-arch-context.json"])
        review_and_pack(work)
        self.assertEqual(wb.commit_cycle(self.project, wb.Project(work.root), "Vera Lang")["status"], "committed")


class ReviewLoop(ProjectCase):
    golden_name = "review-regression"

    def test_findings_keep_their_ids_and_reopen_instead_of_duplicating(self):
        first = wb.record_checks(self.project, wb.deterministic_checks(self.project))
        self.assertEqual(first["created"], ["F-001", "F-002", "F-003"])
        again = wb.record_checks(self.reload(), wb.deterministic_checks(self.project))
        self.assertEqual((again["created"], sorted(again["stillOpen"])), ([], ["F-001", "F-002", "F-003"]))
        wb.dispose_finding(self.reload(), "F-001", "resolved", "Raj Patel", "fixed", None, None, None)
        reopened = wb.record_checks(self.reload(), wb.deterministic_checks(self.project))
        self.assertEqual(reopened["reopened"], ["F-001"])
        self.assertEqual(len(self.reload().items("F")), 3)
        self.assertTrue(any("reopened" in h["change"] for h in self.project.item("F-001")["history"]))

    def test_three_review_iterations_then_carry_forward(self):
        work = self.start_cycle()
        wb.record_checks(work, wb.deterministic_checks(work))
        for iteration in (1, 2, 3):
            review = deliver_review(wb.Project(work.root), "delta")
            self.assertEqual(review["iteration"], iteration)
        plan = wb.route_plan(wb.Project(work.root))
        self.assertTrue(plan["limitReached"])
        self.assertEqual(plan["action"], "carry-forward")
        self.assertEqual(sorted(plan["carriedForward"]), ["F-001", "F-002", "F-003"])
        with self.assertRaises(wb.WorkbenchError):
            wb.write_review(wb.Project(work.root), "delta", None, "1.0.0")
        # At the limit, open majors no longer route back; this M3 project proceeds with them as conditions.
        self.assertEqual(wb.review_outcome(wb.Project(work.root), 3)["outcome"], "ready-to-proceed-with-conditions")
        self.assertEqual(wb.review_outcome(wb.Project(work.root), 2)["outcome"], "return-to-stage")

    def test_dispositions_need_people_owners_and_references(self):
        wb.record_checks(self.project, wb.deterministic_checks(self.project))
        with self.assertRaises(wb.WorkbenchError):
            wb.dispose_finding(self.reload(), "F-001", "deferred", "Raj Patel", None, None, None, None)
        with self.assertRaises(wb.WorkbenchError):
            wb.dispose_finding(self.reload(), "F-001", "converted-question", "Raj Patel", None, "SPK-001", None, None)
        result = wb.dispose_finding(self.reload(), "F-002", "accepted-risk", "Raj Patel", "accepted", None, None, None)
        risk = self.reload().item(result["risk"])
        self.assertEqual((risk["status"], risk["acceptedBy"]["by"]), ("accepted", "Raj Patel"))

    def test_unverified_feasibility_routes_to_research_before_a_spike(self):
        wb.add_item_with_rules(self.project, "F", {"type": "UNVERIFIED_FEASIBILITY", "severity": "blocking",
                                                   "dimension": "decision", "description": "x", "evidence": ["ADR-001"],
                                                   "affectedArtifacts": ["ADR-001"], "consequence": "x"})
        outcome = wb.review_outcome(self.reload())
        self.assertEqual(outcome["outcome"], "return-to-stage")
        self.assertEqual(outcome["routes"][0]["to"], ["arch-research"])
        self.assertIsNone(outcome["routes"][0]["variant"])
        self.assertEqual(self.project.items("F")[0]["suggestedRoute"], "arch-research")
        self.project.items("F")[0]["suggestedRoute"] = "spike-gate"
        self.assertEqual(wb.route_plan(self.project)["nextStage"], "arch-research")


class Tools(unittest.TestCase):
    def test_catalog_checks_reject_missing_or_inconsistent_role_versions(self):
        packager = load_tool("package_skills", "package-skills.py")
        with tempfile.TemporaryDirectory() as tmp:
            skills = Path(tmp) / "skills"
            shutil.copytree(packager.SKILLS_DIR, skills)
            role = skills / "arch-review" / "SKILL.md"
            original = role.read_text(encoding="utf-8")
            role.write_text(original.replace(f"version: {wb.VERSION}", "version: 0.0.1"), encoding="utf-8")
            with patch.object(packager, "SKILLS_DIR", skills):
                self.assertIn("arch-review", packager.check_all())
                role.write_text(original.replace(f'"version": "{wb.VERSION}"', '"version": "0.0.1"'), encoding="utf-8")
                self.assertIn("arch-review", packager.check_all())

    def test_install_targets_and_refuses_this_repository(self):
        installer = load_tool("install_skills", "install-skills.py")
        self.assertEqual(installer.target_dir("personal", None), Path.home() / ".copilot" / "skills")
        with self.assertRaises(SystemExit):
            installer.target_dir("project", str(golden.WORKBENCH_ROOT.parents[1]))
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stdout"):
            self.assertEqual(installer.main(["--target", tmp]), 0)
            self.assertTrue((Path(tmp) / "arch-orchestrator" / "scripts" / "workbench.py").exists())
            self.assertEqual(installer.main(["--target", tmp]), 1, "refuses to overwrite without --force")
            self.assertEqual(installer.main(["--target", tmp, "--force", "--layout", "single"]), 0)

    def test_installed_helper_runs_from_the_schema_bundle(self):
        installer = load_tool("install_skills", "install-skills.py")
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stdout"):
            installer.main(["--target", tmp])
            installed = Path(tmp) / "arch-clarify" / "scripts" / "workbench.py"
            spec = importlib.util.spec_from_file_location("installed_wb", installed)
            copy = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(copy)
            self.assertEqual(len(copy.Schemas().docs), 16)

    def test_both_package_layouts_stay_within_cowork_limits(self):
        packager = load_tool("package_skills", "package-skills.py")
        from io import StringIO
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stdout", new_callable=StringIO) as output:
            self.assertEqual(packager.main(["--out", tmp]), 0)
            result = json.loads(output.getvalue())
            self.assertEqual(len(result["coworkUpload"]), len(wb.SKILLS) + 1)
            self.assertEqual(len(result["transportOnly"]), 1)
            with patch("sys.stderr"), self.assertRaises(SystemExit):
                packager.main(["--out", tmp])
            single = Path(tmp) / "single" / "arch-workbench"
            self.assertEqual(packager.check_package(single), [])
            self.assertEqual(len(list((Path(tmp) / "multi").glob("*.zip"))), 13)
            self.assertTrue((Path(tmp) / "multi" / "arch-research.zip").is_file())
            self.assertTrue((single / "references" / "arch-research.md").is_file())
            for layout in (single, Path(tmp) / "multi" / "arch-orchestrator", Path(tmp) / "multi" / "arch-research"):
                helper = layout / "scripts" / "workbench.py"
                spec = importlib.util.spec_from_file_location("packaged_wb", helper)
                copy = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(copy)
                self.assertEqual(copy.skill_versions(), wb.skill_versions())
                self.assertEqual(copy.build_info()["buildId"], result["buildId"])
                root = Path(tmp) / ("test-" + layout.name)
                copy.init_project(root, golden._init_args(golden.read("sparse-first-call", "seed.json")["init"]))
                state = copy.Project(root).require_manifest()
                self.assertEqual(state["skillVersions"], {name: wb.VERSION for name in wb.SKILLS})
                self.assertEqual(state["buildId"], wb.build_info()["buildId"])
                (layout / "interaction-standard.md").write_text("wrong build", encoding="utf-8")
                with self.assertRaisesRegex(copy.WorkbenchError, "package"):
                    copy.build_info()

    def test_a_file_left_behind_by_an_update_is_named_and_stops_nothing(self):
        packager = load_tool("package_skills", "package-skills.py")
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stdout"):
            self.assertEqual(packager.main(["--out", tmp, "--layout", "multi"]), 0)
            package = Path(tmp) / "multi" / "arch-meeting"

            def build_info():
                run = subprocess.run([sys.executable, str(package / "scripts" / "workbench.py"), "build-info"],
                                     capture_output=True, text=True, encoding="utf-8")
                return run.returncode, run.stdout + run.stderr

            code, before = build_info()
            self.assertEqual((code, json.loads(before)), (0, wb.build_info()))
            leftover = package / "templates" / "question-sheet.template.md"
            leftover.write_text("# Question sheet\n", encoding="utf-8")
            code, output = build_info()
            self.assertEqual((code, json.loads(output)), (0, {
                **wb.build_info(), "additionalFiles": ["templates/question-sheet.template.md"]}))
            bundle = package / "scripts" / "schemas.bundle.json"
            original_bundle = bundle.read_text(encoding="utf-8")
            for field, invalid in (("files", ["not a mapping"]), ("version", "0.0.0"),
                                   ("schemaDigest", "0" * 64)):
                with self.subTest(field=field):
                    docs = json.loads(original_bundle)
                    docs["common.schema.json"]["x-workbench-build"][field] = invalid
                    bundle.write_text(json.dumps(docs), encoding="utf-8")
                    code, output = build_info()
                    self.assertNotEqual(code, 0)
                    self.assertIn("package content or version mismatch", json.loads(output)["error"])
            bundle.write_text(original_bundle, encoding="utf-8")
            page = package / "templates" / "agenda.template.md"
            original = page.read_bytes()
            for case, change in (("changed", lambda: page.write_bytes(original + b"x")), ("missing", page.unlink)):
                with self.subTest(case):
                    change()
                    code, output = build_info()
                    self.assertNotEqual(code, 0)
                    self.assertIn("mismatch: templates/agenda.template.md;", output)


if __name__ == "__main__":
    unittest.main()
