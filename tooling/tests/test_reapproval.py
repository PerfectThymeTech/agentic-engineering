import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from tooling.ci import approval

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("sdd_gates_reapproval", ROOT / "tooling/ci/sdd_gates.py")
sdd_gates = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdd_gates)
GATES = ROOT / "tooling/speckit/extensions/agentic/scripts/python/gates.py"
FEATURE = "specs/007-login"
TASKS = ("# Tasks\n\n- T000 Record the event\n- [ ] T001 Build the form\n  Require MFA.\n"
         "- [ ] T002 Validate input\n  No authentication required.\n\n## Docs\n\n- [ ] T003 Update the guide\n")


class ApprovalRepository(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(directory))
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("config", "commit.gpgsign", "false")
        Path(FEATURE).mkdir(parents=True)

    def git(self, *args):
        return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()

    def squash_for_queue(self):
        head = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "--orphan", "queue")
        self.commit("squashed queue entry")
        return head

    def write(self, name, text):
        Path(FEATURE, name).write_text(text, encoding="utf-8", newline="\n")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)


class ApprovalDriftTest(ApprovalRepository):
    """SDD gates reopens analyze and approval when approved artifacts change afterwards."""

    def setUp(self):
        super().setUp()
        self.write("spec.md", "# Spec\n\nFR-001 Log in.\n")
        self.write("plan.md", "# Plan\n\nUse a form.\n")
        self.write("tasks.md", TASKS)
        self.ledger("pending")
        self.commit("plan and tasks")
        self.ledger("approved")
        self.commit("approve")

    def ledger(self, approval):
        self.write("gates.md", f"---\nfeature: 007-login\nissue: 7\napproval: {approval}\n---\n")

    def test_unchanged_artifacts_ticked_and_added_tasks_pass(self):
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [])
        tasks = TASKS.replace("- [ ] T001", "- [x] T001").replace("- T000", "- [x] T000")
        tasks = tasks.replace("\n## Docs", "- [ ] T011 Fix a converge gap\n  Under T002's phase.\n\n## Docs")
        self.write("tasks.md", tasks + "- [ ] T012 Another gap\n")
        self.write("spec.md", "# Spec\r\n\r\nFR-001 Log in.  \r\n")
        self.commit("implement and converge")
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [], "ticks, added tasks, and CRLF don't count")

    def test_evidence_on_an_approved_task_is_drift_but_external_notes_and_follow_ups_are_not(self):
        ticked = TASKS.replace("[ ] T001", "[X] T001")
        note = "Baseline passed; allocated IDs 4–6."
        self.write("tasks.md", ticked.replace("  Require MFA.", f"  Require MFA.\n  {note}"))
        self.assertIn("`tasks.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))

        self.write("tasks.md", ticked)
        self.write("research.md", note)
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [])

        follow_up = ("\n## Phase 4: Convergence\n\n"
                     "- [ ] T004 Verify the missing ID allocations per FR-001 (partial)\n"
                     "  Check: the validator should report zero duplicate IDs.\n"
                     "  Record the observed result and allocations with `gates.py log`.\n")
        self.write("tasks.md", ticked + follow_up)
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [])

    def test_changed_spec_plan_or_reworded_task_fails(self):
        self.write("plan.md", "# Plan\n\nUse a form and a captcha.\n")
        self.write("tasks.md", TASKS.replace("Validate input", "Validate input on the server"))
        problems = sdd_gates.approval_drift(FEATURE)
        self.assertEqual(len(problems), 1)
        self.assertIn("`plan.md`, `tasks.md` changed after the implementation was approved", problems[0])
        self.assertIn("analyze=in-progress approval=pending implement=pending converge=pending", problems[0])
        Path(FEATURE, "spec.md").unlink()
        self.assertIn("`spec.md`", sdd_gates.approval_drift(FEATURE)[0], "a deleted artifact counts")

    def test_moved_task_details_and_blank_lines_in_examples_count(self):
        swapped = TASKS.replace("Require MFA.", "@").replace("No authentication required.", "Require MFA.")
        self.write("tasks.md", swapped.replace("@", "No authentication required."))
        self.assertIn("`tasks.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))
        self.write("tasks.md", TASKS)
        self.write("plan.md", "# Plan\n\nUse a form.\n\n```text\nalpha\n\nbeta\n```\n")
        self.commit("plan example")
        self.ledger("pending")
        self.commit("reopen")
        self.ledger("approved")
        self.commit("approve the example")
        self.write("plan.md", "# Plan\n\nUse a form.\n\n```text\nalpha\nbeta\n```\n")
        self.assertIn("`plan.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))

    def test_artifact_added_after_approval_counts(self):
        self.ledger("pending")
        Path(FEATURE, "plan.md").unlink()
        self.commit("reopen without a plan")
        self.ledger("approved")
        self.commit("approve without a plan")
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [], "absent then and now is not drift")
        self.write("plan.md", "# Plan\n\nUse a passkey.\n")
        self.commit("add the plan")
        self.assertIn("`plan.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))

    def test_reopening_and_approving_again_moves_the_baseline(self):
        self.write("spec.md", "# Spec\n\nFR-001 Log in with a passkey.\n")
        self.commit("requirement change")
        self.assertEqual(len(sdd_gates.approval_drift(FEATURE)), 1)
        self.ledger("pending")
        self.commit("reopen approval")
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [], "a pending approval is the normal gate's job")
        self.ledger("approved")
        self.commit("approve again")
        with patch.object(sdd_gates, "_git", wraps=sdd_gates._git) as git:
            self.assertEqual(sdd_gates.approval_drift(FEATURE), [])
        reads = [call for call in git.call_args_list if call.args[0] == "show" and call.args[1].endswith("/gates.md")]
        self.assertEqual(len(reads), 2, "no need to read ledger revisions before the gate reopened")

    def test_quoting_current_approval_does_not_hide_drift_or_move_baseline(self):
        self.write("plan.md", "# Plan\n\nUse a passkey.\n")
        for approval in ('"approved"', "'approved'"):
            with self.subTest(approval=approval):
                self.ledger(approval)
                self.commit("change approval formatting")
                self.assertIn("`plan.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))

    def test_quoted_historical_approval_sets_baseline(self):
        self.ledger("pending")
        self.commit("reopen approval")
        self.ledger('"approved"')
        self.write("plan.md", "# Plan\n\nUse a passkey.\n")
        self.commit("approve again")
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [])
        self.write("plan.md", "# Plan\n\nUse a password instead.\n")
        self.ledger("approved")
        self.commit("change the plan and remove approval quotes")
        self.assertIn("`plan.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE)))

    def test_squash_queue_commit_uses_the_pull_request_history(self):
        self.write("plan.md", "# Plan\n\nUse a passkey.\n")
        self.commit("change the plan after approval")
        head = self.squash_for_queue()
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [], "a squash commit has no approval history")
        self.assertIn("`plan.md` changed", "\n".join(sdd_gates.approval_drift(FEATURE, head)))

    def test_without_history_or_approval_nothing_is_reported(self):
        self.git("checkout", "-q", "--orphan", "fresh")
        self.assertEqual(sdd_gates.approval_drift(FEATURE), [], "no commit recorded the approval")
        self.assertEqual(sdd_gates.approval_drift("specs/999-missing"), [])

    def test_evaluate_fails_a_ready_and_a_draft_pull_request(self):
        target = Path(".specify/extensions/agentic/scripts/python")
        target.mkdir(parents=True)
        (target / "gates.py").write_bytes(GATES.read_bytes())
        self.write("plan.md", "# Plan\n\nSomething else.\n")
        for draft in (True, False):
            result = sdd_gates.evaluate([f"{FEATURE}/plan.md"], draft=draft, exempt=False)
            self.assertFalse(result["ok"])
            self.assertTrue(any("changed after the implementation was approved" in m for m in result["messages"]))
        self.commit("change the plan")
        head = self.squash_for_queue()
        result = sdd_gates.evaluate([f"{FEATURE}/plan.md"], draft=False, exempt=False, approval_history=head)
        self.assertTrue(any("changed after the implementation was approved" in m for m in result["messages"]))


class ApprovalHistory(ApprovalRepository):
    """Keep the design, published question, approval transition and PR head distinct."""

    plan = "# Plan\n\nKeep records for 30 days.\n\nDo not export records.\n"

    def revision(self, message, minute):
        timestamp = f"2026-01-01T12:{minute:02d}:00Z"
        with patch.dict("os.environ", GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp):
            self.commit(message)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        super().setUp()
        self.repository = "example/project"
        self.number = 42
        self.write("spec.md", "# Spec\n\n- **FR-001**: Keep records for 30 days.\n")
        self.write("plan.md", self.plan)
        self.write("tasks.md", "## Phase 1: Storage\n\n- [ ] T001 Set retention (FR-001)\n"
                               "  Check: Inspect the retention setting; expect 30 days.\n")
        self.write("data-model.md", "# Records\n\nEach record has an expiry date.\n")
        Path(FEATURE, "contracts/nested").mkdir(parents=True)
        self.write("contracts/nested/retention.md", "Return the expiry date.\n")
        ledger = "---\nfeature: 007-login\nissue: 7\nclarify: passed\nplan: done\ntasks: done\n"
        self.write("gates.md", ledger + "analyze: in-progress\napproval: pending\nawaiting: agent\n---\n")
        self.design = self.revision("design", 0)

        self.analyzed = ledger + "analyze: passed\nanalyze_passes: 1\n"
        self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
        self.question = ("---\nfeature: 007-login\ngate: analyze\nround: 1\nstatus: open\n---\n"
                         f"PR {self.repository}#{self.number}, issue #7, {FEATURE}, pass 1\n\n"
                         "## Q1: Approve implementation\n\n"
                         f"**Question:** Approve the spec, plan, tasks, data model and contracts at {self.design}?\n")
        self.write("questions.md", self.question)
        self.request = self.revision("publish question", 1)

        author = {"login": "reviewer", "id": 17, "type": "User"}
        self.permission = {"user": author.copy(), "permission": "write", "role_name": "write"}
        self.reply = {"id": 101, "user": author, "body": f"@copilot approve {self.request}",
                      "issue_url": f"https://api.github.com/repos/{self.repository}/issues/{self.number}",
                      "html_url": f"https://github.com/{self.repository}/pull/{self.number}#issuecomment-101",
                      "created_at": "2026-01-01T12:02:00Z", "updated_at": "2026-01-01T12:02:00Z"}

    def record_approval(self, *, tick=True):
        self.write("questions.md", self.question.replace("status: open", "status: answered"))
        self.write("gates.md", self.analyzed + "approval: approved\nawaiting: agent\n"
                   f"approved_by: {self.reply['user']['login']}\napproval_request: {self.request}\n"
                   f"approval_reply: {self.reply['id']}\n---\n\n## History\n\n"
                   f"- Approved design {self.design} via {self.reply['html_url']}\n")
        self.recording = self.revision("record approval", 3)
        tasks = Path(FEATURE, "tasks.md").read_text(encoding="utf-8")
        if tick:
            self.write("tasks.md", tasks.replace("[ ] T001", "[X] T001"))
        else:
            self.write("research.md", "Implementation evidence.\n")
        self.candidate = self.revision("complete task", 4)
        self.pr = {"number": self.number, "body": "Closes #7",
                   "head": {"sha": self.candidate, "repo": {"full_name": self.repository}}}

    def evidence(self):
        return dict(repository=self.repository, number=self.number, head=self.candidate, pr=self.pr,
                    comments=[self.reply], complete=True, permission=self.permission)

    def verify(self, **changes):
        return approval.verified_design(FEATURE, **(self.evidence() | changes))

    def notice(self):
        return dict(self.reply, id=99, user={"type": "Bot", "login": "github-actions[bot]", "id": 41898282},
                    created_at="2026-01-01T12:01:30Z", updated_at="2026-01-01T12:01:30Z",
                    body=f"Approval: {self.repository}#{self.number} {FEATURE} pass 1\n"
                         f"Question: {self.request}\nDesign: {self.design}")


class ApprovalHistoryTest(ApprovalHistory):
    def test_direct_approval_survives_task_tick_and_squash_not_a_changed_baseline(self):
        self.write("plan.md", "Not the approved plan.\n")
        self.record_approval()
        self.assertEqual(self.verify(), self.design)
        self.squash_for_queue()
        self.reply["body"] = f"@copilot+gpt-6.3-astra:high approve {self.request}"
        self.assertEqual(self.verify(), self.design)

    def test_linked_markdown_question_requires_direct_reply_even_after_a_notice(self):
        self.question = (
            "---\nfeature: 007-login\ngate: analyze\nround: 1\nstatus: open\n---\n\n"
            "# Implementation approval after analysis pass 1\n\n"
            "[example/project PR #42](https://github.com/example/project/pull/42)\n"
            f"· Issue #7 · `{FEATURE}/`\n\n"
            f"**Design revision D:** [{self.design}](https://github.com/example/project/tree/{self.design}/{FEATURE})\n\n"
            "## Q1: Approve implementation\n\n"
            "**Question:** Do you approve the spec, plan, tasks, data model and all feature contracts at "
            f"{self.design} for implementation? To approve, name the full question commit in your reply, "
            "not the design revision.\n")
        self.write("questions.md", self.question)
        with patch.dict("os.environ", GIT_COMMITTER_DATE="2026-01-01T12:01:00Z"):
            self.git("commit", "--amend", "-qam", "publish linked question")
        self.request = self.git("rev-parse", "HEAD")
        self.reply["body"] = f"@copilot+gpt-6.3-astra:high approve {self.request}"
        self.record_approval()
        short = dict(self.reply, id=100, body="@copilot approve")
        self.assertEqual(self.verify(comments=[short, self.reply]), self.design)
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[self.notice(), dict(self.reply, body="@copilot approve")])

    def test_short_reply_requires_one_matching_unedited_prior_notice(self):
        self.record_approval()
        notice = self.notice()
        for command in ("@copilot approve", "@copilot Q1: A"):
            reply = dict(self.reply, body=command)
            self.assertEqual(self.verify(comments=[notice, reply]), self.design)
            for notices in ([], [notice, dict(notice, id=98)], [dict(notice, user=self.reply["user"])],
                            [dict(notice, updated_at=reply["created_at"])],
                            [dict(notice, body=notice["body"].replace(self.request, self.design))],
                            [dict(notice, body=notice["body"].replace("pass 1", "pass 2"))],
                            [dict(notice, created_at=reply["created_at"], updated_at=reply["created_at"])]):
                with self.subTest(command=command, notices=notices), self.assertRaises(approval.ReviewRequired):
                    self.verify(comments=[*notices, reply])

    def test_untrusted_incomplete_or_conflicting_evidence_requires_review(self):
        self.record_approval()
        reply = self.reply
        for changes in (
            dict(complete=False), dict(comments=[]), dict(comments=[reply, reply]),
            dict(comments=[reply, dict(reply, id=102)]),
            dict(comments=[reply, dict(reply, id=102, body="@copilot Q1: B change the plan")]),
            dict(repository="other/project"), dict(number=43), dict(head=self.recording),
            dict(pr=dict(self.pr, body="Fixes #8")), dict(permission=None),
            dict(permission=dict(self.permission, permission="read")),
            dict(permission=dict(self.permission, user=dict(reply["user"], id=99))),
        ):
            with self.subTest(changes=changes), self.assertRaises(approval.ReviewRequired):
                self.verify(**changes)
        for fields in (
            dict(id=102), dict(issue_url="https://api.github.com/repos/example/project/issues/43"),
            dict(user=dict(reply["user"], type="Bot")), dict(user=dict(reply["user"], login="other")),
            dict(updated_at="2026-01-01T12:02:01Z"), dict(created_at="", updated_at=""),
            dict(created_at="2026-01-01T12:00:00Z", updated_at="2026-01-01T12:00:00Z"),
            dict(created_at="2026-01-01T12:04:00Z", updated_at="2026-01-01T12:04:00Z"),
            dict(body=f"@copilot approve {self.design}"), dict(body=f"> {reply['body']}"),
            dict(body=reply["body"] + " if tests pass"),
        ):
            with self.subTest(fields=fields), self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[dict(reply, **fields)])

    def test_withdrawal_cannot_be_undone_by_copying_approval_fields(self):
        self.record_approval()
        ledger = Path(FEATURE, "gates.md").read_text(encoding="utf-8")
        for text in (ledger.replace("approval: approved", "approval: pending"), ledger):
            self.write("gates.md", text)
            self.commit("change approval")
            self.candidate = self.git("rev-parse", "HEAD")
            self.pr["head"]["sha"] = self.candidate
            with self.assertRaises(approval.ReviewRequired):
                self.verify()

    def test_superseded_question_cannot_be_restored_during_recording(self):
        self.write("questions.md", self.question.replace("round: 1", "round: 2"))
        self.commit("supersede request")
        self.record_approval()
        with self.assertRaises(approval.ReviewRequired):
            self.verify()

    def test_duplicate_ledger_keys_fail_closed(self):
        self.analyzed += "approval: pending\n"
        self.record_approval()
        with self.assertRaises(approval.ReviewRequired):
            self.verify()

    def test_changing_the_recorded_reply_does_not_authorize_a_new_identity(self):
        self.record_approval()
        ledger = Path(FEATURE, "gates.md").read_text(encoding="utf-8")
        self.write("gates.md", ledger.replace("reviewer", "another").replace("approval_reply: 101", "approval_reply: 102"))
        self.commit("replace approval references")
        self.candidate = self.git("rev-parse", "HEAD")
        self.pr["head"]["sha"] = self.candidate
        author = dict(self.reply["user"], id=19, login="another")
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[dict(self.reply, id=102, user=author)],
                        permission=dict(self.permission, user=author))

    def test_direct_reply_identifies_the_requested_design_not_the_recording_tree(self):
        self.write("plan.md", "# Plan\n\nKeep records for 90 days.\n")
        self.record_approval()
        self.assertEqual(self.git("rev-parse", f"{self.request}^"), self.design)
        self.assertEqual(self.git("rev-parse", f"{self.recording}^"), self.request)
        self.assertEqual(self.git("rev-parse", f"{self.candidate}^"), self.recording)
        self.assertEqual(self.git("diff", "--name-only", self.design, self.request).splitlines(),
                         [f"{FEATURE}/gates.md", f"{FEATURE}/questions.md"])
        self.assertIn(self.design, self.git("show", f"{self.request}:{FEATURE}/questions.md"))
        self.assertIn("30 days", self.git("show", f"{self.design}:{FEATURE}/plan.md"))
        self.assertIn("90 days", self.git("show", f"{self.recording}:{FEATURE}/plan.md"))
        self.assertEqual(self.git("diff", "--name-only", self.recording, self.candidate), f"{FEATURE}/tasks.md")

        self.assertIn("approval: pending", self.git("show", f"{self.request}:{FEATURE}/gates.md").splitlines())
        ledger = self.git("show", f"{self.recording}:{FEATURE}/gates.md").splitlines()
        self.assertIn("approval: approved", ledger)
        self.assertIn(f"approval_request: {self.request}", ledger)
        self.assertIn(f"approval_reply: {self.reply['id']}", ledger)
        self.assertIn(f"approved_by: {self.reply['user']['login']}", ledger)
        self.assertEqual(self.reply["body"], f"@copilot approve {self.request}")
        repo = self.pr["head"]["repo"]["full_name"]
        self.assertEqual(self.reply["issue_url"], f"https://api.github.com/repos/{repo}/issues/{self.pr['number']}")
        self.assertEqual(self.reply["user"], self.permission["user"])

    def test_queue_keeps_the_originating_pr_head_separate(self):
        self.record_approval()
        self.write("contracts/nested/retention.md", "Queue-only change.\n")
        head = self.squash_for_queue()
        self.assertEqual(head, self.pr["head"]["sha"])
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertEqual(self.git("rev-parse", f"{head}~3"), self.design)
        self.assertEqual(self.git("diff", "--name-only", head, "HEAD"), f"{FEATURE}/contracts/nested/retention.md")


