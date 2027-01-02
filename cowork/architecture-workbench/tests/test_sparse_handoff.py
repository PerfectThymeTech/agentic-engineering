"""A cycle stays saveable when its evidence changes, a step fails, or a folder is lost."""

import datetime as dt
import json
import shutil
from unittest.mock import patch

from support import ProjectCase, deliver_review, forward, read_all, wb
from test_temporary_folders import refused_removals

PERSON = wb.TEST_AGENT
OUTDATED = "run `assess --root <work> --handoff`, then continue"


class SparseHandoff(ProjectCase):
    stage = "onboarded"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.first_round()

    def first_round(self):
        source = wb.add_item_with_rules(self.work, "SRC", {"type": "user", "title": "Round 1", "status": "proposed"})
        self.source = source["id"]
        wb.record_approval(self.work, "CP1", PERSON, "included as requested", [self.source], "explicit-request",
                           "Use my answers.")
        self.work.item(self.source).update(status="included", includedBy={
            "by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": "C001"})
        self.work.save_register(wb.PREFIX_REGISTER["SRC"])
        self.core = [topic["id"] for topic in wb.applicable_core(self.work)]
        self.brief = self.evidence("We want to shorten the time spent on routine requests.", ["TOP-business"])

    def evidence(self, statement, topics):
        return wb.add_item_with_rules(self.work, "EVD", {
            "sourceId": self.source, "sourceType": "user", "sourceDate": wb.today(), "speakerOrAuthor": PERSON,
            "statement": statement, "statementType": "preference", "topics": topics, "confidence": "low",
            "freshness": "current"})["id"]

    def entry(self):
        self.work = wb.Project(self.work.root)
        return self.work.cycle_record("C001")

    def assess(self):
        code, result = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertEqual(code, 0, result)
        return self.entry()

    def resume(self):
        code, state = self.cli("cycle", "start", "--record", str(self.root), "--work", str(self.work.root),
                               "--user", PERSON, "--resume")
        self.assertEqual(code, 0, state)
        return state

    def answers(self, *levels):
        """Answers of the clarification: evidence on every core topic, then the topic depth."""
        self.given = [self.evidence(f"Answer {number}", self.core) for number in range(3)]
        for level in levels:
            for topic in self.core:
                wb.set_depth(self.work, topic, level, None, self.given[:1], None)
        self.entry()
        self.assertFalse(wb.select_mode(self.work)["sparse"])

    def withdraw(self, freshness="possibly-stale"):
        for ref in self.given:
            self.work.item(ref)["freshness"] = freshness
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        self.entry()
        self.assertEqual(wb.select_mode(self.work)["sparse"], freshness != "current")

    def decision_item(self):
        options = [wb._add_item(self.work, "OPT", {"decisionPoint": "DP-001", "name": name, "reversibility": "easy",
                                                   "status": "candidate"}) for name in "ABC"]
        return {"id": "DP-001", "title": "Hosting", "criteria": ["cost"],
                "options": options, "blockedBy": [], "earliest": None, "status": "open"}

    def decision(self):
        wb.add_item_with_rules(self.work, "DP", self.decision_item())
        self.entry()

    def preflight(self):
        return wb._preflight(self.project, self.work, "C001", before_review=True)

    def pack(self):
        pack = wb.meeting_pack(self.work)
        for name in ("agenda.md", "question-sheet.md", "slide-outline.md"):
            wb.write_text(pack / name, "\n".join(["# Scope", *(q["id"] for q in self.work.items("Q"))]))

    def record_result(self, skill, status):
        errors = [{"code": "refused", "message": "The step was refused."}] if status == "failed" else []
        envelope = {"skill": skill, "version": wb.skill_versions()[skill], "cycle": "C001", "status": status,
                    "summary": f"Synthetic result: {status}", "routes": [], "userPrompts": [], "errors": errors,
                    "stateChanges": [], "writes": []}
        return wb.record_envelope(self.work, envelope, wb.check_envelope(self.work, envelope))["stored"]

    def fail_final_review_archive(self):
        archive = self.work.path("11-Cycle-History/C001/reviews/3")
        write = wb._write_bytes

        def fail_report(target, data):
            if target == archive / "review-report.md":
                raise OSError("interrupted review archive")
            write(target, data)

        with patch.object(wb, "_write_bytes", side_effect=fail_report):
            with self.assertRaisesRegex(OSError, "interrupted review archive"):
                deliver_review(self.work, scope="affected")
        self.assertTrue((archive / "review.json").is_file())
        self.assertFalse((archive / "review-report.md").exists())
        self.record_result("arch-review", "failed")
        self.assertEqual(self.entry()["reviewIterations"], 2)

    def lint(self):
        return wb.lint_tree(wb.Project(self.work.root))

    def problems(self):
        return self.lint()["problems"]

    def save(self):
        wb.summarize_cycle(self.project, self.work)
        wb.commit_cycle(self.project, self.work, PERSON)
        self.reload()
        self.assertEqual(self.project.require_manifest()["state"]["currentCycle"], "C001")
        return self.project.cycle_record("C001")

    def test_cycle_is_saved_after_answers_end_the_sparse_context(self):
        self.assertTrue(self.assess()["sparse"])
        business = "TOP-business"
        other_topics = [topic for topic in self.core if topic != business]
        basis = self.evidence("Routine requests need a shared queue.", self.core)
        self.evidence("The current process is manual.", other_topics)
        self.evidence("The initial rollout is internal.", other_topics)
        for topic in self.core:
            wb.set_depth(self.work, topic, "L1", None, [basis], None)
        self.assertTrue(wb.select_mode(self.work)["sparse"])

        question = wb.add_item_with_rules(self.work, "Q", {
            "topic": business, "depthLevel": "L1", "title": "Which requests come first?",
            "whyItMatters": "Set the scope of the shared queue.", "forward": forward("Internal", "External", "Both"),
            "verifyWith": {"stakeholderRole": "Owner", "targetMeeting": "Next"}})["id"]
        wb.mark_asked(self.work, question, True)
        statement = "There are forty routine requests each week."
        result = wb.apply_answer(self.work, question, 6, statement, PERSON, classification="new-information")
        evidence, = result["created"]
        self.assertFalse(wb.select_mode(self.work)["sparse"])
        wb.mark_asked(self.work, question, True)
        wb.apply_answer(self.work, question, 2, None, PERSON)
        answered = self.work.item(question)
        self.assertEqual(answered["answer"]["text"], "Internal")

        refresh = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.entry()
        self.pack()
        deliver_review(self.work)
        self.assertFalse(self.save()["sparse"])
        self.assertEqual(refresh[0], 0, refresh[1])
        saved_question = self.project.item(question)
        self.assertEqual(saved_question["status"], "answered")
        for key in ("answer", "answerEvents", "history"):
            self.assertEqual(saved_question[key], answered[key])
        saved_evidence = self.project.item(evidence)
        self.assertIn(evidence, saved_question["currentEvidence"])
        self.assertEqual((saved_evidence["statement"], saved_evidence["freshness"], saved_evidence["answerEvent"]),
                         (statement, "current", saved_question["answerEvents"][0]["id"]))

    def test_refreshed_handoff_is_handed_off_when_a_temporary_folder_stays(self):
        self.cli("cycle", "discard", "--record", str(self.root), "--work", str(self.work.root), "--user", PERSON)
        wb.start_cycle(wb.Project(self.copy_tree("private-base")), wb.Project(self.work.root), PERSON, None,
                       False, False, False)
        self.entry()
        self.first_round()
        self.assertTrue(self.assess()["sparse"])
        self.answers("L1")
        self.assertFalse(self.assess()["sparse"])
        self.pack()
        deliver_review(self.work)
        output = self.tmp / "out" / "handoff"
        with refused_removals(self.tmp) as refused:
            code, result = self.cli("cycle", "handoff", "--record", str(self.root), "--work", str(self.work.root),
                                    "--draft", str(output), "--user", PERSON)
        self.assertEqual((code, bool(refused)), (0, True), result)
        self.assertFalse(json.loads((output / "11-Cycle-History" / "C001" / "cycle.json").read_text("utf-8"))["sparse"])

    def test_last_review_is_recorded_after_answers_end_the_sparse_context(self):
        self.assess()
        finding = wb.add_item_with_rules(self.work, "F", {
            "type": "MISSING_EVIDENCE", "severity": "major", "dimension": "evidence", "description": "Scope is unclear",
            "evidence": [self.brief], "affectedArtifacts": [self.brief], "consequence": "Delay"})["id"]
        self.pack()
        for _ in range(2):
            deliver_review(self.work)
        self.work.item(self.brief).update(statement="Routine requests take two days.", confidence="medium")
        self.work.save_register(wb.PREFIX_REGISTER["EVD"])
        self.answers("L1")
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            deliver_review(self.work, resolved=[f"{finding}={self.brief}"])
        self.assertEqual(wb.review_iterations(self.work), 2)
        self.assess()
        review = deliver_review(self.work, resolved=[f"{finding}={self.brief}"])
        self.assertEqual((review["iteration"], review["noLongerDetected"]), (3, [finding]))
        wb.settle_findings(self.work)
        wb.render_handoff(self.work)
        self.assertEqual(self.save()["reviewIterations"], 3)

    def test_early_brief_ends_with_the_sparse_context(self):
        self.assess()
        arguments = ("--record", str(self.root), "--work", str(self.work.root))
        code, result = self.cli("cycle", "provisional", *arguments, "--evidence", self.brief)
        self.assertEqual(code, 0, result)
        self.answers("L1")
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            self.preflight()
        next_step = self.resume()["next"]
        self.assertIn(OUTDATED, next_step)
        self.assertNotIn("independent review of the provisional brief", next_step)
        self.assertNotIn("provisionalEvidence", self.assess())
        state = self.resume()
        self.assertEqual(state["phase"], "meeting")
        self.assertIn("Verify the bound meeting pack", state["next"])
        self.assertNotIn(OUTDATED, state["next"])
        self.pack()
        deliver_review(self.work)
        self.save()

    def test_recorded_question_limit_stays_valid(self):
        self.assess()
        for _ in range(8):
            question = wb.add_item_with_rules(self.work, "Q", {
                "topic": "TOP-business", "depthLevel": "L0", "title": "Scope?", "whyItMatters": "Scope.",
                "forward": forward("Yes", "Partly", "No"),
                "verifyWith": {"stakeholderRole": "Owner", "targetMeeting": "Next"}})["id"]
            wb.mark_asked(self.work, question, True)
            wb.apply_answer(self.work, question, 1, None, PERSON)
        wb.stop_clarification(self.work, "cap-reached", PERSON)
        self.answers("L1")
        self.assess()
        self.pack()
        deliver_review(self.work)
        self.assertEqual(self.save()["clarification"]["stopReason"], "cap-reached")

    def test_first_decision_point_needs_the_current_handoff(self):
        self.answers("L1")
        self.assertEqual(self.assess()["mode"], "follow-up")
        for topic in self.core:
            wb.set_depth(self.work, topic, "L2", None, self.given[:1], None)
        self.entry()
        self.assertEqual(wb.select_mode(self.work)["mode"], "candidate-design")
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            self.preflight()
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            wb.add_item_with_rules(self.work, "DP", {"title": "Hosting"})
        self.entry()
        self.assertFalse(self.work.items("DP"))
        self.assertEqual(self.assess()["mode"], "candidate-design")
        self.preflight()
        self.decision()
        self.preflight()

    def test_first_decision_point_needs_a_recorded_handoff(self):
        self.answers("L1", "L2")
        decision = self.decision_item()
        with self.assertRaisesRegex(wb.WorkbenchError, "run `assess --root <work> --handoff`"):
            wb.add_item_with_rules(self.work, "DP", decision)
        self.assertFalse(self.work.items("DP"))
        self.assertEqual(self.assess()["mode"], "candidate-design")
        wb.add_item_with_rules(self.work, "DP", decision)
        self.preflight()

    def test_first_decision_point_needs_current_l2_coverage(self):
        self.answers("L1", "L2")
        saved = self.assess()
        self.assertEqual(saved["mode"], "candidate-design")
        wb.set_depth(self.work, "TOP-business", "L1", None, self.given[:1], None)
        assessment = wb.select_mode(self.work)
        self.assertEqual((assessment["mode"], assessment["sparse"]), ("follow-up", False))
        decision = self.decision_item()
        with self.assertRaisesRegex(wb.WorkbenchError, "first design needs L2 core coverage"):
            wb.add_item_with_rules(self.work, "DP", decision)
        self.assertFalse(self.work.items("DP"))
        self.assertEqual(self.assess(), saved)
        wb.set_depth(self.work, "TOP-business", "L2", None, self.given[:1], None)
        wb.add_item_with_rules(self.work, "DP", decision)
        self.preflight()

    def test_repeated_handoff_keeps_a_current_snapshot(self):
        self.answers("L1", "L2")
        before = self.assess()
        self.assertEqual(self.assess(), before)
        self.decision()
        code, result = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertNotEqual(code, 0)
        self.assertIn("created decision points", str(result))
        self.assertEqual(self.entry(), before)

    def test_repeated_handoff_can_project_a_different_mode_without_saving_it(self):
        self.answers("L1")
        for topic in self.core:
            if topic not in ("TOP-business", "TOP-users", "TOP-scope"):
                wb.set_depth(self.work, topic, "L0", None, self.given[:1], None)
        saved = self.assess()
        self.assertEqual((saved["mode"], saved["sparse"]), ("discovery", False))
        for topic in self.core:
            wb.set_depth(self.work, topic, "L1", None, self.given[:1], None)
        code, result = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["mode"], "follow-up")
        self.assertEqual(self.entry(), saved)

    def test_withdrawn_evidence_returns_the_cycle_to_discovery(self):
        self.answers("L1")
        self.assertFalse(self.assess()["sparse"])
        self.withdraw()
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            self.preflight()
        with self.assertRaisesRegex(wb.WorkbenchError, OUTDATED):
            wb.add_item_with_rules(self.work, "DP", {"title": "Hosting"})
        entry = self.assess()
        self.assertEqual((entry["mode"], entry["sparse"]), ("discovery", True))
        with self.assertRaisesRegex(wb.WorkbenchError, "sparse context: collect current evidence"):
            wb.add_item_with_rules(self.work, "DP", {"title": "Hosting"})
        self.assertFalse(self.work.items("DP"))
        self.pack()
        deliver_review(self.work)
        self.save()

    def test_decision_points_need_the_evidence_they_were_based_on(self):
        self.answers("L1", "L2")
        self.assess()
        self.decision()
        self.preflight()
        self.withdraw()
        with self.assertRaisesRegex(wb.WorkbenchError, "restore current evidence, or discard the cycle"):
            self.preflight()
        self.assertNotEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.withdraw("current")
        self.preflight()

    def test_resume_names_the_refresh_first(self):
        self.assess()
        self.answers("L1")
        next_step = self.resume()["next"]
        self.assertIn(OUTDATED, next_step)
        self.assertNotIn("do not repeat discovery or the handoff", next_step)
        self.assertIn("`cycle start --resume` again", next_step)
        self.assess()
        self.assertNotIn(OUTDATED, self.resume()["next"])

    def test_a_successful_retry_settles_a_failed_result(self):
        self.assess()
        self.pack()
        failed = self.record_result("arch-context", "failed")
        self.assertIn("arch-context", " ".join(self.problems()))
        self.record_result("arch-visualize", "ok")
        self.assertIn("arch-context", " ".join(self.problems()))
        self.assertNotIn(failed, " ".join(self.lint()["warnings"]))
        self.record_result("arch-context", "blocked")
        self.assertIn("arch-context is blocked", " ".join(self.problems()))
        self.record_result("arch-context", "ok")
        self.assertEqual(self.problems(), [])
        self.assertEqual(len([w for w in self.lint()["warnings"] if failed in w]), 1)
        deliver_review(self.work)
        self.assertEqual([run["result"] for run in self.save()["skillsRun"]], ["failed", "ok", "blocked", "ok", "ok"])
        self.assertEqual(wb.read_json(self.project.path(failed))["status"], "failed")

    def test_a_failed_review_can_be_retried_in_every_round(self):
        self.assess()
        self.pack()
        for number in (1, 2, 3):
            with self.subTest(round=number):
                self.record_result("arch-review", "failed")
                self.assertIn("arch-review", " ".join(self.problems()))
                if number == 3:
                    self.record_result("arch-context", "failed")
                    with self.assertRaises(wb.WorkbenchError):
                        deliver_review(self.work)
                    self.record_result("arch-context", "ok")
                self.assertEqual(deliver_review(self.work)["iteration"], number)
                self.assertEqual(self.problems(), [])
        self.assertEqual(self.save()["reviewIterations"], 3)

    def test_a_failed_review_outcome_does_not_spend_a_round(self):
        self.assess()
        self.pack()
        past = {}
        for number in (1, 2, 3):
            with self.subTest(round=number):
                read_all(self.work)
                partial = wb.write_review(self.work, "full", "abandoned attempt", wb.VERSION)
                self.assertEqual(partial["iteration"], number)
                self.record_result("arch-review", "failed")
                with self.assertRaises(wb.WorkbenchError) as refused:
                    wb.summarize_cycle(self.project, self.work)
                self.assertIn("the latest result of arch-review is failed", str(refused.exception.details))
                if number == 2:
                    report = self.work.path("11-Cycle-History/C001/reviews/1/review-report.md")
                    wb.write_text(report, "Changed report")
                    with self.assertRaisesRegex(wb.WorkbenchError, "handoff receipt for round 1"):
                        wb.write_review(self.work, "full", None, wb.VERSION)
                    report.write_bytes(past[report])
                result = deliver_review(self.work)
                self.assertEqual(result["iteration"], number)
                self.assertEqual([r["trigger"] for r in result["priorReviews"]], [None] * (number - 1))
                for path, content in past.items():
                    self.assertEqual(path.read_bytes(), content)
                folder = self.work.path(f"11-Cycle-History/C001/reviews/{number}")
                past.update((path, path.read_bytes()) for path in folder.iterdir())
        with self.assertRaisesRegex(wb.WorkbenchError, "already used 3 review iterations"):
            deliver_review(self.work)
        self.assertEqual(self.save()["reviewIterations"], 3)

    def test_an_interrupted_archive_does_not_spend_the_final_review(self):
        self.assess()
        self.pack()
        for _ in range(2):
            deliver_review(self.work)
        history = self.work.path("11-Cycle-History/C001")
        past = {path: path.read_bytes() for folder in ("reviews", "envelopes")
                for path in (history / folder).rglob("*") if path.is_file()}
        self.fail_final_review_archive()
        with self.assertRaises(wb.WorkbenchError) as refused:
            wb.commit_cycle(self.project, self.work, PERSON)
        self.assertIn("the latest result of arch-review is failed", str(refused.exception.details))
        retry = deliver_review(self.work)
        self.assertEqual((retry["iteration"], retry["scope"]), (3, "full"))
        for path, content in past.items():
            self.assertEqual(path.read_bytes(), content)
        with self.assertRaisesRegex(wb.WorkbenchError, "already used 3 review iterations"):
            deliver_review(self.work)
        self.assertEqual(self.save()["reviewIterations"], 3)

    def test_a_saved_receipt_counts_even_if_the_cycle_update_failed(self):
        self.assess()
        self.pack()
        for _ in range(2):
            deliver_review(self.work)
        with patch.object(self.work, "save_cycle_record", side_effect=OSError("interrupted cycle update")):
            with self.assertRaisesRegex(OSError, "interrupted cycle update"):
                deliver_review(self.work, prepare=False)
        self.record_result("arch-review", "failed")
        self.assertEqual(self.entry()["reviewIterations"], 2)
        with self.assertRaisesRegex(wb.WorkbenchError, "already used 3 review iterations"):
            wb.write_review(self.work, "affected", None, wb.VERSION)

    def test_results_count_in_the_order_of_their_numbers(self):
        self.assess()
        self.pack()
        folder = self.work.path("11-Cycle-History/C001/envelopes")
        for older, latest in (("failed", "ok"), ("ok", "failed")):
            with self.subTest(latest=latest):
                shutil.rmtree(folder, ignore_errors=True)
                filler = self.work.path(self.record_result("arch-visualize", "ok"))
                for number in range(2, 99):
                    shutil.copyfile(filler, folder / f"{number:02d}-arch-visualize.json")
                self.assertIn("/99-", self.record_result("arch-context", older))
                last = self.record_result("arch-context", latest)
                self.assertIn("/100-", last)
                found = " ".join(self.problems())
                self.assertEqual(found.count(f"{last}: the latest result of arch-context is failed"),
                                 int(latest == "failed"), found)
                self.assertEqual("the latest result" in found, latest == "failed", found)
        (folder / "99-arch-context.json").unlink()
        (folder / "100-arch-context.json").unlink()
        for number in (1, 2):
            self.assertEqual(deliver_review(self.work)["iteration"], number)
        self.assertTrue((folder / "100-arch-review.json").is_file())
        self.assertEqual(self.save()["reviewIterations"], 2)

    def test_a_draft_with_a_failed_review_is_ready_for_the_retry(self):
        self.assess()
        self.pack()
        deliver_review(self.work)
        deliver_review(self.work)
        self.fail_final_review_archive()
        drafts = [self.tmp / "review-failed", self.tmp / "other-failed"]
        shutil.copytree(self.work.root, drafts[0])
        with self.assertRaises(wb.WorkbenchError) as refused:
            wb.commit_cycle(self.project, self.work, PERSON)
        self.assertIn("the latest result of arch-review is failed", f"{refused.exception} {refused.exception.details}")
        self.record_result("arch-context", "failed")
        shutil.copytree(self.work.root, drafts[1])
        wb.discard_cycle(self.project, self.work, PERSON)
        stage = ["--work", str(self.tmp / "staged")]
        for draft, action, options, expected in (
                (drafts[0], "preflight", ["--before-review"], True), (drafts[0], "preflight", [], False),
                (drafts[1], "preflight", ["--before-review"], False), (drafts[1], "stage", stage, False),
                (drafts[0], "stage", stage, True)):
            with self.subTest(draft=draft.name, action=action, options=options):
                code, result = self.cli("cycle", action, "--record", str(self.root), "--draft", str(draft),
                                        "--user", PERSON, *options)
                self.assertEqual(code == 0, expected, result)
        staged = wb.Project(self.tmp / "staged")
        self.assertEqual(deliver_review(staged)["iteration"], 3)

    def test_a_lost_empty_folder_does_not_stop_the_cycle(self):
        for tree in (self.root, self.work.root):
            for folder in ("01-Evidence/snapshots", "04-Diagrams/src", "04-Diagrams/rendered", "09-Meeting-Packs"):
                (tree / folder).rmdir()
        self.assertEqual(self.problems(), [])
        self.assess()
        self.pack()
        deliver_review(self.work)
        self.save()
        shutil.rmtree(self.work.root / "02-Requirements")
        self.assertIn("02-Requirements/: missing folder", " ".join(self.problems()))

    def test_the_tool_sets_when_an_item_was_created(self):
        self.assess()
        self.pack()
        for hours in (-24, 1):
            before = wb.iso(wb.now_utc())
            risk = wb.add_item_with_rules(self.work, "RSK", {
                "title": "Queue", "statement": "The queue may grow.", "description": "The queue may grow.",
                "severity": "low", "likelihood": "low", "impact": "low", "owner": "Owner", "status": "open", "now": None,
                "createdAt": wb.iso(wb.now_utc() + dt.timedelta(hours=hours)), "createdCycle": "C009"})["id"]
            item = self.work.item(risk)
            self.assertTrue(before <= item["createdAt"] <= wb.iso(wb.now_utc()), item["createdAt"])
            self.assertEqual(item["createdCycle"], "C001")
        deliver_review(self.work)
        self.save()
