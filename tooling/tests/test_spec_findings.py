"""Offline replay of the required SDD gates check for body-only spec findings."""

import hashlib
import io
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import triage_sweep as sweep  # noqa: E402
import spec_findings  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HEAD = "4540a39" + "a" * 33
PR_URL = "https://github.com/octo/example/pull/17"
INDEX = f"{PR_URL}#issuecomment-900"
CALL_ID = '[gh-aw-workflow-call-id]: # "octo%2Fexample%2Fsdd-spec-review"'
CHANGE = {"id": "F1", "severity": "MINOR", "intent": "change", "disposition": "open",
          "location": "FR-001", "rationale": "Show the missing message."}
ADVICE = dict(CHANGE, id="F2", intent="advice", disposition="advisory", rationale="Consider shorter copy.")


def review_snapshot(review_id, findings, **overrides):
    """Model the trusted collector's output, not a trust assertion in the review body."""
    target = {"repository_id": 42, "pr": 17, "branch": "feature/login", "head": HEAD}
    verdict = "changes-requested" if any(f.get("intent") == "change" for f in findings) else "conformant"
    record = {"version": 1, "verdict": verdict, "count": len(findings), "findings": findings}
    record.update(overrides)
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"))
    title = "Changes requested" if record["verdict"] == "changes-requested" else "Conformant"
    return {
        "target": target, "same_repo": True, "index_url": INDEX, "complete": True,
        "default_ref": "refs/heads/main", "history": [], "request_id": f"request-{review_id}",
        "attempt": {
            "request_id": f"request-{review_id}", "workflow": ".github/workflows/sdd-spec-review.lock.yml",
            "ref": "refs/heads/main", "run_id": 1000 + review_id, "run_attempt": 1, "checkout": HEAD,
        },
        "review": {
            "id": review_id, "html_url": f"{PR_URL}#pullrequestreview-{review_id}",
            "user": {"login": "github-actions[bot]"}, "commit_id": HEAD, "state": "COMMENTED",
            "body": f"**{title}**\n\n```sdd-review-v1\n{payload}\n```",
        },
        "receipt": {
            "target": target, "request_id": f"request-{review_id}", "review_id": review_id,
            "sha256": hashlib.sha256(payload.encode()).hexdigest(), "verdict": record["verdict"],
            "count": record["count"], "mirrors": {},
        },
        "threads": [], "dispositions": [],
    }


def persisted(snapshot):
    return dict(snapshot, outstanding_record=spec_findings.restore_outstanding_record(
        snapshot, snapshot["request_id"], PR_URL))


def with_mirror(snapshot, key="F1", root=501):
    comment = {"id": root, "pull_request_review_id": snapshot["review"]["id"],
               "user": {"login": "github-actions[bot]"}, "body": f"{key}: Show the missing message.",
               "path": "login.py", "line": 8, "side": "RIGHT"}
    snapshot["threads"].append(comment)
    snapshot["receipt"]["mirrors"][key] = {"root": root, "sha256": spec_findings.mirror_digest(comment)}
    return snapshot


def triage_round(snapshot, key, action, run=120, pushed="", reason="obsolete requirement",
                 published_reason=None, repo="octo/example"):
    choices = sweep.triage_decisions
    target = snapshot["target"]
    rows, _ = spec_findings.reconcile(snapshot, f"https://github.com/{repo}/pull/{target['pr']}")
    head = target["head"]
    pr = dict(number=target["pr"], head=dict(sha=head, ref=target["branch"]))
    threads = [dict(id=f"T{c['id']}", isResolved=False, comments=[dict(databaseId=c["id"])])
               for c in snapshot["threads"]]
    view = choices.View(repo, pr, [], [], rows, threads)
    events, source = [], None
    if action == "dismissed":
        source = dict(event="commented", user=dict(login="owner", type="User"), id=400,
                      created_at="2026-12-16T10:58:00Z", updated_at="2026-12-16T10:58:00Z",
                      body=f"triage: reject {key} @{view.code} -- {reason}")
        view.response = choices.parse(source)
        events.append(source)
        text = "Not applied: " + (published_reason if published_reason is not None else reason)
    elif action == "escalated":
        text = "Escalated: unclear scope; Maintainer: clarify login; Verify: login test on original branch."
    else:
        evidence = "on matching patch" if pushed else f"at `{head[:12]}`"
        text = (f"Applied in `{pushed or head}`. Evidence: passed {evidence}: "
                "python3 -m unittest tests.test_login; unaffected by restored files: exercises only login")
    line = choices.finding_prefix(view, key) + text
    summary = dict(type="add_comment", body="### Review triage: round 1\n" + line)
    outputs = [summary]
    for mirror in view.mirrors[key]:
        reply = dict(type="reply_to_pull_request_review_comment", comment_id=mirror["comments"][0]["databaseId"],
                     output_id="reply", body=text.replace(". Evidence:", ".\nEvidence:") + "\n" + line)
        outputs.extend([reply, {"type": "resolve_pull_request_review_thread", "thread_id": mirror["id"],
                                "depends-on": "reply"}])
    if pushed:
        summary["depends-on"] = "push"
        outputs.append(dict(type="push_to_pull_request_branch", output_id="push"))
    results = choices.check_findings(view, [key], outputs, False)
    manifest = dict(target=snapshot["target"], snapshot=view.digest, nonce=view.nonce, code=view.code,
                    request=snapshot["request_id"], response=spec_findings.digest(view.response),
                    source=400 if source else None, results=results)
    landing = dict(pushed=pushed, start=dict(branch=target["branch"], head=head, checks=[]))
    footer = (f"\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-review-triage, "
              f"run: https://github.com/{repo}/actions/runs/{run} -->"
              '\n<!-- gh-aw-execution: {"run_attempt":"1"} -->')
    events.append(dict(event="commented", user=dict(login="github-actions[bot]", type="Bot"),
                       id=run+500, body=summary["body"]+footer, created_at="2026-12-16T11:00:00Z"))
    return events, (manifest, landing)


def read_outcomes(snapshot, rounds, writer=True, original=True, threads=()):
    timeline = [comment for events, _ in rounds.values() for comment in events]
    with patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="octo/example",
                    DEFAULT_BRANCH="main"), patch.object(sweep, "original_response", return_value=original), \
            patch.object(spec_findings, "audit_artifacts", side_effect=lambda rid, target: rounds[rid][1]):
        sweep.read_dispositions(snapshot, timeline, threads, lambda login: writer)


