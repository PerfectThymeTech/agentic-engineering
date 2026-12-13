"""Contract tests CT-01 to CT-14 (design §26.2), checked against the deterministic helper.

The behavioral side of the same contracts (does the model actually show the six choices,
ask three at a time, and route findings) is covered by the conversational scripts in
contract-tests/ and the golden-project evaluation (run-golden.py evaluate).
"""

from __future__ import annotations

import copy
import shutil
import tempfile
import unittest
from pathlib import Path

import golden
from support import ProjectCase, forward, load_tool, wb

SIX = ["unknown", "option", "option", "option", "explain", "freetext"]


class SixChoiceContract(ProjectCase):
    def test_ct01_positions_are_unknown_three_options_explain_freetext(self):
        question = self.project.item(self.add_question())
        self.assertEqual([o["kind"] for o in question["options"]], SIX)
        self.assertEqual([o["pos"] for o in question["options"]], [1, 2, 3, 4, 5, 6])
        self.assertEqual(question["options"][0]["label"], wb.UNKNOWN_LABEL)
        self.assertEqual(question["options"][4]["label"], wb.EXPLAIN_LABEL)

    def test_ct01_schema_rejects_reordered_choices(self):
        question = copy.deepcopy(self.project.item(self.add_question()))
        question["options"][0], question["options"][1] = question["options"][1], question["options"][0]
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))
        with self.assertRaises(wb.WorkbenchError):
            wb.normalize_question({k: v for k, v in question.items() if k != "id"})

    def test_ct02_no_choice_means_unknown_verify(self):
        qid = self.add_question()
        result = wb.apply_answer(self.project, qid, None, None, "Marvin Buss")
        question = self.reload().item(qid)
        self.assertEqual((result["status"], question["answer"]["pos"]), ("unknown-verify", 1))
        self.assertIn("better to verify than to assume", result["message"])

    def test_ct02_only_choice_one_is_the_default(self):
        card = wb.render_card(self.project, self.project.item(self.add_question()), "json")
        self.assertEqual([c["pos"] for c in card["choices"] if c["default"]], [1])
        suggested = self.add_question(labels=("A", "B", "C"))
        question = self.reload().item(suggested)
        question["options"][2]["suggested"] = True
        card = wb.render_card(self.project, question, "json")
        self.assertEqual([c["pos"] for c in card["choices"] if c["default"]], [1])

    def test_ct03_exactly_three_forward_options(self):
        for labels in (("A", "B"), ("A", "B", "C", "D")):
            with self.subTest(count=len(labels)), self.assertRaises(wb.WorkbenchError):
                self.add_question(labels=labels)
        question = copy.deepcopy(self.project.item(self.add_question()))
        question["options"].insert(4, {"pos": 5, "kind": "option", "label": "D"})
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))

    def test_ct03_a_decision_point_needs_exactly_three_options(self):
        dp = {"id": "DP-001", "title": "x", "criteria": ["cost"], "options": ["OPT-001", "OPT-002"], "status": "open"}
        self.assertTrue(wb.validate_item(dp, wb.PREFIX_REGISTER["DP"]))

    def test_ct04_explain_keeps_the_same_question_and_choices(self):
        qid = self.add_question()
        before = copy.deepcopy(self.project.item(qid)["options"])
        first = wb.apply_answer(self.project, qid, 5, None, "Marvin Buss")
        second = wb.apply_answer(self.reload(), qid, 5, None, "Marvin Buss")
        question = self.reload().item(qid)
        self.assertEqual((question["id"], question["options"]), (qid, before))
        self.assertEqual((question["status"], question["explainCount"]), ("asked", 2))
        self.assertEqual([h["change"] for h in question["history"] if h["change"].startswith("explained")],
                         ["explained (1)", "explained (2)"])
        self.assertIn(qid, first["card"])
        self.assertNotIn("suggestUnknown", first)
        self.assertTrue(second["suggestUnknown"])
        self.assertEqual(wb.apply_answer(self.reload(), qid, 3, None, "Marvin Buss")["status"], "answered")

    def test_deferral_follows_unknown_and_is_never_a_seventh_choice(self):
        qid = self.add_question()
        with self.assertRaises(wb.WorkbenchError):
            wb.defer_question(self.project, qid, "Tom Becker", "C003", "Marvin Buss")
        wb.apply_answer(self.project, qid, 1, None, "Marvin Buss")
        with self.assertRaises(wb.WorkbenchError):
            wb.defer_question(self.reload(), qid, "Copilot", "C003", "Marvin Buss")
        code, result = self.cli("question", "defer", "--root", str(self.root), "--id", qid, "--owner", "Tom Becker",
                                "--until", "C003", "--by", "Marvin Buss")
        self.assertEqual((code, result["status"]), (0, "deferred"))
        question = self.reload().item(qid)
        self.assertEqual(question["deferral"], {"owner": "Tom Becker", "until": "C003"})
        self.assertEqual(len(question["options"]), 6)

    def test_ct05_free_text_is_always_last(self):
        question = copy.deepcopy(self.project.item(self.add_question()))
        self.assertEqual(question["options"][-1]["kind"], "freetext")
        question["options"][4], question["options"][5] = question["options"][5], question["options"][4]
        self.assertTrue(wb.validate_item(question, wb.PREFIX_REGISTER["Q"]))

    def test_ct06_unknown_never_creates_an_assumption(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, 1, None, "Marvin Buss")
        self.assertEqual(self.reload().items("ASM"), [])
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "ASM", {"statement": "x", "origin": "user-option",
                                                         "validationQuestion": qid, "impactIfWrong": "low",
                                                         "status": "unvalidated"})

    def test_ct06_lint_catches_an_assumption_written_around_the_helper(self):
        qid = self.add_question()
        wb.apply_answer(self.project, qid, None, None, "Marvin Buss")
        wb._add_item(self.reload(), "ASM", {"statement": "x", "origin": "user-option", "validationQuestion": qid,
                                            "impactIfWrong": "low", "status": "unvalidated"})
        problems = wb.lint_tree(self.reload())["problems"]
        self.assertTrue(any("CT-06" in p for p in problems), problems)

    def test_ct06_free_text_assumption_only_when_the_person_chooses(self):
        kept = self.add_question()
        wb.apply_answer(self.project, kept, 6, "I think they're all licensed", "Marvin Buss", "assumption")
        self.assertEqual(self.reload().items("ASM"), [])
        recorded = self.add_question()
        result = wb.apply_answer(self.project, recorded, 6, "I think they're all licensed", "Marvin Buss",
                                 "assumption", record_assumption=True, impact="high")
        assumption = self.reload().item(result["created"][0])
        self.assertEqual((assumption["origin"], assumption["validationQuestion"]), ("user-free-text", recorded))
        self.assertEqual(self.project.item(recorded)["status"], "unknown-verify")

    def test_ct07_no_question_deeper_than_the_topic_allows(self):
        wb.set_depth(self.project, "TOP-business", "L1", None, ["EVD-001"], None)
        shallow = self.add_question(level="L1")
        deep = self.add_question(level="L3")
        batch = wb.next_batch(self.reload())
        self.assertEqual([q["id"] for q in batch["filteredDeeperThanAllowed"]], [deep])
        self.assertNotIn(deep, [q["id"] for q in batch["batch"]])
        self.assertIn(shallow, [q["id"] for q in batch["batch"]])
        code, _ = self.cli("question", "card", "--root", str(self.root), "--id", deep)
        self.assertEqual(code, wb.EXIT_FAIL)

    def test_ct07_sparse_context_caps_at_l1_and_eight_questions(self):
        wb.set_depth(self.project, "TOP-business", "L2", None, ["EVD-001"], None)
        self.assertEqual(wb.allowed_level(self.reload(), "TOP-business", sparse=True), 1)
        work = self.start_cycle()
        for _ in range(8):
            qid = wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "q?",
                                                      "whyItMatters": "x", "forward": forward("A", "B", "C")})["id"]
            work.item(qid)["askedInCycle"] = work.current_cycle()
            work.save_register(wb.PREFIX_REGISTER["Q"])
        wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "ninth?",
                                           "whyItMatters": "x", "forward": forward("A", "B", "C")})
        self.assertEqual(wb.next_batch(wb.Project(work.root))["cap"], 0)


