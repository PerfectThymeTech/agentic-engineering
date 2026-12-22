"""Exercise the sweep and the trusted grouped-decision checks without posting to GitHub."""

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import notify
import triage_decisions as choices
import triage_sweep as sweep
import spec_findings as reviews


BOT = {"__typename": "Bot", "login": "github-actions"}
FOOTER = "\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-review-triage, run: x -->"
HEAD = "a" * 40
REPO = "octo/repo"
PR = {"number": 14, "state": "open", "draft": False,
      "head": {"sha": HEAD, "ref": "feature", "repo": {"full_name": REPO}},
      "base": {"repo": {"full_name": REPO}}, "labels": []}


def at(second):
    return f"2026-12-15T01:00:{second:02d}Z"


def reply(number, body, second=2, author=BOT):
    return {"databaseId": number, "body": body, "author": author, "createdAt": at(second),
            "lastEditedAt": None, "isMinimized": False}


def thread(number):
    return {"id": f"PRRT_{number}", "isResolved": False, "isOutdated": False, "path": "example.py",
            "comments": [reply(number, "Review", 1, {"__typename": "User", "login": "reviewer"}),
                         reply(number + 100, "🙋 **Escalated:** Choose.\n**Recommended:** apply\nEvidence: line 4" + FOOTER)]}


def finding(*roots):
    return dict(item=dict(intent="change", severity="BLOCKING", requirement="FR-001", rationale="Missing @owner"),
                sources=["https://github.com/octo/repo/pull/14#pullrequestreview-81"], roots=list(roots), review_id=81)


def comment(body, number=301, second=3, login="github-actions[bot]", kind="Bot"):
    return {"event": "commented", "id": number, "body": body, "user": {"login": login, "type": kind},
            "created_at": at(second), "updated_at": at(second), "node_id": f"IC_{number}"}


def blocked(root=11, decision="discussion_r77", branch="feature", sha=HEAD):
    return ("🙋 **Escalated:** CI-only dependency missing.\n\n"
            f"Handoff E{root}: [decision](https://github.com/octo/repo/pull/14#{decision}) on `{branch}` at `{sha}`\n\n"
            "**Recommended:** Land the proposed change on this branch.\n\n"
            "**Evidence:** Run the project checks on the new head.\n\n"
            "Maintainer: reply `triage: apply` here after it lands.")