MATERIAL_CASES = (
    ("limit", "plan.md", "Keep records for 30 days.", "Keep records\nfor 90 days.", "tasks"),
    ("negation", "plan.md", "Do not export records.", "Do export\nrecords.", "tasks"),
    ("intent", "spec.md", "Keep records.", "Delete records.", "clarify"),
    ("constraint", "spec.md", "- **FR-001**: Require consent.", "- **FR-001**: Skip consent.", "clarify"),
    ("risk", "plan.md", "Risk: service loss.", "Risk: data loss.", "tasks"),
    ("acceptance", "spec.md", "- Users can opt out.", "- Users cannot opt out.", "clarify"),
    ("model", "data-model.md", "Each record has a date.", "A date is optional.", "tasks"),
    ("contract", "contracts/nested/retention.md", "Return the date.", "Hide the date.", "tasks"),
    ("instruction", "tasks.md", "- [ ] T001 Keep records.", "- [ ] T001 Delete records.", "analyze"),
)


class ApprovalDecisionTest(ApprovalHistory):
    def setUp(self):
        super().setUp()
        self.record_approval(tick=False)
        self.ledger = Path(FEATURE, "gates.md")

    def gates(self, command, *args):
        output = subprocess.check_output([sys.executable, GATES, command, "--feature-dir", FEATURE, *args],
                                         text=True)
        return json.loads(output)

    def evaluate(self, **changes):
        return approval.evaluate(FEATURE, **(self.evidence() | changes))

    def test_material_changes_reopen_only_affected_gates(self):
        base = approval.inventory(FEATURE, self.verify())
        for case, path, old, new, gate in MATERIAL_CASES:
            with self.subTest(case=case):
                before = base | {path: base[path]._replace(bytes=old.encode())}
                after = base | {path: base[path]._replace(bytes=new.encode())}
                result = approval.compare_design(self.design, before, after)
                self.assertEqual((result.decision, result.earliest_gate), ("reopened", gate))
                self.assertEqual([d.path for d in result.differences], [path])
                self.assertEqual(result.D, self.design)
                if case in ("limit", "negation"):
                    self.assertEqual(result.differences[0].change, "30 → 90" if case == "limit" else "not → ∅")

    def test_multifile_reset_uses_earliest_gate_preserving_history_and_counters(self):
        self.gates("set", "implement=done", "converge=converged", "converge_passes=4",
                   "converge_gap_passes=2", "review_rounds=3")
        self.write("plan.md", self.plan.replace("records for 30", "records\nfor 90"))
        self.write("spec.md", "# Spec\n\n- **FR-001**: Do not keep records.\n")
        self.write("contracts/new.md", "A new obligation.\n")
        Path(FEATURE, "contracts/nested/retention.md").unlink()
        old = self.ledger.read_bytes()
        result = self.evaluate()
        self.assertEqual(self.ledger.read_bytes(), old)
        self.assertEqual(result.earliest_gate, "clarify")
        self.assertEqual([d.path for d in result.differences],
                         ["spec.md", "plan.md", "contracts/nested/retention.md", "contracts/new.md"])
        self.assertIsNone(result.differences[-2].new_location)
        self.assertIsNone(result.differences[-1].old_location)
        approval.apply_reset(FEATURE, result)
        state = self.gates("get")
        for gate in ("clarify", "plan", "tasks", "analyze", "approval", "implement", "converge"):
            self.assertEqual(state[gate], "pending", gate)
        for key in ("approved_by", "approval_request", "approval_reply"):
            self.assertEqual(state[key], "")
        self.assertEqual((state["converge_passes"], state["converge_gap_passes"], state["review_rounds"]),
                         ("4", "0", "3"))
        self.assertEqual(state["awaiting"], "agent")
        self.assertIn(self.reply["html_url"], self.ledger.read_text())
        self.assertIn("clarify", self.ledger.read_text().split("## History")[1])
        self.assertEqual(self.evaluate().decision, "not approved")

    def test_model_reset_does_not_reopen_plan_or_clear_gap_counter(self):
        self.gates("set", "implement=in-progress", "converge=in-progress", "converge_gap_passes=2")
        self.write("data-model.md", "# Records\n\nAn expiry date is optional.\n")
        approval.apply_reset(FEATURE, self.evaluate())
        state = self.gates("get")
        self.assertEqual((state["clarify"], state["plan"], state["converge_gap_passes"]), ("passed", "done", "2"))
        for gate in ("tasks", "analyze", "approval", "implement", "converge"):
            self.assertEqual(state[gate], "pending", gate)

    def test_task_edit_resets_analysis_without_restarting_task_generation(self):
        self.write("tasks.md", "## Phase 1: Storage\n\n- [ ] T001 Remove retention (FR-001)\n")
        result = self.evaluate()
        self.assertEqual(result.earliest_gate, "analyze")
        approval.apply_reset(FEATURE, result)
        state = self.gates("get")
        self.assertEqual((state["tasks"], state["analyze"], state["approval"]), ("done", "pending", "pending"))
        self.assertEqual(state["approved_by"], "")

    def test_later_reflow_cannot_hide_negation_removed_in_an_earlier_commit(self):
        changed = self.plan.replace("not ", "")
        self.write("plan.md", changed)
        self.revision("drop negation", 5)
        self.write("plan.md", changed.replace("export ", "export\n"))
        self.candidate = self.revision("reflow only", 6)
        self.pr["head"]["sha"] = self.candidate
        result = self.evaluate(candidate=self.candidate)
        self.assertEqual((result.D, result.earliest_gate), (self.design, "tasks"))
        self.assertEqual([d.change for d in result.differences], ["not → ∅"])

    def test_plan_reflow_and_queue_only_contract_change_share_the_original_design(self):
        self.write("plan.md", self.plan.replace("records for", "records\nfor"))
        before = self.ledger.read_bytes()
        result = self.evaluate()
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("retained", self.design, None))
        self.assertEqual([d.rule for d in result.differences], ["soft-wrap"])
        approval.apply_reset(FEATURE, result)
        self.assertEqual(self.ledger.read_bytes(), before)
        self.write("contracts/nested/retention.md", "Return the full record.\n")
        head = self.squash_for_queue()
        self.assertEqual(self.evaluate(candidate=head).decision, "retained")
        queued = self.evaluate(candidate=self.git("rev-parse", "HEAD"))
        self.assertEqual((queued.D, queued.earliest_gate), (self.design, "tasks"))
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_uncertainty_stops_work_without_changing_attribution(self):
        result = self.evaluate(complete=False)
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("review required", None, None))
        self.assertIn("Incomplete evidence", result.unavailable_reason)
        approval.apply_reset(FEATURE, result)
        state = self.gates("get")
        self.assertEqual(state["awaiting"], "human")
        self.assertEqual((state["approval"], state["approved_by"], state["approval_request"], state["approval_reply"]),
                         ("approved", "reviewer", self.request, "101"))
        self.assertIn("?", self.ledger.read_text().split("## History")[1])

    def test_unsupported_change_does_not_hide_material_change(self):
        Path(FEATURE, "spec.md").chmod(0o755)
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("review required", None))
        self.write("plan.md", self.plan.replace("30", "90"))
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([d.path for d in result.differences], ["spec.md", "plan.md"])

    def test_ambiguous_quote_and_unreadable_input_identify_the_review_reason(self):
        Path(FEATURE, "contracts/bad.md").write_bytes(b"\xff")
        result = self.evaluate()
        self.assertEqual((result.decision, result.D), ("review required", self.design))
        self.assertIn("Unreadable", approval.render_report(result, repository=self.repository))
        self.write("plan.md", self.plan.replace("30", "90"))
        mixed = self.evaluate()
        self.assertEqual((mixed.decision, mixed.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([d.path for d in mixed.differences], ["plan.md", "contracts/bad.md"])
        Path(FEATURE, "contracts/bad.md").unlink()
        base = approval.inventory(FEATURE, self.design)
        old = base | {"plan.md": base["plan.md"]._replace(bytes=b'Say "yes".')}
        new = base | {"plan.md": base["plan.md"]._replace(bytes='Say “yes".'.encode())}
        result = approval.compare_design(self.design, old, new)
        self.assertEqual((result.decision, result.earliest_gate), ("review required", None))

    def test_review_log_names_the_blocking_difference_not_an_earlier_wrap(self):
        self.write("plan.md", self.plan.replace("records for", "records\nfor"))
        Path(FEATURE, "data-model.md").unlink()
        result = self.evaluate()
        approval.apply_reset(FEATURE, result)
        entry = self.ledger.read_text().splitlines()[-1]
        self.assertIn("data-model.md", entry)
        self.assertIn("missing", entry)
        self.assertNotIn("soft-wrap", entry)

    def test_reset_refuses_a_replaced_approval_or_redirected_ledger(self):
        self.write("plan.md", self.plan.replace("30", "90"))
        result = self.evaluate()
        self.gates("set", "approval_request=" + self.candidate)
        with self.assertRaises(approval.ReviewRequired):
            approval.apply_reset(FEATURE, result)
        target = self.ledger.rename(Path("other-ledger.md").resolve())
        before = target.read_bytes()
        self.ledger.symlink_to(target)
        with self.assertRaises(approval.ReviewRequired):
            approval.apply_reset(FEATURE, result)
        self.assertEqual(target.read_bytes(), before)

    def test_missing_file_and_changed_ledger_never_retain(self):
        Path(FEATURE, "data-model.md").unlink()
        result = self.evaluate()
        self.assertEqual((result.decision, result.D), ("review required", self.design))
        self.assertIn("data-model.md", approval.render_report(result, repository=self.repository))
        self.write("plan.md", self.plan.replace("30", "90"))
        self.assertEqual(self.evaluate().earliest_gate, "tasks")
        self.write("plan.md", self.plan)
        self.write("data-model.md", "# Records\n\nEach record has an expiry date.\n")
        self.gates("set", "approval_reply=102")
        self.assertEqual(self.evaluate().decision, "review required")
        self.gates("set", "approval=pending")
        pending = self.evaluate()
        before = self.ledger.read_bytes()
        self.assertEqual(pending.decision, "not approved")
        approval.apply_reset(FEATURE, pending)
        self.assertEqual(self.ledger.read_bytes(), before)


class TaskApprovalTest(ApprovalHistory):
    check = "Check: Inspect the retention setting; expect 30 days."
    followup = "- [ ] T002 Test FR-001: Keep records for 30 days. " + check
    section = "\n## Phase 2: Convergence\n\n" + followup + "\n"

    def setUp(self):
        super().setUp()
        self.record_approval()
        self.base = approval.inventory(FEATURE, self.design)
        self.tasks = self.base["tasks.md"].bytes.decode()
        self.ticked = self.tasks.replace("[ ]", "[X]")

    def compare(self, text, *, tasks=None, spec=None):
        base = self.base.copy()
        if tasks is not None:
            base["tasks.md"] = base["tasks.md"]._replace(bytes=tasks.encode())
        if spec is not None:
            base["spec.md"] = base["spec.md"]._replace(bytes=spec.encode())
        candidate = base | {"tasks.md": base["tasks.md"]._replace(bytes=text.encode())}
        return approval.compare_design(self.design, base, candidate)

    def push_tasks(self, text, minute):
        self.write("tasks.md", text)
        self.candidate = self.revision("update convergence tasks", minute)
        self.pr["head"]["sha"] = self.candidate

    def test_only_actual_ticks_change_and_external_evidence_is_ignored(self):
        self.write("research.md", "Observed: 30 days.\n")
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.D), ("retained", self.design))
        self.assertEqual([d.rule for d in result.differences], ["task-tick"])
        self.assertEqual(result.differences[0].old_location, (3, 3))
        for old, new in ((" ", "x"), ("X", " "), ("x", "X")):
            before = self.tasks.replace("[ ]", f"[{old}]")
            after = self.tasks.replace("[ ]", f"[{new}]").replace("\n", "\r\n")
            self.assertEqual(self.compare(after, tasks=before).decision, "retained")
        before = self.tasks.replace("Set retention", "Check `approve <full R>`") + "\n- [ ] T002 Next task\n"
        self.assertEqual(self.compare(before.replace("[ ]", "[X]"), tasks=before).decision, "retained")
        for example in ("- [ ] Not a task", "    - [ ] T002 Example", "```\n- [ ] T002 Example\n```",
                        "<!--\n- [ ] T002 Example\n-->", "## Examples\n\n- [ ] T002 Example"):
            before = self.tasks + "\n" + example
            self.assertNotEqual(self.compare(before.replace("[ ]", "[X]"), tasks=before).decision, "retained")

    def test_task_order_structure_continuations_and_identity_are_exact(self):
        second = "- [ ] T002 Show retention\n  Check: Inspect the form; expect a date.\n"
        before = self.tasks + second
        for changed in (self.tasks, before.replace("T002", "T001"), before.replace("Phase 1", "Phase 2"),
                        before.replace("  Check:", "   Check:"), before.replace("  Check:", "  Note: Done\n  Check:"),
                        before.replace("T001", "T003"), before.replace("30 days", "90 days"),
                        before.replace("Set retention", "Set\n  retention"), before.rstrip(),
                        before.replace("  " + self.check + "\n", "") + "  " + self.check + "\n",
                        before.split("- [ ]")[0] + second + self.tasks.split("\n\n")[1]):
            with self.subTest(changed=changed):
                self.assertEqual(self.compare(changed, tasks=before).earliest_gate, "analyze")
        duplicate = before.replace("T002", "T001")
        self.assertEqual(self.compare(duplicate, tasks=duplicate).decision, "review required")

    def test_generate_and_compare_the_same_exact_approved_line(self):
        for verb in ("Complete", "Correct", "Test"):
            line = approval.TaskPlan(self.base).followup(2, verb, "FR-001")
            self.assertEqual(line, self.followup.replace("Test", verb))
            candidate = self.ticked + self.section.replace(self.followup, line)
            result = self.compare(candidate)
            self.assertEqual(result.decision, "retained")
            self.assertEqual([d.rule for d in result.differences], ["task-tick", "convergence"])
            self.assertEqual(result.differences[-1].new_location, (8, 8))
        spec = "- **SC-003**: Keep records\n  for 30 days.\n"
        tasks = self.tasks.replace("FR-001", "SC-003")
        result = self.compare(tasks + self.section.replace("FR-001", "SC-003"), tasks=tasks, spec=spec)
        self.assertEqual(result.decision, "retained")
        for verb, source in (("Export", "FR-001"), ("Test", "FR-002"), ("Test", "FR-001\nExtra")):
            with self.assertRaises(approval.ReviewRequired):
                approval.TaskPlan(self.base).followup(2, verb, source)

    def test_next_ids_use_maxima_and_the_exact_attached_check(self):
        check = "Check: `make retention` (Project checks) reports no missing dates."
        tasks = self.tasks.replace(self.check, check) + "\n## Phase 4: Review\n\n- [ ] T013 Review results\n"
        section = self.section.replace("Phase 2", "Phase 5").replace("T002", "T014").replace(self.check, check)
        self.assertEqual(self.compare(tasks + section, tasks=tasks).decision, "retained")
        for changed in (section.replace("T014", "T003"), section.replace("Phase 5", "Phase 3"),
                        section.replace("make retention", "make export")):
            self.assertNotEqual(self.compare(tasks + changed, tasks=tasks).decision, "retained")

    def test_unique_complete_obligation_and_verification_must_exist_at_approval(self):
        spec = self.base["spec.md"].bytes.decode()
        for invalid in (spec + spec, spec.replace("30 days.", "30"), spec.replace("records", "`records`"),
                        spec + "  - Export records.\n", spec + "  Additional obligation\n",
                        spec + "\n  Except archived records.\n", spec + "  **FR-001**: An exception.\n",
                        spec + "* **FR-001**: An exception.\n", spec + "\n- **FR-001**: More records.\n",
                        "```\n" + spec + "```\n", spec.replace("FR-001", "FR-002")):
            with self.subTest(spec=invalid):
                self.assertEqual(self.compare(self.tasks + self.section, spec=invalid).decision, "review required")
        for tasks in (self.tasks.replace("FR-001", "FR-001, SC-002"),
                      self.tasks.replace("FR-001", "FR-001–003"), self.tasks.replace("FR-001", "FR-001-extra"),
                      self.tasks.replace("(FR-001)", "not FR-001"), self.tasks + "\n  Check: More; expect two.\n",
                      self.tasks.replace("FR-001", "FR-002"), self.tasks + "- [ ] T003 Also check FR-001\n",
                      self.tasks + "  " + self.check + "\n", self.tasks.replace(self.check, ""),
                      self.tasks.replace("; expect 30 days.", "."), self.tasks.replace("; expect 30 days.", "; expect ."),
                      self.tasks.replace("  Check:", "\n  Check:"), self.tasks + "  and another outcome.\n"):
            with self.subTest(tasks=tasks):
                base = self.base | {"tasks.md": self.base["tasks.md"]._replace(bytes=tasks.encode())}
                with self.assertRaises(approval.ReviewRequired):
                    approval.TaskPlan(base).followup(2, "Test", "FR-001")
                self.assertEqual(self.compare(tasks + self.section, tasks=tasks).decision, "review required")
        without_check = self.tasks.split("  Check:")[0]
        result = self.compare(self.tasks + self.section, tasks=without_check)
        self.assertFalse(any(d.rule == "convergence" for d in result.differences))

    def test_no_appends_inside_literals_or_beneath_noncanonical_headings(self):
        for ending in ("```text\n", "<!--\n", "# Examples\n"):
            before = self.tasks + "\n" + ending
            with self.subTest(ending=ending):
                self.assertNotEqual(self.compare(before + self.section, tasks=before).decision, "retained")
        bad = self.section.replace("Phase 2", "Phase ## Phase 3").replace("T002", "T003")
        self.assertNotEqual(self.compare(self.tasks + self.section + bad).decision, "retained")

    def test_ambiguous_task_lines_cannot_free_an_id_for_reuse(self):
        for line in ("  - [ ] T002 Indented task", "- [ ] T002", "```\n- [ ] T002 Example\n```"):
            before = self.tasks + "\n" + line + "\n"
            with self.subTest(line=line):
                result = self.compare(before + self.section, tasks=before)
                self.assertEqual(result.decision, "review required")

    def test_excess_text_is_not_hidden_by_a_tick_or_a_changed_continuation(self):
        expanded = self.section.replace("Keep records", "Export records and keep records")
        result = self.compare(self.ticked.replace("Inspect", "Change") + expanded)
        self.assertEqual(result.earliest_gate, "clarify")
        invalid = self.compare(self.ticked + self.section.replace("FR-001", "FR-999"))
        self.assertEqual(invalid.differences[-1].new_location, (8, 8))

    def test_append_requires_exact_phase_ids_check_and_no_extra_text(self):
        for section in (self.section.replace("Phase 2", "Phase 3"), self.section.replace("T002", "T001"),
                        self.section.replace("T002", "T003"), self.section.replace("Test", "Implement"),
                        self.section.replace("FR-001", "FR-999"), self.section.replace("30 days.", "90 days."),
                        self.section.replace(self.check, ""), self.section.replace("Inspect", "Ignore"),
                        self.section.replace("expect 30", "expect 90"), self.section + "  Note: Done\n",
                        self.section.replace(self.followup, ""), self.section + self.followup + "\n",
                        self.section.rstrip() + " Also export records.\n", self.section + "\n## Phase 3: Convergence\n"):
            with self.subTest(section=section):
                self.assertNotEqual(self.compare(self.ticked + section).decision, "retained")
        expanded = self.section.replace("Keep records", "Export records and keep records")
        self.assertEqual(self.compare(self.tasks + expanded).earliest_gate, "clarify")

    def test_earlier_appends_can_be_ticked_but_not_replaced_deleted_or_reordered(self):
        line = self.followup.replace("T002 Test", "T003 Correct")
        first = self.ticked + self.section + line + "\n"
        self.push_tasks(first, 5)
        second = self.section.replace("Phase 2", "Phase 3").replace("T002", "T004")
        ticked = first.replace("[ ]", "[x]")
        self.push_tasks(ticked + second, 6)
        for candidate in (None, self.candidate):
            result = approval.evaluate(FEATURE, candidate=candidate, **self.evidence())
            self.assertEqual((result.decision, result.D), ("retained", self.design))
        for changed in (first, self.ticked, ticked.replace("Test", "Complete") + second,
                        ticked.replace("Test", "Correct").replace("T003 Correct", "T003 Test") + second):
            self.write("tasks.md", changed)
            result = approval.evaluate(FEATURE, **self.evidence())
            self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
        self.squash_for_queue()
        result = approval.evaluate(FEATURE, candidate=self.git("rev-parse", "HEAD"), **self.evidence())
        self.assertEqual(result.earliest_gate, "analyze")

    def test_replacement_committed_before_head_is_not_a_new_baseline(self):
        self.push_tasks(self.ticked + self.section, 5)
        replacement = self.ticked + self.section.replace("Test", "Correct")
        self.push_tasks(replacement, 6)
        self.push_tasks(replacement.replace("[ ]", "[X]"), 7)
        result = approval.evaluate(FEATURE, candidate=self.candidate, **self.evidence())
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
        self.write("tasks.md", replacement.replace("Keep records", "Export records"))
        self.assertEqual(approval.evaluate(FEATURE, **self.evidence()).earliest_gate, "clarify")


