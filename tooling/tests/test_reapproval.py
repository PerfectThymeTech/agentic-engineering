import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from textwrap import dedent
from unittest.mock import patch

from tooling.ci import approval

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("sdd_gates_reapproval", ROOT / "tooling/ci/sdd_gates.py")
sdd_gates = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdd_gates)
staged_approval = importlib.import_module("approval")
GATES = ROOT / "tooling/speckit/extensions/agentic/scripts/python/gates.py"
FEATURE = "specs/007-login"
VERIFY_COVERAGE = approval._verify_coverage
# main before the staged verifier was installed (#178); tests skip when a shallow checkout lacks it.
PRE_INSTALLATION = "872994ab74490fcf23f7c2ce30baaf40d9c452bd"
LEDGER_HELPER = ".specify/extensions/agentic/scripts/python/gates.py"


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


class ApprovalHistory(ApprovalRepository):
    """Keep the design, published question, approval transition and PR head distinct."""

    plan = "# Plan\n\nWe keep records for 30 days.\n\nDo not export records.\n"

    def revision(self, message, minute):
        timestamp = f"2026-01-01T12:{minute:02d}:00Z"
        with patch.dict("os.environ", GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp):
            self.commit(message)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(approval, "_verify_coverage", return_value=None))
        self.enterContext(patch.object(staged_approval, "_verify_coverage", return_value=None))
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
        self.publication_event = {
            "id": "1", "type": "PushEvent", "repo": {"id": 123},
            "payload": {"push_id": 11, "ref": "refs/heads/feature", "before": self.design,
                        "head": self.request}, "created_at": "2026-01-01T12:01:00Z"}

        author = {"login": "reviewer", "id": 17, "type": "User"}
        self.permission = {"user": author.copy(), "permission": "write", "role_name": "write"}
        self.reply = {"id": 101, "user": author, "body": f"@copilot approve {self.request}",
                      "issue_url": f"https://api.github.com/repos/{self.repository}/issues/{self.number}",
                      "html_url": f"https://github.com/{self.repository}/pull/{self.number}#issuecomment-101",
                      "created_at": "2026-01-01T12:02:00Z", "updated_at": "2026-01-01T12:02:00Z"}

    def record_approval(self, *, tick=True, minute=3):
        publication_minute = max(1, minute - 2)
        self.write("questions.md", self.question.replace("status: open", "status: answered"))
        self.write("gates.md", self.analyzed + "approval: approved\nawaiting: agent\n"
                   f"approved_by: {self.reply['user']['login']}\napproval_request: {self.request}\n"
                   f"approval_reply: {self.reply['id']}\n---\n\n## History\n\n"
                   f"- Approved design {self.design} via {self.reply['html_url']}\n")
        self.recording = self.revision("record approval", minute)
        tasks = Path(FEATURE, "tasks.md").read_text(encoding="utf-8")
        if tick:
            self.write("tasks.md", tasks.replace("[ ] T001", "[X] T001"))
        else:
            self.write("research.md", "Implementation evidence.\n")
        self.candidate = self.revision("complete task", minute + 1)
        self.pr = {"number": self.number, "body": "Closes #7", "created_at": "2026-01-01T11:00:00Z",
                   "updated_at": "2026-01-01T12:09:00Z",
                   "head": {"sha": self.candidate, "ref": "feature",
                            "repo": {"full_name": self.repository, "id": 123}}}
        self.publication_event = {
            "id": "1", "type": "PushEvent", "repo": {"id": 123},
            "payload": {"push_id": 11, "ref": "refs/heads/feature", "before": self.design,
                        "head": self.request}, "created_at": f"2026-01-01T12:{publication_minute:02d}:00Z"}
        self.events = [
            self.publication_event,
            {"id": "2", "type": "PushEvent", "repo": {"id": 123},
             "payload": {"push_id": 12, "ref": "refs/heads/feature", "before": self.request,
                         "head": self.recording}, "created_at": f"2026-01-01T12:{minute:02d}:00Z"},
        ]

    def evidence(self):
        return dict(repository=self.repository, number=self.number, head=self.candidate, pr=self.pr,
                    comments=[self.reply], events=self.events, coverage=None, permission=self.permission)

    def verify(self, **changes):
        return approval.verified_design(FEATURE, **(self.evidence() | changes))

    def later(self, minute, body, login="reviewer"):
        time = f"2026-01-01T12:{minute:02d}:00Z"
        user = dict(self.reply["user"], login=login, id=17 if login == "reviewer" else 30 + minute)
        return dict(self.reply, id=200 + minute, body=body, user=user, created_at=time, updated_at=time)

    def notice(self):
        return dict(self.reply, id=99, user={"type": "Bot", "login": "github-actions[bot]", "id": 41898282},
                    created_at="2026-01-01T12:01:30Z", updated_at="2026-01-01T12:01:30Z",
                    body=f"Approval: {self.repository}#{self.number} {FEATURE} pass 1\n"
                         f"Question: {self.request}\nDesign: {self.design}")