class DepthGating(ProjectCase):
    golden_name = "rich-context"

    def test_ct07_an_l3_question_must_block_a_decision_point(self):
        wb.set_depth(self.project, "TOP-data", "L2", None, ["EVD-001"], None)
        loose = self.add_question(topic="TOP-data", level="L3")
        project = self.reload()
        self.assertIn("decision point", wb.depth_check(project, project.item(loose), False))
        filtered = {q["id"]: q for q in wb.next_batch(project)["filteredDeeperThanAllowed"]}
        self.assertIn("decision point", filtered[loose]["reason"])
        code, _ = self.cli("question", "card", "--root", str(self.root), "--id", loose)
        self.assertEqual(code, wb.EXIT_FAIL)
        for i in range(1, 4):
            wb._add_item(project, "OPT", {"id": f"OPT-09{i}", "decisionPoint": "DP-009", "name": str(i),
                                          "reversibility": "easy", "status": "candidate"})
        wb._add_item(project, "DP", {"id": "DP-009", "title": "Retention", "criteria": ["cost"],
                                     "options": ["OPT-091", "OPT-092", "OPT-093"], "status": "open"})
        tied = self.add_question(topic="TOP-data", level="L3", blocks=["DP-009"])
        project = self.reload()
        self.assertIsNone(wb.depth_check(project, project.item(tied), False))
        self.assertIn(tied, [q["id"] for q in wb.next_batch(project, 10)["batch"]])

    def test_ct07_an_l4_question_needs_maturity_m3(self):
        wb.set_depth(self.project, "TOP-data", "L3", None, ["EVD-001"], None)
        qid = self.add_question(topic="TOP-data", level="L4")
        question = self.reload().item(qid)
        self.assertIn("M3", wb.depth_check(self.project, question, False, "M2"))
        self.assertIsNone(wb.depth_check(self.project, question, False, "M3"))