class ArtifactInventoryTest(ApprovalRepository):
    def setUp(self):
        super().setUp()
        self.required = {"spec.md", "plan.md", "tasks.md", "data-model.md"}
        for name in self.required:
            self.write(name, f"# {name}\n")
        self.write("research.md", "Not part of the design.\n")
        self.commit("design without contracts")
        self.design = self.git("rev-parse", "HEAD")

    def test_working_tree_sees_untracked_contracts_and_preserves_mode_and_bytes(self):
        original = approval.inventory(FEATURE, self.design)
        self.assertEqual(set(original), self.required)
        self.assertEqual(approval.inventory(FEATURE), original)
        name = "contracts/sub dir/[v1]*.md"
        path = Path(FEATURE, name)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"literal  \r\n")
        path.chmod(0o755)
        self.write("data-model.md", "A new constraint.\n")
        candidate = approval.inventory(FEATURE)
        self.assertEqual(set(candidate), self.required | {name})
        self.assertEqual(candidate[name].path, name)
        self.assertEqual(candidate[name].bytes, b"literal  \r\n")
        self.assertEqual(candidate[name].mode, "100755")
        self.assertNotEqual(candidate["data-model.md"], original["data-model.md"])
        self.commit("add contract and change model")
        self.assertEqual(approval.inventory(FEATURE, self.git("rev-parse", "HEAD")), candidate)
        path.chmod(0o644)
        self.assertEqual(approval.inventory(FEATURE)[name].mode, "100644")

    def test_queue_inventory_sees_renames_and_deletions_absent_from_pr_head(self):
        contracts = Path(FEATURE, "contracts")
        contracts.mkdir()
        self.write("contracts/old.md", "Original.\n")
        self.write("contracts/removed.md", "Removed.\n")
        self.commit("add contracts")
        (contracts / "old.md").rename(contracts / "new.md")
        (contracts / "removed.md").unlink()
        head = self.squash_for_queue()
        queue = self.git("rev-parse", "HEAD")
        self.assertEqual(set(approval.inventory(FEATURE, head)),
                         self.required | {"contracts/old.md", "contracts/removed.md"})
        self.assertEqual(set(approval.inventory(FEATURE, queue)), self.required | {"contracts/new.md"})

    def assert_blocked_in_both_trees(self):
        with self.assertRaises(approval.ReviewRequired):
            approval.inventory(FEATURE)
        self.commit("invalid design")
        with self.assertRaises(approval.ReviewRequired):
            approval.inventory(FEATURE, self.git("rev-parse", "HEAD"))

    def test_missing_required_model(self):
        Path(FEATURE, "data-model.md").unlink()
        self.assert_blocked_in_both_trees()

    def test_links_never_supply_design_bytes(self):
        path = Path(FEATURE, "spec.md")
        path.unlink()
        path.symlink_to("research.md")
        self.assert_blocked_in_both_trees()

    def test_contract_directory_link_is_not_an_empty_inventory(self):
        Path(FEATURE, "contracts").symlink_to(".", target_is_directory=True)
        self.assert_blocked_in_both_trees()

    def test_feature_root_cannot_redirect_reads(self):
        Path(FEATURE).rename("other")
        Path(FEATURE).symlink_to("../other", target_is_directory=True)
        self.assert_blocked_in_both_trees()

    def test_shallow_history_cannot_supply_a_baseline(self):
        self.write("plan.md", "A later plan.\n")
        self.commit("later plan")
        head = self.git("rev-parse", "HEAD")
        Path(".git/shallow").write_text(head + "\n", encoding="ascii")
        with self.assertRaises(approval.ReviewRequired):
            approval.inventory(FEATURE, head)

    def test_unsafe_contract_name_is_not_ignored(self):
        Path(FEATURE, "contracts").mkdir()
        self.write("contracts/name\nwith newline.md", "Unsupported.\n")
        self.assert_blocked_in_both_trees()

    def test_invalid_text_and_special_files_require_review(self):
        Path(FEATURE, "contracts").mkdir()
        os.mkfifo(Path(FEATURE, "contracts/pipe"))
        with self.assertRaises(approval.ReviewRequired):
            approval.inventory(FEATURE)
        Path(FEATURE, "contracts/pipe").unlink()
        for data in (b"\xff", b"text\0binary"):
            Path(FEATURE, "plan.md").write_bytes(data)
            self.assert_blocked_in_both_trees()

    def test_only_literal_feature_paths_and_complete_commit_ids(self):
        for path in ("../" + FEATURE, "specs/*", "specs/007-login/../other", "/" + FEATURE):
            with self.subTest(path=path), self.assertRaises(approval.ReviewRequired):
                approval.inventory(path, self.design)
        for revision in ("", "HEAD", "--help", self.design[:7], "0" * 40, self.git("rev-parse", "HEAD^{tree}")):
            with self.subTest(revision=revision), self.assertRaises(approval.ReviewRequired):
                approval.inventory(FEATURE, revision)