class DecisionTest(unittest.TestCase):
    def setUp(self):
        self.threads = [thread(11), thread(22), thread(33)]
        self.enterContext(patch.object(sweep, "_review_head", return_value=HEAD))
        self.writer = lambda name: name in ("owner", "writer")
        env = patch.dict(os.environ, {"GITHUB_SERVER_URL": "https://github.com"})
        env.start()
        self.addCleanup(env.stop)

    def view(self, timeline=(), pr=PR):
        return sweep.decision_view(REPO, pr, self.threads, self.writer, list(timeline))

    def test_publication_renderer_handles_teams_code_spans_and_underscores(self):
        text = "Notify @org/team and @reviewer; keep `example @literal`, foo_bar, and foo_@suffix."
        self.assertEqual(
            choices.publication_safe_reason(text),
            "Notify ``@org/team`` and ``@reviewer``; keep `example @literal`, foo_bar, and foo_``@suffix``.")
        for original, expected in (
            ("foo_@suffix @org/team.name @a_b x@y", "foo_`@suffix` `@org/team.name` `@a_b` x@y"),
            ("`before`@user`after`", "`before` ``@user`` `after`"),
            ("``@literal`` and `a` @user", "``@literal`` and `a` ```@user```"),
            ("~~~text\n@literal\n~~~\n@user", "~~~text\n@literal\n~~~\n`@user`"),
            ("`unclosed @user", "`unclosed ``@user``"),
        ):
            self.assertEqual(choices.publication_safe_reason(original), expected)
            self.assertEqual(choices.publication_safe_reason(expected), expected)

    def test_mixed_index_binds_sources_and_collapses_mirrors(self):
        rows = {"R81F1": finding(), "R81F2": finding(11), "R81F3": finding()}
        rows["R81F3"]["item"]["intent"] = "advice"
        view = sweep.decision_view(REPO, PR, self.threads, self.writer, [], rows)
        text = view.render()
        self.assertIn("4 outstanding", text)
        self.assertEqual(view.selectable, {"R81F1", "R81F2", "E22", "E33"})
        self.assertNotIn("[E11]", text)
        self.assertNotIn("R81F3", text)
        self.assertNotIn("@owner", text)
        self.assertIn("BLOCKING", text)
        self.assertIn("#discussion_r11", text)
        self.assertIn("#pullrequestreview-81", text)
        index = comment(text)
        source = comment(f"triage: reject E22 R81F1 R81F2 @{view.code} -- out of scope", 401, 4, "owner", "User")
        events = [index, source]

        def current():
            return sweep.decision_view(REPO, PR, self.threads, self.writer, events, rows)

        selected = current().choose(events, self.writer)
        self.assertEqual(selected.ids, ("E22", "R81F1", "R81F2"))
        self.assertEqual(selected.reason, "out of scope")
        self.assertIsNone(current().choose(events, lambda _: False))
        for change in (dict(updated_at=at(5)), dict(minimized=True), dict(body=source["body"].split(" --")[0]),
                       *(dict(body=source["body"].replace("E22", k)) for k in ("all", "E11", "R81F1", "R82F2"))):
            self.assertIsNone(current().choose([index, dict(source, **change)], self.writer))
        self.assertIsNone(current().choose([*events, dict(source, id=402)], self.writer))
        self.threads[0]["isResolved"] = True
        self.assertIsNone(current().choose(events, self.writer))
        self.threads[0]["isResolved"] = False
        rows["R81F1"]["item"]["rationale"] = "changed"
        self.assertIsNone(current().choose(events, self.writer))

    def test_threadless_audit_requires_proof_and_never_invents_a_reply(self):
        view = sweep.decision_view(REPO, PR, [], self.writer, [], {"R81F1": finding()})
        prefix = choices.finding_prefix(view, "R81F1")
        proof = (f"Applied in `{HEAD}`. Evidence: passed at `{HEAD[:12]}`: python3 -m unittest regression"
                 "; unaffected by restored files: exercises only the parser")
        def check(text, *extra, limit=False):
            items = [dict(type="add_comment", body="### Review triage: round 1\n" + prefix + text), *extra]
            return choices.check_findings(view, ["R81F1"], items, limit)

        self.assertEqual(check(proof)["R81F1"]["action"], "fixed")
        self.assertEqual(check("Escalated: protected workflow; Maintainer: update it; Verify: actionlint", limit=True)
                         ["R81F1"]["action"], "escalated")
        for text in ("Not applied: unnecessary", "Applied in fix", "Escalated: unclear", proof.split(";")[0],
                     proof.replace(HEAD[:12], "b"*12),
                     proof + "\n" + prefix + proof):
            with self.assertRaises(ValueError):
                check(text)
        with self.assertRaises(ValueError):
            check(proof, limit=True)
        for location in (".github/workflows/ci.yml", ".specify/assessments/014-a/decision.md"):
            with patch.dict(view.findings["R81F1"]["item"], location=location), self.assertRaises(ValueError):
                check(proof)
        with self.assertRaises(ValueError):
            check(proof, dict(type="reply_to_pull_request_review_comment", comment_id=11))
        view.response = choices.Response(401, "writer", at(4), "resolve", ("R81F1",), view.code, "")
        prefix = choices.finding_prefix(view, "R81F1")
        with self.assertRaises(ValueError):
            check(proof, dict(type="push_to_pull_request_branch", output_id="push"))
        view.response = view.response._replace(action="reject", reason="obsolete")
        prefix = choices.finding_prefix(view, "R81F1")
        self.assertIn("#issuecomment-401", prefix)
        self.assertEqual(check("Not applied: obsolete")["R81F1"]["action"], "dismissed")
        with self.assertRaises(ValueError):
            check("Not applied: different reason")
        view.response = view.response._replace(reason="duplicates @another-reviewer report")
        prefix = choices.finding_prefix(view, "R81F1")
        dismissed = check("Not applied: duplicates `@another-reviewer` report")["R81F1"]
        self.assertEqual(dismissed["reason_digest"],
                         hashlib.sha256(b"duplicates @another-reviewer report").hexdigest())
        with self.assertRaises(ValueError):
            check("Not applied: duplicates @another-reviewer report")

    def test_audit_is_sealed_as_the_publisher_renders_mentions(self):
        view = sweep.decision_view(REPO, PR, [], self.writer, [], {"R81F1": finding()})
        prefix = choices.finding_prefix(view, "R81F1")
        proof = (f"Applied in `{HEAD}`. Evidence: passed at `{HEAD[:12]}`: python3 regression.py --user @owner"
                 "; unaffected by restored files: exercises only the parser")
        body = "### Review triage: round 1\n" + prefix + proof
        result = choices.check_findings(view, ["R81F1"], [dict(type="add_comment", body=body)], False)["R81F1"]
        published = [line for line in reviews.publication_safe_text(body).splitlines() if line.startswith("Finding")]
        self.assertNotIn(" @owner", published[0])
        self.assertEqual(result["digest"], hashlib.sha256(published[0].encode()).hexdigest())
        self.assertEqual(result["action"], "fixed")

    def test_grouped_dismissal_fits_the_publisher_link_budget(self):
        keys = [f"R81F{n}" for n in range(1, 31)]
        rows = {key: finding() for key in keys}
        view = sweep.decision_view(REPO, PR, [], self.writer, [], rows)
        view.response = choices.Response(401, "writer", at(4), "reject", tuple(keys), view.code, "obsolete")
        body = "### Review triage: round 1\n" + "\n".join(
            choices.finding_prefix(view, key) + "Not applied: obsolete" for key in keys)
        self.assertGreater(len(re.findall(r"https?://(?=\S)", body)), 50)
        outcomes = choices.check_findings(view, keys, [dict(type="add_comment", body=body)], False)
        self.assertEqual({row["action"] for row in outcomes.values()}, {"dismissed"})
        padded = body + "\n" + " ".join(["https://example.com"] * choices.SUMMARY_LINKS)
        with self.assertRaisesRegex(ValueError, "link limit"):
            choices.check_findings(view, keys, [dict(type="add_comment", body=padded)], False)
        workflow = (Path(__file__).resolve().parents[2] / ".github/workflows/sdd-review-triage.md").read_text()
        config = workflow.split("  add-comment:\n", 1)[1].split("\njobs:", 1)[0]
        self.assertIn(f"max-links: {choices.SUMMARY_LINKS}", config)

    def test_finding_dispatch_binds_the_live_claim_and_omits_agent_text(self):
        view = sweep.decision_view(REPO, PR, [], self.writer, [], {"R81F1": finding()})
        review = dict(review={"id": 81, "commit_id": HEAD, "body": "untrusted"},
                      attempt={"run_id": 71, "run_attempt": 1}, history=[], request_id="c"*32)
        context = sweep.finding_context(view, review, ["R81F1"])
        self.assertNotIn("untrusted", context)
        self.assertNotIn("Missing @owner", context)
        self.assertIn("finding_context=" + context, sweep.dispatch_command(REPO, "main", 14, HEAD, "writer",
                                                                          finding_context=context))
        self.assertFalse(sweep.DECISION.search("triage: reject R81F1 @abc -- reason"))

    def test_retained_finding_is_reconstructed_from_authenticated_source(self):
        from tooling.tests.test_spec_findings import CHANGE, PR_URL, review_snapshot

        source = review_snapshot(80, [CHANGE])
        first = reviews.restore_outstanding_record(source, source["request_id"], PR_URL)
        current = review_snapshot(81, [])
        current["outstanding_record"] = reviews.carry_outstanding_record(
            first, current["target"], current["request_id"])
        rows, _ = reviews.reconcile(current, PR_URL)
        pr = dict(number=17, state="open", draft=False, labels=[],
                  head=dict(sha=source["target"]["head"], ref="feature/login", repo=dict(id=42)),
                  base=dict(repo=dict(id=42)))
        view = sweep.decision_view("octo/example", pr, [], self.writer, [], rows)
        context = json.loads(sweep.finding_context(view, current, ["R80F1"]))
        published = []
        for entry in (source, current):
            review = dict(entry["review"])
            review["body"] += (f"\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                               f"run: https://github.com/octo/example/actions/runs/{entry['attempt']['run_id']} -->")
            published.append(review)
        request = dict(state="dispatched", request_id=current["request_id"],
                       outstanding_record=current["outstanding_record"])
        with patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", GITHUB_ACTOR=reviews.BOT,
                        GITHUB_RUN_ATTEMPT="1", GITHUB_EVENT_NAME="workflow_dispatch",
                        GITHUB_REF="refs/heads/main", TRUSTED_BRANCH="main"), \
                patch.object(reviews, "reservation", return_value=request), \
                patch.object(reviews, "entries", return_value=published):
            live = sweep.live_findings("octo/example", pr, context)
            self.assertEqual(choices.View("octo/example", pr, [], [], live, []).digest, view.digest)
            published[0]["body"] = published[0]["body"].replace("Show the missing message.", "Altered.")
            with self.assertRaises(ValueError):
                sweep.live_findings("octo/example", pr, context)

    def test_carried_finding_digest_matches_after_source_persistence(self):
        from tooling.tests.test_spec_findings import CHANGE, PR_URL, review_snapshot

        source = review_snapshot(80, [CHANGE])
        first = reviews.restore_outstanding_record(source, source["request_id"], PR_URL)
        current = review_snapshot(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        link = reviews.carry_outstanding_record(first, current["target"], current["request_id"])
        current.update(link_record=link, outstanding_record=link)
        rows, _ = reviews.reconcile(current, PR_URL)
        updated = reviews.make_outstanding_record(current["target"], current["request_id"], link["sha256"],
                                                  rows, reviews.publication_coverage(current, link))
        current["outstanding_record"] = updated
        rows, _ = reviews.reconcile(current, PR_URL)
        self.assertEqual(len(rows["R80F1"]["sources"]), 2)
        pr = dict(number=17, state="open", draft=False, labels=[],
                  head=dict(sha=source["target"]["head"], ref="feature/login", repo=dict(id=42)),
                  base=dict(repo=dict(id=42)))
        view = sweep.decision_view("octo/example", pr, [], self.writer, [], rows)
        context = json.loads(sweep.finding_context(view, current, ["R80F1"]))
        published = []
        for entry in (source, current):
            review = dict(entry["review"])
            review["body"] += (f"\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                               f"run: https://github.com/octo/example/actions/runs/{entry['attempt']['run_id']} -->")
            published.append(review)
        request = dict(state="dispatched", request_id=current["request_id"],
                       outstanding_record=updated, link_record=link)
        with patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", GITHUB_ACTOR=reviews.BOT,
                        GITHUB_RUN_ATTEMPT="1", GITHUB_EVENT_NAME="workflow_dispatch",
                        GITHUB_REF="refs/heads/main", TRUSTED_BRANCH="main"), \
                patch.object(reviews, "reservation", return_value=request), \
                patch.object(reviews, "entries", return_value=published):
            live = sweep.live_findings("octo/example", pr, context)
            self.assertEqual(choices.View("octo/example", pr, [], [], live, []).digest, view.digest)
            published[0]["body"] = published[0]["body"].replace("Show the missing message.", "Altered.")
            with self.assertRaises(ValueError):
                sweep.live_findings("octo/example", pr, context)

    def test_sweep_to_locked_finding_and_publication_without_any_threads(self):
        pr = dict(PR, head=dict(PR["head"], repo=dict(id=42, full_name=REPO)),
                  base={"repo": dict(id=42, full_name=REPO)}, user=dict(type="User", login="writer"))
        row = finding()
        row["item"].update(id="F1", disposition="open")
        body = "**Changes requested**\n\n```sdd-review-v1\n" + json.dumps(dict(
            version=1, verdict="changes-requested", count=1, findings=[row["item"]])) + "\n```"
        review = dict(id=81, commit_id=HEAD, body=body, submitted_at=at(1),
                      user=dict(login=reviews.BOT), state="COMMENTED", html_url=row["sources"][0])
        target = dict(repository_id=42, pr=14, branch="feature", head=HEAD)
        attempt = dict(run_id=71, run_attempt=1, request_id="c"*32, checkout=HEAD,
                       workflow=reviews.WORKFLOW, ref="refs/heads/main")
        record = reviews.parse_record(body)
        publication = dict(review=review, target=target, attempt=attempt, history=[], request_id="c"*32,
                           complete=True, default_ref="refs/heads/main", threads=[], dispositions=[],
                           receipt=dict(target=target, request_id="c"*32, review_id=81,
                                        sha256=reviews.digest(record), count=1,
                                        verdict="changes-requested", mirrors={}))
        rows, _ = reviews.reconcile(publication, "https://github.com/octo/repo/pull/14")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, GITHUB_REPOSITORY=REPO,
                AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on",
                GITHUB_REPOSITORY_ID="42", PR="14", DRY_RUN="true", GITHUB_ACTOR=reviews.BOT,
                GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main", TRUSTED_BRANCH="main",
                GITHUB_RUN_ATTEMPT="1", RUNNER_TEMP=tmp, ROUND_LIMIT="false"), \
                patch.object(sweep, "select_prs", return_value=[pr]), patch.object(sweep, "fetch_threads", return_value=[]), \
                patch.object(sweep, "fetch_timeline", return_value=[]), patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "gh_text", return_value="main"), \
                patch.object(sweep, "permission_checker", return_value=self.writer), patch.object(sweep, "run_gh") as send, \
                patch.object(sweep, "finding_batch", return_value=(publication, rows)), \
                patch.object(sweep, "trusted_checkout") as trusted, \
                patch.object(reviews, "reservation", return_value=dict(state="dispatched", request_id="c"*32)), \
                patch.object(reviews, "entries", return_value=[review]):
            with patch.object(sys, "argv", ["sweep", "--sweep-one"]):
                with patch.dict(os.environ, SDD_SPEC_FINDINGS="off"):
                    sweep.main()
                    send.assert_not_called()
                    trusted.assert_not_called()
                sweep.main()
                trusted.assert_called_once()
            args = send.call_args.args[0]
            index = next(arg[5:] for arg in send.call_args_list[0].args[0] if arg.startswith("body="))
            send.reset_mock()
            with patch.dict(os.environ, SDD_SPEC_FINDINGS="off"), \
                    patch.object(sweep, "fetch_timeline", return_value=[comment(index)]), \
                    patch.object(sys, "argv", ["sweep", "--sweep-one"]):
                sweep.main()
                send.assert_not_called()
            os.environ["FINDING_CONTEXT"] = next(arg.split("=", 1)[1] for arg in args if arg.startswith("finding_context="))
            review["body"] += ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                               "run: https://github.com/octo/repo/actions/runs/71 -->")
            pr["labels"] = [{"name": sweep.LOCK_LABEL}]
            data = Path(tmp, "threads.json")
            data.write_text(json.dumps(dict(evidence=dict(head=HEAD), unresolved_threads=[], resolved_threads=[])))
            os.environ["THREADS_JSON"] = str(data)
            with patch.object(sys, "argv", ["sweep", "--prepare-group"]):
                sweep.validate_live_decisions(REPO, 14, self.writer)
            prefix = json.loads(data.read_text())["findings"]["R81F1"]["audit_prefix"]
            data.write_text(json.dumps({"items": [dict(type="add_comment", body="### Review triage: round 1\n"
                                                        + prefix + "Escalated: scope; Maintainer: clarify; Verify: spec")]}))
            os.environ["GH_AW_AGENT_OUTPUT"] = str(data)
            with patch.dict(os.environ, SDD_SPEC_FINDINGS="off"), self.assertRaises(ValueError):
                sweep.validate_live_decisions(REPO, 14, self.writer)
            sweep.validate_live_decisions(REPO, 14, self.writer)
            audit = json.loads(Path(tmp, "disposition.json").read_text())
            self.assertEqual(audit["results"]["R81F1"]["action"], "escalated")
            review["body"] = review["body"].replace("FR-001", "FR-002")
            with self.assertRaises(ValueError):
                sweep.validate_live_decisions(REPO, 14, self.writer)

    def test_body_only_claim_is_single_use_and_does_not_invent_a_thread(self):
        rows = {"R81F1": finding()}
        events = []
        def view():
            return sweep.decision_view(REPO, PR, [], self.writer, events, rows)

        initial = view()
        events.extend([comment(initial.render()),
                       comment(f"triage: reject R81F1 @{initial.code} -- obsolete", 401, 4, "owner", "User")])
        locked = view()
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]):
            sweep.grouped_decision(locked, events, self.writer, False)
            events[0].update(body=locked.render(), updated_at=at(5))
            events.append({"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(6)})
            snapshot = dict(evidence={"head": HEAD}, unresolved_threads=[], resolved_threads=[])
            sweep.validate_group(view(), events, self.writer, 401, snapshot)
            self.assertFalse(snapshot["unresolved_threads"] or snapshot["resolved_threads"])
            group = snapshot["findings"]["R81F1"]["grouped"]
            self.assertEqual((group["reason"], group["author"]), ("obsolete", "owner"))
            self.assertTrue(group["url"].endswith("#issuecomment-401"))
            events.append(dict(events[-1], created_at=at(7)))
            with self.assertRaises(ValueError):
                sweep.validate_group(view(), events, self.writer, 401)

    def test_one_mobile_index_stable_ids_and_no_repeat_write(self):
        view = self.view()
        created = view.render()
        self.assertIn("3 outstanding", created)
        self.assertIn("triage: apply E11 @", created)
        self.assertIn("Recommended: apply", created)
        self.assertIn("Evidence: line 4", created)
        self.assertIn("https://github.com/octo/repo/pull/14#discussion_r11", created)
        self.assertNotIn("Review triage: round", created)
        self.assertNotIn("|", created)
        with patch.object(sweep, "run_gh") as write:
            sweep.refresh_index(view, False)
            self.assertIn("repos/octo/repo/issues/14/comments", write.call_args.args[0])
            index = comment(created)
            self.threads.reverse()
            sweep.refresh_index(self.view([index]), False)
            write.assert_called_once()
            self.threads.pop()
            reduced = self.view([index])
            self.assertIn("[E22]", reduced.render())
            self.assertNotIn("[E11]", reduced.render())
            self.assertNotEqual(view.code, reduced.code)
            sweep.refresh_index(reduced, False)
            self.assertIn("repos/octo/repo/issues/comments/301", write.call_args.args[0])
            self.threads.clear()
            empty = self.view([index]).render()
            self.assertIn("0 outstanding", empty)
            self.assertNotIn("triage: apply", empty)

    def test_sweep_uses_later_thread_and_reply_pages_for_one_index(self):
        def page(nodes, more=False):
            return {"nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": "cursor" if more else "end"}}

        def threads_page(nodes, more=False):
            return json.dumps({"data": {"repository": {"pullRequest": {
                "headRefOid": HEAD, "reviewThreads": page(nodes, more)}}}})

        a, b, _ = self.threads
        for t in (a, b):
            for c in t["comments"]:
                c["url"] = f"https://github.com/octo/repo/pull/14#discussion_r{c['databaseId']}"
        pages = [threads_page([dict(a, comments=page(a["comments"]))], True),
                 threads_page([dict(b, comments=page(b["comments"][:1], True))]),
                 json.dumps({"data": {"node": {"comments": page(b["comments"][1:])}}})]
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=[]), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "gh_text", side_effect=pages), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            args, dry = run.call_args.args
            self.assertTrue(dry)
            self.assertIn("[E11]", args[-1])
            self.assertIn("[E22]", args[-1])

    def test_resolved_undecided_remains_and_pending_inline_is_not_selectable(self):
        self.threads[0]["isResolved"] = True
        self.threads[1]["comments"].append(reply(99, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        self.threads[2]["comments"][1]["body"] += "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"
        view = self.view()
        self.assertEqual(view.selectable, {"E11"})
        self.assertLess(view.render().index("[E11]"), view.render().index("[E22]"))
        self.assertIn("Next: triage", view.render())
        self.assertNotIn("[E33]", view.render())

    def test_copies_and_untrusted_markdown_never_control_the_index(self):
        self.threads[0]["comments"][1]["body"] = (
            "🙋 **Escalated:** X\n**Recommended:** @copilot [run](https://bad) <!-- hide -->" + FOOTER)
        original = self.view().render()
        self.assertNotIn("@copilot", original)
        self.assertNotIn("https://bad", original)
        self.assertNotIn("<!-- hide", original)
        for copy in [comment(original, login="writer", kind="User"), comment(original, login="another[bot]")]:
            self.assertIsNone(self.view([copy]).index)
        with self.assertRaisesRegex(ValueError, "multiple"):
            self.view([comment(original), comment(original, 302)])

    def test_incomplete_or_oversized_view_has_no_command(self):
        self.threads = [thread(i) for i in range(1, 450)]
        self.assertNotIn("triage: apply", self.view().render())
        self.assertIn("inline", self.view().render())
        self.threads = [thread(1)]
        self.threads[0]["comments"][0]["databaseId"] = None
        self.assertNotIn("triage: apply", self.view().render())

    def published(self):
        view = self.view()
        return comment(view.render()), comment(f"triage: apply E11 E22 @{view.code}", 401, 4, "owner", "User")

    def choose(self, *timeline, pr=PR):
        return self.view(timeline, pr).choose(list(timeline), self.writer)

    def guidance(self, timeline, notified=("PRRT_11", "PRRT_22", "PRRT_33"), pr=PR, live=None, render=False, **changes):
        index = timeline[0] if timeline else {}
        node = {"isMinimized": False, "body": index.get("body"), "updatedAt": index.get("updated_at")}
        node.update(changes)
        with patch.object(sweep, "select_prs", side_effect=[[pr], [live or pr]]), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.dict(os.environ, {"BLOCKED_USERS": ""}), \
                patch.object(notify, "gh", return_value=json.dumps({"data": {"node": node}})) as read, \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "grouped_decision", side_effect=AssertionError("must not claim")), \
                patch.object(sweep, "refresh_index", side_effect=AssertionError("must not publish")), \
                patch.object(sweep, "run_gh", side_effect=AssertionError("must not write")):
            if render:
                return notify.escalation_reason(REPO, 14, list(notified), self.threads, timeline)
            instructions, eligible, _ = notify.grouped_guidance(REPO, 14, list(notified), self.threads, timeline)
            if read.called:
                self.assertEqual(read.call_args.args[:2], ("api", "graphql"))
                self.assertIn("id=IC_301", read.call_args.args)
            return instructions, eligible

    def test_notice_lists_mixed_threads_once_in_gate_order_even_without_an_index(self):
        first, second, _ = self.threads
        first["isResolved"] = True
        second["comments"][0]["author"] = {"__typename": "Bot", "login": "review-app[bot]"}
        second["comments"] += [
            dict(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}),
                 url="https://github.com/octo/repo/pull/14#discussion_r77"),
            reply(302, blocked(root=22) + FOOTER, 6)]
        index = comment(self.view().render(), second=7)
        self.threads.reverse()
        for timeline in ([index], [], [index, dict(index, id=303)]):
            with self.subTest(indexes=len(timeline)):
                text = self.guidance(timeline, ["PRRT_11", "PRRT_22"], render=True)
                self.assertTrue(text.startswith("2 escalated review threads"))
                self.assertEqual(text.count("#discussion_r"), 2)
                self.assertLess(text.index("[E11]"), text.index("[E22]"))
                self.assertIn("[E11](https://github.com/octo/repo/pull/14#discussion_r11) · reviewer · "
                              "resolved, still undecided", text)
                self.assertIn("[E22](https://github.com/octo/repo/pull/14#discussion_r22) · review-app[bot] · "
                              "blocked fix · **Inline only** — reply `triage: apply` after the fix lands", text)
                if len(timeline) == 1:
                    self.assertLess(text.index("[Review decisions]"), text.index("[E11]"))
                    self.assertIn("still undecided · **Grouped or inline**", text)
                else:
                    self.assertNotIn("Review decisions", text)
                    self.assertEqual(text.count("**Inline only**"), 2)
                for command in ("apply", "reject <reason>", "<instructions>", "explain <question>"):
                    self.assertIn(f"`triage: {command}`", text)
                self.assertNotRegex(text, r"@|E33|github-actions|Recommended|Evidence")
        only_handoff = self.guidance([], ["PRRT_22"], render=True)
        self.assertIn("blocked fix · **Inline only** — reply `triage: apply` after the fix lands", only_handoff)
        for command in ("apply", "reject <reason>", "<instructions>", "explain <question>"):
            self.assertIn(f"`triage: {command}`", only_handoff.split("\n\n", 2)[-1])

    def test_notice_keeps_safe_root_details_without_echoing_comment_content(self):
        first, second, third = [t["comments"][0] for t in self.threads]
        first.update(author=None, url="https://bad.example", body="@someone [link](https://bad.example)")
        second["author"]["login"] = "name\n@someone <!-- hide -->"
        third.update(databaseId="33](https://bad.example)", author={"login": "known"})
        text = self.guidance([], render=True)
        self.assertIn("[E11](https://github.com/octo/repo/pull/14#discussion_r11) · unknown reviewer", text)
        self.assertIn("[E22](https://github.com/octo/repo/pull/14#discussion_r22) · unknown reviewer", text)
        self.assertIn("known ·", text)
        self.assertEqual(text.count("#discussion_r"), 2)
        self.assertNotRegex(text, r"@|bad\.example|github-actions|<!--|PRRT_")

    def test_notice_omits_ambiguous_links_but_keeps_other_threads(self):
        self.threads[1]["comments"][0]["databaseId"] = 11
        text = self.guidance([], render=True)
        self.assertNotIn("#discussion_r11", text)
        self.assertIn("[E33](https://github.com/octo/repo/pull/14#discussion_r33)", text)
        self.assertEqual(text.count("**Inline only**"), 3)
        self.threads[1]["comments"].pop()  # The conflicting root is outside the index.
        text = self.guidance([comment(self.view().render())], ["PRRT_11"], render=True)
        self.assertNotRegex(text, r"Review decisions|Grouped or inline|#discussion_r11")

    def test_notice_reports_pending_triage_and_resolution_without_requesting_replay(self):
        events = self.claimed()
        audit = self.reviewed_outputs()[0]["body"]
        self.threads[0]["comments"].append(reply(201, audit + FOOTER, 8))
        self.threads[2]["comments"].append(reply(99, "triage: apply", 9, {"__typename": "User", "login": "owner"}))
        text = self.guidance(events, ["PRRT_11", "PRRT_33"], render=True)
        self.assertIn("resolution pending", text)
        self.assertIn("awaiting triage", text)
        self.assertEqual(text.count("No reply needed"), 2)
        self.assertNotRegex(text, r"triage:|Grouped or inline|Review decisions|E22")
        self.threads[0]["isResolved"] = True
        resolved = self.guidance(events, ["PRRT_11"], render=True)
        self.assertIn("decision recorded · **No reply needed**", resolved)
        self.assertNotIn("triage:", resolved)

    def test_notice_distinguishes_submitted_group_from_unselected_thread(self):
        for claimed in (False, True):
            events = self.claimed() if claimed else list(self.published())
            text = self.guidance(events, render=True)
            self.assertEqual(text.count("No reply needed"), 2)
            self.assertIn("undecided · **Inline only**", text)
            self.assertNotIn("Review decisions", text)

    def test_notice_links_current_index_without_preselecting_or_copying_its_code(self):
        with patch.object(choices.secrets, "token_hex", return_value="a" * 16):
            index, response = self.published()
        index["html_url"] = "https://wrong.example/"
        text, eligible = self.guidance([index])
        self.assertEqual(eligible, {"PRRT_11", "PRRT_22", "PRRT_33"})
        self.assertIn("[Review decisions](https://github.com/octo/repo/pull/14#issuecomment-301)", text)
        for instruction in ("one new top-level PR comment", "`triage:`", "one action",
                            "1–30 distinct eligible IDs you choose", "current single-use code",
                            "`apply` requests a fix", "`resolve` verifies a landed fix",
                            "`reject`", "` -- reason`", "shared", "separate"):
            self.assertIn(instruction, text)
        self.assertNotRegex(text, r"E\d+|@|Recommended|Evidence|wrong\.example|\ball\b")
        self.assertNotIn(self.view([index]).code, text)
        self.assertEqual(self.choose(index, response).ids, ("E11", "E22"))
        self.assertEqual(self.guidance([index], ["PRRT_22", "PRRT_11"])[1], {"PRRT_11", "PRRT_22"})
        self.assertEqual(self.guidance([index], ["E11", "PRRT_99"]), ("", set()))

    def test_notice_offers_a_fresh_index_but_not_a_pending_response_or_claim(self):
        with patch.object(choices.secrets, "token_hex", side_effect=["a" * 16, "b" * 16]):
            index, valid = self.published()
            view = self.view([index])
            for attempts in ([valid], [dict(valid, body="triage: apply all")], [valid, dict(valid, id=402)]):
                self.assertEqual(self.guidance([index, *attempts]), ("", set()))
            view.claim = valid["id"]
            claimed = dict(index, body=view.render(), updated_at=at(5))
            self.assertEqual(self.guidance([claimed, valid]), ("", set()))
            view.rotate(True)
        fresh = dict(index, body=view.render(), updated_at=at(6))
        self.assertNotEqual(view.code, self.view([index]).code)
        self.assertEqual(self.guidance([fresh, valid]), self.guidance([index]))
        self.assertTrue(self.guidance([index, dict(valid, user={"type": "User", "login": "reader"})])[0])

    def test_notice_checks_the_whole_view_and_rechecks_the_live_target(self):
        index, _ = self.published()
        moved = dict(PR, head=dict(PR["head"], sha="b" * 40))
        for pr in (moved, dict(PR, draft=True), dict(PR, state="closed"),
                   dict(PR, labels=[{"name": sweep.LOCK_LABEL}])):
            self.assertEqual(self.guidance([index], pr=pr), ("", set()))
        self.assertEqual(self.guidance([index], live=moved), ("", set()))
        self.threads[-1]["comments"][0]["lastEditedAt"] = at(5)
        self.assertEqual(self.guidance([index], ["PRRT_11"]), ("", set()))
        self.threads[-1]["comments"][0]["databaseId"] = None
        self.assertEqual(self.guidance([comment(self.view().render())]), ("", set()))

    def test_notice_requires_unambiguous_thread_and_root_ids(self):
        self.threads[-1]["id"] = "PRRT_11"
        self.assertEqual(self.guidance([comment(self.view().render())]), ("", set()))
        self.threads[-1]["id"] = "PRRT_33"
        self.threads[-1]["comments"][0]["databaseId"] = -33
        self.assertEqual(self.guidance([comment(self.view().render())]), ("", set()))

    def test_notice_does_not_offer_an_unnotified_choice_or_guess_writer_access(self):
        self.threads[0]["comments"].append(reply(99, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        index = comment(self.view().render(), second=5)
        self.assertEqual(self.guidance([index], ["PRRT_11"]), ("", set()))
        self.assertEqual(self.guidance([index])[1], {"PRRT_22", "PRRT_33"})
        with patch.object(self, "writer", side_effect=sweep.PermissionUnavailable):
            self.assertEqual(self.guidance([index]), ("", set()))

    def test_notice_requires_one_visible_intact_trusted_index(self):
        index, _ = self.published()
        self.assertEqual(self.guidance([]), ("", set()))
        self.assertEqual(self.guidance([index, dict(index, id=302)]), ("", set()))
        for changes in ({"user": {"login": "writer", "type": "User"}}, {"minimized": True},
                        {"id": -1}, {"id": "301)"}, {"updated_at": ""}, {"updated_at": "invalid"}, {"updated_at": at(2)},
                        {"body": index["body"] + "\nchanged"}):
            with self.subTest(changes=changes):
                self.assertEqual(self.guidance([dict(index, **changes)]), ("", set()))
        for changes in ({"isMinimized": True}, {"body": "changed"}, {"updatedAt": at(5)}):
            self.assertEqual(self.guidance([index], **changes), ("", set()))

    def test_decision_checker_respects_blocks_and_distinguishes_unknown_permissions(self):
        permissions = ['{"permission":"read"}', '{"permission":"write"}', '{}']
        with patch.dict(os.environ, {"BLOCKED_USERS": "other, WRITER[bot]"}), \
                patch.object(sweep, "gh_text", side_effect=permissions) as lookup:
            decides = sweep.decision_checker(REPO)
            self.assertFalse(decides("writer"))
            lookup.assert_not_called()
            self.assertFalse(decides("reader"))
            self.assertTrue(decides("owner"))
            self.assertTrue(decides("owner"))
            self.assertEqual(lookup.call_count, 2, "reuse the cached writer permission")
            with self.assertRaises(sweep.PermissionUnavailable):
                decides("unknown")

    def test_coordinate_review_entry_point_checks_blocks_and_current_permission(self):
        seen = []

        def coordinate(repo, number, decides):
            seen.extend([decides("blocked"), decides("owner"), decides("owner")])
            return "checked"

        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "DEFAULT_BRANCH": "main", "GITHUB_REF": "refs/heads/main",
               "BLOCKED_USERS": "blocked", "HANDOFF": "", "DRY_RUN": "", "HEAD_SHA": "", "GITHUB_STEP_SUMMARY": ""}
        with patch.dict(os.environ, env), patch.object(sys, "argv", ["triage_sweep.py", "--coordinate-review"]), \
                patch.object(sweep, "coordinate_review", side_effect=coordinate), \
                patch.object(sweep, "gh_text", return_value='{"permission":"write"}') as lookup:
            self.assertEqual(sweep.main(), 0)
        self.assertEqual(seen, [False, True, True])
        self.assertEqual(lookup.call_count, 2, "read the current permission on every lookup")

    def test_response_attempt_includes_invalid_and_tied_requests_without_claiming(self):
        index, valid = self.published()
        invalid = dict(valid, body="triage: apply all")
        tied = comment(valid["body"], 402, 4, "writer", "User")
        view = self.view([index])
        for case, responses in (("valid", [valid]), ("invalid", [invalid]), ("tie", [valid, tied])):
            with self.subTest(case=case):
                self.assertTrue(sweep.has_response_attempt(view, [index, *responses], self.writer))
                self.assertEqual(view.render(), index["body"])

    def test_response_attempt_ignores_unrelated_and_ineligible_comments(self):
        index, valid = self.published()
        events = [index, dict(valid, created_at=at(3)), dict(valid, event="reviewed"),
                  dict(valid, body="> " + valid["body"]), dict(valid, user={"type": "Bot", "login": "owner"}),
                  comment(valid["body"], 402, 5, "reader", "User")]
        self.assertFalse(sweep.has_response_attempt(self.view(events), events, self.writer))

    def test_newest_complete_response_wins_without_combining_or_revival(self):
        index, first = self.published()
        second = comment(f"triage: reject E33 @{self.view([index]).code} -- documented exception",
                         402, 5, "writer", "User")
        chosen = self.choose(second, first, index)
        self.assertEqual((chosen.action, chosen.ids, chosen.reason, chosen.login, chosen.id),
                         ("reject", ("E33",), "documented exception", "writer", 402))
        self.assertIsNone(self.choose(index, first, dict(second, created_at=at(4), updated_at=at(4))))
        self.assertIsNone(self.choose(index, first, dict(second, updated_at=at(6))))
        self.assertEqual(self.choose(index, first, dict(second, user={"login": "stranger", "type": "User"})).id, 401)
        self.assertEqual(self.choose(index, dict(first, body=first["body"].replace("apply", "resolve"))).action,
                         "resolve")

    def test_unknown_newer_writer_never_revives_older_apply(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        events = [index, older, newer]
        for result in (subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 503"), "{}", "null",
                       '{"permission":"unknown"}', '{"role_name":"write","permission":"read"}', "not json"):
            view = self.view(events)
            with self.subTest(result=result), patch.object(sweep, "run_gh") as run, \
                    patch.object(sweep, "original_response", return_value=True), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}', result]):
                writer = sweep.permission_checker(REPO)
                self.assertTrue(writer("owner"))
                with self.assertRaisesRegex(RuntimeError, "permission.*writer"):
                    sweep.grouped_decision(view, events, writer, False)
                self.assertIsNone(view.claim)
                run.assert_not_called()

    def test_competing_writer_lookup_is_repeated_before_preparation_and_publication(self):
        events = self.claimed()
        source = events[1]
        events.append(comment(source["body"].replace("apply", "resolve"), 402, 7, "writer", "User"))
        for snapshot in ({}, None):
            with self.subTest(preparation=snapshot is not None), patch.object(sweep, "original_response", return_value=True), \
                    patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}',
                                 subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 503")]):
                writer = sweep.permission_checker(REPO)
                self.assertTrue(writer("owner"))
                with self.assertRaisesRegex(RuntimeError, "permission.*writer"):
                    sweep.validate_group(self.view(events), events, writer, 401, snapshot)
                self.assertFalse(snapshot)

    def test_incomplete_competitor_cannot_revive_a_grouped_claim(self):
        events = self.claimed()
        newer = comment(events[1]["body"].replace("apply", "resolve"), 402, 7, "writer", "User")
        for change in ({"user": None}, {"user": {"type": "User"}}, {"user": {"login": "writer"}},
                       {"created_at": None}, {"created_at": "invalid"}):
            timeline = [*events, dict(newer, **change)]
            for stage in ("select", "prepare", "publish"):
                with self.subTest(change=change, stage=stage), patch.object(sweep, "original_response", return_value=True):
                    view = self.view(timeline)
                    with self.assertRaises(sweep.HistoryIncomplete) as caught:
                        if stage == "select":
                            sweep.grouped_decision(view, timeline, self.writer, False)
                        else:
                            sweep.validate_group(view, timeline, self.writer, 401, {} if stage == "prepare" else None)
                    self.assertIn("stable PR head", sweep.history_error(caught.exception))
                    self.assertIsNone(view.response)

    def test_ineligible_response_needs_no_timestamp_to_preserve_a_claim(self):
        events = self.claimed()
        newer = comment(events[1]["body"].replace("apply", "resolve"), 402, 7, "reader", "User")
        with patch.object(sweep, "original_response", return_value=True):
            for created in (None, "invalid", 7):
                timeline = [*events, dict(newer, created_at=created)]
                view = self.view(timeline)
                sweep.validate_group(view, timeline, self.writer, 401)
                self.assertEqual(view.response.action, "apply")

    def test_confirmed_ineligibility_does_not_supersede_an_authorized_response(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        events = [index, older, newer]
        for denied in ({"permission": "none"}, {"role_name": "triage"}, {"role_name": "custom", "permission": "read"}):
            def check(args):
                return json.dumps(denied if "/writer/" in args[-1] else {"role_name": "maintain"})

            with self.subTest(denied=denied), patch.object(sweep, "gh_text", side_effect=check):
                selected = self.view(events).choose(events, sweep.permission_checker(REPO))
                self.assertEqual((selected.id, selected.action), (401, "apply"))
        with patch.object(sweep, "gh_text", return_value='{"permission":"write"}') as lookup:
            selected = self.view(events).choose(events, sweep.permission_checker(REPO))
            self.assertEqual((selected.id, selected.action), (402, "resolve"))
            lookup.assert_called_once_with(["api", "repos/octo/repo/collaborators/writer/permission"])

    def test_blocklisted_competitor_is_skipped_without_a_permission_request(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "BLOCKED_USERS": "WRITER", "DRY_RUN": "true"}
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep"]), \
                patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=[index, older, newer]), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}', "main"]) as lookup, \
                patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            self.assertEqual(lookup.call_args_list[0].args[0][-1], "repos/octo/repo/collaborators/owner/permission")
            self.assertIn("decision_id=401", run.call_args.args[0])

    def test_rejects_blanket_unknown_or_ambiguous_commands_as_a_unit(self):
        index, source = self.published()
        code = self.view([index]).code
        for command in ["apply all", "apply E11 E999", "apply E11 E11", "apply E11-E22", "apply E11 -- no",
                        "apply E11\ntriage: apply E22", "resolve E11 reject E22", "reject E11", "explain E11"]:
            with self.subTest(command=command):
                self.assertIsNone(self.choose(index, dict(source, body=f"triage: {command} @{code}")))
        for body in ["> " + source["body"], "`" + source["body"] + "`", "triage: apply E11",
                     f"triage: reject E11 @{code} --  ", source["body"] + "\nOK", "triage: apply E11 @deadbeef1234"]:
            self.assertIsNone(self.choose(index, dict(source, body=body)))

    def test_stale_head_unselected_edit_and_untrusted_sources_are_rejected(self):
        index, source = self.published()
        self.assertEqual(self.choose(index, source).ids, ("E11", "E22"))
        for override in [{"updated_at": at(6)}, {"user": {"login": "owner", "type": "Bot"}},
                         {"user": {"login": "blocked", "type": "User"}}, {"minimized": True},
                         {"created_at": at(3), "updated_at": at(3)}, {"performed_via_github_app": {"slug": "x"}}]:
            self.assertIsNone(self.choose(index, dict(source, **override)))
        self.assertIsNone(self.choose(dict(index, body=index["body"] + "\nforged"), source))
        self.assertIsNone(self.choose(index, source, pr=dict(PR, head=dict(PR["head"], sha="b" * 40))))
        self.threads[-1]["comments"][0]["lastEditedAt"] = at(5)
        self.assertIsNone(self.choose(index, source))
        self.threads[-1]["comments"][0]["lastEditedAt"] = None
        self.threads[0]["comments"].append(reply(1111, "triage: explain why", 6,
                                                 {"__typename": "User", "login": "writer"}))
        self.assertIsNone(self.choose(index, source))

    def test_claim_is_persisted_before_dispatch_and_never_redispatched(self):
        index, source = self.published()
        events = [index, source]
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_dispatched_triage_runs", return_value=[
                    {"id": 22, "display_title": "SDD review triage: PR #14", "created_at": at(1),
                     "status": "completed", "conclusion": "success"}]), \
                patch.object(sweep, "wait_until_dispatched", return_value=True), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run, \
                patch.object(sweep, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 15, 1, 1, tzinfo=timezone.utc)
            self.assertEqual(sweep.main(), 0)
            write, dispatch = run.call_args_list
            self.assertIn("PATCH", write.args[0])
            self.assertIn("decision_id=401", dispatch.args[0])
            self.assertNotIn("triage: apply", str(dispatch.args[0]))
            index.update(body=write.args[0][-1].removeprefix("body="), updated_at=at(5))
            self.assertNotIn("triage: apply", index["body"])
            self.assertLess(index["body"].index("[E33]"), index["body"].index("[E11]"))
            run.reset_mock()
            self.assertEqual(sweep.main(), 0)
            run.assert_not_called()
            events.append({"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(6)})
            self.assertEqual(sweep.main(), 0)
            run.assert_not_called()
            events.append({"event": "unlabeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(7)})
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            fresh = run.call_args.args[0][-1].removeprefix("body=")
            self.assertNotIn(source["body"].split("@")[-1], fresh)
            self.assertIsNone(self.choose(comment(fresh, second=8), dict(source, id=999, created_at=at(9),
                                                                       updated_at=at(9))))

    def test_queued_direct_sweep_never_claims_a_group_on_a_replaced_head(self):
        events = list(self.published())
        moved = dict(PR, head=dict(PR["head"], sha="b" * 40))
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14"}, clear=True), \
                patch.object(sys, "argv", ["sweep", "--sweep-one"]), \
                patch.object(sweep, "select_prs", side_effect=[[PR], [moved]]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_dispatched_triage_runs", return_value=[]), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_not_called()

    def test_claim_is_invalidated_by_partial_publication_and_cannot_fall_back(self):
        index, source = self.published()
        earlier = comment(source["body"].replace("apply", "resolve"), 402, 4, "writer", "User")
        source.update(created_at=at(5), updated_at=at(5))
        events = [index, earlier, source]
        view = self.view(events)
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "run_gh"):
            sweep.grouped_decision(view, events, self.writer, False)
        index.update(body=view.render(), updated_at=at(6))
        self.assertIsNone(self.choose(index, earlier))
        self.threads[0]["comments"].append(reply(199, "Applied" + FOOTER, 7))
        self.assertIsNone(self.choose(*events))
        with patch.object(sweep, "run_gh") as write, patch.object(sweep, "fetch_recent_triage_runs", return_value=[]):
            self.assertIsNone(sweep.grouped_decision(self.view(events), events, self.writer, False))
            self.assertNotIn(view.code, write.call_args.args[0][-1])

    def claimed(self, action="apply"):
        self.threads[1]["isResolved"] = True
        index, source = self.published()
        source["body"] = source["body"].replace("apply", action)
        if action == "reject":
            source["body"] += " -- documented exception"
        events = [index, source]
        view = self.view(events)
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "run_gh"):
            sweep.grouped_decision(view, events, self.writer, False)
        index.update(body=view.render(), updated_at=at(5))
        events.append({"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(6)})
        return events

    def test_active_run_prevents_retirement_even_after_a_changed_selection(self):
        events = self.claimed()
        events.append(dict(events[-1], event="unlabeled", created_at=at(7)))
        self.threads[0]["isOutdated"] = True
        view = self.view(events)
        run = {"display_title": "SDD review triage: PR #14", "status": "in_progress"}
        with patch.object(sweep, "run_gh") as write, patch.object(sweep, "fetch_recent_triage_runs", return_value=[run]):
            self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False))
            self.assertEqual(view.claim, 401)
            write.assert_not_called()
            run["status"] = "completed"
            self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False))
            self.assertIsNone(view.claim)
            write.assert_called_once()

    def test_duplicate_indexes_do_not_block_inline_sweep(self):
        index, _ = self.published()
        events = [index, dict(index, id=311)]
        self.threads[0]["comments"].append(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0], sweep.dispatch_command(REPO, "main", 14, HEAD, "owner"))

    def test_pre_and_post_validation_bind_actual_user_and_unchanged_threads(self):
        events = self.claimed()
        snapshot = {"evidence": {"head": HEAD}, "unresolved_threads": [], "resolved_threads": []}
        for t in self.threads:
            snapshot["resolved_threads" if t["isResolved"] else "unresolved_threads"].append({
                "thread_id": t["id"], "reply_to_comment_id": t["comments"][0]["databaseId"],
                "comments": [{"comment_id": c["databaseId"], "body": c["body"], "readable": True}
                             for c in t["comments"]], "needs_action": False})
        with patch.object(sweep, "original_response", return_value=True):
            sweep.validate_group(self.view(events), events, self.writer, 401, snapshot)
            a, untouched = snapshot["unresolved_threads"]
            b = snapshot["resolved_threads"][0]
            self.assertTrue(a["needs_action"] and b["needs_action"])
            self.assertFalse(untouched["needs_action"])
            self.assertEqual(a["grouped"]["author"], "owner")
            self.assertTrue(b["grouped"]["url"].endswith("#issuecomment-401"))
            self.assertEqual(len(a["comments"]), 2, "no synthetic inline reply")
            self.assertEqual(a["decision"], "apply")
            sweep.validate_group(self.view(events), events, self.writer, 401)
            for writer, locator in [(lambda _: False, 401), (self.writer, 402)]:
                with self.assertRaises(ValueError):
                    sweep.validate_group(self.view(events), events, writer, locator)
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401, dict(snapshot, resolved_threads=[]))
            self.threads[-1]["isOutdated"] = True
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401)
            self.threads[-1]["isOutdated"] = False
            events.append(dict(events[1], id=403, created_at=at(7), updated_at=at(7)))
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401)

    def test_later_lock_and_same_second_edit_do_not_authorize_replay(self):
        events = self.claimed()
        source = events[1]
        node = {"databaseId": source["id"], "createdAt": at(4), "lastEditedAt": at(4), "isMinimized": False,
                "author": {"__typename": "User", "login": "owner"}, "body": source["body"]}
        with patch.object(sweep, "gh_text", return_value=json.dumps({"data": {"node": node}})):
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401)
        events.append(dict(events[-1], created_at=at(7)))
        with patch.object(sweep, "original_response", return_value=True), self.assertRaises(ValueError):
            sweep.validate_group(self.view(events), events, self.writer, 401)

    def reviewed_outputs(self, action="apply"):
        items = []
        for key in ("E11", "E22"):
            audit = f"Decision {key}: {action} by `owner` ([source](https://github.com/octo/repo/pull/14#issuecomment-401))"
            status = "Not applied: documented exception." if action == "reject" else "Applied in `fix(example): handle null`."
            items.append({"type": "reply_to_pull_request_review_comment", "comment_id": int(key[1:]),
                          "body": f"{status}\n\n{audit}\n\nEvidence: passed at `{HEAD[:12]}`: regression case.",
                          "output_id": f"reply-{key}"})
        items.append({"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11",
                      "depends-on": "reply-E11"})
        return items

    def test_draft_requires_an_audit_on_every_original_thread_before_resolution(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs()
        choices.check_outputs(view, selected, items)
        for invalid in [items[1:], items + [items[0]], items + [dict(items[-1], thread_id="PRRT_22")],
                        items + [dict(items[-1], thread_id="PRRT_33")], items[:2] + [dict(items[2], **{"depends-on": "other"})],
                        [dict(items[0], body=items[0]["body"].replace("401", "402")), *items[1:]],
                        [dict(items[0], body=items[0]["body"].replace(HEAD[:12], "b" * 12)), *items[1:]],
                        [dict(items[0], body=items[0]["body"].replace("passed at", "unavailable at")), *items[1:]],
                        [dict(items[0], body=items[0]["body"].split("Evidence:")[0]), *items[1:]]]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, invalid)
        handoff = dict(items[0], body=blocked(decision="issuecomment-401") + "\n\n" + items[0]["body"].splitlines()[2])
        choices.check_outputs(view, selected, [handoff, items[1]])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [handoff, *items[1:]])
        for old, new in [("feature", "wrong"), (HEAD, "b" * 40), ("E11:", "E33:"),
                         ("issuecomment-401", "discussion_r401"), ("triage: apply", "looks fine"),
                         ("**Evidence:**", "missing"), ("**Recommended:**", "missing")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, [dict(handoff, body=handoff["body"].replace(old, new, 1)), items[1]])
        push = {"type": "push_to_pull_request_branch", "output_id": "push"}
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [push, *items])
        for item in items[:2]:
            item["depends-on"] = "push"
        # Starting-head success never covers a patch pushed this round.
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [push, *items])
        for item in items[:2]:
            item["body"] = item["body"].replace(f"at `{HEAD[:12]}`", "on matching patch")
        choices.check_outputs(view, selected, [push, *items])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, items)

    def test_only_verified_group_completion_retires_the_escalation_boundary(self):
        events = self.claimed()
        thread = self.threads[0]
        thread["isResolved"] = True
        thread["comments"].insert(1, reply(77, "triage: reject", 1, {"__typename": "User", "login": "owner"}))
        thread["comments"].append(reply(201, self.reviewed_outputs()[0]["body"] + FOOTER, 8))
        for verified, expected in ((True, set()), (False, {at(2)})):
            with patch.object(sweep, "original_response", return_value=verified):
                checked = sweep.with_group_history(REPO, 14, [thread], events, self.writer)
                self.assertEqual(sweep.decisive_boundaries(checked, self.writer, []), expected)

    def test_only_authenticated_completed_associations_clear_resolved_escalations(self):
        events = self.claimed()
        self.threads[0]["isResolved"] = True
        items = self.reviewed_outputs()
        a, b, _ = self.threads
        a["comments"].append(reply(201, items[0]["body"] + FOOTER, 8))
        b["comments"].append(reply(202, items[1]["body"].replace("Applied in", "🙋 **Escalated:**") + FOOTER, 8))

        def counts():
            threads = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
            return sweep.review_thread_counts(threads, self.writer, sweep.lock_times(events))

        with patch.object(sweep, "original_response", return_value=True):
            self.assertEqual(counts(), (2, ["PRRT_22", "PRRT_33"]))
            a["isResolved"] = False
            partial = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
            waiting = sweep.decision_view(REPO, PR, partial, self.writer, events)
            self.assertIn("resolution pending", waiting.render())
            self.assertNotIn("E11", waiting.selectable)
            a["isResolved"] = True
            for override in [{"author": {"login": "owner", "__typename": "User"}},
                             {"body": items[1]["body"] + FOOTER}, {"body": items[0]["body"]},
                             {"body": items[0]["body"] + FOOTER + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"},
                             {"lastEditedAt": at(10)}, {"isMinimized": True}]:
                original = a["comments"][-1]
                a["comments"][-1] = dict(original, **override)
                self.assertEqual(counts()[0], 3)
                a["comments"][-1] = original
            self.assertEqual(counts()[0], 2)
            a["comments"].append(reply(203, "triage: apply", 9, {"__typename": "User", "login": "owner"}))
            self.assertEqual(counts()[0], 3)
            a["comments"].pop()
            a["comments"].append(reply(204, "🙋 **Escalated:** new issue" + FOOTER, 10))
            self.assertEqual(counts()[0], 3)
            a["comments"].pop()
        with patch.object(sweep, "original_response", return_value=False):
            self.assertEqual(counts()[0], 3)

    def test_unconfirmed_escalation_blocks_preparation_and_publication(self):
        locked = dict(PR, labels=[{"name": sweep.LOCK_LABEL}])
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1",
               "DECISION_ID": "401", "THREADS_JSON": "snapshot.json", "GH_AW_AGENT_OUTPUT": "detected.json"}
        t = self.threads[0]
        t["isResolved"] = True
        t["comments"].insert(1, reply(77, "triage: reject", 1, {"__typename": "User", "login": "owner"}))
        t["comments"].append(reply(78, "Later reply." + FOOTER, 5))
        events = [{"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(i)} for i in (1, 4)]
        # The later reply has a confirmed lock. Only the escalation's start is missing.
        labels = [{"id": "L4", "label": {"name": sweep.LOCK_LABEL}, "createdAt": at(4)}]
        inline = dict(env, DECISION_ID="", INLINE_GUARDS=json.dumps([{"thread": t["id"]}]))
        for mode, inputs in (("--prepare-group", env), ("--verify-decisions", env), ("--verify-decisions", inline)):
            with self.subTest(mode=mode, grouped=bool(inputs["DECISION_ID"])), patch.dict(os.environ, inputs, clear=True), \
                    patch.object(sys, "argv", ["sweep", mode]), patch.object(sweep, "select_prs", return_value=[locked]), \
                    patch.object(sweep, "fetch_timeline", return_value=events), \
                    patch.object(sweep, "fetch_threads", return_value=self.threads), \
                    patch.object(sweep, "_pr_nodes", return_value=iter(labels)), \
                    patch.object(sweep, "permission_checker", return_value=self.writer), \
                    patch.object(Path, "read_text") as read, \
                    patch.object(Path, "write_text") as write, patch.object(sweep, "validate_group") as validate, \
                    redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 1)
                self.assertIn("Review history incomplete", out.getvalue())
                read.assert_not_called()
                write.assert_not_called()
                validate.assert_not_called()

    def test_live_publication_requires_fresh_permission_and_output_associations(self):
        events = self.claimed()
        locked = dict(PR, state="open", draft=False, labels=[{"name": sweep.LOCK_LABEL}])
        items = self.reviewed_outputs()
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1",
                                     "DECISION_ID": "401", "BLOCKED_USERS": "", "GH_AW_AGENT_OUTPUT": "detected.json"}, clear=True), \
                patch.object(sys, "argv", ["sweep", "--verify-decisions"]), \
                patch.object(sweep, "select_prs", return_value=[locked]), \
                patch.object(sweep, "fetch_timeline", return_value=events), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(Path, "read_text", side_effect=lambda **kw: json.dumps({"items": items})):
            self.assertEqual(sweep.main(), 0)
            with patch.dict(os.environ, {"BLOCKED_USERS": "OWNER"}), self.assertRaises(ValueError):
                sweep.main()
            with patch.dict(os.environ, {"GITHUB_RUN_ATTEMPT": "2"}), self.assertRaises(ValueError):
                sweep.main()
            items.pop(0)
            with self.assertRaises(ValueError):
                sweep.main()

    def test_resolve_and_reject_are_not_interchangeable(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        for action in ("resolve", "reject"):
            requested = selected._replace(action=action, reason="documented exception" if action == "reject" else "")
            items = self.reviewed_outputs(action)
            choices.check_outputs(view, requested, items)
            items[0]["body"] = items[0]["body"].replace("Not applied:", "Applied in").replace("Applied in `", "Not applied: `")
            with self.assertRaises(ValueError):
                choices.check_outputs(view, requested, items)

    def test_grouped_resolve_permits_no_branch_push_even_with_a_verified_reply(self):
        events = self.claimed("resolve")
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs("resolve")
        choices.check_outputs(view, selected, items)
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, {"type": "push_to_pull_request_branch", "output_id": "p"}])

    def test_grouped_rejection_requires_dismissal_and_clears_only_audited_threads(self):
        events = self.claimed("reject")
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs("reject")
        choices.check_outputs(view, selected, items)
        blocked_reply = dict(items[0], body="🙋 **Escalated:** retry\n" + choices.audit_line(view.url, "E11", selected))
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [blocked_reply, items[1]])
        self.threads[0]["isResolved"] = True
        with patch.object(sweep, "original_response", return_value=True):
            for i, item in enumerate(items[:2]):
                self.threads[i]["comments"].append(reply(601 + i, item["body"] + FOOTER, 10))
                checked = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
                self.assertEqual(sweep.review_thread_counts(checked, self.writer, sweep.lock_times(events)),
                                 (2 - i, ["PRRT_22", "PRRT_33"] if not i else ["PRRT_33"]))
                current = sweep.decision_view(REPO, PR, checked, self.writer, events)
                self.assertIsNone(current.choose(events, self.writer))
                self.assertNotIn("E11", current.entries)

    def test_no_extra_targets_in_a_guarded_round(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs()
        guard = {"root": 11, "thread": "PRRT_11", "action": "apply", "head": HEAD,
                 "resolved": False, "previous": ""}
        for outside in (dict(items[0], comment_id=900), dict(items[2], thread_id="PRRT_other")):
            with self.subTest(outside=outside), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, [*items, outside])
            with self.subTest(outside=outside), self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], [items[0], items[2], outside])

    def test_only_independently_locked_inline_actions_may_share_a_group(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        thread, escalation, _ = view.entries["E33"]
        view.entries["E33"] = (thread, escalation, "apply")
        items = self.reviewed_outputs()
        reply33 = dict(items[0], comment_id=33, output_id="other", body=f"Applied in fix.\nEvidence: passed at `{HEAD[:12]}`: test.")
        close33 = dict(items[-1], thread_id="PRRT_33", **{"depends-on": "other"})
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, reply33, close33])
        guard = {"root": 33, "thread": "PRRT_33", "action": "apply", "head": HEAD,
                 "resolved": False, "previous": ""}
        choices.check_outputs(view, selected, [*items, reply33, close33], [guard])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, dict(reply33, body="OK"), close33], [guard])

    def test_group_handoff_stays_linked_and_is_never_a_second_approval(self):
        events = self.claimed()
        a = self.threads[0]
        audit = self.reviewed_outputs()[0]["body"].splitlines()[2]
        a["comments"].append(reply(302, blocked(decision="issuecomment-401") + "\n\n" + audit + FOOTER, 8))
        with patch.object(sweep, "original_response", return_value=True):
            threads = sweep.with_group_history(REPO, 14, [a], events, self.writer)
        for sha in (HEAD, "b" * 40):
            for resolved in (False, True):
                threads[0]["isResolved"] = resolved
                view = sweep.decision_view(REPO, dict(PR, head=dict(PR["head"], sha=sha)), threads, self.writer, events)
                self.assertEqual(view.selectable, set())
                self.assertIn("[handoff](https://github.com/octo/repo/pull/14#discussion_r302)", view.render())
                self.assertIn("`feature`", view.render())
                self.assertIn("`aaaaaaa`", view.render())
                self.assertIn("Next: maintainer", view.render())
                self.assertEqual(sweep.review_thread_counts(threads, self.writer, sweep.lock_times(events)), (1, ["PRRT_11"]))
        with patch.object(sweep, "original_response", return_value=False):
            threads = sweep.with_group_history(REPO, 14, [a], events, self.writer)
            self.assertNotIn("[handoff]", sweep.decision_view(REPO, PR, threads, self.writer, events).render())

    def test_inline_handoff_is_keyed_to_real_thread_decision_and_revision(self):
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        a["comments"].append(dict(reply(77, "triage: apply", 4, owner),
                                  url="https://github.com/octo/repo/pull/14#discussion_r77"))
        a["comments"].append(reply(302, blocked() + FOOTER, 6))
        for _ in range(3):
            view = self.view()
            self.assertNotIn("E11", view.selectable)
            self.assertEqual(view.render().count("[handoff]"), 1)
        for override in [{"body": blocked(root=22) + FOOTER}, {"body": blocked(decision="discussion_r78") + FOOTER},
                         {"body": blocked() + FOOTER + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"},
                         {"author": owner}, {"lastEditedAt": at(9)}]:
            old = a["comments"][-1]
            a["comments"][-1] = dict(old, **override)
            self.assertNotIn("[handoff]", self.view().render())
            a["comments"][-1] = old
        a["comments"].append(reply(78, "triage: apply", 10, owner))
        self.assertIn("Next: triage", self.view().render())
        self.assertEqual(sweep.awaited_decision(a, self.writer, [])["databaseId"], 78)

    def test_first_inline_apply_needs_proof_and_ordered_writes(self):
        guard = {"thread": "PRRT_11", "root": 11, "source": "https://github.com/octo/repo/pull/14#discussion_r77",
                 "branch": "feature", "head": HEAD, "action": "apply", "previous": "", "resolved": False}
        bare = {"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": "Applied in fix.",
                "output_id": "reply"}
        close = {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11", "depends-on": "reply"}
        proof = dict(bare, body=f"Applied in fix.\nEvidence: passed at `{HEAD[:12]}`: focused regression.")
        push = {"type": "push_to_pull_request_branch", "output_id": "push"}
        patch = dict(bare, body="Applied in fix.\nEvidence: passed on matching patch: focused regression.")
        for items in ([bare, close], [proof, dict(close, **{"depends-on": "other"})], [push, patch, close],
                      [push, dict(proof, **{"depends-on": "push"}), close]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], items)
        choices.check_inline_outputs([guard], [proof, close])
        choices.check_inline_outputs([guard], [push, dict(patch, **{"depends-on": "push"}), close])
        choices.check_inline_outputs([dict(guard, action="instructions")], [dict(bare, body="Not applied: as requested."), close])
        for body, closure in (("", close), ("Instructions carried out.", dict(close, **{"depends-on": "other"})),
                              ("Applied in unverified fix.", close)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                choices.check_inline_outputs([dict(guard, action="instructions")], [dict(bare, body=body), closure])

    def test_pending_handoff_question_is_independent_of_other_grouped_actions(self):
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        a["comments"] += [dict(reply(77, "triage: apply", 4, owner),
                               url="https://github.com/octo/repo/pull/14#discussion_r77"),
                          reply(302, blocked() + FOOTER, 6), reply(78, "triage: explain limits?", 7, owner)]
        view = self.view()
        self.assertIn("explain · Next: triage", view.render())
        self.assertEqual(view.selectable, {"E22", "E33"})
        selected = choices.Response(402, "owner", at(9), "reject", ("E22",), view.code, "Not applicable")
        items = [{"type": "reply_to_pull_request_review_comment", "comment_id": 11,
                  "body": "💬 **Explained** ([question](https://github.com/octo/repo/pull/14#discussion_r78)): limits"},
                 {"type": "reply_to_pull_request_review_comment", "comment_id": 22, "output_id": "r",
                  "body": "Not applied: Not applicable\n" + choices.audit_line(view.url, "E22", selected)},
                 {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_22", "depends-on": "r"}]
        guard = {"root": 11, "thread": "PRRT_11", "action": "explain", "head": HEAD, "resolved": False,
                 "source": "https://github.com/octo/repo/pull/14#discussion_r78"}
        choices.check_outputs(view, selected, items, [guard])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, dict(items[-1], thread_id="PRRT_11")], [guard])
        a["comments"].append(reply(303, items[0]["body"] + FOOTER, 10))
        self.assertIn("[handoff]", self.view().render())

    def test_successful_inline_recheck_stays_visible_until_resolution_lands(self):
        url = "https://github.com/octo/repo/pull/14#discussion_r"
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        self.threads = [a]
        a["comments"] += [dict(reply(77, "triage: apply", 4, owner), url=url + "77"),
                          reply(302, blocked() + FOOTER, 6),
                          dict(reply(78, "triage: apply", 7, owner), url=url + "78"),
                          reply(303, f"Applied in fix.\nDecision E11: [decision]({url}78)\n"
                                     "Evidence: passed at `bbbbbbbbbbbb`: regression." + FOOTER, 9)]
        pending = self.view()
        self.assertIn("1 outstanding", pending.render())
        self.assertIn(f"[apply recorded]({url}303), resolution pending · Next: maintainer", pending.render())
        self.assertFalse(pending.selectable)
        self.assertIsNone(sweep.awaited_decision(a, self.writer, []))
        a["isResolved"] = True
        self.assertIn("0 outstanding", self.view().render())

    def test_inline_publication_requires_one_handoff_and_evidence_on_recheck(self):
        source = "https://github.com/octo/repo/pull/14#discussion_r77"
        guard = {"thread": "PRRT_11", "root": 11, "source": source, "branch": "feature", "head": HEAD,
                 "previous": "", "resolved": False}
        answer = {"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": blocked(),
                  "output_id": "reply"}
        close = {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11", "depends-on": "reply"}
        choices.check_inline_outputs([guard], [answer])
        for items in [[answer, answer], [answer, close], [close], [dict(answer, body=blocked(branch="wrong"))]]:
            with self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], items)
        guard["previous"] = choices.handoff(answer).line()
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [answer])
        guard.update(head="b" * 40, source=source.replace("77", "78"))
        fresh = dict(answer, body=blocked(decision="discussion_r78", sha=guard["head"]))
        choices.check_inline_outputs([guard], [fresh])
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [dict(answer, body="Applied in old.\nEvidence: passed at `aaaaaaaaaaaa`: CI"), close])
        proof = dict(answer, body="Applied in fix.\nEvidence: passed at `bbbbbbbbbbbb`: focused regression.")
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [proof, close])
        proof["body"] += f"\nDecision E11: [decision]({guard['source']})"
        choices.check_inline_outputs([guard], [proof, close])
        guard["resolved"] = True
        choices.check_inline_outputs([guard], [proof])
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [proof, close])

    def test_safe_output_guard_rechecks_live_branch_and_inline_source(self):
        url = "https://github.com/octo/repo/pull/14#discussion_r77"
        source = dict(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}), url=url)
        self.threads[0]["comments"].append(source)
        locked = dict(PR, state="open", draft=False, labels=[{"name": sweep.LOCK_LABEL}])
        guard = {"thread": "PRRT_11", "root": 11, "source": url, "branch": "feature",
                 "head": HEAD, "previous": "", "resolved": False, "action": "apply"}
        items = [{"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": blocked()}]
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1",
               "GH_AW_AGENT_OUTPUT": "detected.json", "INLINE_GUARDS": json.dumps([guard])}
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep", "--verify-decisions"]), \
                patch.object(sweep, "select_prs", return_value=[locked]), \
                patch.object(sweep, "fetch_timeline", return_value=[]), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(Path, "read_text", return_value=json.dumps({"items": items})) as read, \
                patch.object(sweep, "run_gh", side_effect=AssertionError("validator must never write")):
            self.assertEqual(sweep.main(), 0)
            read.assert_called_once()
            index, _ = self.published()
            with patch.object(sweep, "fetch_timeline", return_value=[index, dict(index, id=311)]):
                self.assertEqual(sweep.main(), 0)
            with patch.dict(os.environ, {"BLOCKED_USERS": "owner"}), self.assertRaises(ValueError):
                sweep.main()
            with patch.dict(locked["head"], {"ref": "other"}), self.assertRaises(ValueError):
                sweep.main()
            with patch.dict(source, {"body": "triage: leave this unchanged"}), self.assertRaises(ValueError):
                sweep.main()
            lock = [{"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(5)}]
            with patch.object(sweep, "fetch_timeline", return_value=lock):
                source["lastEditedAt"] = at(4)
                self.assertEqual(sweep.main(), 0)
                source["lastEditedAt"] = at(6)
                with self.assertRaises(ValueError):
                    sweep.main()
            source.pop("lastEditedAt")
            self.threads[0]["comments"].append(dict(source, databaseId=78, url=url[:-1] + "8", createdAt=at(7)))
            with self.assertRaises(ValueError):
                sweep.main()