class ProcessCheckpoints(ProjectCase):
    def test_checkpoint_questions_use_the_process_topic_and_stay_off_the_question_sheet(self):
        qid = wb.add_item_with_rules(self.project, "Q", {"variant": "source-inclusion", "title": "Include SRC-002?",
                                                         "whyItMatters": "It changes the evidence base."})["id"]
        question = self.reload().item(qid)
        self.assertEqual((question["topic"], question["depthLevel"], question["customerAnswerable"],
                          question["verifyWith"]["stakeholderRole"]), (wb.PROCESS_TOPIC, "L0", False, wb.PROCESS_ROLE))
        self.assertNotIn(qid, [q["id"] for q in wb.next_batch(self.project, 10)["batch"]])
        result = wb.apply_answer(self.project, qid, None, None, "Marvin Buss")
        self.assertIn("checkpoint stays pending", result["message"])
        self.assertNotIn(qid, wb.render_backlog(self.reload()))
        status = wb.render_current_status(self.project)
        self.assertIn("## Checkpoints waiting for a decision", status)
        self.assertIn(qid, status.split("## Checkpoints waiting for a decision")[1])
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if qid in p], [])
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "Q", {"variant": "source-inclusion", "title": "x?",
                                                      "whyItMatters": "x", "depthLevel": "L2"})
        with self.assertRaises(wb.WorkbenchError):
            wb.set_depth(self.project, wb.PROCESS_TOPIC, "L1", None, [], None)


