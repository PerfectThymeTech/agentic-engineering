import importlib.util
import subprocess
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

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


class ApprovalHistoryTest(ApprovalRepository):
    """Keep the design, published question, approval transition and PR head distinct."""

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
        self.write("plan.md", "# Plan\n\nKeep records for 30 days.\n")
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

    def record_approval(self):
        self.write("questions.md", self.question.replace("status: open", "status: answered"))
        self.write("gates.md", self.analyzed + "approval: approved\nawaiting: agent\n"
                   f"approved_by: {self.reply['user']['login']}\napproval_request: {self.request}\n"
                   f"approval_reply: {self.reply['id']}\n---\n\n## History\n\n"
                   f"- Approved design {self.design} via {self.reply['html_url']}\n")
        self.recording = self.revision("record approval", 3)
        tasks = Path(FEATURE, "tasks.md").read_text(encoding="utf-8")
        self.write("tasks.md", tasks.replace("[ ] T001", "[X] T001"))
        self.candidate = self.revision("complete task", 4)
        self.pr = {"number": self.number, "body": "Closes #7",
                   "head": {"sha": self.candidate, "repo": {"full_name": self.repository}}}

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


if __name__ == "__main__":
    unittest.main()