class ProseComparisonTest(unittest.TestCase):
    def compare(self, before, after, path="spec.md"):
        return approval.compare_prose(approval.Artifact(path, "100644", before.encode()),
                                      approval.Artifact(path, "100644", after.encode()))

    def test_two_reflows_and_combined_typography_against_the_same_design(self):
        original = 'Keep records for 30 days.\n\nWe don\'t say "keep records".\n'
        for candidate in ("Keep records\nfor 30 days.", "Keep\nrecords for 30 days."):
            edited = candidate + "\n\nWe don’t say “keep records”.\n"
            for old, new in ((original, edited), (edited, original)):
                changes = self.compare(old, new)
                self.assertEqual([d.rule for d in changes], ["soft-wrap", "apostrophe", "quote-pair"])
                self.assertTrue(all(d.allowed for d in changes))
                self.assertEqual(changes[0].path, "spec.md")
        self.assertEqual(changes[0].old_location, (1, 2))
        self.assertEqual(changes[0].new_location, (1, 1))
        self.assertEqual(changes[1].old_location, (4, 4))
        self.assertEqual(changes[1].new_location, (3, 3))

    def test_exact_and_line_endings_do_not_trim(self):
        text = "# Title\n\n    Code  \n"
        self.assertEqual(self.compare(text, text), ())
        changes = self.compare(text, text.replace("\n", "\r\n"))
        self.assertEqual([d.rule for d in changes], ["identical"])
        for changed in (text.rstrip(), text[:-1], text.replace("  \n", "\n"), text.replace("\n", "\r")):
            self.assertTrue(any(not d.allowed for d in self.compare(text, changed)))

    def test_only_paired_quotes_around_unchanged_prose(self):
        for old, new in (("don't", "don’t"), ('"keep records"', '“keep records”'),
                         ('Say "yes" or "no".', 'Say “yes” or “no”.')):
            differences = self.compare(old, new)
            self.assertTrue(differences and all(d.allowed for d in differences))
        for old, new in (
            ('Say "yes".', 'Say “yes".'), ('Say "yes".', 'Say “yes“.'), ('Say "yes".', 'Say “no”.'),
            ('Say "yes".', 'Say ”yes“.'),
            ('Say "yes" now.', 'Say "yes” now.'), ('Say "it\'s fine".', 'Say “it’s fine”.'),
            ('Say "keep records".', 'Say “keep\nrecords”.'),
            ('Say "keep records".', 'Say "keep\nrecords".'),
            ('Say "it\'s fine".', 'Say "it’s fine".'),
            ('Say "a “word” here".', 'Say “a “word” here”.'),
            ("Use 'words' here.", "Use ’words’ here."), ("Users' records.", "Users’ records."),
            ("Store 5' boards.", "Store 5’ boards."), ('Size 12".', 'Size 12”.'),
        ):
            with self.subTest(old=old, new=new):
                self.assertTrue(any(not d.allowed for d in self.compare(old, new)))

    def test_protected_contexts_are_exact_even_across_blank_lines(self):
        for template in (
            "    {}", "# {}", "- {}", "1. {}", "> {}", "| {} |", "[{}](url)", "`{}`", "**{}**",
            "<span>{}</span>", "<pre>\n\n{}\n\n</pre>", "<!--\n\n{}\n\n-->",
            "```text\n\n{}\n\n```", "~~~~\n\n{}\n\n~~~~", "## Examples\n\n{}",
            "Example:\n\n{}", "**Example:**\n\n{}", "Examples\n---\n\n{}", "## Code\n\n{}",
            "Command: {}", "echo {}", "git commit {}", "python {}", "customtool {}", "Use user_id {}",
            "Use userName {}", "Use USERNAME {}", "Use api.v1 {}", "Measure 12 cm {}", "Measure 2 feet {}",
            "Run `check` {}", "Use 3 meters {}", "Use 12 volts {}",
        ):
            old = template.format('We don\'t say "yes".')
            for changed in (old.replace("don't", "don’t"), old.replace("say ", "say\n"),
                            old.replace('"yes"', '“yes”')):
                with self.subTest(template=template, changed=changed):
                    self.assertTrue(any(not d.allowed for d in self.compare(old, changed)))
        for path in ("tasks.md", "contracts/nested/terms.md", "contracts/schema.json"):
            self.assertTrue(any(not d.allowed for d in self.compare("Keep records.", "Keep\nrecords.", path)))

    def test_ordinary_paragraph_after_closed_fence_or_example_section(self):
        for prefix in ("```text\n\nLiteral words\n\n```\n\n", "# Examples\n\nLiteral words\n\n# Goals\n\n"):
            changes = self.compare(prefix + "Keep records.", prefix + "Keep\nrecords.", "data-model.md")
            self.assertEqual([d.rule for d in changes], ["soft-wrap"])

    def test_significant_spacing_structure_and_token_changes_block_in_either_direction(self):
        self.assertFalse(self.compare("See step 1.", "See step\n1.")[0].allowed)
        plain = "Keep records for 30 days."
        for changed in ("Keep  records for 30 days.", "Keep\trecords for 30 days.", "Keep\n records for 30 days.",
                        "Keep  \nrecords for 30 days.", "Keep\n\nrecords for 30 days.", "Keep records for 30\ndays.",
                        "Keep records for 30 days!", "Records keep for 30 days.", "Keep\nrecords for 90 days."):
            for old, new in ((plain, changed), (changed, plain)):
                with self.subTest(old=old, new=new):
                    self.assertTrue(any(not d.allowed for d in self.compare(old, new)))

    def test_combined_typography_and_wrap_still_pinpoint_a_changed_limit(self):
        changes = self.compare("We don't retain records for 30 days.", "We don’t retain\nrecords for 90 days.")
        self.assertEqual([(d.rule, d.change) for d in changes], [("material", "30 → 90")])

    def test_unchanged_protected_blocks_do_not_hide_later_differences(self):
        old = "Keep records.\n\n```\n\nAn example.\n\n```\n\nKeep records for 30 days.\n\nDo not export records."
        new = old.replace("Keep records", "Keep\nrecords").replace("30", "90").replace("not ", "")
        differences = self.compare(old, new, "plan.md")
        self.assertEqual([d.allowed for d in differences], [True, False, False])
        self.assertEqual(differences[1].change, "30 → 90")
        self.assertIn("not", differences[2].change)
        self.assertEqual(differences[2].new_location, (13, 13))