class OptInGates(ProjectCase):
    def enable(self, key: str) -> None:
        manifest = self.project.require_manifest()
        manifest["capabilities"][key]["enabled"] = True
        self.project.save_manifest(manifest)

    def variant_question(self, variant: str, choice: int | None) -> str:
        qid = wb.add_item_with_rules(self.project, "Q", {"variant": variant, "topic": "TOP-ai", "depthLevel": "L0",
                                                         "title": f"{variant}?", "whyItMatters": "x"})["id"]
        wb.apply_answer(self.reload(), qid, choice, None, "Marvin Buss")
        return qid

    def test_ct08_a_spike_runs_only_after_choice_three_and_an_approved_plan(self):
        question = self.variant_question("spike", 3)
        self.assertEqual([o.get("code") for o in self.project.item(question)["options"][1:4]],
                         ["proceed-without-spike", "run-spike", "already-known"])
        spike = wb.add_item_with_rules(self.project, "SPK", {
            "question": "Can X do Y?", "gateQuestion": question, "timeboxHours": 4, "environment": "repo",
            "dataPolicy": "synthetic-only", "plan": "07-Technical-Spikes/SPK-001-x/spike-plan.md"})["id"]
        gate = wb.spike_gate(self.reload(), spike)
        self.assertFalse(gate["allowed"])
        self.assertTrue(any("disabled" in r for r in gate["reasons"]))
        self.enable("spike")
        wb.write_text(self.project.path("07-Technical-Spikes/SPK-001-x/spike-plan.md"), "# plan\n")
        work = self.start_cycle()
        item = work.item(spike)
        item["approval"] = {"by": "Marvin Buss", "at": "2026-12-10T10:00:00Z"}
        work.save_register(wb.PREFIX_REGISTER["SPK"])
        self.assertFalse(wb.spike_gate(work, spike)["allowed"], "CP4 must be recorded in a cycle")
        envelope = {"skill": "arch-spike", "version": "1.0.0", "cycle": "C001", "status": "ok", "summary": "x",
                    "writes": [{"path": "07-Technical-Spikes/SPK-001-x/spike-result.md", "op": "create"}],
                    "stateChanges": [], "routes": [], "userPrompts": [], "errors": []}
        self.assertFalse(wb.check_envelope(work, envelope)["ok"])
        wb.record_approval(work, "CP4", "Marvin Buss", "plan approved", [spike])
        self.assertTrue(wb.spike_gate(wb.Project(work.root), spike)["allowed"])
        self.assertTrue(wb.check_envelope(wb.Project(work.root), envelope)["ok"])

    def test_ct08_unknown_or_other_choices_never_open_the_gate(self):
        self.enable("spike")
        for choice in (None, 2, 4):
            with self.subTest(choice=choice):
                question = self.variant_question("spike", choice)
                spike = wb.add_item_with_rules(self.reload(), "SPK", {
                    "question": "q", "gateQuestion": question, "timeboxHours": 4, "dataPolicy": "synthetic-only",
                    "approval": {"by": "Marvin Buss", "at": "2026-12-10T10:00:00Z"}})["id"]
                self.assertFalse(wb.spike_gate(self.reload(), spike)["allowed"])

    def test_ct09_no_demo_unless_requested_and_enabled(self):
        request = lambda q: {"type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only",  # noqa: E731
                             "requestedBy": {"question": q, "by": "Marvin Buss", "at": "2026-12-10T10:00:00Z",
                                             "cycle": "C000"}}
        asked = self.variant_question("demo", 3)
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.reload(), "DEM", request(asked))
        self.enable("demo")
        declined = self.variant_question("demo", None)
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.reload(), "DEM", request(declined))
        demo = wb.add_item_with_rules(self.reload(), "DEM", request(asked))["id"]
        item = self.reload().item(demo)
        self.assertFalse(wb.demo_gate(self.project, item, "prototype")["allowed"])
        item["storyboardApproval"] = {"by": "Marvin Buss", "at": "2026-12-10T10:00:00Z"}
        self.assertTrue(wb.demo_gate(self.project, item, "prototype")["allowed"])
        item["finalApproval"] = {"by": "Marvin Buss", "at": "2026-12-10T11:00:00Z"}
        publish = wb.demo_gate(self.project, item, "publish")
        self.assertFalse(publish["allowed"])
        self.assertTrue(any("disclosures" in r for r in publish["reasons"]))
        folder = self.project.path(f"10-Demonstrations/{demo}-journey")
        wb.write_text(folder / "disclosures.md", "".join(f"## {d}\n" for d in wb.DEMO_DISCLOSURES))
        self.assertTrue(wb.demo_gate(self.project, item, "publish")["allowed"])

    def test_ct09_lint_flags_demo_assets_without_opt_in(self):
        wb._add_item(self.project, "DEM", {"type": "storyboard", "status": "requested", "dataPolicy": "synthetic-only",
                                           "requestedBy": {"question": "Q-999", "by": "x", "at": "2026-12-10T10:00:00Z",
                                                           "cycle": "C000"}})
        problems = wb.lint_tree(self.reload())["problems"]
        self.assertTrue(any("CT-09" in p for p in problems), problems)


