"""Offline replay of the required SDD gates check for body-only spec findings."""

import hashlib
import io
import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tooling.ci import spec_findings

ROOT = Path(__file__).resolve().parents[2]
HEAD = "4540a39" + "a" * 33
PR_URL = "https://github.com/octo/example/pull/17"
INDEX = f"{PR_URL}#issuecomment-900"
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


def with_mirror(snapshot, key="F1", root=501):
    comment = {"id": root, "pull_request_review_id": snapshot["review"]["id"],
               "user": {"login": "github-actions[bot]"}, "body": f"{key}: Show the missing message.",
               "path": "login.py", "line": 8, "side": "RIGHT"}
    snapshot["threads"].append(comment)
    snapshot["receipt"]["mirrors"][key] = {"root": root, "sha256": spec_findings.mirror_digest(comment)}
    return snapshot


class HistoryTest(unittest.TestCase):
    def evaluate(self, snapshot):
        return spec_findings.evaluate(json.dumps(snapshot), repository_id="42", pr="17", head=HEAD,
                                      branch="feature/login", pr_url=PR_URL)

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

    def test_overflow_is_body_only_and_artifacts_contain_no_review_text(self):
        manifest = self.manifest()
        receipt = self.finish(manifest)
        self.assertEqual(receipt["mirrors"], self.source["receipt"]["mirrors"])
        self.assertEqual(receipt["count"], 32)
        self.assertEqual(receipt["review_id"], 81)
        self.assertNotIn(CHANGE["rationale"], json.dumps([manifest, receipt]))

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
                              GITHUB_SERVER_URL="https://github.com", DEFAULT_BRANCH="main")
        self.env.start()
        self.addCleanup(self.env.stop)
        self.pr = {"number": 17, "state": "open", "draft": False, "labels": [],
                   "base": {"repo": {"id": 42}}, "head": {"sha": HEAD, "ref": "feature/login", "repo": {"id": 42}}}
        self.request = {"request_id": "request-81", "target": spec_findings.live_target(self.pr, 42),
                        "open": {}, "revision": "a" * 40, "state": "dispatched", "run_id": 1081, "run_attempt": 1}
        self.reviews, self.comments, self.artifacts = [], [], {}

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

    def collect(self):
        def pages(path, key=""):
            if path == "pulls/17/reviews":
                return self.reviews
            if path == "pulls/17/comments":
                return self.comments
            if path.startswith("actions/runs/") and key == "artifacts":
                return [{"name": f"sdd-{kind}-{run}-1"} for run, kind in self.artifacts]
            self.fail(path)

        with patch.object(spec_findings, "entries", side_effect=pages), \
                patch.object(spec_findings, "reservation", return_value=self.request), \
                patch.object(spec_findings, "verify_run") as verify, \
                patch.object(spec_findings, "artifact", side_effect=lambda r, n, k, a: self.artifacts[r, k]):
            result = spec_findings.collect(self.pr)
            self.assertTrue(verify.called)
            return result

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

    def test_squash_queue_binds_active_entry_and_exact_ref_not_parentage(self):
        queue = spec_findings.queue_target(self.target, "main", self.entry, self.refs)
        self.assertEqual(queue["head"], HEAD)
        self.assertEqual(queue["queue_sha"], self.queued)
        self.assertEqual(queue["queue_ref"], self.ref)
        self.assertIsNone(spec_findings.queue_target(self.target, "main", None, []))
        for entry, refs in ((None, self.refs), (self.entry, []), (self.entry, self.refs * 2),
                            (dict(self.entry, headCommit={"oid": "e"*40}), self.refs),
                            (dict(self.entry, pullRequest={"number": 18, "headRefOid": HEAD}), self.refs),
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
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                os.environ, RUNNER_TEMP=tmp, PR="17", HEAD_SHA=self.queued, QUEUE_REF="refs/heads/"+self.ref,
                GITHUB_RUN_ID="92", GITHUB_RUN_ATTEMPT="2", GITHUB_REPOSITORY_ID="42",
                SPEC_REVIEW_SNAPSHOT=str(Path(tmp, "snapshot.json"))), \
                patch.object(spec_findings, "active_queue", return_value=queue), \
                patch.object(spec_findings, "reservation", return_value=self.request), \
                patch.object(spec_findings, "api", side_effect={"actions/runs/92": run, "pulls/17": pr}.__getitem__):
            Path(tmp, "pr.json").write_text(json.dumps(pr))
            path = Path(tmp, "snapshot.json")
            path.write_text(json.dumps(snapshot))
            spec_findings.gate_stamp(final=False)
            stamp = json.loads(Path(tmp, "evaluation.json").read_bytes())
            self.assertEqual(stamp["target"], queue)
            self.assertNotIn("review", stamp)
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
            "AGENTIC_WORKFLOWS": "on", "UNRESOLVED_THREADS": "0", "ESCALATED_THREADS": "0",
            "TRIAGE_RUNNING": "false", "CHANGED_FILES": "paths", "SPEC_REVIEW_SNAPSHOT": "review.json",
            "GITHUB_STEP_SUMMARY": str(summary),
            **env_overrides,
        }
        result = subprocess.run([sys.executable, ROOT / "tooling/ci/sdd_gates.py"], cwd=self.root,
                                env=env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.stderr, "")
        return result.returncode, summary.read_text(encoding="utf-8")

    def test_pending_reservation_overrides_clean_review_and_names_cause_on_queue(self):
        snapshot = review_snapshot(80, [])
        snapshot.update(pending=True, request_id="a"*32)
        code, summary = self.gate(snapshot, APPROVAL_HISTORY=HEAD, HEAD_SHA="d"*40)
        self.assertEqual(code, 1, summary)
        self.assertIn("pending", summary)
        self.assertIn("a"*32, summary)
        self.assertIn(HEAD, summary)

    def test_same_head_body_only_changes_replace_prior_green_with_two_blockers(self):
        code, summary = self.gate(review_snapshot(80, []))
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

    def test_excluded_targets_keep_their_existing_checks(self):
        snapshot = review_snapshot(81, [CHANGE])
        for env in ({"IS_DRAFT": "true"}, {"EXEMPT": "true"}, {"AGENTIC_WORKFLOWS": "off"}):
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
        code, summary = self.gate(review_snapshot(80, []), PR_BODY="Refs #7")
        self.assertEqual(code, 0, summary)
        code, summary = self.gate(review_snapshot(81, [CHANGE]), PR_BODY="Refs #7")
        self.assertEqual(code, 1, summary)
        self.assertIn("R81F1", summary)

    def test_minor_advice_is_visible_but_every_change_blocks(self):
        code, summary = self.gate(review_snapshot(80, [ADVICE]))
        self.assertEqual(code, 0, summary)
        self.assertIn("0 blockers", summary)
        self.assertIn("Consider shorter copy", summary)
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