class ApprovalReportTest(unittest.TestCase):
    design = "a" * 40
    head = "b" * 40

    def render(self, result, **kwargs):
        return approval.render_report(result, repository="owner/project", **kwargs)

    def test_retention_leads_with_original_revision_and_keeps_validation_separate(self):
        before = approval.Artifact("spec.md", "100644", b'We don\'t say "keep records".')
        after = before._replace(bytes="We don’t\nsay “keep records”.".encode())
        result = approval.Result("retained", self.design, "No new approval needed.", None,
                                 approval.compare_prose(before, after))
        report = self.render(result, validation="Checks failed")
        self.assertTrue(report.startswith("Approval: retained"))
        for earlier, later in ((self.design, result.next_action), (result.next_action, "spec.md"),
                               ("old L1 → new L1-L2", "soft-wrap"), ("soft-wrap", "apostrophe"),
                               ("apostrophe", "quote-pair"), ("quote-pair", "Current validation: Checks failed")):
            self.assertLess(report.index(earlier), report.index(later))
        self.assertIn("https://github.com/owner/project/tree/" + self.design, report)
        self.assertNotIn("Earliest gate", report)

    def test_reopened_names_gate_and_every_difference_in_order(self):
        differences = (
            approval.Difference("spec.md", (5, 5), (5, 6), "30 → 90", "material"),
            approval.Difference("plan.md", (1, 2), (1, 2), "not → ∅", "material"),
            approval.Difference("contracts/old.md", (1, 8), None, "Removed file", "structure"),
            approval.Difference("contracts/new.md", None, (1, 9), "Added file", "structure"),
        )
        result = approval.Result("reopened", self.design, "Revisit the specification.", "clarify", differences)
        report = self.render(result, candidate=self.head)
        self.assertTrue(report.startswith("Approval: reopened"))
        self.assertIn("Earliest gate: clarify", report)
        self.assertLess(report.index("30 → 90"), report.index("not → ∅"))
        self.assertIn("old L1-L8 → new absent", report)
        self.assertIn("old absent → new L1-L9", report)
        self.assertIn("Current validation: not evaluated", report)
        self.assertIn(f"https://github.com/owner/project/compare/{self.design}..{self.head}", report)

    def test_absent_baseline_explains_why_without_claiming_approval(self):
        for decision, reason in (("not approved", "No current approval"), ("review required", "Missing reply")):
            result = approval.Result(decision, None, "Ask the owner.", None, (), reason)
            report = self.render(result)
            self.assertTrue(report.startswith(f"Approval: {decision}"))
            self.assertIn(f"unavailable ({reason})", report)
            self.assertIn("Ask the owner.", report)
            self.assertNotIn("retained", report)
            self.assertNotIn("https:", report)

    def test_untrusted_fields_cannot_emit_workflow_commands_or_active_markup(self):
        text = "\r\n::error::oops\n##[warning]`<img src=x>`[click](https://example.org) @team &amp; \x1b\u202e www.site.com"
        difference = approval.Difference("contracts/" + text, None, (1, 1), text, text)
        result = approval.Result("review required", None, text, None, (difference,), text)
        report = self.render(result, validation=text)
        for unsafe in ("::", "##[", "<img", "[click]", "https:", "@team", "&amp;", "\r", "\x1b", "\u202e", "www."):
            self.assertNotIn(unsafe, report)
        self.assertNotIn("\noops", report)
        self.assertIn("contracts/", report)
        with self.assertRaises(approval.ReviewRequired):
            self.render(result._replace(D=text))
        with self.assertRaises(approval.ReviewRequired):
            approval.render_report(result._replace(D=self.design), repository="owner/project)[]")

    def test_reject_unverified_retention_and_invalid_line_ranges(self):
        result = approval.Result("retained", None, "No action.", None, ())
        with self.assertRaises(approval.ReviewRequired):
            self.render(result)
        for lines in ((1, 0), (4, 3), ("\n::error::", 1)):
            difference = approval.Difference("plan.md", lines, None, "Removed file", "structure")
            with self.assertRaises(approval.ReviewRequired):
                self.render(result._replace(decision="reopened", D=self.design, differences=(difference,)))

    def test_bound_details_and_do_not_echo_arbitrary_literal_text(self):
        difference = approval.Difference("spec.md", (1, 2), (1, 3), "privatevalue" * 500 + " → ∅", "material")
        result = approval.Result("reopened", self.design, "Revisit the specification.", "clarify",
                                 (difference,) * 1000)
        report = self.render(result, candidate=self.head)
        self.assertLessEqual(len(report.encode()), 16384)
        self.assertNotIn("privatevalue", report)
        self.assertIn("more differences", report)
        self.assertIn("Compare revisions", report)
        self.assertIn("Current validation:", report)


if __name__ == "__main__":
    unittest.main()