class ReviewerAndRouting(ProjectCase):
    golden_name = "review-regression"

    def envelope(self, **overrides) -> dict:
        data = {"skill": "arch-review", "version": "1.0.0", "cycle": "C001", "status": "ok", "summary": "x",
                "writes": [{"path": "08-Reviews/C001/review.json", "op": "create"}], "stateChanges": [],
                "routes": [], "userPrompts": [], "errors": []}
        data.update(overrides)
        return data

    def test_ct10_reviewer_writes_only_08_reviews(self):
        self.assertTrue(wb.check_envelope(self.project, self.envelope())["ok"])
        for path in ("04-Diagrams/src/DIA-002-c4-container.mmd", "05-Decisions/decisions.json",
                     "00-Start-Here/project-manifest.json"):
            with self.subTest(path=path):
                result = wb.check_envelope(self.project, self.envelope(writes=[{"path": path, "op": "update"}]))
                self.assertFalse(result["ok"])
        changed = self.envelope(stateChanges=[{"entity": "ADR-001", "op": "status"}])
        self.assertFalse(wb.check_envelope(self.project, changed)["ok"])

    def test_ct10_reviewer_never_sets_a_disposition(self):
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(self.project, "F", {
                "type": "COVERAGE_GAP", "severity": "major", "dimension": "coverage", "description": "x",
                "evidence": ["DRV-004"], "affectedArtifacts": ["DRV-004"], "consequence": "x",
                "disposition": "resolved"})
        with self.assertRaises(wb.WorkbenchError):
            wb.dispose_finding(self.project, "F-001", "resolved", "arch-review", None, None, None, None)

    def test_ct11_every_finding_type_routes_to_its_skill(self):
        design = {
            "MISSING_EVIDENCE": "arch-context", "AMBIGUOUS_REQUIREMENT": "arch-clarify", "CONFLICT": "arch-clarify",
            "INSUFFICIENT_DEPTH": "arch-discovery", "WEAK_OPTIONS": "arch-options",
            "UNSUPPORTED_RECOMMENDATION": "arch-options", "DIAGRAM_NARRATIVE_MISMATCH": "arch-visualize",
            "DIAGRAM_ADR_MISMATCH": "arch-visualize", "STALE_DECISION": "arch-adr",
            "UNVERIFIED_FEASIBILITY": "spike-gate", "COVERAGE_GAP": "arch-options",
            "UNNECESSARY_COMPONENT": "arch-visualize", "MEETING_PACK_GAP": "arch-meeting",
            "RECORD_INCOMPLETE": "orchestrator-commit"}
        for ftype, skill in design.items():
            with self.subTest(type=ftype):
                self.assertEqual(wb.route_for(ftype)["to"][0], skill)
        self.assertEqual(wb.route_for("INSUFFICIENT_DEPTH")["to"], ["arch-discovery", "arch-clarify"])
        self.assertEqual(wb.route_for("CONFLICT")["variant"], "conflict")
        self.assertEqual(wb.route_for("COVERAGE_GAP")["to"], ["arch-options", "arch-visualize"])

    def test_ct11_seeded_findings_get_the_right_routes(self):
        wb.record_checks(self.project, wb.deterministic_checks(self.project))
        routes = {f["type"]: f["suggestedRoute"] for f in self.reload().items("F")}
        self.assertEqual(routes, {"DIAGRAM_ADR_MISMATCH": "arch-visualize", "COVERAGE_GAP": "arch-options",
                                  "QUESTION_QUALITY": "arch-clarify"})
        plan = wb.route_plan(self.project)
        self.assertEqual(plan["nextStage"], "arch-clarify")
        wrong = self.envelope(routes=[{"finding": "F-001", "to": "arch-context"}])
        self.assertFalse(wb.check_envelope(self.project, wrong)["ok"])

    def test_d1_the_orchestrator_settles_what_a_re_review_no_longer_detects(self):
        work = self.start_cycle()
        wb.record_checks(work, wb.deterministic_checks(work))
        wb.write_review(wb.Project(work.root), "delta", None, "1.0.0")
        work = wb.Project(work.root)
        blocker = wb.add_item_with_rules(work, "F", {
            "type": "STALE_DECISION", "severity": "blocking", "dimension": "decision", "description": "x",
            "evidence": ["ADR-001"], "affectedArtifacts": ["ADR-001"], "consequence": "x"})["id"]
        question = work.item("Q-002")
        question["verifyWith"] = {"stakeholderRole": "Data owner", "targetMeeting": "Design review"}
        work.save_register(wb.PREFIX_REGISTER["Q"])
        # QQ-01 (F-003) is fixed; the reviewer judges that F-001 and the blocking finding are gone too.
        review = wb.write_review(wb.Project(work.root), "delta", None, "1.0.0", ["F-001", blocker])
        self.assertEqual(review["noLongerDetected"], ["F-001", "F-003", blocker])
        self.assertNotIn("F-003", review["findings"])
        self.assertIn(blocker, review["findings"])
        work = wb.Project(work.root)
        self.assertEqual(work.item("F-001")["disposition"], "open", "the reviewer never resolves")
        code, settled = self.cli("finding", "settle", "--root", str(work.root))
        self.assertEqual((code, settled["autoResolved"], settled["needsPerson"]), (0, ["F-001", "F-003"], [blocker]))
        work = wb.Project(work.root)
        finding = work.item("F-003")
        self.assertEqual((finding["disposition"], finding["dispositionBy"]), ("resolved", wb.AUTO_RESOLVER))
        self.assertIn("resolved by re-review", finding["dispositionNote"])
        self.assertEqual(work.item(blocker)["disposition"], "open")
        self.assertEqual([p for p in wb.lint_tree(work)["problems"] if p.startswith("F-")], [])
        summary = wb.summarize_cycle(self.project, work)
        self.assertEqual([a["id"] for a in summary["autoResolved"]], ["F-001", "F-003"])
        self.assertIn("resolved by re-review", summary["confirm"])
        work.item(blocker).update(disposition="resolved", dispositionBy=wb.AUTO_RESOLVER)
        work.save_register(wb.PREFIX_REGISTER["F"])
        self.assertTrue([p for p in wb.lint_tree(wb.Project(work.root))["problems"] if blocker in p])
        self.assertFalse(wb.is_named_person(wb.AUTO_RESOLVER))