class ApprovalHistoryTest(ApprovalHistory):
    def test_recording_commit_is_the_first_transition_not_a_later_ledger_write(self):
        self.record_approval()
        request, ledger, recorded, _ = approval._history(FEATURE, self.repository, self.number, self.candidate)
        self.assertEqual((recorded.C, recorded.approved_by, recorded.approval_request,
                          recorded.approval_reply), (self.recording, "reviewer", self.request, "101"))
        self.assertEqual(request.design, self.design)
        self.write("gates.md", self.ledger_text() + "\n")
        later = self.revision("append later ledger history", 5)
        _, later_ledger, later_recorded, _ = approval._history(FEATURE, self.repository, self.number, later)
        self.assertEqual(later_recorded.C, self.recording)
        self.assertEqual(later_ledger["approval_reply"], ledger["approval_reply"])

    def ledger_text(self):
        return Path(FEATURE, "gates.md").read_text(encoding="utf-8")

    def test_direct_approval_survives_task_tick_and_squash_not_a_changed_baseline(self):
        # The recording commit also edits plan.md: the baseline stays D (approval.md "Compare to D even if the
        # recording commit changed text"), and that plan edit is material against D, so it reopens tasks.
        self.write("plan.md", "Not the approved plan.\n")
        self.record_approval()
        self.assertEqual(self.verify(), self.design)
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("reopened", self.design, "tasks"))
        self.assertEqual({(d.path, d.rule) for d in result.differences if d.path != "plan.md"},
                         {("tasks.md", "task-tick")})
        self.assertIn(self.recording, {d.revision for d in result.differences if d.path == "plan.md"})
        self.squash_for_queue()
        self.reply["body"] = f"@copilot+gpt-6.3-astra:high approve {self.request}"
        self.assertEqual(self.verify(), self.design)
        result = approval.evaluate(FEATURE, **self.evidence(), approval_history=self.candidate)
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("reopened", self.design, "tasks"))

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
        self.git("switch", "-q", "--detach", self.design)
        self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
        self.write("questions.md", self.question + "\nThis approval excludes FR-001.\n")
        qualified = self.revision("qualify linked request", 5)
        with self.assertRaises(approval.ReviewRequired):
            approval.pending_request(FEATURE, self.repository, self.number, qualified)

    def test_request_fixture_is_the_analyze_writer_format_and_extra_lines_fail_closed(self):
        wrap = (ROOT / "tooling/speckit/presets/agentic-sdd/commands/speckit.analyze.wrap.md").read_text(
            encoding="utf-8")
        block = next(part for part in wrap.split("   ```markdown\n")[1:] if "## Q1: Approve implementation" in part)
        rendered = dedent(block.split("   ```\n", 1)[0])
        for placeholder, value in (("<feature>", "007-login"), ("<n>", "1"), ("<owner/repo>", self.repository),
                                   ("<PR>", str(self.number)), ("<issue>", "7"), ("<FEATURE_DIR>", FEATURE),
                                   ("<D>", self.design)):
            rendered = rendered.replace(placeholder, value)
        self.assertEqual(rendered, self.question)
        self.assertIsNotNone(approval.pending_request(FEATURE, self.repository, self.number, self.request))
        # The writer reports checklist status in the PR comment; an extra line in the question can narrow scope.
        self.git("switch", "-q", "--detach", self.design)
        self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
        self.write("questions.md", self.question + "\nChecklist: `requirements.md` is 16/16 checked.\n")
        listed = self.revision("checklist in question", 2)
        with self.assertRaises(approval.ReviewRequired):
            approval.pending_request(FEATURE, self.repository, self.number, listed)

    def test_first_publication_needs_the_writer_s_lower_pass_count_unlike_a_reset(self):
        # speckit.analyze.wrap.md commits D with the previous pass count and raises it only in the question
        # commit, so D's count equal to the round is a replay of a published round, not a first publication.
        ledger = self.analyzed.replace("analyze_passes: 1\n", "")
        for previous, accepted in (("", True), ("analyze_passes: 0\n", True), ("analyze_passes: 1\n", False),
                                   ("analyze_passes: 2\n", False)):
            with self.subTest(previous=previous):
                self.git("switch", "-q", "--detach", self.design)
                self.write("gates.md", ledger + previous + "approval: pending\nawaiting: agent\n---\n")
                design = self.revision("design pass count", 5)
                self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
                self.write("questions.md", self.question.replace(self.design, design))
                request = self.revision("publish question", 6)
                if accepted:
                    found = approval.pending_request(FEATURE, self.repository, self.number, request)
                    self.assertEqual((found.question, found.design, found.round), (request, design, 1))
                else:
                    with self.assertRaisesRegex(approval.ReviewRequired, "Not the first publication"):
                        approval.pending_request(FEATURE, self.repository, self.number, request)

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
                            [dict(notice, body=notice["body"].replace("example/project#42",
                                                                    "other/project#42"))],
                            [dict(notice, body=notice["body"].replace("007-login pass 1",
                                                                    "008-other pass 1"))],
                            [dict(notice, created_at=reply["created_at"], updated_at=reply["created_at"])]):
                with self.subTest(command=command, notices=notices), self.assertRaises(approval.ReviewRequired):
                    self.verify(comments=[*notices, reply])

    def test_partial_or_unverified_event_coverage_never_retains_approval(self):
        self.record_approval()
        interval = ("2026-01-01T12:01:00Z", "2026-01-01T12:03:00Z")
        for coverage in (None,
                         approval.Coverage("github-repository-events", interval, "page-exhaustion"),
                         approval.Coverage("github-repository-events", interval, "elapsed-time"),
                         approval.Coverage("github-repository-events", interval, "git-commit-timestamp")):
            with self.subTest(coverage=coverage), patch.object(
                    approval, "_verify_coverage", side_effect=VERIFY_COVERAGE):
                result = approval.evaluate(FEATURE, **(self.evidence() | {"coverage": coverage}))
            self.assertEqual((result.decision, result.D), ("review required", self.design))
            self.assertIn("coverage", result.unavailable_reason.lower())

    def test_publication_and_recording_must_strictly_surround_the_reply(self):
        self.record_approval()
        # The Git recording time is 12:03, but GitHub published C at 12:04.
        later_push = dict(self.events[-1], created_at="2026-01-01T12:04:00Z")
        objection = dict(self.later(3, "@copilot Q1: B change the plan"), created_at="2026-01-01T12:03:30Z",
                         updated_at="2026-01-01T12:03:30Z")
        with self.assertRaisesRegex(approval.ReviewRequired, "Disputed"):
            self.verify(events=[self.events[0], later_push], comments=[self.reply, objection])
        for event in self.events:
            tied = dict(self.reply, created_at=event["created_at"], updated_at=event["created_at"])
            with self.subTest(event=event["id"]), self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[tied])
        for key in ("id", "ref", "sha"):
            with self.subTest(key=key):
                pr = dict(self.pr, comments=1)
                live = json.loads(json.dumps(pr))
                if key == "id":
                    live["head"]["repo"]["id"] += 1
                else:
                    live["head"][key] = "other"
                snapshot = dict(pr=pr, live=live, pages=[[self.reply]], permissions={"reviewer": self.permission},
                                event_pages=[self.events])
                with self.assertRaises(approval.ReviewRequired):
                    approval.collect(FEATURE, self.repository, self.number, self.candidate, snapshot=snapshot)

    def test_intervening_pushes_must_chain_publication_to_recording(self):
        # setUp supplies an independent coverage guarantee, so only the server's ref transitions decide.
        self.write("research.md", "Notes.\n")
        middle = self.revision("notes between the reply and the recording", 2)
        self.record_approval(minute=4)
        publication, recording = self.events
        publication["created_at"] = "2026-01-01T12:01:00Z"
        recording["payload"]["before"] = middle

        def push(event_id, before, head, time="2026-01-01T12:03:00Z"):
            return dict(recording, id=event_id, created_at=time,
                        payload=dict(recording["payload"], push_id=int(event_id) + 10, before=before, head=head))

        link = push("3", self.request, middle)
        self.assertEqual(self.verify(events=[publication, link, recording]), self.design)
        for events, reason in (
                ([publication, recording], "Incomplete push history"),
                ([publication, push("3", self.design, middle), recording], "Inconsistent push history"),
                ([publication, link, push("4", middle, self.request), recording],
                 "Inconsistent push history|does not match the PR transition"),
                ([publication, link, push("4", self.request, "f" * 40), recording], "Inconsistent push history"),
                ([publication, link, push("4", self.request, middle), recording], "Inconsistent push history"),
                ([publication, push("3", self.request, middle, "2026-01-01T12:05:00Z"), recording],
                 "Incomplete push history")):
            with self.subTest(events=[e["id"] for e in events], reason=reason), \
                    self.assertRaisesRegex(approval.ReviewRequired, reason):
                self.verify(events=events)

    def test_stray_same_ref_push_between_adjacent_boundaries_requires_review(self):
        self.record_approval()
        publication, recording = self.events
        self.assertEqual(self.verify(), self.design)
        stray = dict(recording, id="3", created_at=recording["created_at"],
                     payload=dict(recording["payload"], push_id=13, before=self.request, head="e" * 40))
        other_ref = dict(stray, payload=dict(stray["payload"], ref="refs/heads/other"))
        self.assertEqual(self.verify(events=[publication, other_ref, recording]), self.design)
        with self.assertRaisesRegex(approval.ReviewRequired, "Inconsistent push history"):
            self.verify(events=[publication, stray, recording])

    def test_mixed_case_mentions_cannot_hide_a_withdrawal(self):
        self.record_approval()
        for body in ("@Copilot withdraw", "@COPILOT+model:high revoke approval"):
            comment = self.later(5, body)
            with self.subTest(body=body), self.assertRaisesRegex(approval.ReviewRequired, "Disputed"):
                self.verify(comments=[self.reply, comment])
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[dict(self.reply, body=f"@COPILOT APPROVE {self.request}")])

    def test_corrected_notice_supports_only_revision_specific_recovery(self):
        self.record_approval()
        edited = dict(self.notice(), id=98, updated_at="2026-01-01T12:01:40Z")
        self.assertEqual(self.verify(comments=[edited, self.notice(), self.reply]), self.design)
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[edited, self.notice(), dict(self.reply, body="@copilot approve")])

    def test_pending_request_checks_intervening_edits_even_after_reversion(self):
        self.write("plan.md", self.plan.replace("30", "90"))
        self.revision("change scope", 2)
        self.write("plan.md", self.plan)
        head = self.revision("restore plan", 3)
        with self.assertRaises(approval.ReviewRequired):
            approval.pending_request(FEATURE, self.repository, self.number, head)

    def test_untrusted_incomplete_or_conflicting_evidence_requires_review(self):
        self.record_approval()
        reply = self.reply
        for changes in (
            dict(events=[]), dict(comments=[]), dict(comments=[reply, reply]),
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

    def test_later_generic_answers_require_proof_of_a_distinct_question(self):
        self.record_approval()
        notice = self.notice()
        for reply in (self.reply, dict(self.reply, body="@copilot Q1: A")):
            for body in ("@copilot Q1: A", "@copilot Q1: B stop after this pass"):
                with self.subTest(reply=reply["body"], body=body), self.assertRaises(approval.ReviewRequired):
                    self.verify(comments=[notice, reply, self.later(5, body)])
            for body in ("@copilot withdraw", "@copilot revoke approval", f"@copilot Q1: B reject {self.request}",
                         f"@copilot approve {self.request}"):
                with self.subTest(reply=reply["body"], body=body), self.assertRaises(approval.ReviewRequired):
                    self.verify(comments=[notice, reply, self.later(5, body)])

    def test_later_answer_must_name_a_verified_subsequent_work_question(self):
        self.record_approval()
        previous = self.candidate
        self.write("questions.md", "---\nfeature: 007-login\ngate: converge\nround: 2\nstatus: open\n---\n"
                   "## Q1: Continue convergence?\n")
        self.pr["head"]["sha"] = self.candidate = self.revision("ask about convergence", 5)
        event = dict(self.events[-1], id="3", created_at="2026-01-01T12:05:00Z",
                     payload=dict(self.events[-1]["payload"], push_id=13, before=previous, head=self.candidate))
        for option in ("A", "B"):
            answer = self.later(6, f"@copilot Q1: {option} {self.candidate}")
            with self.subTest(option=option):
                self.assertEqual(self.verify(comments=[self.reply, answer], events=[*self.events, event]), self.design)
                with self.assertRaises(approval.ReviewRequired):
                    self.verify(comments=[self.reply, answer])
                for changed in (dict(answer, updated_at="2026-01-01T12:07:00Z"),
                                dict(answer, body=f"@copilot Q1: {option} {previous}"),
                                dict(answer, body=f"@copilot withdraw {self.candidate}")):
                    with self.assertRaises(approval.ReviewRequired):
                        self.verify(comments=[self.reply, changed], events=[*self.events, event])

    def test_verified_work_answer_survives_later_answered_bookkeeping(self):
        self.record_approval()
        previous = self.candidate
        work = "---\nfeature: 007-login\ngate: converge\nround: 2\nstatus: open\n---\n## Q1: Continue convergence?\n"
        self.write("questions.md", work)
        asked = self.revision("ask about convergence", 5)
        self.write("questions.md", work.replace("status: open", "status: answered"))
        self.pr["head"]["sha"] = self.candidate = self.revision("record the answer", 7)

        def push(event_id, before, head, time):
            return dict(self.events[-1], id=event_id, created_at=time,
                        payload=dict(self.events[-1]["payload"], push_id=int(event_id) + 10, before=before, head=head))

        question = push("3", previous, asked, "2026-01-01T12:05:00Z")
        answered = push("4", asked, self.candidate, "2026-01-01T12:07:00Z")
        answer = self.later(6, f"@copilot Q1: A {asked}")
        self.assertEqual(self.verify(comments=[self.reply, answer], events=[*self.events, question, answered]),
                         self.design)
        stale = dict(answered, created_at="2026-01-01T12:05:30Z")
        for events, comment, reason in (
                ([*self.events, question, stale], answer, "Stale"),
                ([*self.events, question], answer, "timing"),
                ([*self.events, question, answered, dict(answered, id="5", payload=dict(
                    answered["payload"], push_id=15, before=previous))], answer, "timing"),
                ([*self.events, question, answered], dict(answer, updated_at="2026-01-01T12:06:30Z"), "Edited"),
                ([*self.events, answered], answer, "question push"),
                ([*self.events, question, answered], dict(answer, body=f"@copilot Q1: A {self.candidate}"),
                 "Unverified later work question")):
            with self.subTest(reason=reason), self.assertRaisesRegex(approval.ReviewRequired, reason):
                self.verify(comments=[self.reply, comment], events=events)

    def test_only_authenticated_writers_compete_with_the_recorded_answer(self):
        self.record_approval()
        reader = dict(self.later(2, "@copilot withdraw", login="reader"),
                      created_at="2026-01-01T12:02:30Z", updated_at="2026-01-01T12:02:30Z")
        copied = dict(reader, id=301, body=f"@copilot approve {self.request}")
        bot = dict(reader, id=302, user={"login": "helper[bot]", "id": 5, "type": "Bot"})
        writer = dict(reader, id=303, user=dict(reader["user"], login="maintainer", id=40))
        access = {login: dict(self.permission, user=dict(self.permission["user"], login=login, id=uid), **role)
                  for login, uid, role in (("reader", reader["user"]["id"], {"permission": "read", "role_name": "read"}),
                                           ("maintainer", 40, {"permission": "admin", "role_name": "admin"}))}
        permissions = {"reviewer": self.permission, **access}
        for comment in (reader, copied, bot):
            with self.subTest(comment=comment["body"]):
                self.assertEqual(self.verify(comments=[self.reply, comment], permissions=permissions), self.design)
        for comment, known in ((writer, permissions), (reader, {"reviewer": self.permission}),
                               (dict(reader, user=dict(reader["user"], id=99)), permissions)):
            with self.subTest(comment=comment["user"], known=list(known)), self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[self.reply, comment], permissions=known)

    def test_withdrawal_edited_into_an_older_comment_requires_review(self):
        self.record_approval()
        earlier = self.later(0, "@copilot withdraw")
        self.assertEqual(self.verify(comments=[earlier, self.reply]), self.design)
        for updated in ("2026-01-01T12:02:30Z", "2026-01-01T12:05:00Z"):
            edited = dict(earlier, updated_at=updated)
            with self.subTest(updated=updated), self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[edited, self.reply])
            reader = dict(self.permission, role_name="read", permission="read",
                          user=dict(earlier["user"], login="reader", id=45))
            self.assertEqual(self.verify(comments=[dict(edited, user=reader["user"]), self.reply],
                                         permissions={"reviewer": self.permission, "reader": reader}), self.design)

    def test_short_reply_cannot_choose_between_open_requests(self):
        self.record_approval()
        notice = self.notice()
        other = "f" * 40
        competing = dict(notice, id=98, created_at="2026-01-01T12:01:40Z", updated_at="2026-01-01T12:01:40Z",
                         body=f"Approval: {self.repository}#{self.number} {FEATURE} pass 2\n"
                              f"Question: {other}\nDesign: {other}")
        for command in ("@copilot approve", "@copilot Q1: A"):
            with self.subTest(command=command), self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[notice, competing, dict(self.reply, body=command)])
        self.assertEqual(self.verify(comments=[notice, competing, self.reply]), self.design)
        older = dict(competing, created_at="2026-01-01T11:59:00Z", updated_at="2026-01-01T11:59:00Z")
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[older, notice, dict(self.reply, body="@copilot approve")])
        answered = dict(self.reply, id=97, body="@copilot Q1: B", created_at="2026-01-01T11:59:30Z",
                        updated_at="2026-01-01T11:59:30Z")
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[older, answered, notice, dict(self.reply, body="@copilot approve")])
        later = dict(competing, created_at="2026-01-01T12:02:30Z", updated_at="2026-01-01T12:02:30Z")
        self.assertEqual(self.verify(comments=[notice, dict(self.reply, body="@copilot approve"), later]),
                         self.design)

    def test_decline_must_name_the_competing_request_to_settle_it(self):
        self.record_approval()
        request = approval.pending_request(FEATURE, self.repository, self.number, self.request)
        older = self.later(1, "@copilot Q1: B")
        time = approval._comment_time(older)
        for command, expected in (("Q1: B", False), (f"Q1: B {self.request}", True),
                                  ("approve", True), ("approve only if accepted", False)):
            with self.subTest(command=command):
                self.assertEqual(approval._settled([(time - 1, request)], [time + 1], [(older, command)],
                                                   time + 2, {"reviewer": self.permission}), expected)

    def test_answer_naming_one_competing_request_does_not_settle_another(self):
        self.record_approval()

        def competing(question, minute, second):
            time = f"2026-01-01T11:{minute:02d}:{second:02d}Z"
            return dict(self.notice(), id=90 + second, created_at=time, updated_at=time,
                        body=f"Approval: {self.repository}#{self.number} {FEATURE} pass 2\n"
                             f"Question: {question}\nDesign: {question}")

        b, c = "b" * 40, "c" * 40
        notices = [competing(b, 58, 0), competing(c, 58, 30)]
        answer_c = dict(self.later(0, f"@copilot approve {c}"), created_at="2026-01-01T11:59:00Z",
                        updated_at="2026-01-01T11:59:00Z")
        answer_b = dict(answer_c, id=199, body=f"@copilot Q1: B {b}")
        short = dict(self.reply, body="@copilot approve")
        with self.assertRaisesRegex(approval.ReviewRequired, "another approval request"):
            self.verify(comments=[*notices, answer_c, self.notice(), short])
        with self.assertRaisesRegex(approval.ReviewRequired, "another approval request"):
            self.verify(comments=[*notices, answer_c, answer_b, self.notice(), short])
        self.assertEqual(self.verify(comments=[*notices, answer_c, self.notice(), self.reply]), self.design)
        standalone = dict(answer_b, body=f"@copilot approve {b}")
        with self.assertRaisesRegex(approval.ReviewRequired, "another approval request"):
            self.verify(comments=[*notices, answer_c, standalone, self.notice(), short])
        edited = dict(notices[0], updated_at="2026-01-01T12:03:00Z")
        with self.assertRaises(approval.ReviewRequired):
            self.verify(comments=[edited, standalone, self.notice(), short])
        for invalid in (dict(standalone, updated_at="2026-01-01T12:03:00Z"),
                        dict(standalone, body=f"@copilot approve {b} only if the scope is reduced"),
                        dict(standalone, body=f"@copilot Q1: B {b}\nadditional terms")):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(approval.ReviewRequired, "another approval"):
                self.verify(comments=[*notices, answer_c, invalid, self.notice(), short])

    def test_fork_pull_requests_stay_on_manual_review(self):
        self.record_approval()
        fork = dict(self.pr, head=dict(self.pr["head"], repo={"full_name": "contributor/project"}))
        with self.assertRaisesRegex(approval.ReviewRequired, "fork pull requests"):
            self.verify(pr=fork)

    def test_feature_ids_are_posix_and_native_windows_fails_closed(self):
        self.assertEqual(approval.feature_id("specs\\007-login", sep="\\"), FEATURE)
        self.record_approval()
        with patch.dict(os.environ, GITHUB_REPOSITORY=self.repository), \
                patch.object(approval, "NATIVE_WINDOWS", True), redirect_stdout(StringIO()) as out:
            self.assertEqual(approval.main(["--feature-dir", FEATURE, "--pr", "42"]), 1)
        self.assertIn("WSL", out.getvalue())
        self.assertIn("Approval: review required", out.getvalue())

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

    def test_later_work_questions_do_not_replace_the_recording_transition(self):
        self.record_approval()
        for gate in ("implement", "converge"):
            self.write("questions.md", self.question.replace("gate: analyze", f"gate: {gate}"))
            self.candidate = self.revision("ask about work", 6)
            self.pr["head"]["sha"] = self.candidate
            self.assertEqual(self.verify(), self.design)
        self.write("questions.md", self.question)
        self.candidate = self.revision("reopen approval", 7)
        self.pr["head"]["sha"] = self.candidate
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