class HistoryTest(unittest.TestCase):
    def evaluate(self, snapshot, head=HEAD):
        return spec_findings.evaluate(json.dumps(snapshot), repository_id="42", pr="17", head=head,
                                      branch="feature/login", pr_url=PR_URL)

    def test_outstanding_record_is_complete_bound_and_carries_verified_sources(self):
        source = review_snapshot(81, [CHANGE, dict(CHANGE, id="F2")])
        findings, partial = spec_findings.reconcile(source, PR_URL)
        self.assertFalse(partial)
        record = spec_findings.make_outstanding_record(source["target"], "request-82", None, findings)
        self.assertEqual(record["complete"], True)
        self.assertEqual(record["count"], 2)
        self.assertEqual(spec_findings.outstanding_open(record), {
            "R81F1": spec_findings.change_digest(CHANGE),
            "R81F2": spec_findings.change_digest(CHANGE),
        })
        self.assertEqual(
            spec_findings.validate_outstanding_record(record, source["target"], "request-82"), record)
        for update in (
            {"complete": False},
            {"count": 1},
            {"request_id": "other"},
            {"target": dict(source["target"], pr=18)},
            {"sha256": "0" * 64},
        ):
            with self.subTest(update=update), self.assertRaises(spec_findings.InvalidReview):
                spec_findings.validate_outstanding_record({**record, **update}, source["target"], "request-82")
        corrupted = deepcopy(record)
        corrupted["findings"][0]["receipt"]["request_id"] = "other"
        corrupted["sha256"] = spec_findings.digest({k: v for k, v in corrupted.items() if k != "sha256"})
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings.validate_outstanding_record(corrupted, source["target"], "request-82")

    def test_complete_empty_outstanding_record_and_history_restoration_are_explicit(self):
        target = review_snapshot(81, [])["target"]
        empty = spec_findings.make_outstanding_record(target, "request-81", None, {})
        self.assertEqual(empty["complete"], True)
        self.assertEqual(empty["count"], 0)
        self.assertEqual(empty["findings"], [])
        self.assertEqual(spec_findings.outstanding_open(empty), {})
        source = review_snapshot(82, [CHANGE])
        restored = spec_findings.restore_outstanding_record(source, "request-83", PR_URL)
        self.assertEqual(restored["count"], 1)
        self.assertIn("R82F1", spec_findings.outstanding_open(restored))

    def test_outstanding_history_ignores_valid_advice(self):
        for findings, expected in (([ADVICE], set()), ([CHANGE, ADVICE], {"R82F1"})):
            with self.subTest(findings=findings):
                source = review_snapshot(82, findings)
                rows, _ = spec_findings.reconcile(source, PR_URL)
                record = spec_findings.make_outstanding_record(source["target"], "request-83", None, rows)
                self.assertEqual(set(spec_findings.outstanding_open(record)), expected)

    def test_coordinator_restores_only_complete_verified_history_and_covers_known_items(self):
        source = review_snapshot(82, [CHANGE])
        record = sweep.outstanding_record_from_snapshot(
            spec_findings, source, source["target"], "request-83", None, {}, PR_URL)
        self.assertEqual(record["count"], 1)
        self.assertIn("R82F1", spec_findings.outstanding_open(record))

        with self.assertRaises(spec_findings.InvalidReview):
            sweep.outstanding_record_from_snapshot(
                spec_findings, dict(source, complete=False), source["target"], "request-83", None, {}, PR_URL)
        with self.assertRaises(spec_findings.InvalidReview):
            sweep.outstanding_record_from_snapshot(
                spec_findings, source, source["target"], "request-83", None,
                {"R81F1": "0" * 64}, PR_URL)

        partial = with_mirror(review_snapshot(83, [CHANGE]))
        partial["receipt"]["mirrors"] = {}
        with self.assertRaises(spec_findings.InvalidReview):
            sweep.outstanding_record_from_snapshot(
                spec_findings, partial, partial["target"], "request-84", None, {}, PR_URL)

    def test_unchanged_reconciliation_preserves_the_record_hash(self):
        source = review_snapshot(82, [CHANGE])
        first = sweep.outstanding_record_from_snapshot(
            spec_findings, source, source["target"], source["request_id"], None, {}, PR_URL)
        again = sweep.outstanding_record_from_snapshot(
            spec_findings, source, source["target"], source["request_id"], first,
            spec_findings.outstanding_open(first), PR_URL)
        self.assertEqual(again, first)

    def test_new_reservation_carries_authenticated_history_without_dropping_items(self):
        source = review_snapshot(81, [CHANGE])
        findings, _ = spec_findings.reconcile(source, PR_URL)
        record = spec_findings.make_outstanding_record(source["target"], "request-81", None, findings)
        previous = {
            "target": source["target"], "request_id": "request-81", "retry": 0, "heads": [HEAD],
            "open": spec_findings.outstanding_open(record), "outstanding_record": record,
            "state": "dispatched", "refresh": {},
        }
        target = dict(source["target"], head="d" * 40)
        request = spec_findings.new_request(target, previous, "a" * 40, "owner", 1, {})
        carried = spec_findings.validate_outstanding_record(
            request["outstanding_record"], target, request["request_id"])
        self.assertEqual(carried["predecessor"], record["sha256"])
        self.assertEqual(request["open"], spec_findings.outstanding_open(record))

    def test_authenticated_record_restores_findings_when_historical_artifacts_expire(self):
        source = with_mirror(review_snapshot(81, [CHANGE]))
        findings, _ = spec_findings.reconcile(source, PR_URL)
        first_record = spec_findings.make_outstanding_record(
            source["target"], "request-81", None, findings)
        active = review_snapshot(82, [dict(CHANGE, id="F2", prior_id="R81F1")])
        active["outstanding_record"] = spec_findings.carry_outstanding_record(
            first_record, active["target"], active["request_id"])
        active["threads"] = deepcopy(source["threads"])

        restored, partial = spec_findings.reconcile(active, PR_URL)
        self.assertFalse(partial)
        self.assertIn("R81F1", restored)
        self.assertEqual(restored["R81F1"]["sources"],
                         [source["review"]["html_url"], active["review"]["html_url"]])
        blocked, lines = self.evaluate({**active, "blocking_roots": [501]})
        self.assertTrue(blocked)
        self.assertIn("R81F1", "\n".join(lines))
        with self.assertRaisesRegex(spec_findings.InvalidReview, "Unknown"):
            spec_findings.reconcile({key: value for key, value in active.items()
                                     if key != "outstanding_record"}, PR_URL)

        corrupted = deepcopy(active)
        corrupted["outstanding_record"]["findings"][0]["item_sha256"] = "0" * 64
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings.reconcile(corrupted, PR_URL)

    def test_retained_record_revalidates_mirror_identity_and_content(self):
        source = with_mirror(review_snapshot(81, [CHANGE]))
        findings, _ = spec_findings.reconcile(source, PR_URL)
        record = spec_findings.make_outstanding_record(
            source["target"], "request-81", None, findings)
        current = review_snapshot(82, [])
        current["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, current["target"], current["request_id"])
        current["threads"] = deepcopy(source["threads"])

        restored, partial = spec_findings.reconcile(current, PR_URL)
        self.assertFalse(partial)
        self.assertEqual(restored["R81F1"]["roots"], [501])
        self.assertEqual(restored["R81F1"]["mirrors"][0]["sha256"], source["receipt"]["mirrors"]["F1"]["sha256"])

        current["threads"][0]["body"] = "F1: altered mirror"
        with self.assertRaisesRegex(spec_findings.InvalidReview, "mirror"):
            spec_findings.reconcile(current, PR_URL)

    def test_retained_closures_require_currently_verified_disposition_evidence(self):
        source = review_snapshot(81, [CHANGE])
        events, audit = triage_round(source, "R81F1", "dismissed")
        read_outcomes(source, {120: (events, audit)})
        findings, _ = spec_findings.reconcile(source, PR_URL)
        self.assertEqual(findings, {})
        record = spec_findings.make_outstanding_record(
            source["target"], "request-81", None, findings, closures=source["dispositions"])
        self.assertEqual(len(record["closures"]), 1)

        current = review_snapshot(82, [])
        current["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, current["target"], current["request_id"])
        current["dispositions"] = []
        with self.assertRaisesRegex(spec_findings.InvalidReview, "closure"):
            spec_findings.validate_outstanding_closures(current)

        current["dispositions"] = deepcopy(source["dispositions"])
        self.assertTrue(spec_findings.validate_outstanding_closures(current))

    def test_replay_and_carry_forward_preserve_original_identity_and_omissions(self):
        first = with_mirror(review_snapshot(81, [CHANGE, dict(CHANGE, id="F2")]))
        repeat = review_snapshot(82, [dict(CHANGE, id="F3", prior_id="R81F1")])
        clean = review_snapshot(83, [])
        clean["history"] = [repeat, first, first]
        clean["threads"] = first["threads"]
        blocked, lines = self.evaluate(clean)
        self.assertTrue(blocked)
        self.assertIn("2 blockers", lines[0])
        rows = [row for row in lines if "R81F1" in row]
        self.assertEqual(len(rows), 1)
        self.assertIn("#discussion_r501", rows[0])
        self.assertIn("#pullrequestreview-82", rows[0])
        self.assertIn("R81F2", "\n".join(lines))
        clean["history"] = [first, repeat]
        self.assertEqual(self.evaluate(clean), (blocked, lines))
        clean["history"] = [first]
        first["target"]["head"] = first["attempt"]["checkout"] = first["review"]["commit_id"] = "e" * 40
        self.assertTrue(self.evaluate(clean)[0])

    def test_mirror_requires_exact_readback_but_missing_mirror_keeps_body_actionable(self):
        original = with_mirror(review_snapshot(81, [CHANGE, dict(CHANGE, id="F2")]))
        original["threads"].append({"id": 99, "pull_request_review_id": 1})
        blocked, lines = self.evaluate(original)
        self.assertTrue(blocked)
        self.assertIn("2 blockers", lines[0])
        self.assertNotIn("sdd:re-review", "\n".join(lines))
        for fields in (None, {"id": 502}, {"body": "F2: other"}, {"line": 10},
                       {"user": {"login": "other"}}, {"pull_request_review_id": 90}):
            snapshot = deepcopy(original)
            if fields:
                snapshot["threads"][0].update(fields)
            else:
                snapshot["threads"].pop(0)
            with self.subTest(fields=fields):
                blocked, lines = self.evaluate(snapshot)
                self.assertTrue(blocked)
                self.assertIn("R81F1", "\n".join(lines))
                self.assertIn("sdd:re-review", "\n".join(lines))

    def test_mirror_digest_ignores_whitespace_the_publisher_trims(self):
        comment = {"body": "F1: Show the missing message.", "path": "login.py", "line": 8, "side": "RIGHT"}
        proposed = dict(comment, body="  F1: Show the missing message.\n")
        self.assertEqual(spec_findings.mirror_digest(proposed), spec_findings.mirror_digest(comment))
        self.assertNotEqual(spec_findings.mirror_digest(dict(comment, body="F1: Show the message.")),
                            spec_findings.mirror_digest(comment))

    def test_invalid_prior_links_never_collapse_changes(self):
        first = review_snapshot(81, [CHANGE, ADVICE])
        linked = dict(CHANGE, prior_id="R81F1")
        for findings in ([dict(linked, prior_id="R80F1")], [dict(linked, prior_id="R81F2")],
                         [dict(linked, location="FR-002")], [linked, dict(linked, id="F3")]):
            current = review_snapshot(82, findings)
            current["history"] = [first]
            with self.subTest(findings=findings), self.assertRaises(spec_findings.InvalidReview):
                self.evaluate(current)
        current = review_snapshot(82, [linked])
        current["history"] = [first]
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings.reconcile(current, PR_URL, closed={"R81F1"})
        first["target"]["pr"] = 18
        with self.assertRaises(spec_findings.InvalidReview):
            self.evaluate(current)

    def test_persisted_fix_survives_push_but_needs_current_verification(self):
        first = review_snapshot(81, [CHANGE])
        rounds = {120: triage_round(first, "R81F1", "fixed")}
        read_outcomes(first, rounds)
        current = review_snapshot(82, [])
        head = "d" * 40
        current["target"]["head"] = current["attempt"]["checkout"] = current["review"]["commit_id"] = head
        current["history"] = [first]
        current["outstanding_record"] = spec_findings.carry_outstanding_record(
            persisted(first)["outstanding_record"], current["target"], current["request_id"])
        read_outcomes(current, rounds)
        self.assertTrue(spec_findings.validate_outstanding_closures(current))
        self.assertTrue(self.evaluate(current, head)[0])
        self.assertEqual(spec_findings.reconcile(current, PR_URL)[0]["R81F1"]["handoff"], 620)
        rounds[121] = triage_round(current, "R81F1", "fixed", run=121)
        read_outcomes(current, rounds)
        self.assertFalse(self.evaluate(persisted(current), head)[0])
        self.assertEqual(len(current["verified_closures"]), 2)
        rounds[120][0][-1]["minimized"] = True
        read_outcomes(current, rounds)
        with self.assertRaisesRegex(spec_findings.InvalidReview, "closure"):
            spec_findings.validate_outstanding_closures(current)

    def test_link_to_reopened_fix_preserves_original_audit_and_mirrors(self):
        key = "R81F1"
        first = with_mirror(review_snapshot(81, [CHANGE]))
        rounds = {120: triage_round(first, key, "fixed")}

        def reply(run):
            body = rounds[run][0][-1]["body"].split("\n", 1)[1]
            return dict(databaseId=run+600, body=body,
                        author={"__typename": "Bot", "login": "github-actions[bot]"})

        threads = [dict(id="T501", comments=[dict(databaseId=501), reply(120)])]
        read_outcomes(first, rounds, threads=threads)
        closed = persisted(first)["outstanding_record"]
        self.assertEqual(closed["count"], 0)
        head = "d"*40
        reopened = review_snapshot(82, [])
        reopened["target"]["head"] = reopened["attempt"]["checkout"] = reopened["review"]["commit_id"] = head
        reopened.update(history=[first], threads=first["threads"])
        reopened["outstanding_record"] = spec_findings.carry_outstanding_record(
            closed, reopened["target"], reopened["request_id"])
        read_outcomes(reopened, rounds, threads=threads)
        record = persisted(reopened)["outstanding_record"]
        self.assertEqual(list(spec_findings.outstanding_open(record)), [key])

        linked = with_mirror(review_snapshot(83, [dict(CHANGE, id="F2", prior_id=key)]), "F2", 502)
        linked["target"]["head"] = linked["attempt"]["checkout"] = linked["review"]["commit_id"] = head
        linked["threads"].extend(first["threads"])
        linked["history"] = [reopened, first]
        linked["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, linked["target"], linked["request_id"])
        proposal = spec_findings.parse_record(linked["review"]["body"])
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings._validate_links(proposal, spec_findings.outstanding_open(closed))
        spec_findings._validate_links(proposal, spec_findings.outstanding_open(record))
        threads.append(dict(id="T502", comments=[dict(databaseId=502)]))
        audit, _ = rounds[120][1]
        with patch.dict(audit["results"][key], finding="0"*64):
            read_outcomes(linked, rounds, threads=threads)
            self.assertEqual(linked["verified_closures"], [])
        read_outcomes(linked, rounds, threads=threads)
        self.assertEqual(linked["verified_closures"], closed["closures"])
        self.assertTrue(spec_findings.validate_outstanding_closures(linked))
        findings, _ = spec_findings.reconcile(linked, PR_URL)
        self.assertEqual(list(findings), [key])
        self.assertEqual(findings[key]["roots"], [501, 502])
        self.assertIn("1 blocker", self.evaluate(persisted(linked), head)[1][0])

        rounds[119] = triage_round(reopened, key, "fixed", run=119)
        rounds[119][1][0]["request"] = linked["request_id"]
        threads[0]["comments"].append(reply(119))
        read_outcomes(linked, {119: rounds.pop(119)}, threads=threads)
        self.assertEqual(linked["verified_closures"], [])
        rounds[121] = triage_round(linked, key, "fixed", run=121)
        for thread in threads:
            thread["comments"].append(reply(121))
        read_outcomes(linked, rounds, threads=threads)
        self.assertFalse(self.evaluate(persisted(linked), head)[0])
        self.assertEqual(len(linked["verified_closures"]), 2)
        threads[0]["comments"][1]["isMinimized"] = True
        read_outcomes(linked, rounds, threads=threads)
        with self.assertRaisesRegex(spec_findings.InvalidReview, "closure"):
            spec_findings.validate_outstanding_closures(linked)

    def test_matching_patch_requires_actual_landing_and_withdrawal_reopens(self):
        first = review_snapshot(81, [CHANGE])
        landed = "c"*40
        events, (manifest, result) = triage_round(first, "R81F1", "fixed", pushed=landed)
        current = review_snapshot(82, [])
        current["target"]["head"] = current["attempt"]["checkout"] = current["review"]["commit_id"] = landed
        current["history"] = [first]
        for pushed in ("", "d"*40, landed):
            with self.subTest(pushed=pushed):
                read_outcomes(current, {120: (events, (manifest, dict(result, pushed=pushed)))})
                self.assertEqual(self.evaluate(persisted(current), landed)[0], pushed != landed)
        events[-1]["body"] = events[-1]["body"].replace("tests.test_login", "unrelated")
        read_outcomes(current, {120: (events, (manifest, result))})
        self.assertTrue(self.evaluate(current, landed)[0])

    def test_only_preclosure_links_keep_disposition_and_never_dismiss_recurrence(self):
        first = review_snapshot(81, [CHANGE])
        carried = review_snapshot(82, [dict(CHANGE, prior_id="R81F1")])
        carried["history"] = [first]
        rounds = {120: triage_round(carried, "R81F1", "dismissed")}
        read_outcomes(carried, rounds)
        self.assertFalse(self.evaluate(persisted(carried))[0])
        for item in (CHANGE, dict(CHANGE, prior_id="R81F1")):
            later = review_snapshot(83, [item])
            later["history"] = [carried, first]
            read_outcomes(later, rounds)
            self.assertTrue(self.evaluate(later)[0])

    def test_audit_attempt_and_summary_must_be_unique(self):
        snapshot = review_snapshot(81, [CHANGE])
        events, audit = triage_round(snapshot, "R81F1", "fixed")
        comment = events[-1]
        for copies in ([comment, dict(comment, id=700)], [dict(comment, body=comment["body"].replace(
                '"run_attempt":"1"', '"run_attempt":"2"'))], [dict(comment, minimized=True)]):
            read_outcomes(snapshot, {120: (copies, audit)})
            self.assertTrue(self.evaluate(snapshot)[0])

    def test_relevant_remote_proof_requires_the_live_job_and_actual_head_checkout(self):
        url = "https://github.com/octo/example/actions/runs/10/job/77"
        detail = f"Applied in `{HEAD}`. Evidence: passed at `{HEAD[:12]}`: {url}; verifies: login regression"
        check = dict(name="Project checks", result="success", url=url, tested=HEAD, checkout="head", attempt=1)
        run = dict(id=10, head_sha=HEAD, run_attempt=1)
        job = dict(id=77, run_id=10, run_attempt=1, head_sha=HEAD, conclusion="success")
        landing = dict(pushed="", start=dict(head=HEAD, checks=[check]))
        with patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="octo/example"), \
                patch.object(spec_findings, "api", side_effect={"actions/runs/10": run, "actions/jobs/77": job}.__getitem__):
            def verify():
                return sweep.verified_fix(dict(commit=HEAD, pushed=False), landing, HEAD, detail)
            self.assertTrue(verify())
            for record, change in ((run, dict(run_attempt=2)), (job, dict(conclusion="failure")),
                                   (check, dict(checkout="merge")), (check, dict(tested="a"*40)),
                                   (check, dict(name="SDD gates")), (check, dict(url=url+"0"))):
                with patch.dict(record, change):
                    self.assertFalse(verify())

    def test_reasoned_dismissal_requires_original_live_writer_and_exact_item(self):
        snapshot = review_snapshot(81, [dict(CHANGE, severity="BLOCKING")])
        events, audit = triage_round(snapshot, "R81F1", "dismissed")
        for writer, original in ((True, True), (True, False), (False, True)):
            read_outcomes(snapshot, {120: (events, audit)}, writer, original)
            self.assertEqual(self.evaluate(persisted(snapshot))[0], not (writer and original))
        for change in (dict(body=events[0]["body"].split(" --")[0]), dict(body=events[0]["body"].replace("F1", "F2")),
                       dict(updated_at="2026-12-16T11:01:00Z")):
            read_outcomes(snapshot, {120: ([dict(events[0], **change), events[-1]], audit)})
            self.assertTrue(self.evaluate(snapshot)[0])
        for change in (dict(user={"type": "Bot", "login": "other"}), dict(body=events[-1]["body"] +
                       "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->")):
            read_outcomes(snapshot, {120: ([events[0], dict(events[-1], **change)], audit)})
            self.assertTrue(self.evaluate(snapshot)[0])

    def test_published_mention_rendering_preserves_the_raw_dismissal_commitment(self):
        snapshot = review_snapshot(81, [dict(CHANGE, severity="BLOCKING")])
        reason = "foo_@suffix `code`@org/team.name"
        rendered = "foo_``@suffix`` `code` ``@org/team.name``"
        read_outcomes(snapshot, {120: triage_round(snapshot, "R81F1", "dismissed",
                                                   reason=reason, published_reason=rendered)})
        self.assertEqual(snapshot["dispositions"][0]["reason_digest"], hashlib.sha256(reason.encode()).hexdigest())
        self.assertEqual(snapshot["dispositions"][0]["source"], 400)
        snapshot = review_snapshot(81, [dict(CHANGE, severity="BLOCKING")])
        events, audit = triage_round(
            snapshot, "R81F1", "dismissed", reason="duplicates @another-reviewer report",
            published_reason="duplicates `@another-reviewer` report")
        result = audit[0]["results"]["R81F1"]
        self.assertEqual(result["reason_digest"],
                         hashlib.sha256(b"duplicates @another-reviewer report").hexdigest())
        read_outcomes(snapshot, {120: (events, audit)})
        self.assertFalse(self.evaluate(persisted(snapshot))[0])
        self.assertEqual(snapshot["dispositions"][0]["source"], 400)
        self.assertEqual(snapshot["dispositions"][0]["reason_digest"], result["reason_digest"])

        bad_events = deepcopy(events)
        bad_events[-1]["body"] = bad_events[-1]["body"].replace(
            "`@another-reviewer`", "`@different-reviewer`")
        read_outcomes(snapshot, {120: (bad_events, audit)})
        self.assertTrue(self.evaluate(snapshot)[0])

        bad_audit = deepcopy(audit)
        bad_audit[0]["results"]["R81F1"]["reason_digest"] = "0" * 64
        read_outcomes(snapshot, {120: (events, bad_audit)})
        self.assertTrue(self.evaluate(snapshot)[0])

        with self.assertRaises(ValueError):
            triage_round(review_snapshot(81, [dict(CHANGE, severity="BLOCKING")]), "R81F1",
                         "dismissed", reason="duplicates @another-reviewer report",
                         published_reason="different reason")

    def test_footer_only_inline_mirror_is_bound_to_verified_first_attempt_audit(self):
        snapshot = with_mirror(review_snapshot(81, [dict(CHANGE, severity="BLOCKING")]))
        events, audit = triage_round(snapshot, "R81F1", "dismissed")
        summary = events[-1]["body"]
        line = next(row for row in summary.splitlines() if row.startswith("Finding R81F1:"))
        footer = ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-review-triage, "
                  f"run: https://github.com/octo/example/actions/runs/120 -->")

        def thread(reply_body, **reply_fields):
            reply = {"databaseId": 700, "body": reply_body,
                     "author": {"__typename": "Bot", "login": "github-actions[bot]"},
                     "lastEditedAt": None, "isMinimized": False, **reply_fields}
            return [{"id": "T501", "isResolved": False,
                     "comments": [{"databaseId": 501}, reply]}]

        read_outcomes(snapshot, {120: (events, audit)}, threads=thread(line + footer))
        self.assertFalse(self.evaluate(persisted(snapshot))[0])

        for body, fields in (
            (line + footer.replace("/120 -->", "/121 -->"), {}),
            (line + footer + '\n<!-- gh-aw-execution: {"run_attempt":"2","run_id":"120"} -->', {}),
            (line + footer + "\n<!-- gh-aw-execution: invalid -->", {}),
            (line + footer, {"lastEditedAt": "2026-12-16T11:01:00Z"}),
        ):
            with self.subTest(body=body, fields=fields):
                read_outcomes(snapshot, {120: (events, audit)}, threads=thread(body, **fields))
                self.assertTrue(self.evaluate(snapshot)[0])

    def test_handoff_and_unrelated_checks_never_close_a_finding(self):
        snapshot = review_snapshot(81, [CHANGE])
        read_outcomes(snapshot, {120: triage_round(snapshot, "R81F1", "escalated")})
        blocked, lines = self.evaluate(snapshot)
        self.assertTrue(blocked)
        self.assertIn("Maintainer", lines[2])
        self.assertIn("#issuecomment-620", lines[2])
        snapshot["dispositions"] = [{"id": "R81F1", "action": "fixed", "verified": True}]
        with self.assertRaises(spec_findings.InvalidReview):
            self.evaluate(snapshot)

    def test_invalid_source_is_not_evidence(self):
        for section, fields in [
            (None, {"complete": False}), (None, {"request_id": "other"}), (None, {"history": None}),
            ("receipt", {"expired": True}), ("receipt", {"sha256": "0" * 64}), ("receipt", {"review_id": 82}),
            ("review", {"user": {"login": "lookalike"}}), ("review", {"state": "DISMISSED"}),
            ("review", {"commit_id": "f" * 40}), ("attempt", {"workflow": "other.yml"}),
            ("attempt", {"ref": "refs/heads/topic"}), ("attempt", {"run_attempt": 0}),
        ]:
            snapshot = review_snapshot(81, [])
            (snapshot[section] if section else snapshot).update(fields)
            with self.subTest(section=section, fields=fields), self.assertRaises(spec_findings.InvalidReview):
                self.evaluate(snapshot)
        snapshot = review_snapshot(81, [])
        for other in (review_snapshot(81, [CHANGE]), review_snapshot(82, [])):
            snapshot["history"] = [other]
            with self.assertRaises(spec_findings.InvalidReview):
                self.evaluate(snapshot)


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.source = with_mirror(review_snapshot(81, [dict(CHANGE, id=f"F{i}") for i in range(1, 33)]))
        self.target = self.source["target"]
        self.attempt = dict(self.source["attempt"], revision="a" * 40)
        self.run_url = "https://github.com/octo/example/actions/runs/1081"
        self.footer = ("\n\n> Generated by [SDD spec-conformance review](" + self.run_url + ")\n\n"
                       "<!-- gh-aw-agentic-workflow: SDD spec-conformance review, engine: copilot, "
                       f"workflow_id: sdd-spec-review, run: {self.run_url} -->\n"
                       '<!-- gh-aw-execution: {"run_attempt":"1"} -->')
        self.items = [dict(self.source["threads"][0], type="create_pull_request_review_comment"),
                      {"type": "submit_pull_request_review", "event": "COMMENT",
                       "body": self.source["review"]["body"], "pull_request_number": 17}]
        self.source["review"]["body"] += self.footer

    def manifest(self, prior=None):
        return spec_findings.proposal(self.items, self.target, self.attempt, "octo/example", prior or {})

    def finish(self, manifest, prior=None):
        return spec_findings.read_back(manifest, self.target, self.attempt, self.run_url, PR_URL,
                                       [self.source["review"]], self.source["threads"], prior or {})

    def test_only_change_requests_can_have_inline_mirrors(self):
        self.items[1]["body"] = review_snapshot(81, [CHANGE, ADVICE])["review"]["body"]
        self.assertEqual(list(self.manifest()["mirrors"]), ["F1"])
        self.items[0]["body"] = "F2: Advice"
        for findings in ([CHANGE, ADVICE], [ADVICE]):
            self.items[1]["body"] = review_snapshot(81, findings)["review"]["body"]
            with self.assertRaises(spec_findings.InvalidReview):
                self.manifest()
        self.items.pop(0)
        self.assertEqual(self.manifest()["mirrors"], {})

    def test_overflow_is_body_only_and_artifacts_contain_no_review_text(self):
        manifest = self.manifest()
        receipt = self.finish(manifest)
        self.assertEqual(receipt["mirrors"], self.source["receipt"]["mirrors"])
        self.assertEqual(receipt["count"], 32)
        self.assertEqual(receipt["review_id"], 81)
        self.assertNotIn(CHANGE["rationale"], json.dumps([manifest, receipt]))

    def test_publisher_call_reference_is_terminal_and_bound_to_the_run_repository(self):
        manifest = self.manifest()
        review = self.source["review"]
        original = review["body"]
        footer = original.partition("<!-- gh-aw-execution:")[0].rstrip()
        for body in (footer, original):
            review["body"] = body + "\n\n" + CALL_ID + "\n"
            self.assertEqual(self.finish(manifest)["review_id"], 81)
        for suffix in (CALL_ID * 2, CALL_ID + "\n" + CALL_ID, CALL_ID + "\nother", "other\n" + CALL_ID,
                       CALL_ID.replace("octo", "foreign"), CALL_ID.replace("example", "other"),
                       CALL_ID.replace("spec-review", "review-triage"), CALL_ID.replace("%2F", "/")):
            review["body"] = footer + "\n\n" + suffix
            with self.subTest(suffix=suffix), self.assertRaises(spec_findings.InvalidReview):
                self.finish(manifest)
        review["body"] = footer + "\n\n" + CALL_ID
        with patch.dict(self.attempt, run_attempt=2), self.assertRaises(spec_findings.InvalidReview):
            self.finish(self.manifest())
        with patch.dict(review, user={"login": "other"}), self.assertRaises(spec_findings.InvalidReview):
            self.finish(manifest)

    def test_publisher_call_reference_precedes_execution_metadata(self):
        manifest = self.manifest()
        body, execution = self.source["review"]["body"].split("<!-- gh-aw-execution:", 1)
        self.source["review"]["body"] = body.rstrip() + "\n\n" + CALL_ID + "\n<!-- gh-aw-execution:" + execution
        self.assertEqual(self.finish(manifest)["review_id"], 81)

    def test_publisher_rendering_round_trips_records_and_mirrors(self):
        record = spec_findings.parse_record(self.items[1]["body"])
        original = "Check @reviewer and @org/team.name; keep `use @literal`@alias and foo_@suffix."
        rendered = "Check ``@reviewer`` and ``@org/team.name``; keep `use @literal` ``@alias`` and foo_``@suffix``."
        record["findings"][0]["rationale"] = original
        payload = json.dumps(record, sort_keys=True, separators=(",", ":"))
        self.items[1]["body"] = f"**Changes requested**\n\n```sdd-review-v1\n{payload}\n```"
        self.items[0]["body"] = "F1: " + original
        manifest = self.manifest()

        published = deepcopy(record)
        published["findings"][0]["rationale"] = rendered
        rendered_payload = json.dumps(published, sort_keys=True, separators=(",", ":"))
        self.source["review"]["body"] = (
            f"**Changes requested**\n\n```sdd-review-v1\n{rendered_payload}\n```" + self.footer)
        self.source["threads"][0]["body"] = "F1: " + rendered
        self.assertEqual(self.finish(manifest)["sha256"], manifest["sha256"])

        self.source["review"]["body"] = self.source["review"]["body"].replace(
            "`@reviewer`", "`@different-reviewer`")
        with self.assertRaises(spec_findings.InvalidReview):
            self.finish(manifest)

    def test_no_receipt_for_missing_replayed_or_changed_proposal(self):
        manifest = self.manifest()
        for bad in (None, {}, dict(manifest, sha256="x"), dict(manifest, count=31),
                    dict(manifest, attempt=dict(self.attempt, run_attempt=2)),
                    dict(manifest, target=dict(self.target, pr=18))):
            with self.subTest(bad=bad), self.assertRaises(spec_findings.InvalidReview):
                self.finish(bad)
        original = self.source["review"]["body"]
        for bad in (original.replace("1081", "1082"), original.replace('"1"', '"2"'),
                    original.replace("message", "edit"), original.split("> Generated")[0]):
            self.source["review"]["body"] = bad
            with self.assertRaises(spec_findings.InvalidReview):
                self.finish(manifest)
        self.source["review"]["body"] = original
        self.source["threads"].clear()
        with self.assertRaises(spec_findings.InvalidReview):
            self.finish(manifest)

    def test_reject_wrong_target_event_duplicates_and_unlisted_mirrors(self):
        original = deepcopy(self.items)
        for i, fields in [(0, {"body": "F99: missing"}), (1, {"repo": "other/repo"}),
                          (1, {"event": "APPROVE"}), (1, {"pull_request_number": 19})]:
            self.items = deepcopy(original)
            self.items[i].update(fields)
            with self.assertRaises(spec_findings.InvalidReview):
                self.manifest()
        for self.items in ([], original * 2, [original[0]] * 31 + original[1:]):
            with self.assertRaises(spec_findings.InvalidReview):
                self.manifest()

    def test_prior_link_must_be_open_before_and_after_publication(self):
        body = review_snapshot(81, [dict(CHANGE, prior_id="R80F1")])["review"]["body"]
        self.items[1]["body"] = body
        self.source["review"]["body"] = body + self.footer
        with self.assertRaises(spec_findings.InvalidReview):
            self.manifest()
        prior = {"R80F1": spec_findings.change_digest(CHANGE)}
        manifest = self.manifest(prior)
        with self.assertRaises(spec_findings.InvalidReview):
            self.finish(manifest)
        self.assertEqual(self.finish(manifest, prior)["count"], 1)

    def test_manifest_requires_the_trusted_run_attempt_and_successful_ordered_steps(self):
        run = {"id": 1081, "workflow_id": 74, "run_attempt": 1, "head_branch": "main", "event": "workflow_dispatch",
               "status": "completed", "conclusion": "success",
               "repository": {"id": 42}, "head_repository": {"id": 42},
               "head_sha": "a" * 40, "path": spec_findings.WORKFLOW}
        steps = [{"name": name, "conclusion": "success"} for name in
                 ("Validate spec proposal", "Upload spec manifest", "Process Safe Outputs")]
        job = {"name": "safe_outputs", "steps": steps, "conclusion": "success"}
        comparison = {"status": "ahead", "merge_base_commit": {"sha": "a" * 40}}
        responses = {"actions/runs/1081/attempts/1": run, "actions/workflows/sdd-spec-review.lock.yml": {"id": 74},
                     f"compare/{'a' * 40}...main?per_page=1": comparison}
        with patch.object(spec_findings, "api", side_effect=responses.__getitem__), \
                patch.object(spec_findings, "entries", return_value=[job]):
            spec_findings.verify_run(self.attempt, 42, finished=False)
            with patch.dict(comparison, status="diverged"), self.assertRaises(spec_findings.InvalidReview):
                spec_findings.verify_run(self.attempt, 42, finished=False)
            for key, value in (("run_attempt", 2), ("head_sha", "f" * 40), ("event", "pull_request"),
                               ("head_branch", "topic"), ("path", "unrelated.yml"), ("workflow_id", 75)):
                with patch.dict(run, {key: value}), self.assertRaises(spec_findings.InvalidReview):
                    spec_findings.verify_run(self.attempt, 42, finished=False)
            with self.assertRaises(spec_findings.InvalidReview):
                spec_findings.verify_run(self.attempt, 42, finished=True)
            for invalid in (steps[::-1], steps[1:], steps * 2):
                with patch.dict(job, steps=invalid), self.assertRaises(spec_findings.InvalidReview):
                    spec_findings.verify_run(self.attempt, 42, finished=False)


class CollectionTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, GITHUB_REPOSITORY="octo/example", GITHUB_REPOSITORY_ID="42",
                              AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on",
                              GITHUB_SERVER_URL="https://github.com", DEFAULT_BRANCH="main")
        self.env.start()
        self.addCleanup(self.env.stop)
        self.pr = {"number": 17, "state": "open", "draft": False, "labels": [],
                   "base": {"repo": {"id": 42}}, "head": {"sha": HEAD, "ref": "feature/login", "repo": {"id": 42}}}
        self.request = {"request_id": "request-81", "target": spec_findings.live_target(self.pr, 42),
                        "open": {}, "revision": "a" * 40, "state": "dispatched", "run_id": 1081, "run_attempt": 1}
        self.reviews, self.comments, self.artifacts = [], [], {}
        self.expired_artifacts = set()
        self.origins = {}

    def test_audit_artifacts_require_a_trusted_dispatch_and_both_ordered_jobs(self):
        run = dict(id=120, run_attempt=1, head_sha="a"*40, head_branch="main", event="workflow_dispatch",
                   repository={"id": 42}, head_repository={"id": 42}, actor={"login": spec_findings.BOT},
                   path=spec_findings.TRIAGE, workflow_id=22, status="completed",
                   display_title="SDD review triage: findings PR #17")
        responses = {"actions/runs/120/attempts/1": run, "actions/workflows/sdd-review-triage.lock.yml": {"id": 22},
                     f"compare/{'a'*40}...main?per_page=1": dict(status="ahead", merge_base_commit={"sha": "a"*40})}
        jobs = [dict(name=name, conclusion="success", steps=[dict(name=s, conclusion="success") for s in steps])
                for name, steps in (("safe_outputs", ["Verify live decisions and handoffs before publication",
                                                      "Upload finding audit", "Process Safe Outputs"]),
                                    ("finish", ["Record actual landing and starting checks", "Upload finding landing"]))]
        with patch.object(spec_findings, "api", side_effect=responses.__getitem__), \
                patch.object(spec_findings, "entries", return_value=jobs), \
                patch.object(spec_findings, "artifact", side_effect=lambda r, n, k, a: k):
            def read():
                return spec_findings.audit_artifacts(120, self.request["target"])

            self.assertEqual(read(), ("disposition", "landing"))
            with patch.dict(jobs[0], conclusion="failure"), patch.dict(jobs[0]["steps"][-1], conclusion="failure"):
                self.assertEqual(read(), ("disposition", "landing"))
                with patch.dict(jobs[0]["steps"][1], conclusion="failure"), self.assertRaises(spec_findings.InvalidReview):
                    read()
            for bad in (dict(actor={"login": "other"}), dict(head_branch="topic"), dict(run_attempt=2),
                        dict(path=spec_findings.WORKFLOW), dict(display_title="SDD review triage: findings PR #18")):
                with patch.dict(run, bad), self.assertRaises(spec_findings.InvalidReview):
                    read()
            for job in jobs:
                with patch.dict(job, steps=list(reversed(job["steps"]))), self.assertRaises(spec_findings.InvalidReview):
                    read()

    def add_review(self, review_id, findings):
        source = review_snapshot(review_id, findings)
        if findings:
            with_mirror(source, findings[0]["id"], 420 + review_id)
        attempt = dict(source["attempt"], revision="a" * 40)
        receipt = dict(source["receipt"], attempt=attempt)
        run = attempt["run_id"]
        self.artifacts[run, "receipt"] = receipt
        self.artifacts[run, "manifest"] = {
            "target": source["target"], "attempt": attempt, "count": len(findings), "sha256": receipt["sha256"],
            "mirrors": {k: v["sha256"] for k, v in receipt["mirrors"].items()}}
        source["review"]["body"] += (f"\n\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                                     f"run: https://github.com/octo/example/actions/runs/{run} -->")
        self.reviews.append(source["review"])
        self.comments.extend(source["threads"])

    def collect(self, recovery_request=None, *, carried=False, unreserved=False, snapshot=False, **options):
        timeline = options.get("timeline", ())
        def origin(path):
            if path == "actions/workflows/sdd-spec-review.lock.yml":
                return {"id": 42}
            run = int(path.split("/")[-1])
            return dict(id=run, repository={"id": 42}, workflow_id=42, path=spec_findings.WORKFLOW) | self.origins.get(run, {})

        def pages(path, key=""):
            if path == "pulls/17/reviews":
                return self.reviews
            if path == "pulls/17/comments":
                return self.comments
            if path.startswith("actions/runs/") and key == "artifacts":
                return [{"name": f"sdd-{kind}-{run}-1", "expired": (run, kind) in self.expired_artifacts,
                         "workflow_run": {"id": run}} for run, kind in self.artifacts]
            self.fail(path)

        def read_artifact(run, number, kind, artifacts):
            meta = next(item for item in artifacts if item["name"] == f"sdd-{kind}-{run}-{number}")
            if meta["expired"] is not False:
                raise spec_findings.InvalidReview("Unusable publication artifact")
            return self.artifacts[run, kind]

        with patch.object(spec_findings, "api", side_effect=origin), \
                patch.object(spec_findings, "entries", side_effect=pages), \
                patch.object(spec_findings, "scheduling_record", return_value=(123, self.request)), \
                patch.object(spec_findings, "verify_run") as verify, \
                patch.object(spec_findings, "artifact", side_effect=read_artifact):
            result = (sweep.review_snapshot(self.pr, [], timeline, lambda _: True,
                                            recovery_request=recovery_request,
                                            for_replacement=options.get("for_replacement", False)) if snapshot
                      else spec_findings.collect_history(spec_findings.live_target(self.pr, 42), timeline=timeline)
                      if unreserved
                      else spec_findings.collect_carried(self.request, timeline) if carried
                      else spec_findings.collect(self.pr, recovery_request=recovery_request, **options))
            if not snapshot or not result.get("history_incomplete"):
                self.assertTrue(verify.called)
            return result

    def test_intact_prior_review_never_satisfies_a_new_head(self):
        self.add_review(81, [])
        self.pr["head"]["sha"] = "e"*40
        with self.assertRaisesRegex(spec_findings.InvalidReview, "Stale review reservation"):
            self.collect()

    def test_recovery_replays_publications_without_trusting_corrupt_record(self):
        self.add_review(81, [CHANGE])
        self.request["outstanding_record"] = {"complete": False}
        recovery_request = {key: value for key, value in self.request.items() if key != "outstanding_record"}
        snapshot = self.collect(recovery_request)
        record = spec_findings.restore_outstanding_record(snapshot, self.request["request_id"], PR_URL)
        self.assertIn("R81F1", spec_findings.outstanding_open(record))
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect(self.request)
        source = review_snapshot(80, [CHANGE])
        retained = spec_findings.restore_outstanding_record(source, source["request_id"], PR_URL)
        recovery_request["link_record"] = spec_findings.carry_outstanding_record(
            retained, self.request["target"], self.request["request_id"])
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect(recovery_request)

    def test_reserved_collection_detects_a_review_missing_from_the_reviews_response(self):
        self.add_review(81, [CHANGE])
        review = self.reviews[0]
        timeline = [{"event": "reviewed", "id": review["id"],
                     "user": {"login": spec_findings.BOT}, "body": review["body"]}]
        self.reviews.clear()
        recovery_request = dict(target=self.request["target"], request_id=self.request["request_id"],
                                state="dispatched", open={})

        calls = [
            lambda: self.collect(snapshot=True, timeline=timeline),
            lambda: self.collect(snapshot=True, for_replacement=True, timeline=timeline),
            lambda: self.collect(recovery_request, snapshot=True, timeline=timeline),
        ]
        for read in calls:
            with self.subTest(read=read):
                self.assertTrue(read()["history_incomplete"])
        self.add_review(81, [CHANGE])
        timeline[0]["body"] = "**Changes requested**\n\nLegacy text." + review["body"].rpartition("\n\n")[2]
        timeline[0]["id"] = 79
        for read in calls:
            with self.subTest(read=read, legacy=True):
                self.assertTrue(read()["history_incomplete"])

    def test_pending_replacement_reports_lost_carried_receipt_until_restored(self):
        self.add_review(81, [CHANGE])
        record = persisted(self.collect())["outstanding_record"]
        self.request.update(heads=[HEAD], retry=0, outstanding_record=record, link_record=record,
                            open=spec_findings.outstanding_open(record),
                            link_open=spec_findings.outstanding_open(record))
        target = dict(self.request["target"], head="e" * 40)
        self.request = spec_findings.new_request(target, self.request, "b" * 40, "writer", 0, {})
        self.pr["head"]["sha"] = target["head"]
        receipt = self.artifacts[1081, "receipt"]
        del self.artifacts[1081, "receipt"]

        blocked = self.collect(snapshot=True)
        self.assertTrue(blocked["history_incomplete"])
        self.assertEqual(blocked.get("missing_evidence"), "publication")
        for checked_head in (target["head"], "f" * 40):
            with self.subTest(checked_head=checked_head):
                is_blocked, summary = spec_findings.evaluate(
                    json.dumps(blocked), repository_id="42", pr="17", head=checked_head,
                    branch="feature/login", pr_url=PR_URL)
                self.assertTrue(is_blocked)
                self.assertIn(checked_head, summary[0])
                self.assertIn("restore original authenticated", "\n".join(summary))
                self.assertNotIn("Independent review pending", "\n".join(summary))

        self.artifacts[1081, "receipt"] = receipt
        restored = self.collect(snapshot=True)
        self.assertTrue(restored["pending"])
        self.assertNotIn("history_incomplete", restored)
        with self.assertRaisesRegex(spec_findings.PendingReview, "Independent review pending"):
            spec_findings.evaluate(json.dumps(restored), repository_id="42", pr="17", head=target["head"],
                                   branch="feature/login", pr_url=PR_URL)

    def test_collect_pinned_publisher_reference_on_current_and_prior_reviews(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        for review in self.reviews:
            review["body"] += "\r\n\r\n" + CALL_ID
        snapshot = self.collect()
        self.assertEqual(snapshot["receipt"]["review_id"], 81)
        self.assertEqual(snapshot["history"][0]["receipt"]["review_id"], 80)
        self.reviews[0]["body"] += "\nextra"
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_live_history_ignores_unrelated_copies_and_retains_outstanding_changes(self):
        self.add_review(81, [])
        self.add_review(80, [CHANGE])
        self.reviews.append(dict(self.reviews[0], id=90, user={"login": "other"}))
        self.reviews.append(dict(self.reviews[0], id=91, html_url=f"{PR_URL}#pullrequestreview-91"))
        snapshot = self.collect()
        self.assertEqual(snapshot["review"]["id"], 81)
        self.assertEqual(len(snapshot["history"]), 1)
        snapshot["blocking_roots"] = [500, 901]
        blocked, lines = spec_findings.evaluate(json.dumps(snapshot), repository_id="42", pr="17", head=HEAD,
                                                branch="feature/login", pr_url=PR_URL)
        self.assertTrue(blocked)
        self.assertIn("2 blockers", lines[0])
        self.assertIn("R80F1", lines[2])
        self.assertIn("#discussion_r901", "\n".join(lines))

    def test_collection_uses_the_authenticated_record_when_prior_artifacts_expire(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        carried = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["outstanding_record"] = carried
        self.request["open"] = spec_findings.outstanding_open(carried)
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        del self.artifacts[1080, "manifest"]

        snapshot = self.collect()
        self.assertEqual([entry["review"]["id"] for entry in snapshot["history"]], [80])
        self.assertEqual(snapshot["outstanding_record"], carried)
        self.assertIn("R80F1", spec_findings.reconcile(snapshot, PR_URL)[0])
        self.reviews[0]["body"] = self.reviews[0]["body"].replace("Show the missing message.", "Altered.")
        with self.assertRaisesRegex(spec_findings.InvalidReview, "complete review history"):
            self.collect()

    def test_collection_recovers_expired_historical_manifest_from_verified_receipt(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        self.expired_artifacts.add((1080, "manifest"))

        snapshot = self.collect()

        self.assertEqual([entry["review"]["id"] for entry in snapshot["history"]], [80])
        self.assertEqual(snapshot["outstanding_record"], self.request["outstanding_record"])
        self.assertIn("R80F1", spec_findings.reconcile(snapshot, PR_URL)[0])

        self.artifacts[1080, "receipt"]["sha256"] = "0" * 64
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_collection_rejects_retained_record_edits_not_supported_by_receipts(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        del self.artifacts[1080, "manifest"]
        row = self.request["outstanding_record"]["findings"][0]
        row["item"]["rationale"] = "Edited without a verified publication."
        row["item_sha256"] = spec_findings.change_digest(row["item"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.request["outstanding_record"]["sha256"] = spec_findings.digest(
            {key: value for key, value in self.request["outstanding_record"].items() if key != "sha256"})

        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_collection_blocks_when_receipt_and_manifest_are_unavailable(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        del self.artifacts[1080, "manifest"]
        del self.artifacts[1080, "receipt"]

        with self.assertRaisesRegex(spec_findings.InvalidReview, "complete review history"):
            self.collect()

    def test_last_covered_receipt_restores_only_for_replacement(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, prior_id="R80F1")])
        self.request["link_open"] = {"R80F1": spec_findings.change_digest(CHANGE)}
        record = persisted(self.collect())["outstanding_record"]
        self.request.update(outstanding_record=record, open=spec_findings.outstanding_open(record))
        self.expired_artifacts.add((1081, "manifest"))
        for missing in (False, True):
            with self.subTest(missing=missing), patch.dict(self.artifacts):
                if missing:
                    del self.artifacts[1081, "manifest"]
                with self.assertRaisesRegex(spec_findings.InvalidReview, "complete current review"):
                    self.collect()
                restored = self.collect(for_replacement=True)
                self.assertEqual(persisted(restored)["outstanding_record"], record)
                self.assertEqual(spec_findings.reconcile(restored, PR_URL)[0]["R80F1"]["roots"], [500, 501])
                with patch.dict(self.pr["head"], sha="e"*40), self.assertRaises(spec_findings.InvalidReview):
                    self.collect(for_replacement=True)

        for change in (dict(revision="e"*40), dict(run_id=1082), dict(run_attempt=2), dict(state="sending")):
            with self.subTest(change=change), patch.dict(self.request, change), \
                    self.assertRaises(spec_findings.IncompleteHistory):
                self.collect(for_replacement=True)
        with patch.dict(self.artifacts[1081, "receipt"], request_id="other"), \
                self.assertRaises(spec_findings.InvalidReview):
            self.collect(for_replacement=True)
        with patch.dict(self.comments[-1], body="Altered"), self.assertRaises(spec_findings.InvalidReview):
            self.collect(for_replacement=True)
        self.expired_artifacts.add((1081, "receipt"))
        with self.assertRaises(spec_findings.IncompleteHistory):
            self.collect(for_replacement=True)
        del self.artifacts[1081, "receipt"]
        with self.assertRaises(spec_findings.IncompleteHistory):
            self.collect(for_replacement=True)

    def test_unreserved_history_requires_complete_verified_publications(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, prior_id="R80F1")])
        self.pr["head"]["sha"] = "e"*40
        self.request = None
        with self.assertRaisesRegex(spec_findings.InvalidReview, "Missing review reservation"):
            self.collect()
        for missing in (False, True):
            with self.subTest(missing=missing), patch.dict(self.artifacts):
                if missing:
                    del self.artifacts[1080, "manifest"]
                history = self.collect(unreserved=True)
                self.assertEqual(history["target"]["head"], HEAD)
                self.assertEqual([r["review"] for r in spec_findings.publication_coverage(history)], [80, 81])
                self.assertEqual(spec_findings.reconcile(history, PR_URL)[0]["R80F1"]["roots"], [500, 501])
                with patch.dict(self.artifacts[1080, "receipt"], request_id="other"), \
                        self.assertRaises(spec_findings.InvalidReview):
                    self.collect(unreserved=True)
                del self.artifacts[1080, "receipt"]
                with self.assertRaises(spec_findings.InvalidReview):
                    self.collect(unreserved=True)
                with self.assertRaises(spec_findings.IncompleteHistory):
                    self.collect()
        with patch.dict(self.comments[0], body="edited"), self.assertRaises(spec_findings.InvalidReview):
            self.collect(unreserved=True)
        with patch.dict(self.artifacts[1081, "manifest"], count=0), self.assertRaises(spec_findings.InvalidReview):
            self.collect(unreserved=True)

    def test_lost_reservation_reconciles_legacy_and_withdrawn_reviews(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        self.request = None
        self.assertEqual(self.collect(unreserved=True)["review"]["id"], 81)
        footer = "\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, run: " \
                 "https://github.com/octo/example/actions/runs/1079 -->"
        legacy = {"event": "reviewed", "id": 79, "user": {"login": spec_findings.BOT},
                  "body": "**Changes requested**\n\nAdd the missing check." + footer}
        unrelated = dict(legacy, id=78, body="Lint\n<!-- gh-aw-agentic-workflow: lint, workflow_id: lint, "
                                              "run: https://github.com/octo/example/actions/runs/1078 -->")
        for timeline in ([legacy], [dict(legacy, body=legacy["body"].replace(footer, ""))]):
            with self.subTest(timeline=timeline), self.assertRaises(spec_findings.IncompleteHistory):
                self.collect(unreserved=True, timeline=timeline)
        withdrawn = self.reviews[0]["body"]
        self.reviews[0]["body"] = "Superseded."
        with self.assertRaises(spec_findings.IncompleteHistory):
            self.collect(unreserved=True, timeline=[dict(self.reviews[0], event="reviewed")])
        for edited in ("Superseded." + unrelated["body"][4:], withdrawn.replace("sdd-spec-review", "lint")):
            with self.subTest(edited=edited[:20]), patch.dict(self.reviews[0], body=edited), \
                    self.assertRaises(spec_findings.IncompleteHistory):
                self.collect(unreserved=True)
        self.reviews[0]["body"] = withdrawn
        self.reviews.append(dict(unrelated, state="COMMENTED"))
        self.origins[1078] = dict(path=".github/workflows/lint.lock.yml", workflow_id=7)
        self.assertEqual(self.collect(unreserved=True, timeline=[unrelated])["review"]["id"], 81)
        self.origins[1078] = dict(workflow_id=42)
        with self.assertRaises(spec_findings.IncompleteHistory):
            self.collect(unreserved=True, timeline=[unrelated])

    def test_pending_history_requires_every_receipt_source_and_mirror(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, prior_id="R80F1")])
        self.request["link_open"] = {"R80F1": spec_findings.change_digest(CHANGE)}
        record = persisted(self.collect())["outstanding_record"]
        self.request.update(outstanding_record=record, open=spec_findings.outstanding_open(record),
                            heads=[HEAD], retry=0)
        target = dict(self.request["target"], head="e"*40)
        self.request = spec_findings.new_request(target, self.request, "b"*40, "writer", 0, {})
        del self.artifacts[1081, "manifest"]
        replay = self.collect(carried=True)
        self.assertEqual(replay["target"]["head"], HEAD)
        self.assertEqual(spec_findings.publication_coverage(replay), record["coverage"])
        self.assertEqual(spec_findings.reconcile(replay, PR_URL)[0]["R80F1"]["roots"], [500, 501])
        for run in (1080, 1081):
            with self.subTest(run=run), patch.dict(self.artifacts), self.assertRaises(spec_findings.InvalidReview):
                del self.artifacts[run, "receipt"]
                self.collect(carried=True)
        with patch.dict(self.comments[0], body="edited"), self.assertRaises(spec_findings.InvalidReview):
            self.collect(carried=True)
        with patch.dict(self.reviews[1], commit_id=target["head"]), self.assertRaises(spec_findings.InvalidReview):
            self.collect(carried=True)
        self.reviews.pop()
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect(carried=True)

    def test_covered_receipt_loss_is_not_a_new_partial_publication(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        record = persisted(self.collect())["outstanding_record"]
        self.request.update(outstanding_record=record, open=spec_findings.outstanding_open(record))
        for run in (1080, 1081):
            for expired in (False, True):
                with self.subTest(run=run, expired=expired), patch.dict(self.artifacts):
                    if expired:
                        self.expired_artifacts.add((run, "receipt"))
                    else:
                        del self.artifacts[run, "receipt"]
                    with self.assertRaises(spec_findings.IncompleteHistory):
                        self.collect()
                self.expired_artifacts.clear()
        self.assertIn("R80F1", spec_findings.reconcile(self.collect(), PR_URL)[0])

    def test_collection_rejects_a_recomputed_record_that_drops_a_verified_finding(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        self.request["outstanding_record"]["findings"] = []
        self.request["outstanding_record"]["count"] = 0
        self.request["open"] = {}
        self.request["outstanding_record"]["sha256"] = spec_findings.digest(
            {key: value for key, value in self.request["outstanding_record"].items() if key != "sha256"})

        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_collection_rejects_removed_mirror_evidence_even_with_a_recomputed_record(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["open"] = spec_findings.outstanding_open(self.request["outstanding_record"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        self.comments.clear()
        self.request["outstanding_record"]["findings"][0]["mirrors"] = []
        self.request["outstanding_record"]["sha256"] = spec_findings.digest(
            {key: value for key, value in self.request["outstanding_record"].items() if key != "sha256"})

        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_collection_keeps_original_link_context_after_disposition(self):
        source = review_snapshot(80, [CHANGE])
        first = spec_findings.restore_outstanding_record(source, source["request_id"], PR_URL)
        original = spec_findings.carry_outstanding_record(
            first, source["target"], self.request["request_id"])
        self.request["link_record"] = original
        self.request["link_open"] = spec_findings.outstanding_open(original)
        self.request["open"] = dict(self.request["link_open"])
        self.request["outstanding_record"] = original
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])

        self.comments.clear()
        for artifact in self.artifacts.values():
            artifact["mirrors"] = {}
        snapshot = self.collect()
        rounds = {120: triage_round(snapshot, "R80F1", "dismissed")}
        read_outcomes(snapshot, rounds)
        self.assertEqual(spec_findings.reconcile(snapshot, PR_URL)[0], {})
        self.request["outstanding_record"] = sweep.outstanding_record_from_snapshot(
            spec_findings, snapshot, snapshot["target"], snapshot["request_id"], original,
            self.request["open"], PR_URL)
        self.request["open"] = {}

        snapshot = self.collect()
        read_outcomes(snapshot, rounds)
        self.assertEqual(spec_findings.reconcile(snapshot, PR_URL)[0], {})
        del self.artifacts[1080, "manifest"]
        snapshot = self.collect()
        read_outcomes(snapshot, rounds)
        self.assertEqual(spec_findings.reconcile(snapshot, PR_URL)[0], {})
        self.request["link_open"]["R80F1"] = "0" * 64
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_collection_keeps_carried_lineage_after_persistence_and_expiry(self):
        source = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        first = spec_findings.restore_outstanding_record(source, source["request_id"], PR_URL)
        original = spec_findings.carry_outstanding_record(
            first, self.request["target"], self.request["request_id"])
        self.request.update(link_record=original, link_open=spec_findings.outstanding_open(original),
                            outstanding_record=original, open=spec_findings.outstanding_open(original))
        self.add_review(80, [CHANGE])
        self.add_review(81, [dict(CHANGE, id="F2", prior_id="R80F1")])
        del self.artifacts[1080, "manifest"]

        snapshot = self.collect()
        updated = sweep.outstanding_record_from_snapshot(
            spec_findings, snapshot, snapshot["target"], snapshot["request_id"], original,
            self.request["open"], PR_URL)
        self.assertEqual(updated["findings"][0]["source_review_id"], 81)
        self.request["outstanding_record"] = updated
        self.request["open"] = spec_findings.outstanding_open(updated)
        recollected = self.collect()
        self.assertIn("R80F1", spec_findings.reconcile(recollected, PR_URL)[0])

    def test_copied_footer_only_ignored_for_confirmed_unrelated_run(self):
        self.add_review(80, [CHANGE])
        self.artifacts.clear()
        self.add_review(81, [])
        self.origins[1080] = dict(workflow_id=99, path=".github/workflows/ci.yml")
        self.assertEqual(self.collect()["history"], [])
        for fields in ({}, {"path": None}, {"workflow_id": 99}, {"repository": {"id": 99}}):
            self.origins[1080] = fields
            with self.subTest(fields=fields), self.assertRaises(spec_findings.InvalidReview):
                self.collect()
        self.origins[1081] = dict(workflow_id=99, path=".github/workflows/ci.yml")
        self.origins[1080] = self.origins[1081]
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_clean_review_cannot_replace_legacy_history_with_missing_artifacts(self):
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        del self.artifacts[1080, "manifest"]
        del self.artifacts[1080, "receipt"]
        with self.assertRaisesRegex(spec_findings.InvalidReview, "complete review history"):
            self.collect()

    def test_legacy_review_requires_restoration_even_after_a_clean_review(self):
        self.add_review(80, [])
        footer = self.reviews[0]["body"].split("<!--", 1)[1]
        self.reviews[0].update(body="Changes requested: legacy text\n<!--" + footer,
                               submitted_at="2025-01-01T00:00:00Z")
        self.artifacts.clear()
        self.add_review(81, [])
        with self.assertRaises(spec_findings.InvalidReview) as error:
            self.collect()
        with patch.object(spec_findings, "collect", side_effect=error.exception):
            snapshot = sweep.review_snapshot(self.pr, [], [], lambda _: False)
        self.assertFalse(snapshot["complete"])
        blocked, lines = spec_findings.evaluate(json.dumps(snapshot), repository_id="42", pr="17",
                                               head=HEAD, branch="feature/login", pr_url=PR_URL)
        self.assertTrue(blocked)
        summary = "\n".join(lines)
        self.assertIn(HEAD, summary)
        self.assertIn("restore original authenticated", summary)
        self.assertIn("fresh review cannot replace", summary)
        self.assertNotIn("sdd:re-review", summary)

    def test_a_predecessor_alone_does_not_cover_an_unavailable_publication(self):
        empty = spec_findings.make_outstanding_record(
            self.request["target"], "request-80", None, {})
        self.request["outstanding_record"] = spec_findings.carry_outstanding_record(
            empty, self.request["target"], self.request["request_id"])
        self.add_review(80, [CHANGE])
        self.add_review(81, [])
        del self.artifacts[1080, "manifest"]
        del self.artifacts[1080, "receipt"]
        with self.assertRaisesRegex(spec_findings.InvalidReview, "complete review history"):
            self.collect()

    def test_clean_listing_cannot_erase_a_known_open_finding(self):
        self.request["open"] = {"R80F1": spec_findings.change_digest(CHANGE)}
        self.add_review(81, [])
        with self.assertRaisesRegex(spec_findings.IncompleteHistory, "restore original authenticated"):
            self.collect()

    def test_deleted_covered_review_does_not_count_as_readable_history(self):
        source = review_snapshot(80, [CHANGE])
        record = spec_findings.restore_outstanding_record(source, "request-80", PR_URL)
        carried = spec_findings.carry_outstanding_record(
            record, self.request["target"], self.request["request_id"])
        self.request["outstanding_record"] = carried
        self.request["open"] = spec_findings.outstanding_open(carried)
        self.add_review(81, [])
        with self.assertRaisesRegex(spec_findings.InvalidReview, "complete review history"):
            self.collect()

    def test_partial_round_credits_only_published_ids_in_both_gate_and_index(self):
        self.add_review(81, [CHANGE, dict(CHANGE, id="F2")])
        snapshot = self.collect()
        events, (audit, landing) = triage_round(snapshot, "R81F1", "fixed")
        second, (other, _) = triage_round(snapshot, "R81F2", "fixed")
        audit["results"].update(other["results"])
        line = second[0]["body"].splitlines()[1]
        events[0]["body"] = events[0]["body"].replace("round 1\n", "round 1\n" + line + "\n")
        events.append(dict(event="commented", id=500, user=dict(login=spec_findings.BOT),
                           body=spec_findings.REQUEST_MARKER))
        root = dict(id="T501", comments=[dict(databaseId=501)], isResolved=True)
        with patch.object(spec_findings, "collect", side_effect=lambda pr, **kwargs: deepcopy(snapshot)), \
                patch.object(spec_findings, "audit_artifacts", return_value=(audit, landing)):
            current, rows = sweep.finding_batch("octo/example", self.pr, events, [root], lambda _: False)
            self.assertEqual(list(rows), ["R81F1"])
            self.assertEqual(rows["R81F1"]["handoff"], 620)
            view = sweep.decision_view("octo/example", self.pr, [root], lambda _: False, events, rows)
            self.assertIn("[handoff]", view.render())
            self.assertIn("Next: maintainer", view.render())
            self.assertNotIn("R81F2", view.render())
            blocked, lines = spec_findings.evaluate(json.dumps(current), repository_id="42", pr="17",
                                                    head=HEAD, branch="feature/login", pr_url=PR_URL)
            self.assertTrue(blocked)
            self.assertIn("1 blocker", lines[0])
            self.assertIn("Maintainer", lines[2])
            self.assertIn("`R81F2` fixed", "\n".join(lines))

    def test_missing_current_receipt_wrong_revision_or_edited_body_blocks(self):
        self.add_review(81, [])
        for fields in ({"request_id": "pending"}, {"revision": "b" * 40}, {"open": {"R90F1": "missing"}},
                       {"run_id": 1080}, {"run_attempt": 2}):
            with patch.dict(self.request, fields), self.assertRaises(spec_findings.InvalidReview):
                self.collect()
        self.reviews[0]["body"] = self.reviews[0]["body"].replace('"count":0', '"count":1')
        with self.assertRaises(spec_findings.InvalidReview):
            self.collect()

    def test_pagination_requires_complete_job_and_artifact_pages(self):
        pages = [{"total_count": 2, "jobs": [{"id": i}]} for i in (10, 11)]
        with patch.object(spec_findings, "api", return_value=pages) as call:
            self.assertEqual(len(spec_findings.entries("jobs", "jobs")), 2)
            call.assert_called_once_with("jobs?per_page=100", pages=True)
            pages.pop()
            with self.assertRaises(spec_findings.InvalidReview):
                spec_findings.entries("jobs", "jobs")

    def test_manifest_without_receipt_preserves_known_items_but_never_passes(self):
        self.add_review(81, [CHANGE])
        del self.artifacts[1081, "receipt"]
        self.comments.clear()
        snapshot = self.collect()
        self.assertNotIn("receipt", snapshot)
        blocked, lines = spec_findings.evaluate(json.dumps(snapshot), repository_id="42", pr="17", head=HEAD,
                                                branch="feature/login", pr_url=PR_URL)
        self.assertTrue(blocked)
        self.assertIn("R81F1", "\n".join(lines))
        self.assertIn("sdd:re-review", "\n".join(lines))

    def test_artifact_is_bound_to_run_attempt_digest_and_single_expected_file(self):
        for name in ("receipt.json", "../receipt.json"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as archive:
                archive.writestr(name, b'{"review_id":81}')
            raw = buf.getvalue()
            meta = {"name": "sdd-receipt-1081-1", "workflow_run": {"id": 1081}, "id": 123,
                    "size_in_bytes": len(raw), "expired": False, "digest": "sha256:" + hashlib.sha256(raw).hexdigest()}
            with patch.object(subprocess, "Popen") as popen:
                proc = popen.return_value.__enter__.return_value
                proc.stdout.read.return_value = raw
                proc.wait.return_value = 0
                if name == "receipt.json":
                    self.assertEqual(spec_findings.artifact(1081, 1, "receipt", [meta]), {"review_id": 81})
                    for fields in ({"expired": True}, {"digest": "wrong"}, {"workflow_run": {"id": 1082}},
                                   {"name": "sdd-receipt-1081-2"}, {"size_in_bytes": 200000}):
                        with self.assertRaises(spec_findings.InvalidReview):
                            spec_findings.artifact(1081, 1, "receipt", [dict(meta, **fields)])
                else:
                    with self.assertRaises(spec_findings.InvalidReview):
                        spec_findings.artifact(1081, 1, "receipt", [meta])


class GateFreshnessTest(unittest.TestCase):
    def setUp(self):
        self.target = review_snapshot(81, [])["target"]
        self.request = dict(target=self.target, request_id="f"*32, state="pending")
        self.ref = f"gh-readonly-queue/main/pr-17-{HEAD}"
        self.queued = "d" * 40
        self.entry = {"id": "entry", "headCommit": {"oid": self.queued},
                      "pullRequest": {"number": 17, "headRefOid": HEAD}}
        self.refs = [{"ref": f"refs/heads/{self.ref}", "object": {"sha": self.queued}}]

    def test_trusted_installation_requires_opt_in_support_in_each_component(self):
        paths = ["tooling/ci/" + name + ".py" for name in ("spec_findings", "sdd_gates", "triage_sweep", "triage_decisions")]
        paths += [".github/workflows/" + name for name in (
            "sdd-gates.yml", "sdd-triage-sweep.yml", "sdd-spec-review.md", "sdd-spec-review.lock.yml",
            "sdd-review-triage.md", "sdd-review-triage.lock.yml")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in paths:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            spec_findings.require_installation(root)
            for path in paths:
                file = root / path
                text = file.read_text()
                with self.subTest(path=path):
                    file.unlink()
                    with self.assertRaisesRegex(spec_findings.InvalidReview, "default branch"):
                        spec_findings.require_installation(root)
                    file.write_text(text.replace("SDD_SPEC_FINDINGS", "OLD_SWITCH").replace("check_findings", "old_check"))
                    with self.assertRaisesRegex(spec_findings.InvalidReview, "default branch"):
                        spec_findings.require_installation(root)
                file.write_text(text)

    def test_queue_run_49839383725_has_distinct_pr_head_ref_suffix_and_queue_commit(self):
        head = "2b43e02b46ec6ec837470bd5b58012181fd2ff56"
        branch = "gh-readonly-queue/main/pr-187-5bd9a4ff2000ecc21c43d5ffb35f31d4c5676bba"
        sha = "c89e01ed00810c512c81654e2fb883a2a914745d"
        target = dict(self.target, pr=187, head=head)
        entry = dict(id="entry", pullRequest=dict(number=187, headRefOid=head), headCommit=dict(oid=sha))
        refs = [dict(ref="refs/heads/" + branch, object=dict(sha=sha))]
        self.assertEqual(spec_findings.queue_target(target, "main", entry, refs),
                         dict(target, queue_entry="entry", queue_ref=branch, queue_sha=sha))

    def test_squash_queue_binds_active_entry_and_exact_ref_not_parentage(self):
        queue = spec_findings.queue_target(self.target, "main", self.entry, self.refs)
        self.assertEqual(queue["head"], HEAD)
        self.assertEqual(queue["queue_sha"], self.queued)
        self.assertEqual(queue["queue_ref"], self.ref)
        self.assertIsNone(spec_findings.queue_target(self.target, "main", None, []))
        for entry, refs in ((None, self.refs), (self.entry, []), (self.entry, self.refs * 2),
                            (dict(self.entry, id=""), self.refs),
                            (dict(self.entry, pullRequest={"number": 17, "headRefOid": self.queued}), self.refs),
                            (dict(self.entry, headCommit={"oid": "e"*40}), self.refs),
                            (dict(self.entry, pullRequest={"number": 18, "headRefOid": HEAD}), self.refs),
                            (self.entry, [dict(self.refs[0], ref=f"refs/heads/gh-readonly-queue/dev/pr-17-{HEAD}")]),
                            (self.entry, [dict(self.refs[0], ref=f"refs/heads/gh-readonly-queue/main/pr-18-{HEAD}")]),
                            (self.entry, [dict(self.refs[0], ref=self.refs[0]["ref"][:-1] + "z")]),
                            (self.entry, [dict(self.refs[0], ref=self.refs[0]["ref"][:-1])])):
            with self.subTest(entry=entry, refs=refs), self.assertRaises(spec_findings.InvalidReview):
                spec_findings.queue_target(self.target, "main", entry, refs)

    def test_final_comparison_rejects_late_changes_to_evidence_and_attempt(self):
        snapshot = review_snapshot(81, [])
        self.request.update(state="dispatched", request_id=snapshot["request_id"])
        stamp = spec_findings.evaluation(self.target, self.request, 92, 2, snapshot)
        run = dict(id=92, run_attempt=2, head_sha=HEAD, status="in_progress")
        spec_findings.require_fresh(stamp, stamp, run)
        for changes in (dict(target=dict(self.target, head=self.queued)), dict(request_id="old"),
                        dict(digest="changed"), dict(pending=True)):
            with self.assertRaises(spec_findings.InvalidReview):
                spec_findings.require_fresh(stamp, dict(stamp, **changes), run)
        for changes in (dict(id=91), dict(run_attempt=3), dict(head_sha=self.queued), dict(status="completed")):
            with self.assertRaises(spec_findings.InvalidReview):
                spec_findings.require_fresh(stamp, stamp, dict(run, **changes))

    def test_gate_stamp_binds_reviewed_head_and_detects_changed_snapshot(self):
        snapshot = review_snapshot(81, [])
        pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                  head=dict(repo={"id": 42}, ref=self.target["branch"], sha=HEAD))
        self.request.update(state="dispatched", request_id=snapshot["request_id"])
        queue = spec_findings.queue_target(self.target, "main", self.entry, self.refs)
        run = dict(id=92, run_attempt=2, head_sha=self.queued, status="in_progress")
        branch = {"object": {"sha": "b"*40}}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                os.environ, RUNNER_TEMP=tmp, PR="17", HEAD_SHA=self.queued, QUEUE_REF="refs/heads/"+self.ref,
                DEFAULT_BRANCH="main", TRUSTED_REVISION="b"*40, AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on",
                GITHUB_RUN_ID="92", GITHUB_RUN_ATTEMPT="2", GITHUB_REPOSITORY_ID="42",
                SPEC_REVIEW_SNAPSHOT=str(Path(tmp, "snapshot.json"))), \
                patch.object(spec_findings, "active_queue", return_value=queue), \
                patch.object(spec_findings, "reservation", return_value=self.request), \
                patch.object(spec_findings, "api", side_effect={"actions/runs/92": run, "pulls/17": pr,
                             "git/ref/heads/main": branch}.__getitem__):
            Path(tmp, "pr.json").write_text(json.dumps(pr))
            path = Path(tmp, "snapshot.json")
            path.write_text(json.dumps(snapshot))
            spec_findings.gate_stamp(final=False)
            stamp = json.loads(Path(tmp, "evaluation.json").read_bytes())
            self.assertEqual(stamp["target"], queue)
            self.assertNotIn("review", stamp)
            spec_findings.gate_stamp(final=True)
            with patch.dict(branch["object"], sha="c"*40), self.assertRaises(spec_findings.InvalidReview):
                spec_findings.gate_stamp(final=True)
            with patch.dict(pr, labels=[{"name": "sdd:review-triage"}]), self.assertRaises(spec_findings.InvalidReview):
                spec_findings.gate_stamp(final=True)
            path.write_text(json.dumps(dict(snapshot, blocking_roots=[99])))
            with self.assertRaises(spec_findings.InvalidReview):
                spec_findings.gate_stamp(final=True)


class ReviewPolicyTest(unittest.TestCase):
    def test_only_ready_owned_non_exempt_automation_targets_need_a_snapshot(self):
        for enabled, draft, exempt, owned in itertools.product((False, True), repeat=4):
            actual = spec_findings.in_scope(enabled=enabled, draft=draft, exempt=exempt, owned=owned)
            self.assertEqual(actual, (enabled, draft, exempt, owned) == (True, False, False, True))

    def test_requirement_can_replace_location_and_body_limit_includes_the_verdict(self):
        item = dict(ADVICE, requirement="FR-005")
        del item["location"]
        body = review_snapshot(80, [item])["review"]["body"].ljust(65_000)
        self.assertEqual(spec_findings.parse_record(body)["findings"], [item])
        with self.assertRaises(spec_findings.InvalidReview):
            spec_findings.parse_record(body + " ")

    def test_inconsistent_records_require_correction(self):
        for findings, overrides in [
            ([], {"verdict": "changes-requested"}), ([CHANGE], {"verdict": "conformant"}),
            ([ADVICE], {"verdict": "changes-requested"}), ([], {"version": True}),
            ([], {"count": False}), ([], {"count": 1}), ([ADVICE, ADVICE], {}),
            *[([dict(ADVICE, **fields)], {}) for fields in (
                {"severity": "BLOCKING"}, {"severity": "MAJOR"}, {"severity": "unknown"},
                {"disposition": "open"}, {"intent": "ignore"}, {"rationale": "  "},
                {"location": None}, {"id": "F0"}, {"id": "F1\n::warning::bad"},
                {"location": 5, "requirement": "FR-005"}, {"unexpected": "field"},
            )],
        ]:
            with self.subTest(findings=findings, overrides=overrides):
                body = review_snapshot(81, findings, **overrides)["review"]["body"]
                with self.assertRaises(spec_findings.InvalidReview):
                    spec_findings.parse_record(body)


class SpecFindingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ledger = self.root / ".specify/extensions/agentic/scripts/python/gates.py"
        ledger.parent.mkdir(parents=True)
        ledger.write_bytes((ROOT / "tooling/speckit/extensions/agentic/scripts/python/gates.py").read_bytes())
        feature = self.root / "specs/007-login"
        for command, args in [
            ("init", []),
            ("set", ["clarify=passed", "plan=done", "tasks=done", "analyze=passed",
                     "approval=approved", "approved_by=octocat", "implement=done",
                     "converge=converged", "awaiting=none"]),
        ]:
            subprocess.run([sys.executable, ledger, command, "--feature-dir", feature, *args],
                           cwd=self.root, check=True, capture_output=True)
        (feature / "spec.md").write_text("# Login\n", encoding="utf-8")
        (feature / "plan.md").write_text("# Plan\n", encoding="utf-8")
        (feature / "tasks.md").write_text("- [X] T001 Add login\n", encoding="utf-8")
        (self.root / "paths").write_text("src/login.py\nspecs/007-login/spec.md\n", encoding="utf-8")

    def gate(self, snapshot, **env_overrides):
        raw = snapshot if isinstance(snapshot, str) else json.dumps(snapshot)
        (self.root / "review.json").write_text(raw, encoding="utf-8")
        summary = self.root / "summary"
        summary.write_text("", encoding="utf-8")
        env = {
            "PATH": os.environ["PATH"], "BASE_SHA": "b" * 40, "HEAD_SHA": HEAD,
            "GITHUB_REPOSITORY": "octo/example", "GITHUB_REPOSITORY_ID": "42", "PR": "17",
            "PR_BODY": "Closes #7", "IS_DRAFT": "false", "EXEMPT": "false",
            "AGENTIC_WORKFLOWS": "on", "SDD_SPEC_FINDINGS": "on",
            "UNRESOLVED_THREADS": "0", "ESCALATED_THREADS": "0",
            "TRIAGE_RUNNING": "false", "CHANGED_FILES": "paths", "SPEC_REVIEW_SNAPSHOT": "review.json",
            "GITHUB_STEP_SUMMARY": str(summary),
            **env_overrides,
        }
        # The Copilot code review coverage check (test_gates) is independent: treat the head as covered here.
        run = ("import sys; sys.path.insert(0, sys.argv[1]); import sdd_gates; "
               "sdd_gates.review_required = lambda *_: ''; sys.exit(sdd_gates.main())")
        result = subprocess.run([sys.executable, "-c", run, ROOT / "tooling/ci"], cwd=self.root,
                                env=env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.stderr, "")
        return result.returncode, summary.read_text(encoding="utf-8")

    def test_inactive_installation_keeps_preinstall_pr_and_queue_results(self):
        # d9373d3: the original harness counts threads without a reader or a review snapshot.
        workflow = (ROOT / ".github/workflows/sdd-gates.yml").read_text()
        count, evaluate = workflow.split("- name: Count review threads", 1)[1].split("- name: Evaluate gates", 1)
        scripts = [step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0]
                   for step in (count, evaluate)]
        harness = self.root / "tooling/ci"
        harness.mkdir(parents=True)
        (harness / "triage_sweep.py").write_text(
            'import os, sys\nassert sys.argv[1:] == ["--count-review-threads"]\n'
            'assert "SPEC_REVIEW_SNAPSHOT" not in os.environ\n'
            'with open(os.environ["GITHUB_OUTPUT"], "a") as out: print("escalated_ids=", file=out)\n')
        (harness / "sdd_gates.py").write_bytes((ROOT / "tooling/ci/sdd_gates.py").read_bytes())
        for command in (["init", "-q"], ["add", "tooling"]):
            subprocess.run(["git", *command], cwd=self.root, check=True)
        tree = subprocess.check_output(["git", "write-tree"], cwd=self.root, text=True).strip()
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", tree], cwd=self.root, check=True)
        (harness / "spec_findings.py").write_text('raise AssertionError("unexpected PR reader")\n')
        (harness / "code_review.py").write_text(
            'import types\nbase_ref = str\n'
            'def coverage(reviews, base, head): return types.SimpleNamespace(covered=True, reason="")\n')
        (self.root / "reviews.jsonl").write_text("")
        output = self.root / "out"
        pr = dict(draft=False, labels=[], body="Closes #7", base={"repo": {"id": 42}},
                  head={"repo": {"id": 42}, "ref": "topic", "sha": HEAD})
        for queued in (False, True):
            for flag in (None, "off"):
                env = dict(PATH=os.environ["PATH"], RUNNER_TEMP=".", GITHUB_OUTPUT="out", DEFAULT_BRANCH="main",
                           AGENTIC_WORKFLOWS="on", HARNESS="tooling/ci", REVIEW_HARNESS="", CHANGED_FILES="paths",
                           EVENT_BASE_SHA="b"*40, HEAD_SHA="d"*40 if queued else HEAD, APPROVAL_HISTORY=HEAD if queued else "",
                           QUEUE_REF="refs/heads/gh-readonly-queue/main/pr-17-"+"e"*40 if queued else "")
                if flag:
                    env["SDD_SPEC_FINDINGS"] = flag
                with self.subTest(queued=queued, flag=flag):
                    shutil.rmtree(self.root / "review-gate", ignore_errors=True)
                    (self.root / "pr.json").write_text(json.dumps(pr))
                    result = subprocess.run(["bash", "-c", scripts[0]], cwd=self.root, env=env, text=True, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertNotIn("review_harness=", output.read_text())
                    for unresolved, escalated, lock, incomplete in ((0,0,False,False), (1,0,False,False),
                            (1,1,False,False), (0,0,True,False), (0,0,False,True)):
                        labels = [{"name": "sdd:review-triage"}] if lock else []
                        (self.root / "pr.json").write_text(json.dumps(dict(pr, labels=labels)))
                        (self.root / "specs/007-login/tasks.md").write_text(
                            "- [ ] T001 Add login\n" if incomplete else "- [X] T001 Add login\n")
                        output.write_text("")
                        result = subprocess.run(["bash", "-c", scripts[1]], cwd=self.root, text=True, capture_output=True,
                                                env=dict(env, UNRESOLVED_THREADS=str(unresolved), ESCALATED_THREADS=str(escalated)))
                        self.assertEqual(result.returncode, int(bool(unresolved or lock or incomplete)), result.stdout + result.stderr)
                        self.assertIn("needs_input=" + str(bool(escalated)).lower(), output.read_text())

    def test_damaged_reservation_is_not_a_failed_start_on_pr_or_queue(self):
        pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                  head={"repo": {"id": 42}, "ref": "feature/login", "sha": HEAD})
        target = review_snapshot(81, [CHANGE])["target"]
        request = dict(target=target, request_id="c"*32, state="dispatched", run_id=1081,
                       run_attempt=1, retry=0, heads=[HEAD], refresh={}, open={})
        damaged = dict(request, open={"R81F1": spec_findings.change_digest(CHANGE)},
                       outstanding_record={"complete": False})
        review = review_snapshot(81, [CHANGE])["review"]
        review["body"] += ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                           "run: https://github.com/octo/example/actions/runs/1081 -->")
        origin = dict(id=1081, workflow_id=1081, repository={"id": 42}, path=spec_findings.WORKFLOW)

        def snapshot(body, publications, timeline=()):
            comments = [] if body is None else [dict(id=123, user={"login": spec_findings.BOT},
                                                    body=spec_findings.REQUEST_MARKER + body)]
            with patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", DEFAULT_BRANCH="main",
                            GITHUB_REPOSITORY="octo/example", GITHUB_SERVER_URL="https://github.com"), \
                    patch.object(spec_findings, "api", return_value=origin), \
                    patch.object(spec_findings, "entries", side_effect=[comments, publications, [], []]):
                return sweep.review_snapshot(pr, [], timeline, lambda _: False)

        for body in ('{"open":', json.dumps(damaged), json.dumps(dict(damaged, request_id=None))):
            with self.subTest(body=body):
                self.assert_history_blocked(snapshot(body, [review]), HEAD)
        self.assert_history_blocked(snapshot(None, [], [dict(review, event="reviewed")]), HEAD)
        failed_start = snapshot(json.dumps(request), [])
        for env in ({}, dict(HEAD_SHA="d"*40, APPROVAL_HISTORY=HEAD)):
            code, summary = self.gate(failed_start, **env)
            self.assertEqual(code, 1, summary)
            self.assertIn("sdd:re-review", summary)
            self.assertNotIn("restore original authenticated", summary)

    def test_retained_evidence_loss_and_restoration_on_pr_and_queue(self):
        pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                  head={"repo": {"id": 42}, "ref": "feature/login", "sha": HEAD})
        current = review_snapshot(81, [])
        request = dict(target=current["target"], request_id=current["request_id"], state="dispatched")

        def snapshot(source, comments, timeline=()):
            record = spec_findings.restore_outstanding_record(source, source["request_id"], PR_URL)
            request["outstanding_record"] = spec_findings.carry_outstanding_record(
                record, request["target"], request["request_id"])
            request["open"] = spec_findings.outstanding_open(record)
            with patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", DEFAULT_BRANCH="main",
                            GITHUB_REPOSITORY="octo/example", GITHUB_SERVER_URL="https://github.com"), \
                    patch.object(spec_findings, "scheduling_record", return_value=(123, request)), \
                    patch.object(spec_findings, "_read_publications", return_value=([current], [source], comments)):
                return sweep.review_snapshot(pr, [], timeline, lambda _: True)

        mirrored = with_mirror(review_snapshot(80, [CHANGE]), root=500)
        for comments in ([], [dict(mirrored["threads"][0], body="F1: edited")]):
            with self.subTest(comments=comments):
                self.assert_history_blocked(snapshot(mirrored, comments), HEAD, "Retained mirror evidence")
        restored = snapshot(mirrored, mirrored["threads"])
        dismissed = review_snapshot(80, [CHANGE])
        events, audit = triage_round(dismissed, "R80F1", "dismissed")
        read_outcomes(dismissed, {120: (events, audit)})
        with self.subTest(missing="disposition"):
            self.assert_history_blocked(snapshot(dismissed, []), HEAD, "Retained closure evidence")
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(spec_findings, "audit_artifacts", return_value=audit):
            verified = snapshot(dismissed, [], events)
        self.assertTrue(verified["complete"])
        self.assertEqual(verified["verified_closures"], dismissed["verified_closures"])

        current = with_mirror(review_snapshot(81, [dict(CHANGE, id="F2")]), "F2")
        partial = snapshot(mirrored, mirrored["threads"])
        for env in ({}, dict(HEAD_SHA="d"*40, APPROVAL_HISTORY=HEAD)):
            code, summary = self.gate(restored, **env)
            self.assertEqual(code, 1, summary)
            self.assertIn("R80F1", summary)
            self.assertIn("#discussion_r500", summary)
            code, summary = self.gate(partial, **env)
            self.assertEqual(code, 1, summary)
            self.assertIn("sdd:re-review", summary)
            self.assertNotIn("restore original authenticated", summary)

    def test_lost_prior_closure_requires_restoration_but_never_passes_a_new_head(self):
        head = "e"*40
        pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                  head={"repo": {"id": 42}, "ref": "feature/login", "sha": head})
        for action in ("dismissed", "fixed"):
            prior = review_snapshot(81, [CHANGE])
            events, audit = triage_round(prior, "R81F1", action)
            read_outcomes(prior, {120: (events, audit)})
            record = persisted(prior)["outstanding_record"]
            self.assertEqual(record["closures"][0]["action"], action)
            request = dict(target=prior["target"], state="dispatched", request_id=prior["request_id"],
                           outstanding_record=record, open={})
            with self.subTest(action=action), \
                    patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", DEFAULT_BRANCH="main",
                               GITHUB_REPOSITORY="octo/example", GITHUB_SERVER_URL="https://github.com"), \
                    patch.object(spec_findings, "scheduling_record", return_value=(123, request)), \
                    patch.object(spec_findings, "_read_publications", return_value=([prior], [], [])), \
                    patch.object(sweep, "original_response", return_value=True), \
                    patch.object(spec_findings, "audit_artifacts", return_value=audit):
                self.assert_history_blocked(sweep.review_snapshot(pr, [], [], lambda _: True), head,
                                            "Retained closure evidence")
                restored = sweep.review_snapshot(pr, [], events, lambda _: True)
                self.assertFalse(restored["complete"])
                self.assertNotIn("dispositions", restored)
                for env in (dict(HEAD_SHA=head), dict(HEAD_SHA="d"*40, APPROVAL_HISTORY=head)):
                    code, summary = self.gate(restored, **env)
                    self.assertEqual(code, 1, summary)
                    self.assertIn(head, summary)
                    self.assertIn("sdd:re-review", summary)
                    self.assertNotIn("restore original authenticated", summary)

    def test_unreadable_covered_publication_requires_restoration_on_pr_and_queue(self):
        prior = persisted(review_snapshot(81, [CHANGE]))
        record = prior["outstanding_record"]
        attempt = dict(prior["attempt"], revision="a"*40)
        request = dict(target=prior["target"], state="dispatched", request_id=prior["request_id"],
                       outstanding_record=record, open=spec_findings.outstanding_open(record),
                       revision=attempt["revision"], run_id=1081, run_attempt=1)
        receipt = dict(prior["receipt"], attempt=attempt)
        manifest = {k: receipt[k] for k in ("target", "attempt", "sha256", "count", "mirrors")}
        review = prior["review"]
        review["body"] += ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                           "run: https://github.com/octo/example/actions/runs/1081 -->")
        origin = dict(id=1081, workflow_id=42, repository={"id": 42}, path=spec_findings.WORKFLOW)
        artifacts = [dict(name=f"sdd-{kind}-1081-1", expired=False) for kind in ("manifest", "receipt")]

        def snapshot(head, body, run):
            pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                      head={"repo": {"id": 42}, "ref": "feature/login", "sha": head})
            with patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", DEFAULT_BRANCH="main",
                            GITHUB_REPOSITORY="octo/example", GITHUB_SERVER_URL="https://github.com"), \
                    patch.object(spec_findings, "scheduling_record", return_value=(123, request)), \
                    patch.object(spec_findings, "entries", side_effect=[[dict(review, body=body)], [], artifacts]), \
                    patch.object(spec_findings, "api", side_effect=[{"id": 42}, run]), \
                    patch.object(spec_findings, "artifact", side_effect=[manifest, receipt]), \
                    patch.object(spec_findings, "verify_run"):
                return sweep.review_snapshot(pr, [], [], lambda _: False)

        for head in (HEAD, "e"*40):
            body = review["body"]
            for run in (subprocess.CalledProcessError(1, "gh"), dict(origin, repository=None)):
                with self.subTest(head=head, run=run):
                    self.assert_history_blocked(snapshot(head, body, run), head, "restore access")
            for damaged in (body.replace("```sdd-review-v1", "```bad"), 42):
                with self.subTest(head=head, body=type(damaged).__name__):
                    self.assert_history_blocked(snapshot(head, damaged, origin), head, "Retained publication")
            restored = snapshot(head, body, origin)
            self.assertEqual(restored["complete"], head == HEAD)
            for env in (dict(HEAD_SHA=head), dict(HEAD_SHA="d"*40, APPROVAL_HISTORY=head)):
                code, summary = self.gate(restored, **env)
                self.assertEqual(code, 1, summary)
                self.assertIn("R81F1" if head == HEAD else "sdd:re-review", summary)

    def test_lost_prior_history_requires_restoration_after_push_on_pr_and_queue(self):
        prior = persisted(review_snapshot(81, [CHANGE]))
        request = dict(target=prior["target"], state="dispatched", request_id=prior["request_id"],
                       outstanding_record=prior["outstanding_record"], open={"R81F1": spec_findings.change_digest(CHANGE)})
        head = "e"*40
        pr = dict(number=17, state="open", draft=False, labels=[], base={"repo": {"id": 42}},
                  head={"repo": {"id": 42}, "ref": "feature/login", "sha": head})
        review = prior["review"]
        review["body"] += ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                           "run: https://github.com/octo/example/actions/runs/1081 -->")
        origin = dict(id=1081, workflow_id=1081, repository={"id": 42}, path=spec_findings.WORKFLOW)
        for reviews in ([], [review]):
            with self.subTest(source_present=bool(reviews)), \
                    patch.dict(os.environ, GITHUB_REPOSITORY_ID="42", DEFAULT_BRANCH="main",
                               GITHUB_REPOSITORY="octo/example", GITHUB_SERVER_URL="https://github.com"), \
                    patch.object(spec_findings, "scheduling_record", return_value=(123, request)), \
                    patch.object(spec_findings, "api", return_value=origin), \
                    patch.object(spec_findings, "entries", side_effect=[
                        reviews, [], [{"name": "sdd-manifest-1081-1", "expired": False}]]):
                self.assert_history_blocked(sweep.review_snapshot(pr, [], [], lambda _: False), head)

    def assert_history_blocked(self, snapshot, head, reason="Cannot establish complete review history"):
        self.assertFalse(snapshot["complete"])
        self.assertNotIn("request_id", snapshot)
        for env in (dict(HEAD_SHA=head), dict(HEAD_SHA="d"*40, APPROVAL_HISTORY=head)):
            with self.subTest(env=env):
                code, summary = self.gate(snapshot, **env)
                self.assertEqual(code, 1, summary)
                self.assertIn(head, summary)
                self.assertIn(reason, summary)
                self.assertIn("restore original authenticated", summary)
                self.assertNotIn("sdd:re-review", summary)

    def test_pending_reservation_overrides_clean_review_and_names_cause_on_queue(self):
        snapshot = review_snapshot(80, [])
        snapshot.update(pending=True, request_id="a"*32)
        code, summary = self.gate(snapshot, APPROVAL_HISTORY=HEAD, HEAD_SHA="d"*40)
        self.assertEqual(code, 1, summary)
        self.assertIn("pending", summary)
        self.assertIn("a"*32, summary)
        self.assertIn(HEAD, summary)

    def test_clean_review_requires_current_persisted_coverage(self):
        clean = review_snapshot(81, [])
        previous = spec_findings.make_outstanding_record(clean["target"], clean["request_id"], None, {})
        for snapshot in (clean, dict(clean, outstanding_record=previous)):
            code, summary = self.gate(snapshot)
            self.assertEqual(code, 1)
            self.assertIn("persist", summary)
        self.assertEqual(self.gate(persisted(clean))[0], 0)

    def test_same_head_body_only_changes_replace_prior_green_with_two_blockers(self):
        code, summary = self.gate(persisted(review_snapshot(80, [])))
        self.assertEqual(code, 0, summary)
        self.assertIn("Passed", summary)
        self.assertIn("007-login", summary)

        findings = [
            {"id": "F1", "severity": "MAJOR", "intent": "change", "disposition": "open",
             "location": "FR-001", "rationale": "The login form omits the required error message."},
            {"id": "F2", "severity": "MAJOR", "intent": "change", "disposition": "open",
             "location": "FR-002", "rationale": "The success page omits the account name."},
        ]
        code, summary = self.gate(review_snapshot(81, findings))
        self.assertEqual(code, 1, f"Expected two body-only blockers, got:\n{summary}")
        self.assertIn("Failed", summary)
        header = summary.split("R81F", 1)[0]
        self.assertRegex(header, r"(?i)\b2 blockers\b")
        self.assertIn(HEAD[:7], header)
        for key in ("R81F1", "R81F2"):
            rows = [line for line in summary.splitlines() if key in line]
            self.assertEqual(len(rows), 1, summary)
            self.assertIn("triage", rows[0].lower())
            self.assertRegex(rows[0], r"(?i)\b(fix|apply)\b")
            self.assertIn(INDEX, rows[0])

    def test_effective_gate_replays_two_two_one_zero_and_independent_blockers(self):
        snapshot = review_snapshot(81, [dict(CHANGE, severity="MAJOR"), dict(CHANGE, id="F2", severity="MAJOR")])
        def check(count, **env):
            status, text = self.gate(snapshot, **env)
            self.assertEqual(status, int(count > 0), text)
            self.assertIn(f"{count} blocker", text)
            return text

        check(2)
        with_mirror(snapshot)
        snapshot["blocking_roots"] = [501]
        check(2, UNRESOLVED_THREADS="1")
        first = triage_round(snapshot, "R81F1", "fixed")
        audit = first[0][-1]["body"]
        thread = dict(id="T", isResolved=False, comments=[dict(databaseId=501), dict(
            author={"__typename": "Bot", "login": "github-actions"}, body=audit, databaseId=502)])
        read_outcomes(snapshot, {120: first}, threads=[thread])
        self.assertIn("E501", check(2, UNRESOLVED_THREADS="1"))
        thread["isResolved"] = True
        snapshot["blocking_roots"] = []
        self.assertIn("R81F2", check(1))
        second = triage_round(snapshot, "R81F2", "dismissed", run=121)
        read_outcomes(snapshot, {121: second, 120: first}, threads=[thread])
        self.assertEqual(self.gate(snapshot)[0], 1)
        snapshot = persisted(snapshot)
        text = check(0)
        self.assertIn("#issuecomment-400", text)
        self.assertIn("obsolete requirement", text)
        self.assertIn("#issuecomment-620", text)
        self.assertEqual(self.gate(snapshot, TRIAGE_RUNNING="true")[0], 1)
        read_outcomes(snapshot, {121: second, 120: first}, threads=[])
        check(1)

    def test_handoff_sets_needs_input_without_claiming_a_missing_thread(self):
        snapshot = review_snapshot(81, [CHANGE])
        read_outcomes(snapshot, {120: triage_round(snapshot, "R81F1", "escalated")})
        code, text = self.gate(snapshot, GITHUB_OUTPUT=str(self.root / "outputs"))
        self.assertEqual(code, 1)
        self.assertIn("needs_input=true", (self.root / "outputs").read_text())
        self.assertIn("#issuecomment-620", text)
        self.assertNotIn("unresolved review thread", text)

    def test_excluded_targets_keep_their_existing_checks(self):
        snapshot = review_snapshot(81, [CHANGE])
        for env in ({"IS_DRAFT": "true"}, {"EXEMPT": "true"}, {"AGENTIC_WORKFLOWS": "off"},
                    {"AGENTIC_WORKFLOWS": "ON"}, {"SDD_SPEC_FINDINGS": ""}, {"SDD_SPEC_FINDINGS": "off"},
                    {"SDD_SPEC_FINDINGS": "ON"}, {"SDD_SPEC_FINDINGS": "on "}):
            with self.subTest(env=env):
                code, summary = self.gate(snapshot, **env)
                self.assertEqual(code, 0, summary)
                self.assertNotIn("R81F1", summary)
        self.assertEqual(self.gate({"same_repo": False})[0], 0)
        self.assertEqual(self.gate({"same_repo": False}, UNRESOLVED_THREADS="1")[0], 1)
        self.assertEqual(self.gate(snapshot, EXEMPT="true", TRIAGE_RUNNING="true")[0], 1)
        (self.root / "paths").write_text("docs/process.md\n", encoding="utf-8")
        self.assertEqual(self.gate(snapshot)[0], 0)

    def test_verified_mirror_counts_once_but_unrelated_thread_and_lock_still_block(self):
        snapshot = with_mirror(review_snapshot(81, [CHANGE, dict(CHANGE, id="F2")]))
        snapshot["blocking_roots"] = [501]
        code, summary = self.gate(snapshot, UNRESOLVED_THREADS="1")
        self.assertEqual(code, 1, summary)
        self.assertIn("2 blockers", summary)
        snapshot["blocking_roots"].append(503)
        snapshot["escalated_roots"] = [501]
        code, summary = self.gate(snapshot, UNRESOLVED_THREADS="2", ESCALATED_THREADS="1")
        self.assertEqual(code, 1, summary)
        self.assertIn("3 blockers", summary)
        self.assertIn("#discussion_r503", summary)
        self.assertIn("Maintainer", next(row for row in summary.splitlines() if "R81F1" in row))
        self.assertEqual(self.gate(review_snapshot(82, []), TRIAGE_RUNNING="true")[0], 1)

    def test_ready_assessment_needs_its_own_clean_review(self):
        feature = ".specify/assessments/007-login"
        ledger = self.root / ".specify/extensions/agentic/scripts/python/gates.py"
        for command, args in [
            ("init", ["--kind", "assess"]),
            ("set", ["intake=done", "research=done", "define=done", "shape=done", "decide=done",
                     "verdict=go", "approval=approved", "approved_by=octocat", "awaiting=none"]),
        ]:
            subprocess.run([sys.executable, ledger, command, "--feature-dir", feature, *args],
                           cwd=self.root, check=True, capture_output=True)
        (self.root / feature / "decision.md").write_text("- **Verdict**: go\n", encoding="utf-8")
        (self.root / "paths").write_text(f"{feature}/decision.md\n", encoding="utf-8")
        code, summary = self.gate(persisted(review_snapshot(80, [])), PR_BODY="Refs #7")
        self.assertEqual(code, 0, summary)
        code, summary = self.gate(review_snapshot(81, [CHANGE]), PR_BODY="Refs #7")
        self.assertEqual(code, 1, summary)
        self.assertIn("R81F1", summary)

    def test_minor_advice_is_visible_but_every_change_blocks(self):
        code, summary = self.gate(persisted(review_snapshot(80, [ADVICE])))
        self.assertEqual(code, 0, summary)
        self.assertIn("0 blockers", summary)
        self.assertIn("Consider shorter copy", summary)
        advice = persisted(review_snapshot(80, [ADVICE]))
        advice["blocking_roots"] = [501]
        code, summary = self.gate(advice, UNRESOLVED_THREADS="1")
        self.assertEqual(code, 1)
        self.assertIn("E501", summary)
        for severity in ("MINOR", "BLOCKING"):
            with self.subTest(severity=severity):
                code, summary = self.gate(review_snapshot(81, [ADVICE, dict(CHANGE, severity=severity)]))
                self.assertEqual(code, 1, summary)
                self.assertIn("1 blocker", summary)
                self.assertLess(summary.index("R81F1"), summary.index("R81F2"))
                self.assertIn("Consider shorter copy", summary)

    def test_missing_truncated_or_ambiguous_evidence_is_not_an_empty_review(self):
        clean = review_snapshot(80, [])
        body = clean["review"]["body"]
        for invalid in (body[:-3], body + "\n" + body, body.replace("\n\n", " "),
                        body.replace("Conformant", "Changes requested"),
                        body.replace('"count":0', '"count":1,"count":0'), body.replace('"findings":[]', '"other":[]')):
            with self.subTest(body=invalid):
                snapshot = dict(clean, review=dict(clean["review"], body=invalid))
                code, summary = self.gate(snapshot)
                self.assertEqual(code, 1, summary)
                self.assertIn("sdd:re-review", summary)
        for raw in ("{", "[]", '{"same_repo":true,"same_repo":false}', '{"same_repo":"false"}', "{}"):
            with self.subTest(raw=raw):
                self.assertEqual(self.gate(raw)[0], 1)
        self.assertEqual(self.gate(clean, SPEC_REVIEW_SNAPSHOT="missing.json")[0], 1)
        code, summary = self.gate(review_snapshot(81, [], verdict="changes-requested"))
        self.assertEqual(code, 1, summary)
        self.assertIn("sdd:re-review", summary)
        self.assertIn(HEAD, summary)

    def test_clean_review_is_bound_to_the_full_target(self):
        clean = review_snapshot(80, [])
        for env in ({"GITHUB_REPOSITORY_ID": "43"}, {"PR": "18"}, {"GITHUB_HEAD_REF": "different"},
                    {"HEAD_SHA": HEAD[:-1] + "b"}, {"HEAD_SHA": HEAD[:7]}):
            with self.subTest(env=env):
                code, summary = self.gate(clean, **env)
                self.assertEqual(code, 1, summary)
                self.assertIn("sdd:re-review", summary)

    def test_hostile_text_and_index_do_not_become_commands_or_links(self):
        snapshot = review_snapshot(81, [dict(CHANGE, location="`@all`\n::error::bad",
                                             rationale="[go](https://bad.invalid) <b>bad</b>")])
        snapshot["index_url"] = INDEX + ")\n::warning::bad"
        code, summary = self.gate(snapshot)
        self.assertEqual(code, 1, summary)
        self.assertIn("R81F1", summary)
        self.assertIn("sdd:re-triage", summary)
        for text in ("@all", "::error::", "::warning::", "[go](", "<b>"):
            self.assertNotIn(text, summary)