class CommitGate(ProjectCase):
    def test_ct12_completion_only_after_the_manifest_write(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "Who uses it?",
                                           "whyItMatters": "x", "forward": forward("A", "B", "C"),
                                           "verifyWith": {"stakeholderRole": "Product owner", "targetMeeting": "TBD"}})
        order = []

        def writer(target: Path, data: bytes) -> None:
            order.append(target.relative_to(self.root).as_posix())
            wb._write_bytes(target, data)

        result = wb.commit_cycle(self.project, wb.Project(work.root), "Marvin Buss", writer)
        self.assertEqual(result["status"], "committed")
        self.assertEqual(order[-1], wb.MANIFEST)
        groups = [wb.commit_groups([p], "C001") for p in order]
        ranks = [next(i for i, g in enumerate(("artifacts", "registers", "cycle", "status", "manifest")) if grp[g])
                 for grp in groups]
        self.assertEqual(ranks, sorted(ranks), order)
        self.assertEqual(self.reload().require_manifest()["state"]["currentCycle"], "C001")

    def test_ct12_partial_commit_reports_and_keeps_the_lock(self):
        work = self.start_cycle()
        wb.add_item_with_rules(work, "SRC", {"type": "user", "title": "x", "status": "included"})

        def failing(target: Path, data: bytes) -> None:
            if target.name == "sources.json":
                raise OSError("SharePoint write failed")
            wb._write_bytes(target, data)

        with self.assertRaises(wb.WorkbenchError) as ctx:
            wb.commit_cycle(self.project, wb.Project(work.root), "Marvin Buss", failing)
        self.assertEqual(ctx.exception.code, wb.EXIT_PARTIAL)
        record = self.reload().require_manifest()
        self.assertEqual(record["state"]["currentCycle"], "C000", "the manifest marks the commit; it wasn't written")
        self.assertEqual(record["state"]["lock"]["flag"], "partial-commit")
        self.assertEqual(wb.Project(work.root).cycle_record("C001")["commit"]["status"], "partial")
        retry = wb.commit_cycle(self.project, wb.Project(work.root), "Marvin Buss")
        self.assertEqual(retry["status"], "committed")
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"])

    def test_ct12_invalid_state_is_never_written(self):
        work = self.start_cycle()
        bad = wb.Project(work.root)
        register = bad.register(wb.PREFIX_REGISTER["EVD"])
        register["items"].append({"id": "EVD-099", "statement": "missing fields"})
        bad.save_register(wb.PREFIX_REGISTER["EVD"])
        before = self.project.path(wb.PREFIX_REGISTER["EVD"]).read_text(encoding="utf-8")
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, wb.Project(work.root), "Marvin Buss")
        self.assertEqual(self.project.path(wb.PREFIX_REGISTER["EVD"]).read_text(encoding="utf-8"), before)

    def test_ct12_a_named_person_confirms_the_commit(self):
        work = self.start_cycle()
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, work, "Copilot")

    def test_icon_version_follows_the_manifest_at_commit(self):
        work = self.start_cycle()
        manifest = work.require_manifest()
        manifest["capabilities"]["iconPackageVersion"] = "2026-11"
        work.save_manifest(manifest)
        wb.commit_cycle(self.project, wb.Project(work.root), "Marvin Buss")
        self.assertTrue(self.project.path(wb.ICON_VERSION).read_text(encoding="utf-8").startswith("2026-11\n"))

    def draft(self, base="C000", cycle="C001", **cycle_fields) -> Path:
        """What Cowork leaves in its output folder when it can't write the record (D2)."""
        draft = self.tmp / "cowork-output"
        shutil.copytree(self.root, draft)
        entry = {"id": cycle, "baseCycle": base, "startedAt": "2026-12-13T09:00:00Z", "startedBy": "Marvin Buss",
                 "mode": "discovery", "skillsRun": [], "approvals": [], "reviewIterations": 0,
                 "commit": {"status": "pending", "writtenFiles": 0, "errors": []}, **cycle_fields}
        wb.write_json(draft / f"11-Cycle-History/{cycle}/cycle.json", entry)
        project = wb.Project(draft)
        wb.add_item_with_rules(project, "Q", {"topic": "TOP-users", "depthLevel": "L0", "title": "Who uses it?",
                                              "whyItMatters": "x", "forward": forward("A", "B", "C"),
                                              "verifyWith": {"stakeholderRole": "Product owner",
                                                             "targetMeeting": "TBD"}})
        manifest = project.require_manifest()
        manifest["project"]["name"] = "Changed in the draft"
        project.save_manifest(manifest)
        wb.write_text(draft / ".hidden/notes.md", "x")
        wb.write_text(draft / "Unrelated/notes.md", "x")
        return draft

    def test_d2_a_cowork_draft_is_imported_and_committed_on_the_pc(self):
        draft = self.draft()
        work = self.tmp / "work"
        code, result = self.cli("cycle", "import", "--record", str(self.root), "--draft", str(draft),
                                "--work", str(work), "--user", "Marvin Buss")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["cycle"], "C001")
        self.assertIn(wb.PREFIX_REGISTER["Q"], result["imported"])
        self.assertTrue({wb.MANIFEST, ".hidden/notes.md", "Unrelated/notes.md"} <= set(result["skipped"]))
        self.assertFalse((work / "Unrelated").exists())
        self.assertEqual(self.reload().require_manifest()["state"]["lock"]["heldBy"], "Marvin Buss")
        entry = wb.Project(work).cycle_record("C001")
        self.assertEqual((entry["lockHolder"], entry["baseCycle"], entry["commit"]["status"]),
                         ("Marvin Buss", "C000", "pending"))
        self.assertIn("confirm", wb.summarize_cycle(self.project, wb.Project(work)))
        committed = wb.commit_cycle(self.project, wb.Project(work), "Marvin Buss")
        self.assertEqual(committed["status"], "committed")
        record = self.reload()
        self.assertEqual(record.require_manifest()["state"]["currentCycle"], "C001")
        self.assertNotEqual(record.require_manifest()["project"]["name"], "Changed in the draft")
        self.assertTrue(any(q["title"] == "Who uses it?" for q in record.items("Q")))
        with self.assertRaisesRegex(wb.WorkbenchError, "already in the record"):
            wb.import_draft(record, draft, wb.Project(self.tmp / "work2"), "Marvin Buss")

    def test_d2_import_refuses_a_moved_record_a_held_lock_and_a_missing_base(self):
        draft = self.draft(base="C000")
        manifest = self.project.require_manifest()
        manifest["state"]["currentCycle"] = "C001"
        self.project.save_manifest(manifest)
        with self.assertRaises(wb.WorkbenchError) as moved:
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Marvin Buss")
        self.assertEqual(moved.exception.code, wb.EXIT_LOCKED)
        manifest["state"]["currentCycle"] = "C000"
        self.project.save_manifest(manifest)
        wb.acquire_lock(self.reload(), "Ana Lopez")
        with self.assertRaises(wb.WorkbenchError) as locked:
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Marvin Buss")
        self.assertEqual(locked.exception.code, wb.EXIT_LOCKED)
        wb.release_lock(self.reload(), "Ana Lopez")
        entry = wb.read_json(draft / "11-Cycle-History/C001/cycle.json")
        del entry["baseCycle"]
        wb.write_json(draft / "11-Cycle-History/C001/cycle.json", entry)
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.reload(), draft, wb.Project(self.tmp / "work"), "Marvin Buss")
        with self.assertRaises(wb.WorkbenchError):
            wb.import_draft(self.reload(), draft, wb.Project(draft / "nested-work"), "Marvin Buss")
        self.assertIsNone(self.reload().require_manifest()["state"]["lock"]["heldBy"])