class ApprovalIntegrationTest(ApprovalHistory):
    plan = (ApprovalHistory.plan + '\nWe don\'t say "keep records".\n\nSelect "name" from "users";\n\n'
            'Say "yes" today.\n\nCopy user\'s file.\n\nThe shell command is "git status".\n\n'
            "```text\nalpha\n\nbeta\n```\n\n| table entry |\n\nRun git status.\n\n"
            "Use user_id here.\n\nMeasure 12 cm carefully.\n\nExample:\n\nKeep this example.\n")

    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, GITHUB_REPOSITORY=self.repository))
        self.enterContext(patch.object(sdd_gates, "GATES", GATES))
        self.args = ["--feature-dir", FEATURE, "--pr", str(self.number)]
        self.ledger = Path(FEATURE, "gates.md")
        self.tasks = Path(FEATURE, "tasks.md").read_text()

    def oracle(self, decision, gate=None, rule=None, **changes):
        head = self.git("rev-parse", "HEAD")
        self.pr["head"]["sha"] = self.candidate = head
        self.pr["body"] = "## Summary\n\n- Fixes #7"
        evidence = self.evidence() | changes
        expected = approval.evaluate(FEATURE, **evidence)
        self.assertEqual((expected.decision, expected.earliest_gate), (decision, gate))
        if rule:
            self.assertIn(rule, [d.rule for d in expected.differences])
        if decision in ("retained", "reopened"):
            self.assertEqual(expected.D, self.design)
        before = self.ledger.read_bytes()
        queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
        for revision in (head, queue):
            result = sdd_gates.evaluate([f"{FEATURE}/spec.md"], draft=True, exempt=False,
                                        candidate=revision, evidence=evidence)
            self.assertEqual(result["approval"], expected)
            self.assertEqual(result["ok"], decision in ("retained", "not approved"), result["messages"])
            self.assertEqual(before, self.ledger.read_bytes())
        with patch.object(approval, "collect", return_value=evidence), redirect_stdout(StringIO()) as out:
            self.assertEqual(approval.main(self.args + ["--apply"]), int(decision != "retained"))
        self.assertIn(approval.render_report(expected, repository=self.repository), out.getvalue())
        fields, _ = approval._parse_record(self.ledger.read_bytes())
        if gate:
            gates = ("clarify", "plan", "tasks", "analyze", "approval", "implement", "converge")
            for key in gates[gates.index(gate):]:
                self.assertEqual(fields[key], "pending")
            self.assertFalse(fields["approved_by"])
        elif decision == "review required":
            self.assertEqual((fields["awaiting"], fields["approved_by"]), ("human", "reviewer"))
        else:
            self.assertEqual(before, self.ledger.read_bytes())

    def test_shared_candidate_matrix(self):
        self.record_approval(tick=False)
        original = self.candidate
        section = TaskApprovalTest.section
        rows = [
            ("research.md", "External evidence", "retained", None, None),
            ("plan.md", self.plan.replace("keep records for", "keep\nrecords for"), "retained", None, "soft-wrap"),
            ("plan.md", self.plan.replace("Copy user's", "Copy user’s"), "review required", None, "ambiguous"),
            ("plan.md", self.plan.replace("Copy user's", "Copy\nuser's"), "review required", None, "ambiguous"),
            ("plan.md", self.plan + "\n# PowerShell\n\nCopy source destination\n", "reopened", "tasks", "structure"),
            ("plan.md", self.plan.replace("don't", "don’t"), "retained", None, "apostrophe"),
            ("plan.md", self.plan.replace('"keep records"', '“keep records”'), "retained", None, "quote-pair"),
            ("plan.md", self.plan.replace("records for 30", "records\nfor 90"), "reopened", "tasks", "material"),
            ("plan.md", self.plan.replace("Do not export", "Do\nexport"),
             "reopened", "tasks", "material"),
            ("plan.md", self.plan.replace("alpha\n\n", "alpha\n"), "reopened", "tasks", "protected"),
            ("plan.md", self.plan.replace('"keep records"', '“keep records"'), "review required", None, "ambiguous"),
            ("plan.md", self.plan.replace('"name" from "users"', '“name” from “users”'),
             "review required", None, "ambiguous"),
            ("plan.md", self.plan.replace('"yes"', '“yes”'), "review required", None, "ambiguous"),
            ("plan.md", self.plan.replace('"git status"', '“git status”'), "review required", None, "ambiguous"),
            ("contracts/new.md", "New contract", "reopened", "tasks", "structure"),
            ("contracts/nested/retention.md", None, "reopened", "tasks", "structure"),
            ("tasks.md", self.tasks.replace("[ ]", "[x]"), "retained", None, "task-tick"),
            ("tasks.md", self.tasks + section, "retained", None, "convergence"),
            ("tasks.md", self.tasks + section.replace("expect 30", "expect 90"), "reopened", "analyze", "material"),
            ("tasks.md", self.tasks + section.replace("for 30", "for 90"), "reopened", "clarify", "scope"),
            # US3.2: a fixed follow-up that adds export to the cited retention obligation proves expanded scope.
            ("tasks.md", self.tasks + section.replace("Keep records", "Keep and export records"),
             "reopened", "clarify", "scope"),
            ("tasks.md", self.tasks + section.replace("FR-001", "FR-999"), "review required", None, "unsupported"),
            # Free-form additions are proven task changes; whether they expand scope is a human decision.
            ("tasks.md", self.tasks + section.replace(TaskApprovalTest.followup, "- [ ] T002 Export all records"),
             "reopened", "analyze", "ambiguous"),
            ("tasks.md", self.tasks + section.replace("Test FR-001", "Implement FR-001"),
             "reopened", "analyze", "ambiguous"),
            ("tasks.md", self.tasks + "  Observed results.\n", "reopened", "analyze", "material"),
            ("tasks.md", self.tasks.split("  Check:")[0], "reopened", "analyze", "material"),
            ("tasks.md", self.tasks + "- [ ] T001 Duplicate\n", "review required", None, "unsupported"),
            ("spec.md", None, "reopened", "clarify", "material"),
            ("tasks.md", None, "reopened", "analyze", "material"),
        ]
        for word in ("table", "git", "user_id", "cm", "this"):
            rows.append(("plan.md", self.plan.replace(word, "changed"), "reopened", "tasks", None))
        for _, path, _, new, gate in MATERIAL_CASES:
            rows.append((path, new + "\n", "reopened", gate, None))
        for path, text, decision, gate, rule in rows:
            with self.subTest(path=path, text=text):
                self.git("checkout", "-q", "--detach", "-f", original)
                if text is None:
                    Path(FEATURE, path).unlink()
                else:
                    self.write(path, text)
                self.commit("edit candidate")
                self.oracle(decision, gate, rule)

    def test_incomplete_or_disputed_evidence(self):
        self.record_approval()
        for changes in ({"events": []}, {"comments": []}, {"head": self.design},
                        {"comments": [dict(self.reply, updated_at="2026-01-01T12:03:00Z")]},
                        {"comments": [self.reply, dict(self.reply, id=102, body="@copilot withdraw")]},
                        {"permission": dict(self.permission, permission="read")}):
            with self.subTest(changes=changes):
                self.git("restore", "--", str(self.ledger))
                self.oracle("review required", **changes)

    def test_queue_only_change_and_independent_validation(self):
        self.record_approval()
        self.write("contracts/nested/retention.md", "Queue only.\n")
        head = self.squash_for_queue()
        paths = [f"{FEATURE}/spec.md"]
        for sha, decision in ((head, "retained"), (self.git("rev-parse", "HEAD"), "reopened")):
            result = sdd_gates.evaluate(paths, draft=False, exempt=False, unresolved=1,
                                        candidate=sha, evidence=self.evidence())
            self.assertEqual(result["approval"].decision, decision)
            self.assertFalse(result["ok"])
            self.assertIn("unresolved", " ".join(result["messages"]))

    def test_committed_withdrawal_is_checked_against_the_original_approval(self):
        self.record_approval()
        approved = self.ledger.read_text()
        withdrawn = approved.replace("approval: approved", "approval: pending")
        reopened = withdrawn.replace("analyze: passed", "analyze: pending")
        for ledger, decision in ((withdrawn, "review required"), (reopened, "not approved")):
            self.write("gates.md", ledger)
            head = self.revision("withdraw approval", 6)
            queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
            for revision in (head, queue):
                with self.subTest(ledger=decision, queue=revision == queue):
                    # Pending candidates arrive without approval evidence; history comes from the PR head.
                    result = sdd_gates.evaluate([f"{FEATURE}/spec.md"], draft=True, exempt=False,
                                                candidate=revision, evidence={})
                    self.assertEqual(result["approval"].decision, decision)
                    self.assertEqual(result["ok"], decision == "not approved", result["messages"])
            self.git("reset", "-q", "--hard", "HEAD~1")

    def test_queue_only_ledger_downgrade_cannot_pass_a_ready_queue(self):
        self.record_approval()
        head = self.git("rev-parse", "HEAD")
        reopened = self.ledger.read_text().replace("approval: approved", "approval: pending")
        self.write("gates.md", reopened.replace("analyze: passed", "analyze: pending"))
        self.git("add", "-A")
        queue = self.git("commit-tree", self.git("write-tree"), "-p", head, "-m", "squash")
        self.git("switch", "-q", "--detach", queue)
        # A queue entry comes from a ready PR, so a queue-only withdrawal still fails the mandatory check.
        result = sdd_gates.evaluate([f"{FEATURE}/spec.md"], draft=False, exempt=False, candidate=queue,
                                    approval_history=head, evidence=self.evidence())
        self.assertEqual(result["approval"].decision, "not approved")
        self.assertFalse(result["ok"])
        self.assertIn("approval", " ".join(result["messages"]))

    def test_failed_evidence_reads_keep_proven_drift_at_both_entry_points(self):
        self.record_approval()
        approved = self.candidate
        failed = approval.ReviewRequired("Authenticated GitHub read failed or timed out")
        pr = dict(self.pr, comments=1)
        for material in (False, True):
            self.git("checkout", "-q", "--detach", "-f", approved)
            if material:
                self.write("plan.md", self.plan.replace("30", "90"))
                self.commit("change retention")
            head = self.pr["head"]["sha"] = self.candidate = self.git("rev-parse", "HEAD")
            pr = dict(self.pr, comments=1)
            expected = ("reopened", "tasks") if material else ("review required", None)
            for read in ([pr, failed], [pr, [[self.reply]], failed]):
                with self.subTest(material=material, read=len(read)):
                    self.git("checkout", "-q", "--detach", "-f", head)
                    before = self.ledger.read_bytes()
                    with patch.object(approval, "_api", side_effect=read), redirect_stdout(StringIO()) as out:
                        self.assertEqual(approval.main(self.args), 1)
                    self.assertIn(f"Approval: {expected[0]}", out.getvalue())
                    self.assertIn("read failed", out.getvalue())
                    self.assertEqual(before, self.ledger.read_bytes())
                    if material:
                        self.assertIn(f"plan.md (old L3 → new L3): material — 30 → 90 · first material at {head}",
                                      out.getvalue())
                    with patch.object(approval, "_api", side_effect=read), redirect_stdout(StringIO()):
                        self.assertEqual(approval.main(self.args + ["--apply"]), 1)
                    fields, _ = approval._parse_record(self.ledger.read_bytes())
                    if material:
                        self.assertEqual((fields["tasks"], fields["analyze"], fields["approval"],
                                          fields["approved_by"]), ("pending", "pending", "pending", ""))
                    else:
                        self.assertEqual((fields["approval"], fields["approved_by"], fields["awaiting"]),
                                         ("approved", "reviewer", "human"))
            snapshot = dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events],
                            permissions={"reviewer": self.permission}, recheck=[[self.reply]])
            for data in (dict(snapshot, pages=[[]]), dict(snapshot, event_pages=[])):
                with self.subTest(material=material, staged=data), patch.dict(os.environ, PR=str(self.number)), \
                        patch.object(staged_approval, "_api", side_effect=AssertionError):
                    self.git("checkout", "-q", "--detach", "-f", head)
                    before = self.ledger.read_bytes()
                    evidence = sdd_gates.collect_approval([f"{FEATURE}/plan.md"], head, data)
                    for draft in (True, False):
                        result = sdd_gates.evaluate([f"{FEATURE}/plan.md"], draft=draft, exempt=False,
                                                    candidate=head, evidence=evidence,
                                                    uncovered=lambda: "")
                        decision = result["approval"]
                        self.assertFalse(result["ok"])
                        self.assertEqual((decision.decision, decision.earliest_gate), expected)
                        self.assertIn("Incomplete", decision.unavailable_reason)
                        blocking = [d for d in decision.differences if not d.allowed]
                        self.assertEqual([d.path for d in blocking], ["plan.md"] if material else [])
                        if material:
                            self.assertEqual(blocking[0].revision, head)
                    self.assertEqual(before, self.ledger.read_bytes())

    def test_exempt_pull_requests_skip_staged_approval_but_ordinary_ones_do_not(self):
        self.record_approval()
        head = self.git("rev-parse", "HEAD")
        paths = [f"{FEATURE}/spec.md", "tooling/ci/approval.py"]
        with patch.object(staged_approval, "evaluate", side_effect=AssertionError("staged evaluation ran")):
            for draft in (True, False):
                result = sdd_gates.evaluate(paths, draft=draft, exempt=True, candidate=head, evidence=None,
                                            checkout_head=head)
                self.assertTrue(result["ok"], result["messages"])
                self.assertNotIn("approval", result)
        ordinary = sdd_gates.evaluate(paths, draft=True, exempt=False, candidate=head, evidence=None,
                                      checkout_head=head)
        self.assertFalse(ordinary["ok"])
        self.assertEqual(ordinary["approval"].decision, "review required")

    def test_original_claim_precedes_every_helper_and_survives_no_mutation(self):
        self.record_approval()
        original = self.ledger.read_bytes()
        normal = sdd_gates.run_gates
        queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
        for sha in (self.candidate, queue):
            for action in ("rewrite", "replace", "remove", "metadata", "phase"):
                events = []

                def compare(*args, **kwargs):
                    events.append("approval")
                    return approval.evaluate(*args, **kwargs)

                def helper(command, *args):
                    events.append(command)
                    if command == "check":
                        if action == "rewrite":
                            self.ledger.write_bytes(original.replace(b"approval: approved", b"approval: pending"))
                        elif action == "replace":
                            other = self.ledger.with_suffix(".tmp")
                            other.write_bytes(original)
                            other.replace(self.ledger)
                        elif action == "remove":
                            self.ledger.unlink()
                        return 0, "ok"
                    if command == "get" and action == "metadata":
                        return 0, json.dumps(dict(approval._parse_record(original)[0], implement="done"))
                    if command == "phase" and action == "phase":
                        self.ledger.write_bytes(original + b"changed\n")
                    return normal(command, *args)

                with self.subTest(sha=sha, action=action), patch.object(sdd_gates, "run_gates", side_effect=helper), \
                        patch.object(staged_approval, "evaluate", side_effect=compare):
                    self.ledger.write_bytes(original)
                    result = sdd_gates.evaluate([f"{FEATURE}/spec.md"], draft=True, exempt=False,
                                                candidate=sha, evidence=self.evidence())
                    self.assertEqual(events[:2], ["approval", "check"])
                    self.assertFalse(result["ok"])
                    self.assertEqual(result["approval"].decision, "review required")
                    self.assertEqual(result["ledger_dir"], "")
                    if action in ("rewrite", "replace", "remove"):
                        self.assertEqual(events, ["approval", "check"])

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_workflow_reader_and_tokenless_pr_and_queue_summary(self):
        self.record_approval()
        self.write("plan.md", self.plan.replace("30", "90"))
        head = self.squash_for_queue()
        workflow = (ROOT / "tooling/tests/fixtures/approval/staged-steps.yml").read_text(encoding="utf-8")

        def step(name):
            block = workflow.split(f"      - name: {name}\n", 1)[1].split("\n      - name:", 1)[0]
            return dedent(block.split("        run: |\n", 1)[1])

        runner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        pr = dict(self.pr, comments=4, draft=True, labels=[], base={"repo": {"full_name": self.repository}})
        (runner / "pr.json").write_text(json.dumps(pr))
        (runner / "paths").write_text(f"{FEATURE}/spec.md\n")
        ledger_script = Path(".specify/extensions/agentic/scripts/python/gates.py")
        ledger_script.parent.mkdir(parents=True)
        shutil.copyfile(GATES, ledger_script)
        env = dict(os.environ, PR="42", RUNNER_TEMP=str(runner), EVENT_BASE_SHA=self.design,
                   HARNESS=str(ROOT / "tooling/ci"), GITHUB_OUTPUT="outputs")
        env.pop("GH_TOKEN", None)
        fake = r"""timeout() { shift; "$@"; }
        gh() {
          case "$*" in
            *--paginate*--slurp*issues/42/comments*) echo "$PAGES" ;;
            *events*) if [[ "$*" == *page=1 ]]; then echo "$EVENT_PAGE"; else echo '[]'; fi ;;
            *collaborators/absent/permission) echo '{"message":"Not Found"}'; return 1 ;;
            *collaborators/malformed/permission) echo 'invalid' ;;
            *collaborators/reviewer/permission) echo "$ACCESS" ;;
            *pulls/42) cat "$RUNNER_TEMP/pr.json" ;;
            *) exit 1 ;;
          esac
        }
        """
        pages = [[dict(self.reply, id=100, body="unrelated text"),
                  self.later(1, "@Copilot continue", "absent"),
                  self.later(2, "@copilot continue", "malformed")], [self.reply]]
        queue = self.git("rev-parse", "HEAD")
        for candidate, history, paths, code, decision in (
                (head, "", "", 1, "review required"),
                (queue, head, str(runner / "paths"), 1, "reopened")):
            with self.subTest(decision=decision):
                self.git("switch", "-q", "--detach", candidate)
                Path("outputs").write_text("")
                inputs = dict(env, HEAD_SHA=candidate, APPROVAL_HISTORY=history, CHANGED_FILES=paths,
                              GITHUB_STEP_SUMMARY=decision)
                reader = dict(inputs, GH_TOKEN="fixture", PAGES=json.dumps(pages), EVENT_PAGE=json.dumps(self.events),
                              ACCESS=json.dumps(self.permission))
                subprocess.run(["bash", "-c", fake + step("Collect approval evidence")], check=True, env=reader)
                evidence = Path(Path("outputs").read_text().strip().removeprefix("file="))
                self.assertEqual(evidence.parent, runner)
                self.assertEqual(evidence.stat().st_mode & 0o077, 0)
                self.assertNotIn("unrelated text", evidence.read_text())
                roles = json.loads(evidence.read_text())["permissions"]
                self.assertIsNone(roles["absent"])
                self.assertIsNone(roles["malformed"])
                self.assertEqual(roles["reviewer"], self.permission)
                if not history:
                    untrusted = dict(inputs, EVIDENCE=str(evidence), HARNESS=str(runner))
                    blocked = subprocess.run(["bash", "-c", step("Evaluate gates")], env=untrusted,
                                             capture_output=True, text=True)
                    self.assertNotEqual(blocked.returncode, 0)
                    self.assertIn("review required", blocked.stdout)
                    self.assertFalse(evidence.exists())
                    Path("outputs").write_text("")
                    subprocess.run(["bash", "-c", fake + step("Collect approval evidence")], check=True, env=reader)
                    evidence = Path(Path("outputs").read_text().strip().removeprefix("file="))
                result = subprocess.run(["bash", "-c", step("Evaluate gates")], env=dict(inputs, EVIDENCE=str(evidence)),
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertFalse(evidence.exists())
                summary = Path(decision).read_text()
                self.assertIn(f"Approval: {decision}", summary)
                self.assertIn("complete-coverage", summary.lower())
                if history:
                    self.assertIn("30 → 90", summary)
                    self.assertIn("Earliest gate: tasks", summary)
                    stale = subprocess.run(["bash", "-c", fake + step("Collect approval evidence")],
                                           env=dict(reader, APPROVAL_HISTORY=queue), capture_output=True, text=True)
                    self.assertNotEqual(stale.returncode, 0)
                    self.assertIn("live PR head", stale.stderr)
                self.assertLess(summary.index("Next action:"), summary.index("Current validation:"))
                self.assertNotIn(self.reply["body"], summary)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_staged_steps_check_copilot_review_like_the_mandatory_evaluator(self):
        self.record_approval()
        self.write("plan.md", self.plan.replace("30", "90"))
        head = self.squash_for_queue()
        queue = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", self.design)
        workflow = (ROOT / "tooling/tests/fixtures/approval/staged-steps.yml").read_text(encoding="utf-8")
        script = dedent(workflow.split("      - name: Evaluate gates\n", 1)[1].split("        run: |\n", 1)[1])
        runner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        ledger_script = Path(".specify/extensions/agentic/scripts/python/gates.py")
        ledger_script.parent.mkdir(parents=True)
        shutil.copyfile(GATES, ledger_script)
        pr = dict(self.pr, comments=1, draft=False, labels=[],
                  base={"ref": "main", "repo": {"full_name": self.repository}})
        (runner / "pr.json").write_text(json.dumps(pr))
        (runner / "paths").write_text(f"{FEATURE}/spec.md\n")
        snapshot = json.dumps(dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events], coverage=None,
                                   permissions={"reviewer": self.permission}, recheck=[[self.reply]]))
        review = {"user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}, "state": "COMMENTED",
                  "body": "", "commit_id": head, "submitted_at": "2026-01-01T12:10:00Z"}
        env = dict(os.environ, PR=str(self.number), RUNNER_TEMP=str(runner), EVENT_BASE_SHA=self.design,
                   HARNESS=str(ROOT / "tooling/ci"), GITHUB_OUTPUT=os.devnull, GITHUB_STEP_SUMMARY=os.devnull,
                   UNRESOLVED_THREADS="0", ESCALATED_THREADS="0")
        env.pop("GH_TOKEN", None)
        loaded = sdd_gates.REVIEWS_NOT_LOADED
        for queued, candidate, decision in ((False, head, "review required"), (True, queue, "reopened")):
            inputs = dict(env, HEAD_SHA=candidate, APPROVAL_HISTORY=head if queued else "",
                          CHANGED_FILES=str(runner / "paths") if queued else "")
            for reviews, missing in (([review], ""), ([], "no completed Copilot review"),
                                     ([dict(review, commit_id=self.design)], "changed since"), (None, loaded)):
                with self.subTest(queued=queued, missing=missing):
                    self.git("switch", "-q", "--detach", candidate)
                    stored = runner / "reviews.jsonl"
                    stored.unlink(missing_ok=True)
                    if reviews is not None:
                        stored.write_text("".join(json.dumps(r) + "\n" for r in reviews))
                    evidence = runner / "evidence.json"
                    evidence.write_text(snapshot)
                    run = subprocess.run(["bash", "-c", script], env=dict(inputs, EVIDENCE=str(evidence)),
                                         capture_output=True, text=True)
                    self.assertEqual(run.returncode, 1, run.stderr)
                    self.assertIn(f"Approval: {decision}", run.stdout)
                    if missing:
                        self.assertIn("Copilot code review required", run.stdout)
                        self.assertIn(missing, run.stdout)
                    else:
                        self.assertNotIn("Copilot code review required", run.stdout)
                    if reviews is not None:
                        self.assertNotIn(loaded, run.stdout)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_staged_steps_retain_only_with_both_boundaries_and_a_coverage_guarantee(self):
        self.record_approval()
        self.write("gates.md", self.ledger.read_text().replace("awaiting: agent",
                                                             "awaiting: none\nimplement: done\nconverge: converged"))
        self.pr["head"]["sha"] = self.candidate = head = self.revision("ready", 5)
        self.git("update-ref", "refs/remotes/origin/main", self.design)
        queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
        workflow = (ROOT / "tooling/tests/fixtures/approval/staged-steps.yml").read_text(encoding="utf-8")

        def step(name):
            block = workflow.split(f"      - name: {name}\n", 1)[1].split("\n      - name:", 1)[0]
            return dedent(block.split("        run: |\n", 1)[1])

        runner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        # Trusted test-only coverage source: a disposable harness copy; production coverage still fails closed.
        guaranteed = runner / "guaranteed/tooling/ci"
        guaranteed.mkdir(parents=True)
        for module in (ROOT / "tooling/ci").glob("*.py"):
            shutil.copyfile(module, guaranteed / module.name)
        with (guaranteed / "approval.py").open("a", encoding="utf-8") as source:
            source.write("\n\ndef _verify_coverage(*args, **kwargs):\n    return None\n")
        helper = runner / "guaranteed/.specify/extensions/agentic/scripts/python/gates.py"
        helper.parent.mkdir(parents=True)
        shutil.copyfile(GATES, helper)
        ledger_script = Path(".specify/extensions/agentic/scripts/python/gates.py")
        ledger_script.parent.mkdir(parents=True)
        shutil.copyfile(GATES, ledger_script)
        pr = dict(self.pr, comments=1, draft=False, labels=[],
                  base={"ref": "main", "repo": {"full_name": self.repository}})
        (runner / "pr.json").write_text(json.dumps(pr))
        (runner / "paths").write_text(f"{FEATURE}/spec.md\n")
        (runner / "reviews.jsonl").write_text(json.dumps(
            {"user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}, "state": "COMMENTED",
             "body": "", "commit_id": head, "submitted_at": "2026-01-01T12:10:00Z"}) + "\n")
        fake = r"""timeout() { shift; "$@"; }
        gh() {
          case "$*" in
            *--paginate*--slurp*issues/42/comments*) echo "$PAGES" ;;
            *events*) if [[ "$*" == *page=1 ]]; then echo "$EVENT_PAGE"; else echo '[]'; fi ;;
            *collaborators/reviewer/permission) echo "$ACCESS" ;;
            *pulls/42) cat "$RUNNER_TEMP/pr.json" ;;
            *) exit 1 ;;
          esac
        }
        """
        env = dict(os.environ, PR="42", RUNNER_TEMP=str(runner), EVENT_BASE_SHA=self.design,
                   UNRESOLVED_THREADS="0", ESCALATED_THREADS="0", GITHUB_STEP_SUMMARY=os.devnull,
                   PAGES=json.dumps([[self.reply]]), ACCESS=json.dumps(self.permission))
        env.pop("GH_TOKEN", None)
        publication, recording = self.events
        for queued in (False, True):
            inputs = dict(env, HEAD_SHA=queue if queued else head, APPROVAL_HISTORY=head if queued else "",
                          CHANGED_FILES=str(runner / "paths") if queued else "")
            for harness, events, decision in ((guaranteed, self.events, "retained"),
                                              (guaranteed, [recording], "review required"),
                                              (guaranteed, [publication], "review required"),
                                              (ROOT / "tooling/ci", self.events, "review required")):
                with self.subTest(queued=queued, harness=harness.parent.parent.name, events=len(events),
                                  decision=decision):
                    self.git("switch", "-q", "--detach", queue if queued else head)
                    outputs = runner / "outputs"
                    outputs.write_text("")
                    subprocess.run(["bash", "-c", fake + step("Collect approval evidence")], check=True,
                                   env=dict(inputs, GH_TOKEN="fixture", GITHUB_OUTPUT=str(outputs),
                                            EVENT_PAGE=json.dumps(events)))
                    evidence = Path(outputs.read_text().strip().removeprefix("file="))
                    self.assertIsNone(json.loads(evidence.read_text())["coverage"])
                    run = subprocess.run(["bash", "-c", step("Evaluate gates")], capture_output=True, text=True,
                                         env=dict(inputs, EVIDENCE=str(evidence), HARNESS=str(harness),
                                                  GITHUB_OUTPUT=os.devnull))
                    self.assertFalse(evidence.exists())
                    self.assertIn(f"Approval: {decision}", run.stdout)
                    self.assertEqual(run.returncode, int(decision != "retained"), run.stderr + run.stdout)
                    if decision == "retained":
                        self.assertIn("✅ Passed", run.stdout)
                        self.assertIn(self.design, run.stdout)
                    elif harness != guaranteed:
                        self.assertIn("complete-coverage", run.stdout.lower())
                    else:
                        self.assertNotIn("Approval: retained", run.stdout)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_staged_steps_hand_failed_reads_to_the_tokenless_evaluator(self):
        self.record_approval()
        approved = self.candidate
        self.git("update-ref", "refs/remotes/origin/main", self.design)
        workflow = (ROOT / "tooling/tests/fixtures/approval/staged-steps.yml").read_text(encoding="utf-8")

        def step(name):
            block = workflow.split(f"      - name: {name}\n", 1)[1].split("\n      - name:", 1)[0]
            return dedent(block.split("        run: |\n", 1)[1])

        runner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (runner / "paths").write_text(f"{FEATURE}/spec.md\n")
        fake = r"""timeout() { shift; "$@"; }
        gh() {
          case "$*" in
            *--paginate*--slurp*issues/42/comments*)
              calls="$(cat "$RUNNER_TEMP/comment-reads" 2>/dev/null || echo 0)"
              echo "$((calls + 1))" > "$RUNNER_TEMP/comment-reads"
              if [[ "$calls" == 0 && "$FAIL" == comments ]] || [[ "$calls" == 1 && "$FAIL" == recheck ]]; then
                return 1
              fi
              if [[ "$calls" == 1 && "$FAIL" == edited ]]; then echo "$EDITED"; else echo "$PAGES"; fi ;;
            *events*) [[ "$FAIL" != events ]] || return 1
              if [[ "$*" == *page=1 ]]; then echo "$EVENT_PAGE"; else echo '[]'; fi ;;
            *collaborators/reviewer/permission) echo "$ACCESS" ;;
            *pulls/42) [[ "$FAIL" != pull ]] || return 1; cat "$RUNNER_TEMP/pr.json" ;;
            *) exit 1 ;;
          esac
        }
        """
        env = dict(os.environ, PR="42", RUNNER_TEMP=str(runner), EVENT_BASE_SHA=self.design,
                   HARNESS=str(ROOT / "tooling/ci"), UNRESOLVED_THREADS="0", ESCALATED_THREADS="0",
                   GITHUB_STEP_SUMMARY=os.devnull, PAGES=json.dumps([[self.reply]]),
                   EDITED=json.dumps([[dict(self.reply, updated_at="2026-01-01T12:06:00Z")]]),
                   EVENT_PAGE=json.dumps(self.events), ACCESS=json.dumps(self.permission))
        env.pop("GH_TOKEN", None)
        reasons = {"events": "repository event read failed", "comments": "PR comment read failed",
                   "pull": "live PR read failed", "recheck": "PR comment read failed",
                   "edited": "comments changed", None: "complete-coverage"}
        for material in (False, True):
            self.git("checkout", "-q", "--detach", "-f", approved)
            if material:
                self.write("plan.md", self.plan.replace("30", "90"))
                self.commit("change retention")
            head = self.pr["head"]["sha"] = self.git("rev-parse", "HEAD")
            queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
            ledger_script = Path(".specify/extensions/agentic/scripts/python/gates.py")
            pr = dict(self.pr, comments=1, draft=False, labels=[],
                      base={"ref": "main", "repo": {"full_name": self.repository}})
            (runner / "pr.json").write_text(json.dumps(pr))
            (runner / "reviews.jsonl").write_text(json.dumps(
                {"user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}, "state": "COMMENTED",
                 "body": "", "commit_id": head, "submitted_at": "2026-01-01T12:10:00Z"}) + "\n")
            expected = "Approval: reopened" if material else "Approval: review required"
            for queued in (False, True):
                inputs = dict(env, HEAD_SHA=queue if queued else head, APPROVAL_HISTORY=head if queued else "",
                              CHANGED_FILES=str(runner / "paths") if queued else "")
                for failure, reason in reasons.items():
                    with self.subTest(material=material, queued=queued, failure=failure):
                        self.git("switch", "-q", "--detach", queue if queued else head)
                        ledger_script.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(GATES, ledger_script)
                        before = self.ledger.read_bytes()
                        (runner / "comment-reads").unlink(missing_ok=True)
                        outputs = runner / "outputs"
                        outputs.write_text("")
                        reader = subprocess.run(["bash", "-c", fake + step("Collect approval evidence")],
                                                env=dict(inputs, GH_TOKEN="fixture", GITHUB_OUTPUT=str(outputs),
                                                         FAIL=failure or ""), capture_output=True, text=True)
                        # A failed read is handed to the evaluator, never a skipped or passing step.
                        self.assertEqual(reader.returncode, 0, reader.stderr)
                        evidence = Path(outputs.read_text().strip().removeprefix("file="))
                        if failure in ("events", "comments", "pull", "recheck"):
                            self.assertEqual(json.loads(evidence.read_text()), {"unavailable": failure})
                        run = subprocess.run(["bash", "-c", step("Evaluate gates")], capture_output=True, text=True,
                                             env=dict(inputs, EVIDENCE=str(evidence), GITHUB_OUTPUT=os.devnull))
                        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
                        self.assertFalse(evidence.exists())
                        self.assertIn(expected, run.stdout)
                        self.assertIn(reason, run.stdout.lower() if failure is None else run.stdout)
                        self.assertIn("❌ Failed", run.stdout)
                        if material:
                            self.assertIn("Earliest gate: tasks", run.stdout)
                            self.assertIn(f"30 → 90 · first material at {head}", run.stdout)
                        # Only the agent's --apply records a reset; the staged steps never write the ledger.
                        self.assertEqual(before, self.ledger.read_bytes())
                        Path(ledger_script).unlink()

    def installation_fixture(self):
        self.record_approval()
        self.write("gates.md", self.ledger.read_text().replace("awaiting: agent",
                                                             "awaiting: none\nimplement: done\nconverge: converged"))
        head = self.revision("ready", 5)
        queue = self.git("commit-tree", "HEAD^{tree}", "-m", "squash")
        runner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (runner / "paths").write_text(f"{FEATURE}/plan.md\n")
        (runner / "pr.json").write_text(json.dumps(dict(self.pr, draft=False, labels=[], base={"ref": "main"})))
        self.git("update-ref", "refs/remotes/origin/main", self.design)
        (runner / "reviews.jsonl").write_text(json.dumps(
            {"user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}, "state": "COMMENTED",
             "body": "", "commit_id": head, "submitted_at": "2026-01-01T12:10:00Z"}) + "\n")
        env = dict(os.environ, RUNNER_TEMP=str(runner), EVENT_BASE_SHA=self.design,
                   HEAD_SHA=head, APPROVAL_HISTORY="", CHANGED_FILES="", GITHUB_OUTPUT=os.devnull,
                   GITHUB_STEP_SUMMARY=os.devnull, PR=str(self.number), UNRESOLVED_THREADS="0", ESCALATED_THREADS="0")
        return head, queue, runner, env

    @staticmethod
    def evaluate_step(workflow):
        step = workflow.split("      - name: Evaluate gates\n", 1)[1].split("\n      - name:", 1)[0]
        return dedent(step.split("        run: |\n", 1)[1])

    def installation_cases(self, script, harness, head, queue, runner, env):
        """The same PR and queue pass and failure cases through one workflow invocation and trusted harness."""
        env = dict(env, HARNESS=str(harness))

        def check(inputs, expected, message):
            run = subprocess.run(["bash", "-c", script], env=inputs, capture_output=True, text=True)
            self.assertEqual(run.returncode, expected, run.stderr + run.stdout)
            self.assertIn(message, run.stdout)
            self.assertNotIn("Approval: retained", run.stdout)

        for queued in (False, True):
            with self.subTest(harness=str(harness), queued=queued):
                self.git("switch", "-q", "--detach", queue if queued else head)
                inputs = env if not queued else dict(env, CHANGED_FILES=str(runner / "paths"),
                                                     APPROVAL_HISTORY=head, HEAD_SHA=queue)
                check(inputs, 0, "Passed")
                for name, changed in (("plan.md", self.plan.replace("30", "90")),
                                      ("tasks.md", self.tasks.replace("Set retention", "Relax retention"))):
                    path = Path(FEATURE, name)
                    original = path.read_bytes()
                    self.write(name, changed)
                    check(inputs, 1, "changed after the implementation was approved")
                    path.write_bytes(original)
                check(dict(inputs, UNRESOLVED_THREADS="1"), 1, "unresolved review")
                ledger = self.ledger.read_bytes()
                self.ledger.write_bytes(ledger.replace(b"implement: done", b"implement: pending"))
                check(inputs, 1, "implement")
                self.ledger.write_bytes(ledger)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_installation_keeps_mandatory_checks_without_importing_the_verifier(self):
        head, queue, runner, env = self.installation_fixture()
        script = self.evaluate_step((ROOT / ".github/workflows/sdd-gates.yml").read_text(encoding="utf-8"))
        harness = runner / "trusted/tooling/ci"
        harness.mkdir(parents=True)
        for module in (ROOT / "tooling/ci").glob("*.py"):
            if module.name != "approval.py":
                shutil.copyfile(module, harness / module.name)
        helper = runner / "trusted/.specify/extensions/agentic/scripts/python/gates.py"
        helper.parent.mkdir(parents=True)
        shutil.copyfile(GATES, helper)
        for installed in ("absent", "installed"):
            if installed == "installed":
                shutil.copyfile(ROOT / "tooling/ci/approval.py", harness / "approval.py")
            self.installation_cases(script, harness, head, queue, runner, env)
        # Kept separate: the mandatory invocation never imports the staged verifier, even when installed.
        (harness / "approval.py").write_text("raise AssertionError('staged verifier imported')\n")
        self.installation_cases(script, harness, head, queue, runner, env)
        invalid = subprocess.run([sys.executable, "-I", str(harness / "sdd_gates.py"), "--unknown"],
                                 env=env, capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("usage", invalid.stderr.lower())

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "workflow needs bash and jq")
    def test_pinned_pre_installation_harness_keeps_the_same_results(self):
        # main before installation: its own gate scripts, ledger helper and live Evaluate invocation.
        def pinned(*args):
            return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)

        if pinned("cat-file", "-e", f"{PRE_INSTALLATION}^{{commit}}").returncode:
            self.skipTest(f"pinned pre-installation commit {PRE_INSTALLATION[:7]} is not in this checkout")
        head, queue, runner, env = self.installation_fixture()
        archive = pinned("archive", PRE_INSTALLATION, "tooling/ci", LEDGER_HELPER)
        self.assertEqual(archive.returncode, 0, archive.stderr)
        trusted = runner / "pre-installation"
        with tarfile.open(fileobj=BytesIO(archive.stdout)) as tree:
            tree.extractall(trusted, filter="data")
        harness = trusted / "tooling/ci"
        self.assertFalse((harness / "approval.py").exists())
        # That harness runs the ledger helper from the checkout; supply the pinned one there, outside history.
        Path(LEDGER_HELPER).parent.mkdir(parents=True)
        shutil.copyfile(trusted / LEDGER_HELPER, LEDGER_HELPER)
        live = pinned("show", f"{PRE_INSTALLATION}:.github/workflows/sdd-gates.yml")
        self.assertEqual(live.returncode, 0, live.stderr)
        for workflow in (live.stdout.decode("utf-8"),
                         (ROOT / ".github/workflows/sdd-gates.yml").read_text(encoding="utf-8")):
            self.installation_cases(self.evaluate_step(workflow), harness, head, queue, runner, env)

    def test_offline_reader_never_retries_missing_or_stale_evidence_with_github(self):
        self.record_approval()
        pr = dict(self.pr, comments=1)
        snapshot = dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events],
                        permissions={"reviewer": self.permission}, recheck=[[self.reply]])
        with patch.dict(os.environ, PR="42"), patch.object(staged_approval, "_api", side_effect=AssertionError):
            for data, expected in ((snapshot, "retained"), (None, "review required"),
                                   (dict(snapshot, permissions={}), "review required"),
                                   (dict(snapshot, pages=[[]]), "review required"),
                                   (dict(snapshot, coverage={"source": "forged"}), "review required"),
                                   (dict(snapshot, complete=True), "review required"),
                                   (dict(snapshot, live=dict(pr, updated_at="changed")), "review required"),
                                   (dict(snapshot, recheck=[[]]), "review required"),
                                   ({"unavailable": "events"}, "review required"),
                                   (dict(snapshot, unavailable="events"), "review required"),
                                   ({"unavailable": ["events"]}, "review required"),
                                   ({"unavailable": "forged"}, "review required")):
                with self.subTest(expected=expected, data=data):
                    evidence = sdd_gates.collect_approval([f"{FEATURE}/spec.md"], self.candidate, data)
                    decision = staged_approval.evaluate(FEATURE, candidate=self.candidate, **evidence)
                    self.assertEqual(decision.decision, expected)
            # Only the fixed read vocabulary is named; contradictory or unknown handoffs stay invalid.
            for data, reason in (({"unavailable": "events"}, "repository event read failed"),
                                 ({"unavailable": "recheck"}, "final PR comment read failed"),
                                 (dict(snapshot, unavailable="events"), "Invalid approval evidence"),
                                 ({"unavailable": "forged"}, "Invalid approval evidence")):
                with self.subTest(reason=reason), redirect_stderr(StringIO()):
                    evidence = sdd_gates.collect_approval([f"{FEATURE}/spec.md"], self.candidate, data)
                    self.assertIn(reason, evidence["unavailable"])
                    self.assertEqual(set(evidence), {"repository", "number", "head", "unavailable"})

    def test_fresh_approval_advances_baseline_only_after_new_reply(self):
        self.record_approval()
        first_notice = self.notice()
        self.write("plan.md", self.plan.replace("30", "90"))
        self.write("gates.md", self.analyzed.replace("analyze: passed", "analyze: in-progress")
                   + "approval: pending\nawaiting: agent\n---\n")
        old_design = self.design
        self.design = self.revision("reopen approval", 5)
        self.oracle("not approved")
        self.analyzed = self.analyzed.replace("passes: 1", "passes: 2")
        self.question = self.question.replace("round: 1", "round: 2").replace("pass 1", "pass 2")
        self.question = self.question.replace(old_design, self.design)
        self.write("questions.md", self.question)
        self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
        self.request = self.revision("second request", 6)
        original = self.reply
        self.reply = dict(original, id=102, body=f"@copilot approve {self.request}",
                          created_at="2026-01-01T12:07:00Z", updated_at="2026-01-01T12:07:00Z")
        self.record_approval(tick=False, minute=8)
        self.oracle("retained", comments=[original, self.reply])
        notice = dict(self.notice(), id=100, body=self.notice()["body"].replace("pass 1", "pass 2"),
                      created_at="2026-01-01T12:06:30Z", updated_at="2026-01-01T12:06:30Z")
        short = dict(self.reply, body="@copilot approve")
        self.assertEqual(self.verify(comments=[first_notice, original, notice, short]), self.design)
        for prior, settlement in (
                (first_notice, dict(original, body=original["body"] + " only if scope shrinks")),
                (first_notice, dict(original, updated_at="2026-01-01T12:08:30Z")),
                (dict(first_notice, body=first_notice["body"].replace(old_design, self.design)), original)):
            with self.subTest(prior=prior["id"], settlement=settlement["body"]), \
                    self.assertRaises(approval.ReviewRequired):
                self.verify(comments=[prior, settlement, notice, short])

    def test_in_window_settlement_of_a_proven_request_settles_only_that_notice(self):
        self.record_approval()
        first_notice = self.notice()
        old_request = self.request
        self.write("plan.md", self.plan.replace("30", "90"))
        self.write("gates.md", self.analyzed.replace("analyze: passed", "analyze: in-progress")
                   + "approval: pending\nawaiting: agent\n---\n")
        old_design = self.design
        self.design = self.revision("reopen approval", 5)
        self.analyzed = self.analyzed.replace("passes: 1", "passes: 2")
        self.question = self.question.replace("round: 1", "round: 2").replace("pass 1", "pass 2")
        self.question = self.question.replace(old_design, self.design)
        self.write("questions.md", self.question)
        self.write("gates.md", self.analyzed + "approval: pending\nawaiting: human\n---\n")
        self.request = self.revision("second request", 6)
        self.reply = dict(self.reply, id=102, body="@copilot approve",
                          created_at="2026-01-01T12:07:00Z", updated_at="2026-01-01T12:07:00Z")
        self.record_approval(tick=False, minute=8)
        notice = dict(self.notice(), id=100, body=self.notice()["body"].replace("pass 1", "pass 2"),
                      created_at="2026-01-01T12:06:30Z", updated_at="2026-01-01T12:06:30Z")

        def command(body, second=45, login="reviewer", edited=None):
            time = f"2026-01-01T12:{6 + second // 60:02d}:{second % 60:02d}Z"
            user = dict(self.reply["user"], login=login, id=17 if login == "reviewer" else 31)
            return dict(self.reply, id=150 + second, user=user, body=body, created_at=time,
                        updated_at=edited or time)

        settle = command(f"@copilot approve {old_request}")
        for settlement in (settle, command(f"@copilot Q1: B {old_request}")):
            with self.subTest(settlement=settlement["body"]):
                self.assertEqual(self.verify(comments=[first_notice, settlement, notice, self.reply]), self.design)
                self.oracle("retained", comments=[first_notice, settlement, notice, self.reply])
                pr = dict(self.pr, comments=4)
                snapshot = dict(pr=pr, live=pr, pages=[[first_notice, settlement, notice, self.reply]],
                                event_pages=[self.events], permissions={"reviewer": self.permission},
                                recheck=[[first_notice, settlement, notice, self.reply]])
                with patch.dict(os.environ, PR=str(self.number)), \
                        patch.object(staged_approval, "_api", side_effect=AssertionError):
                    evidence = sdd_gates.collect_approval([f"{FEATURE}/spec.md"], self.candidate, snapshot)
                    self.assertEqual(staged_approval.evaluate(FEATURE, candidate=self.candidate,
                                                              **evidence).decision, "retained")
        reader = dict(self.permission, permission="read", role_name="read",
                      user=dict(self.reply["user"], login="reader", id=31))
        open_request = "Short reply could answer another approval request"
        for blocked, permissions, reason in (
                (command(f"@copilot approve {old_request}", edited="2026-01-01T12:06:50Z"), None, "Disputed"),
                (command(f"@copilot approve {old_request} only if scope shrinks"), None, "Disputed"),
                (command(f"@copilot approve {'e' * 40}"), None, "Disputed"),
                (command(f"@copilot Q1: B {self.request}"), None, "Disputed"),
                (command("@copilot Q1: B"), None, "Disputed"),
                (command("@copilot withdraw"), None, "Disputed"),
                (command(f"@copilot approve {old_request}", second=75), None, open_request),
                (command(f"@copilot approve {old_request}", login="reader"),
                 {"reviewer": self.permission, "reader": reader}, open_request)):
            with self.subTest(blocked=blocked["body"], at=blocked["created_at"], login=blocked["user"]["login"]), \
                    self.assertRaisesRegex(approval.ReviewRequired, reason):
                self.verify(comments=[first_notice, blocked, notice, self.reply],
                            **({"permissions": permissions} if permissions else {}))
        stale = dict(first_notice, body=first_notice["body"].replace(old_design, self.design))
        with self.assertRaisesRegex(approval.ReviewRequired, "Disputed"):
            self.verify(comments=[stale, settle, notice, self.reply])

    def test_repeat_wrap_and_quoted_ledger_do_not_move_baseline(self):
        self.record_approval()
        self.write("gates.md", self.ledger.read_text().replace("approval: approved", 'approval: "approved"'))
        self.write("plan.md", self.plan.replace("keep records for", "keep\nrecords for"))
        self.commit("first wrap")
        self.oracle("retained", rule="soft-wrap")
        self.write("plan.md", self.plan.replace("records for", "records\nfor").replace("don't", "don’t"))
        self.commit("second wrap")
        self.oracle("retained", rule="apostrophe")
        self.write("plan.md", self.plan.replace("30", "90"))
        self.commit("change limit")
        self.write("plan.md", self.plan.replace("records for 30", "records\nfor 90"))
        self.commit("wrap again")
        self.oracle("reopened", "tasks", "material")

    def test_agent_read_failure_and_pending_are_not_approval(self):
        with patch.object(approval, "_api", side_effect=approval.ReviewRequired("Unavailable")), \
                redirect_stdout(StringIO()) as out:
            self.assertEqual(approval.main(self.args), 1)
            self.assertIn("Approval: not approved", out.getvalue())
            self.record_approval()
            self.assertEqual(approval.main(self.args), 1)
            self.assertIn("Approval: review required", out.getvalue())
            self.assertEqual(self.git("status", "--porcelain"), "")

    def test_permission_failure_is_unknown_only_for_that_user(self):
        self.record_approval()
        pr = dict(self.pr, comments=3)
        reader = self.later(3, "@copilot withdraw", "reader")
        access = dict(user=reader["user"], permission="read", role_name="read")
        for missing in (approval.ReviewRequired("timeout"), {}, {"permission": "invalid"}):
            for body in ("@copilot continue", "@copilot withdraw", "@Copilot withdraw"):
                comments = [[self.reply, self.later(2, body, "absent"), reader]]
                with self.subTest(body=body, missing=missing), patch.object(
                        approval, "_api", side_effect=[pr, comments, self.events, self.permission, missing, access, pr,
                                                   comments]):
                    result = approval.collect(FEATURE, self.repository, self.number, self.candidate)
                    self.assertIsNone(result["permissions"]["absent"])
                    self.assertEqual(result["permissions"]["reader"], access)
                    decision = approval.evaluate(FEATURE, **result)
                    self.assertEqual(decision.decision, "retained" if body.endswith("continue") else "review required")

    def test_authenticated_collection_requires_complete_pages_and_stable_head(self):
        self.record_approval()
        pr = dict(self.pr, comments=1)
        with patch.object(approval, "_api", side_effect=[pr, [[self.reply]], [*self.events],
                                                         self.permission, pr, [[self.reply]]]) as api:
            evidence = approval.collect(FEATURE, self.repository, self.number, self.candidate)
            self.assertEqual(approval.verified_design(FEATURE, **evidence), self.design)
            self.assertIn("--paginate", api.call_args_list[1].args)
            self.assertIsNone(evidence["coverage"])
        for responses in ([pr, [[]]], [pr, [[self.reply]], [*self.events], self.permission,
                                       dict(pr, head={"sha": self.design})]):
            with patch.object(approval, "_api", side_effect=responses), self.assertRaises(approval.ReviewRequired):
                approval.collect(FEATURE, self.repository, self.number, self.candidate)

    def test_collection_rechecks_the_comment_inventory_after_every_other_read(self):
        self.record_approval()
        pr = dict(self.pr, comments=1)
        reads = [pr, [[self.reply]], [*self.events], self.permission, pr, [[self.reply]]]
        with patch.object(approval, "_api", side_effect=reads) as api:
            evidence = approval.collect(FEATURE, self.repository, self.number, self.candidate)
        self.assertEqual(approval.verified_design(FEATURE, **evidence), self.design)
        self.assertIn("--paginate", api.call_args_list[-1].args)
        self.assertIn("/comments", api.call_args_list[-1].args[0])
        # Same count, different records: an edit or a replaced decision is not the inventory that was verified.
        for recheck, reason in (([[dict(self.reply, updated_at="2026-01-01T12:06:00Z")]], "comments changed"),
                                ([[dict(self.reply, body="@copilot withdraw")]], "comments changed"),
                                ([[self.later(6, "@copilot withdraw")]], "comments changed"),
                                ([[]], "comments changed"),
                                (approval.ReviewRequired("Authenticated GitHub read failed or timed out"),
                                 "read failed")):
            with self.subTest(reason=reason, recheck=recheck), \
                    patch.object(approval, "_api", side_effect=[*reads[:-1], recheck]), \
                    self.assertRaisesRegex(approval.ReviewRequired, reason):
                approval.collect(FEATURE, self.repository, self.number, self.candidate)
            snapshot = dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events],
                            permissions={"reviewer": self.permission}, recheck=recheck)
            if isinstance(recheck, list):
                with self.subTest(snapshot=recheck), self.assertRaisesRegex(approval.ReviewRequired, reason):
                    approval.collect(FEATURE, self.repository, self.number, self.candidate, snapshot=snapshot)
        snapshot = dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events],
                        permissions={"reviewer": self.permission})
        with self.assertRaisesRegex(approval.ReviewRequired, "Malformed"):
            approval.collect(FEATURE, self.repository, self.number, self.candidate, snapshot=snapshot)

    def test_changed_comment_inventory_keeps_drift_and_blocks_recording(self):
        self.record_approval()
        self.write("plan.md", self.plan.replace("30", "90"))
        head = self.pr["head"]["sha"] = self.candidate = self.revision("change retention", 5)
        pr = dict(self.pr, comments=1)
        edited = [[dict(self.reply, updated_at="2026-01-01T12:06:00Z")]]
        reads = [pr, [[self.reply]], [*self.events], self.permission, pr, edited]
        with patch.object(approval, "_api", side_effect=reads), redirect_stdout(StringIO()) as out:
            self.assertEqual(approval.main(self.args), 1)
        self.assertIn("Approval: reopened", out.getvalue())
        self.assertIn("comments changed", out.getvalue())
        self.assertIn(f"first material at {head}", out.getvalue())
        self.assertEqual(self.git("status", "--porcelain"), "")
        with patch.object(approval, "_api", side_effect=reads), redirect_stdout(StringIO()):
            self.assertEqual(approval.main(self.args + ["--apply"]), 1)
        fields, _ = approval._parse_record(self.ledger.read_bytes())
        self.assertEqual((fields["tasks"], fields["approval"], fields["approved_by"]), ("pending", "pending", ""))

    def test_verify_reply_rechecks_comments_before_recording(self):
        pr = {"number": 42, "body": "Closes #7", "comments": 1, "created_at": "2026-01-01T11:00:00Z",
              "updated_at": "2026-01-01T12:03:00Z",
              "head": {"sha": self.request, "ref": "feature",
                       "repo": {"full_name": self.repository, "id": 123}}}
        reads = [pr, [[self.reply]], [self.publication_event], self.permission, pr]
        for recheck in ([[dict(self.reply, updated_at="2026-01-01T12:02:30Z")]],
                        [[dict(self.reply, body="@copilot withdraw")]],
                        approval.ReviewRequired("Authenticated GitHub read failed or timed out")):
            with self.subTest(recheck=recheck), patch.object(approval, "_api", side_effect=[*reads, recheck]), \
                    redirect_stdout(StringIO()) as out:
                self.assertEqual(approval.main(self.args + ["--verify-reply", "101"]), 1)
                self.assertNotIn("Verified reply", out.getvalue())
                self.assertIn("review required", out.getvalue())
            self.assertEqual(self.git("status", "--porcelain"), "")

    def test_unknown_author_permission_cannot_erase_known_queue_drift(self):
        self.record_approval()
        self.write("plan.md", self.plan.replace("30", "90"))
        head = self.squash_for_queue()
        pr = dict(self.pr, comments=1)
        snapshot = dict(pr=pr, live=pr, pages=[[self.reply]], event_pages=[self.events],
                        permissions={"reviewer": None}, recheck=[[self.reply]])
        with patch.dict(os.environ, PR="42"), patch.object(staged_approval, "_api", side_effect=AssertionError):
            evidence = sdd_gates.collect_approval([f"{FEATURE}/plan.md"], head, snapshot)
            result = staged_approval.evaluate(FEATURE, candidate=self.git("rev-parse", "HEAD"), **evidence)
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertIn("permission", result.unavailable_reason.lower())

    def test_verify_before_recording_is_read_only(self):
        pr = {"number": 42, "body": "Closes #7", "comments": 1, "created_at": "2026-01-01T11:00:00Z",
              "updated_at": "2026-01-01T12:03:00Z",
              "head": {"sha": self.request, "ref": "feature",
                       "repo": {"full_name": self.repository, "id": 123}}}
        with patch.object(approval, "_api", side_effect=[pr, [[self.reply]], [self.publication_event],
                                                         self.permission, pr, [[self.reply]]]), \
                redirect_stdout(StringIO()) as out:
            self.assertEqual(approval.main(self.args + ["--verify-reply", "101"]), 0)
        for ref in (self.request, self.design, "reviewer", "101"):
            self.assertIn(ref, out.getvalue())
        self.assertEqual(self.git("status", "--porcelain"), "")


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

    def test_reverted_material_edit_preserves_earliest_revision_and_reset(self):
        changed = self.plan.replace("30", "90")
        self.write("plan.md", changed)
        first_material = self.revision("change retention", 5)
        self.write("plan.md", self.plan)
        self.candidate = self.revision("revert retention", 6)
        self.pr["head"]["sha"] = self.candidate
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([(item.path, item.revision) for item in result.differences],
                         [("plan.md", first_material)])
        self.assertIn(first_material, approval.render_report(result, repository=self.repository))

    def test_distinct_same_rule_changes_keep_their_own_revision_and_lines(self):
        self.write("plan.md", self.plan.replace("30", "90"))
        first = self.revision("change retention", 5)
        self.write("plan.md", self.plan.replace("30", "60"))
        self.candidate = self.pr["head"]["sha"] = self.revision("change retention again", 6)
        result = self.evaluate()
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("reopened", self.design, "tasks"))
        self.assertEqual([(d.path, d.rule, d.change, d.revision) for d in result.differences],
                         [("plan.md", "material", "30 → 60", None), ("plan.md", "material", "30 → 90", first)])
        report = approval.render_report(result, repository=self.repository)
        self.assertIn(f"material — 30 → 90 · first material at {first}", report)
        self.assertNotIn("30 → 60 · first material", report)
        # The same change again (here restored after a different one) is one piece of evidence at its first SHA.
        self.write("plan.md", self.plan.replace("30", "90"))
        self.candidate = self.pr["head"]["sha"] = self.revision("change retention back", 7)
        result = self.evaluate()
        self.assertEqual([(d.change, d.revision) for d in result.differences], [("30 → 90", first)])
        self.write("plan.md", self.plan)
        self.candidate = self.pr["head"]["sha"] = self.revision("restore retention", 8)
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([(d.change, d.revision) for d in result.differences], [("30 → 90", first)])

    def test_required_design_removal_is_material_with_its_offending_revision(self):
        Path(FEATURE, "data-model.md").unlink()
        removed = self.revision("remove required model", 5)
        self.candidate = removed
        self.pr["head"]["sha"] = removed
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([(item.path, item.revision) for item in result.differences],
                         [("data-model.md", removed)])

    def test_merge_result_is_included_in_the_first_parent_history(self):
        main_branch = self.git("branch", "--show-current")
        base = self.candidate
        self.git("switch", "-q", "-c", "approval-history-side", base)
        self.write("plan.md", self.plan.replace("30", "90"))
        self.revision("change plan on side branch", 5)
        self.git("switch", "-q", main_branch)
        self.git("merge", "--no-ff", "-qm", "merge material design change", "approval-history-side")
        merged = self.git("rev-parse", "HEAD")
        self.candidate = merged
        self.pr["head"]["sha"] = merged
        result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertEqual([(item.path, item.revision) for item in result.differences],
                         [("plan.md", merged)])

    def test_side_branch_change_not_in_merge_result_is_not_an_active_revision(self):
        main_branch = self.git("branch", "--show-current")
        self.git("switch", "-q", "-c", "side")
        self.write("plan.md", self.plan.replace("30", "90"))
        side = self.revision("side-only edit", 5)
        self.git("switch", "-q", main_branch)
        self.git("merge", "--no-ff", "-s", "ours", "-qm", "keep approved tree", "side")
        self.pr["head"]["sha"] = self.candidate = self.git("rev-parse", "HEAD")
        revisions = approval._history_revisions(self.request, self.candidate)
        self.assertNotIn(side, revisions)
        self.assertEqual(revisions[-1], self.candidate)
        self.assertEqual(self.evaluate().decision, "retained")

    def test_incomplete_design_history_requires_review_without_reset(self):
        head = self.git("rev-parse", "HEAD")
        self.pr["head"]["sha"] = self.candidate = head
        self.pr["body"] = "Closes #7"
        request_snapshot = approval._snapshot(FEATURE, self.request)
        with patch.object(approval, "_historical_inventory",
                          side_effect=[request_snapshot, approval.ReviewRequired("missing history"), request_snapshot]):
            result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("review required", self.design, None))
        self.assertIn("History unavailable", result.unavailable_reason)

    def test_known_change_resets_even_when_history_and_coverage_are_incomplete(self):
        self.write("plan.md", self.plan.replace("30", "90"))
        first = self.revision("change plan", 5)
        self.write("plan.md", self.plan)
        Path(FEATURE, "contracts/opaque").write_bytes(b"\xff")
        self.pr["head"]["sha"] = self.candidate = self.revision("unreadable artifact", 6)
        with patch.object(approval, "_verify_coverage", side_effect=VERIFY_COVERAGE):
            result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "tasks"))
        self.assertIn(first, [d.revision for d in result.differences if d.path == "plan.md"])
        self.assertIn("contracts/opaque", [d.path for d in result.differences])
        self.assertIn("coverage", approval.render_report(result, repository=self.repository))
        approval.apply_reset(FEATURE, result)
        state = self.gates("get")
        self.assertEqual([state[k] for k in ("tasks", "analyze", "approval")], ["pending"] * 3)
        self.assertFalse(any(state[k] for k in ("approved_by", "approval_request", "approval_reply")))

    def test_later_known_change_is_not_lost_after_an_unavailable_revision(self):
        self.write("spec.md", "# Material change\n")
        self.pr["head"]["sha"] = self.candidate = self.revision("spec change", 5)
        read = approval._historical_inventory

        def incomplete(feature, revision):
            if revision == self.recording:
                raise approval.ReviewRequired("missing history")
            return read(feature, revision)

        with patch.object(approval, "_historical_inventory", side_effect=incomplete):
            result = self.evaluate()
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "clarify"))
        self.assertIn("History unavailable", approval.render_report(result, repository=self.repository))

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
        result = self.evaluate(events=[])
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("review required", self.design, None))
        self.assertIn("boundary", result.unavailable_reason.lower())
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
        Path(FEATURE, "contracts/bad.md").write_bytes(b"\xff")
        result = self.evaluate()
        approval.apply_reset(FEATURE, result)
        entry = self.ledger.read_text().splitlines()[-1]
        self.assertIn("contracts/bad.md", entry)
        self.assertIn("unsupported", entry)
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
        self.assertEqual((result.decision, result.earliest_gate, result.D), ("reopened", "tasks", self.design))
        self.assertEqual([(d.path, d.rule) for d in result.differences], [("data-model.md", "material")])
        self.assertIn("data-model.md", approval.render_report(result, repository=self.repository))
        self.write("plan.md", self.plan.replace("30", "90"))
        self.assertEqual(self.evaluate().earliest_gate, "tasks")
        self.write("plan.md", self.plan)
        self.write("data-model.md", "# Records\n\nEach record has an expiry date.\n")
        self.gates("set", "approval_reply=102")
        self.assertEqual(self.evaluate().decision, "review required")
        self.gates("set", "approval=pending")
        self.assertEqual(self.evaluate().decision, "review required")
        self.gates("set", "analyze=pending", "approved_by=", "approval_request=", "approval_reply=")
        pending = self.evaluate()
        before = self.ledger.read_bytes()
        self.assertEqual(pending.decision, "not approved")
        approval.apply_reset(FEATURE, pending)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_working_tree_deletion_of_an_approved_required_file_is_material(self):
        Path(FEATURE, "spec.md").unlink()
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.earliest_gate, result.D), ("reopened", "clarify", self.design))
        self.assertEqual([(d.path, d.rule, d.change, d.new_location) for d in result.differences],
                         [("spec.md", "material", "Required design file removed", None)])
        approval.apply_reset(FEATURE, result)
        state = self.gates("get")
        for gate in ("clarify", "plan", "tasks", "analyze", "approval"):
            self.assertEqual(state[gate], "pending", gate)
        self.assertEqual((state["approved_by"], state["approval_request"], state["approval_reply"]), ("", "", ""))
        self.assertEqual(self.evaluate().decision, "not approved")

    def test_a_required_file_absent_from_the_baseline_is_not_a_proven_deletion(self):
        base = approval.inventory(FEATURE, self.design)
        absent = {path: artifact for path, artifact in base.items() if path != "data-model.md"}
        for candidate in (absent, base):
            with self.subTest(candidate_has_file=candidate is base):
                result = approval.compare_design(self.design, absent, candidate)
                self.assertEqual((result.decision, result.earliest_gate), ("review required", None))
                self.assertEqual([(d.path, d.rule) for d in result.differences], [("data-model.md", "missing")])
        for path, gate in (("spec.md", "clarify"), ("plan.md", "tasks"), ("tasks.md", "analyze"),
                           ("data-model.md", "tasks")):
            with self.subTest(removed=path):
                removed = approval.compare_design(self.design, base, {k: v for k, v in base.items() if k != path})
                self.assertEqual((removed.decision, removed.earliest_gate), ("reopened", gate))

    def test_pending_ledger_must_show_how_an_existing_approval_was_withdrawn(self):
        self.gates("set", "approval=pending")
        for result in (self.evaluate(), approval.evaluate(FEATURE)):
            self.assertEqual((result.decision, result.unavailable_reason),
                             ("review required", "Approval removed without reopening analysis"))
        # Before the approval was recorded, the same ledger is an ordinary pending state.
        self.assertEqual(approval.evaluate(FEATURE, approval_history=self.request).decision, "not approved")
        self.gates("set", "analyze=pending", "approved_by=", "approval_request=", "approval_reply=")
        for result in (self.evaluate(), approval.evaluate(FEATURE)):
            self.assertEqual(result.decision, "not approved")
        self.gates("set", "analyze=passed", "analyze_passes=2")
        self.assertEqual(self.evaluate().decision, "not approved")

    def test_withdrawal_needs_reopened_analysis_or_a_strictly_later_valid_pass(self):
        # Maintainer decision on PR #224 (comment 7994149765): a different pass number is not enough.
        approved = self.ledger.read_text(encoding="utf-8")
        self.assertIn("analyze: passed\nanalyze_passes: 1\n", approved)
        withdrawn = (self.analyzed + "approval: pending\nawaiting: agent\n---\n").replace(
            "analyze: passed\nanalyze_passes: 1\n", "analyze: {analyze}\nanalyze_passes: {passes}\n")
        cases = [("pending", "1", True), ("in-progress", "1", True), ("in-progress", "0", True),
                 ("passed", "2", True), ("passed", "10", True),
                 ("passed", "1", False), ("passed", "0", False), ("passed", "01", False), ("passed", "02", False),
                 ("passed", "-2", False), ("passed", "+2", False), ("passed", "2.0", False), ("passed", "x", False),
                 ("passed", "", False), ("passed", "\u0662", False), ("passed", "2 # later", False),
                 ("done", "2", False), ("", "2", False), ("Passed", "2", False)]
        for analyze, passes, reset in cases:
            with self.subTest(analyze=analyze, passes=passes):
                self.ledger.write_text(withdrawn.format(analyze=analyze, passes=passes), encoding="utf-8")
                for result in (self.evaluate(), approval.evaluate(FEATURE)):
                    if reset:
                        self.assertEqual(result.decision, "not approved")
                    else:
                        self.assertEqual((result.decision, result.unavailable_reason),
                                         ("review required", "Approval removed without reopening analysis"))
        # The pass is compared with the approved ledger's own, so a malformed approved count fails closed.
        self.ledger.write_text(approved.replace("analyze_passes: 1\n", "analyze_passes: one\n"), encoding="utf-8")
        self.commit("malformed approved count")
        self.ledger.write_text(withdrawn.format(analyze="passed", passes="2"), encoding="utf-8")
        self.assertEqual(approval.evaluate(FEATURE).unavailable_reason, "Approval removed without reopening analysis")
        self.ledger.write_text(withdrawn.format(analyze="in-progress", passes="2"), encoding="utf-8")
        self.assertEqual(approval.evaluate(FEATURE).decision, "not approved")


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
        before = "<!-- Task notes -->\n\n" + self.tasks
        self.assertEqual([d.rule for d in self.compare(before + self.section, tasks=before).differences],
                         ["convergence"])
        # An indented "    - [ ] T002" line is a real task for gates.py and the gate; see the nested-task test.
        for example in ("- [ ] Not a task", "```\n- [ ] T002 Example\n```",
                        "<!--\n- [ ] T002 Example\n-->", "## Examples\n\n- [ ] T002 Example"):
            before = self.tasks + "\n" + example
            self.assertNotEqual(self.compare(before.replace("[ ]", "[X]"), tasks=before).decision, "retained")

    def test_gate_recognized_nested_and_star_task_ticks_match_the_gate(self):
        def gate_ignores(old, new):
            return sdd_gates._task_blocks(old) == sdd_gates._task_blocks(new)

        for task in ("  - [{}] T002 Nested task", "* [{}] T002 Star task", "  * [{}] T002 Nested star task",
                     "\t- [{}] T002 Tab-indented task", "    - [{}] T002 Deeper nested task",
                     "- [{}] T2 Short ID", "- [{}] T002"):
            for old, new in ((" ", "x"), (" ", "X"), ("x", " "), ("X", " ")):
                with self.subTest(task=task, old=old, new=new):
                    before = self.tasks + task.format(old) + "\n"
                    after = self.tasks + task.format(new) + "\n"
                    self.assertTrue(gate_ignores(before, after))
                    result = self.compare(after, tasks=before)
                    self.assertEqual((result.decision, result.earliest_gate), ("retained", None))
                    tick, = result.differences
                    self.assertEqual((tick.rule, tick.old_location, tick.new_location), ("task-tick", (5, 5), (5, 5)))
                    self.assertEqual(tick.change, task.split("] ")[1].split(" ")[0] + " completion marker")
                    both = self.compare(after.replace("[ ] T001", "[X] T001"), tasks=before)
                    self.assertEqual([d.rule for d in both.differences], ["task-tick", "task-tick"])
                    self.assertEqual(both.decision, "retained")

        before = self.tasks + "  - [ ] T002 Nested task\n* [ ] T003 Star task\n"
        for changed in (before.replace("  - [ ] T002 Nested", "  - [x] T002 Changed"),
                        before.replace("  - [ ] T002", "   - [x] T002"), before.replace("  - [ ] T002", "- [x] T002"),
                        before.replace("  - [ ] T002", "  * [x] T002"), before.replace("* [ ] T003", "- [X] T003"),
                        before.replace("  - [ ] T002", "  - [x] T004"), before.replace("  - [ ] T002", "  - T002"),
                        before.replace("* [ ] T003 Star task", "* [X] T003 Star task "),
                        before.replace("  - [ ] T002 Nested task\n* [ ] T003 Star task",
                                       "* [X] T003 Star task\n  - [x] T002 Nested task"),
                        before.replace("  - [ ] T002 Nested task\n", "")):
            with self.subTest(changed=changed):
                result = self.compare(changed, tasks=before)
                self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
                self.assertNotIn("task-tick", [d.rule for d in result.differences if d.old_location == (5, 5)])
        mixed = before.replace("[ ] T002", "[x] T002").replace("[ ] T003 Star task", "[ ] T003 Star tasks")
        result = self.compare(mixed, tasks=before)
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
        self.assertEqual([(d.rule, d.old_location) for d in result.differences],
                         [("task-tick", (5, 5)), ("material", (6, 6))])
        for duplicate in ("  - [ ] T001 Duplicate nested ID\n", "* [ ] T001 Duplicate star-bullet ID\n"):
            with self.subTest(duplicate=duplicate):
                approved = self.tasks + duplicate
                ticked = self.tasks + duplicate.replace("[ ]", "[x]")
                self.assertEqual(self.compare(ticked, tasks=approved).decision, "review required")
        for literal in ("```\n  - [ ] T002 Example\n```", "~~~\n* [ ] T002 Example\n~~~",
                        "<!--\n  - [ ] T002 Example\n-->", "## Examples\n\n* [ ] T002 Example"):
            with self.subTest(literal=literal):
                approved = self.tasks + "\n" + literal + "\n"
                result = self.compare(approved.replace("[ ] T002", "[X] T002"), tasks=approved)
                self.assertNotEqual(result.decision, "retained")
                self.assertNotIn("task-tick", [d.rule for d in result.differences])
        for nested in ("  - [ ] T002 Nested task\n", "* [ ] T002 Star task\n"):
            with self.subTest(nested=nested):
                approved = self.tasks + nested
                section = self.section.replace("T002", "T003")
                result = self.compare(approved.replace("[ ] T002", "[x] T002") + section, tasks=approved)
                self.assertNotEqual(result.decision, "retained")

    def test_task_order_structure_continuations_and_identity_are_exact(self):
        second = "- [ ] T002 Show retention\n  Check: Inspect the form; expect a date.\n"
        before = self.tasks + second
        for changed in (self.tasks, before.replace("Phase 1", "Phase 2"),
                        before.replace("  Check:", "   Check:"), before.replace("  Check:", "  Note: Done\n  Check:"),
                        before.replace("T001", "T003"), before.replace("30 days", "90 days"),
                        before.replace("Set retention", "Set\n  retention"), before.rstrip(),
                        before.replace("  " + self.check + "\n", "") + "  " + self.check + "\n",
                        before.split("- [ ]")[0] + second + self.tasks.split("\n\n")[1]):
            with self.subTest(changed=changed):
                self.assertEqual(self.compare(changed, tasks=before).earliest_gate, "analyze")
        duplicate = before.replace("T002", "T001")
        self.assertEqual(self.compare(duplicate, tasks=duplicate).decision, "review required")

    def test_gate_grammar_duplicate_ids_block_identical_tick_and_candidate_shortcuts(self):
        duplicates = (
            "- [ ] T001 Duplicate top-level ID",
            "  - [ ] T001 Duplicate nested ID",
            "* [ ] T001 Duplicate star-bullet ID",
            "## Phase 2: Repeated ID\n\n  * [ ] T001 Duplicate cross-phase ID",
        )
        for duplicate in duplicates:
            with self.subTest(duplicate=duplicate):
                approved = self.tasks + "\n" + duplicate + "\n"
                candidate = self.tasks + "\n" + duplicate + "\n"
                ticked = self.tasks.replace("- [ ] T001", "- [X] T001", 1) + "\n" + duplicate + "\n"
                appended = self.ticked + self.section.replace("T002", "T001")
                self.assertEqual(self.compare(approved, tasks=approved).decision, "review required")
                self.assertEqual(self.compare(ticked, tasks=approved).decision, "review required")
                self.assertEqual(self.compare(candidate).decision, "review required")
                self.assertEqual(self.compare(ticked).decision, "review required")
                self.assertEqual(self.compare(appended).decision, "review required")
        for name in ("T1", "T1234567890"):
            duplicate = f"  - [ ] {name} first\n* [X] {name} second\n"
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

    def test_unsupported_task_addition_reopens_analysis_but_uncertain_linkage_needs_review(self):
        freeform = self.section.replace(self.followup, "- [ ] T002 Export all records")
        for section in (freeform, self.section.replace("Test FR-001", "Implement FR-001")):
            with self.subTest(section=section):
                result = self.compare(self.ticked + section)
                self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
                # The words are never interpreted: keep the analysis reset and ask a human about scope.
                self.assertEqual([(d.rule, d.new_location) for d in result.differences[-2:]],
                                 [("material", (8, 8)), ("ambiguous", (8, 8))])
                self.assertTrue(result.next_action.startswith(approval._ACTIONS["analyze"]))
                self.assertIn("Review required: tasks.md — Scope of T002 needs a human decision",
                              result.next_action)
                self.assertIn("reopen clarification if it expands the approved scope", result.unavailable_reason)
        # Proven task-only change: the same obligation with an altered check reopens analysis without a scope question.
        task_only = self.compare(self.ticked + self.section.replace("expect 30", "expect 90"))
        self.assertEqual((task_only.decision, task_only.earliest_gate, task_only.next_action),
                         ("reopened", "analyze", approval._ACTIONS["analyze"]))
        self.assertNotIn("ambiguous", [d.rule for d in task_only.differences])
        # Proven scope expansion (US3.2): a valid retention reference cannot authorize export.
        expanded = self.compare(self.ticked + self.section.replace("Keep records", "Keep and export records"))
        self.assertEqual((expanded.decision, expanded.earliest_gate, expanded.next_action),
                         ("reopened", "clarify", approval._ACTIONS["clarify"]))
        self.assertEqual(expanded.differences[-1].rule, "scope")
        # A missing or ambiguous approved link is uncertain evidence, not a proven addition.
        unknown = self.followup.replace("FR-001", "FR-999")
        result = self.compare(self.ticked + self.section.replace(self.followup, unknown))
        self.assertEqual((result.decision, result.earliest_gate), ("review required", None))
        # The earliest proven reset still applies alongside uncertainty.
        result = self.compare(self.ticked + freeform + unknown.replace("T002", "T003") + "\n")
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
        self.assertEqual([d.rule for d in result.differences][-3:], ["material", "ambiguous", "unsupported"])
        # Replacing the unsupported addition with a valid follow-up later keeps the first reset and its SHA.
        self.push_tasks(self.ticked + freeform, 5)
        first = self.candidate
        self.push_tasks(self.ticked + self.section, 6)
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.D, result.earliest_gate), ("reopened", self.design, "analyze"))
        self.assertIn(("material", first), [(d.rule, d.revision) for d in result.differences])
        self.push_tasks(self.ticked + self.section.replace("[ ]", "[x]"), 7)
        self.assertEqual(approval.evaluate(FEATURE, **self.evidence()).earliest_gate, "analyze")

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

    def test_appended_tasks_start_open_before_any_completion_tick(self):
        self.assertEqual(self.compare(self.ticked + self.section).decision, "retained")
        for mark in ("X", "x"):
            checked = self.section.replace("[ ]", f"[{mark}]")
            with self.subTest(mark=mark):
                result = self.compare(self.ticked + checked)
                self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
                self.assertEqual(result.differences[-1].change, "T002 added already complete")
                self.assertEqual(result.differences[-1].new_location, (8, 8))
        self.write("tasks.md", self.ticked + self.section.replace("[ ]", "[X]"))
        self.assertEqual(approval.evaluate(FEATURE, **self.evidence()).earliest_gate, "analyze")

        self.push_tasks(self.ticked + self.section, 5)
        done = (self.ticked + self.section).replace("[ ]", "[X]")
        self.write("tasks.md", done)
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.D), ("retained", self.design))
        later = self.section.replace("Phase 2", "Phase 3").replace("T002", "T003").replace("[ ]", "[X]")
        self.write("tasks.md", done + later)
        result = approval.evaluate(FEATURE, **self.evidence())
        self.assertEqual((result.decision, result.earliest_gate), ("reopened", "analyze"))
        self.assertEqual(result.differences[-1].change, "T003 added already complete")

    def test_a_pushed_precompleted_append_cannot_be_ticked_into_retention(self):
        checked = self.ticked + self.section.replace("[ ]", "[X]")
        self.push_tasks(checked, 5)
        for candidate in (None, self.candidate):
            result = approval.evaluate(FEATURE, candidate=candidate, **self.evidence())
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
        original = 'We keep records for 30 days.\n\nWe don\'t say "keep records".\n'
        for candidate in ("We keep records\nfor 30 days.", "We keep\nrecords for 30 days."):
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
        for old, new in (("We don't.", "We don’t."), ('We say "keep records".', 'We say “keep records”.'),
                         ('We say "keep records" or "delete records".', 'We say “keep records” or “delete records”.')):
            differences = self.compare(old, new)
            self.assertTrue(differences and all(d.allowed for d in differences))
        for old, new in (
            ('We say "keep records".', 'We say "keep records”.'),
            ('We say "keep records".', 'We say “keep records".'),
            ('Say "yes".', 'Say “yes".'), ('Say "yes".', 'Say “yes“.'), ('Say "yes".', 'Say “no”.'),
            ('Say "yes".', 'Say ”yes“.'), ('Say "yes" or "no".', 'Say “yes” or “no”.'),
            ('Select "name" from "users";', 'Select “name” from “users”;'),
            ('Select "first name" from "user table".', 'Select “first name” from “user table”.'),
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

    def test_quote_pairs_cannot_normalize_command_literals(self):
        for text in ('The shell command is "git status".', 'We use "git status".',
                     'The field is "first name".', 'We invoke "custom tool".'):
            changed = text.replace('"', '“', 1).replace('"', '”')
            for old, new in ((text, changed), (changed, text)):
                with self.subTest(text=old):
                    self.assertEqual([d.rule for d in self.compare(old, new)], ["ambiguous"])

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
            changes = self.compare(prefix + "We keep records.", prefix + "We keep\nrecords.", "data-model.md")
            self.assertEqual([d.rule for d in changes], ["soft-wrap"])

    def test_ordinary_paragraph_after_bounded_markup(self):
        for prefix in (
            "<!-- A note -->\n\n", "<!--\n\nA note\n\n-->\n\n", "<pre>\n\n```text\n\n</pre>\n\n",
            "---\n\nsummary: <literal>\n\n---\n\n", "---\nsummary: literal\n...\n\n",
            "The expression is `x < y`.\n\n", "The expression is `` `x` < y ``.\n\n",
            "````text\n\n<!--\n```\n\n````\n\n",
        ):
            with self.subTest(prefix=prefix):
                changes = self.compare(prefix + "We keep records.", prefix + "We keep\nrecords.")
                self.assertEqual([d.rule for d in changes], ["soft-wrap"])

    def test_bounded_or_unclosed_markup_still_protects_its_contents(self):
        before, after = "We don't keep records.", "We don’t keep records."
        for template in (
            "---\n\n{}\n\n---\n\n", "---\nsummary: example\n\n{}", "<!--\n\n{}", "<pre>\n\n{}",
            "````text\n```\n\n{}\n\n````\n", "<!-- note --> <unknown>\n\n{}",
            "The expression is `x < y.\n\n{}", "```bad`info\n\n{}\n\n```",
            "<!-- a --!> b -->\n\n{}", "<!-- note --!>\n\n{}", "<!--\nnote --!>\n\n{}",
        ):
            with self.subTest(template=template):
                self.assertEqual([d.rule for d in self.compare(template.format(before), template.format(after))],
                                 ["protected"])

    def test_significant_spacing_structure_and_token_changes_block_in_either_direction(self):
        self.assertFalse(self.compare("See step 1.", "See step\n1.")[0].allowed)
        plain = "Keep records for 30 days."
        for changed in ("Keep  records for 30 days.", "Keep\trecords for 30 days.", "Keep\n records for 30 days.",
                        "Keep  \nrecords for 30 days.", "Keep\n\nrecords for 30 days.", "Keep records for 30\ndays.",
                        "Keep records for 30 days!", "Records keep for 30 days.", "Keep\nrecords for 90 days."):
            for old, new in ((plain, changed), (changed, plain)):
                with self.subTest(old=old, new=new):
                    self.assertTrue(any(not d.allowed for d in self.compare(old, new)))

    def test_soft_wrap_needs_a_complete_sentence_outside_shell_contexts(self):
        for heading in ("# PowerShell", "## Bash", "### SQL", "Shell:", "**CLI:**", "# Terminal"):
            old = f"{heading}\n\nCopy source destination.\n"
            with self.subTest(heading=heading):
                self.assertEqual([d.rule for d in self.compare(old, old.replace("source ", "source\n"))],
                                 ["protected"])
        for old in ("Copy source destination", "Copy source destination;", "Keep records for 30 days"):
            new = old.replace(" ", "\n", 1)
            for before, after in ((old, new), (new, old)):
                with self.subTest(old=before, new=after):
                    self.assertEqual([d.rule for d in self.compare(before, after)], ["ambiguous"])
        for old in ("We keep records for 30 days.", "Do you keep records?", 'We say "keep records".'):
            with self.subTest(old=old):
                self.assertEqual([d.rule for d in self.compare(old, old.replace(" ", "\n", 1))], ["soft-wrap"])

    def test_ambiguous_imperatives_need_review_even_with_terminal_punctuation(self):
        for old in ("Copy user's file.", "Archive user's file.", "We keep records. Move user's file."):
            for new in (old.replace("'", "’"), old.replace("user's ", "user's\n")):
                with self.subTest(old=old, new=new):
                    self.assertEqual([d.rule for d in self.compare(old, new)], ["ambiguous"])
        self.assertEqual([d.rule for d in self.compare("We copy user's file.", "We copy user’s file.")],
                         ["apostrophe"])

    def test_combined_typography_and_wrap_still_pinpoint_a_changed_limit(self):
        changes = self.compare("We don't retain records for 30 days.", "We don’t retain\nrecords for 90 days.")
        self.assertEqual([(d.rule, d.change) for d in changes], [("material", "30 → 90")])

    def test_unchanged_protected_blocks_do_not_hide_later_differences(self):
        old = "We keep records.\n\n```\n\nAn example.\n\n```\n\nWe keep records for 30 days.\n\nDo not export records."
        new = old.replace("keep records", "keep\nrecords").replace("30", "90").replace("not ", "")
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
