import importlib.util
import os
import subprocess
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

    def verify(self, **changes):
        evidence = dict(repository=self.repository, number=self.number, head=self.candidate, pr=self.pr,
                        comments=[self.reply], complete=True, permission=self.permission)
        return approval.verified_design(FEATURE, **(evidence | changes))

    def notice(self):
        return dict(self.reply, id=99, user={"type": "Bot", "login": "github-actions[bot]", "id": 41898282},
                    created_at="2026-01-01T12:01:30Z", updated_at="2026-01-01T12:01:30Z",
                    body=f"Approval: {self.repository}#{self.number} {FEATURE} pass 1\n"
                         f"Question: {self.request}\nDesign: {self.design}")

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