class NewJoinerAndCoworkOnly(ProjectCase):
    def test_ct13_start_here_links_resolve_without_chat(self):
        text = self.project.path(wb.START_HERE).read_text(encoding="utf-8")
        self.assertIn("## How to continue", text)
        self.assertIn("No chat history is needed", text)
        self.assertEqual([p for p in wb.lint_tree(self.project)["problems"] if "CT-13" in p], [])
        wb.write_text(self.project.path(wb.START_HERE), text + "\n[missing](../99-Nowhere/file.md)\n")
        self.assertTrue([p for p in wb.lint_tree(self.reload())["problems"] if "CT-13" in p])

    def test_ct14_no_skill_depends_on_copilot_chat(self):
        packager = load_tool("package_skills", "package-skills.py")
        self.assertEqual(packager.check_all(), {})
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "arch-test"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: arch-test\ndescription: test\nmetadata:\n  version: 1.0.0\n---\n\n"
                "Open Copilot Chat and pin the result there.\n", encoding="utf-8")
            self.assertTrue(any("CT-14" in p for p in packager.check_skill(skill)))

    def test_front_matter_that_strict_yaml_rejects_is_caught(self):
        packager = load_tool("package_skills", "package-skills.py")
        bad = "---\nname: arch-x\ndescription: Draws diagrams with a legend: C4 views.\n---\n"
        self.assertTrue(packager.yaml_problems(bad))
        good = '---\nname: arch-x\ndescription: "Draws diagrams with a legend: C4 views."\n---\n'
        self.assertEqual(packager.yaml_problems(good), [])


if __name__ == "__main__":
    unittest.main()
