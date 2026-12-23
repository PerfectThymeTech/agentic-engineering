import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import auto_continue  # noqa: E402
import ci_recovery as recovery  # noqa: E402
import ci_recovery_github as github  # noqa: E402
import notify  # noqa: E402
import readiness  # noqa: E402
import readiness_github  # noqa: E402
import status_block  # noqa: E402
import triage_sweep  # noqa: E402


class PolicyTest(unittest.TestCase):
    SHA = "a" * 40

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / ".github/sdd-readiness.json"
        self.path.parent.mkdir()

    def read(self):
        return readiness.read_policy(self.root, checkout_sha=self.SHA, default_sha=self.SHA)

    def test_shipped_policy_is_automatic_at_the_trusted_revision(self):
        policy = readiness.read_policy(ROOT, checkout_sha=self.SHA, default_sha=self.SHA)
        self.assertEqual(policy.revision, self.SHA)
        self.assertEqual(policy.mode, "auto")
        self.assertTrue(policy.automatic)

    def test_manual_policy_forbids_automation(self):
        self.path.write_text('{"mode": "manual"}', encoding="utf-8")
        policy = self.read()
        self.assertEqual(policy.mode, "manual")
        self.assertFalse(policy.automatic)

    def test_rejects_stale_or_unknown_revision(self):
        self.path.write_text('{"mode":"auto"}', encoding="utf-8")
        for checkout, current in ((self.SHA, "b" * 40), ("", ""), ("main", "main"), (None, None)):
            with self.subTest(checkout=checkout), self.assertRaises(ValueError):
                readiness.read_policy(self.root, checkout_sha=checkout, default_sha=current)

    def test_missing_unreadable_or_redirected_policy_does_not_use_a_default(self):
        with self.assertRaises(ValueError):
            self.read()
        self.path.write_bytes(b"\xff")
        with self.assertRaises(ValueError):
            self.read()
        self.path.unlink()
        self.path.symlink_to(ROOT / ".github/sdd-readiness.json")
        with self.assertRaises(ValueError):
            self.read()
        self.path.unlink()
        self.path.parent.rmdir()
        self.path.parent.symlink_to(ROOT / ".github", target_is_directory=True)
        with self.assertRaises(ValueError):
            self.read()

    def test_rejects_malformed_unknown_or_ambiguous_policy(self):
        for text in ("", "{", "null", "[]", '"auto"', "{}", '{"mode":true}', '{"mode":["auto"]}',
                     '{"mode":"AUTO"}', '{"mode":"unknown"}', '{"mode":"auto","hold":false}',
                     '{"mode":"manual","mode":"auto"}', '{"mode":"auto"} trailing'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.path.write_text(text, encoding="utf-8")
                self.read()

    def test_hold_and_tracking_labels_are_registered_separately(self):
        labels = (ROOT / "tooling/repo/labels.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(readiness.HOLD_LABEL, "sdd:hold-ready")
        self.assertEqual(readiness.TRACKING_LABEL, "sdd:ready-tracked")
        for name in (readiness.HOLD_LABEL, readiness.TRACKING_LABEL):
            rows = [row for row in labels if row.startswith(name + "|")]
            self.assertEqual(len(rows), 1, name)
            self.assertRegex(rows[0], r"^[^|]+\|[0-9A-Fa-f]{6}\|[^|]{1,100}$")


REPO = "org/project"
HEAD, BASE = "a" * 40, "b" * 40
BRANCH = "copilot/feature"
GATES = """---
feature: 042-example
issue: 42
awaiting: none
clarify: passed
plan: done
tasks: done
analyze: passed
approval: approved
approved_by: owner
implement: done
converge: converged
---
"""


class DraftFixture(unittest.TestCase):
    def setUp(self):
        repo = {"id": 18, "full_name": REPO}
        self.pr = {
            "number": 7, "node_id": "PR_7", "state": "open", "draft": True, "title": "feat(example): Example",
            "created_at": "2026-12-10T09:00:00Z", "body": "Closes #42", "labels": [],
            "user": {"type": "User", "login": "author", "id": 33}, "changed_files": 2,
            "head": {"repo": repo.copy(), "ref": BRANCH, "sha": HEAD},
            "base": {"repo": repo.copy(), "ref": "main", "sha": BASE},
        }
        self.files = [{"filename": f"specs/042-example/{name}.md"} for name in ("gates", "tasks")]
        self.artifacts = {
            "pullRequest": {"headRefOid": HEAD, "closingIssuesReferences": {
                "totalCount": 1, "nodes": [{"number": 42, "repository": {"nameWithOwner": REPO}}]}},
            "gates": {"text": GATES, "isTruncated": False},
            "tasks": {"text": "- [X] T001 example\n", "isTruncated": False},
            "questions": {"text": "---\nstatus: answered\n---", "isTruncated": False},
        }
        self.agent = {
            "id": 55, "event": "dynamic", "path": auto_continue.AGENT_PATH, "head_branch": BRANCH,
            "head_sha": "c" * 40, "head_repository": repo, "pull_requests": [{"number": 7}],
            "created_at": "2026-12-10T10:00:00Z", "status": "completed", "conclusion": "success",
        }
        self.agents = [self.agent]
        self.triage = []
        self.comments = []
        self.timeline = []
        self.owners = [self.pr]
        self.issue_labels = [{"name": "sdd:feature"}]
        self.roles = {"author": "write", "owner": "maintain", "writer": "admin"}
        self.authority = {
            "viewer": {"databaseId": 81},
            "repository": {"databaseId": 18, "defaultBranchRef": {"name": "main", "target": {"oid": BASE}},
                           "pullRequest": {"id": "PR_7", "headRefOid": HEAD, "isDraft": True,
                                           "state": "OPEN", "viewerCanUpdate": True}},
        }
        self.api = github.GitHub(REPO, self.request, triage_sweep, relay=self.relay)
        self.enterContext(patch("notify.load_maintainers", return_value=["owner"]))

    def event(self, kind, *, login="owner", actor_id=41, actor_type="User"):
        item = {"event": kind, "id": 100 + len(self.timeline), "created_at": "2026-12-10T11:00:00Z",
                "actor": {"type": actor_type, "id": actor_id, "login": login}}
        if kind in ("labeled", "unlabeled"):
            item["label"] = {"name": readiness.HOLD_LABEL}
            self.pr["labels"] = [label for label in self.pr["labels"] if label != item["label"]]
            if kind == "labeled":
                self.pr["labels"].append(item["label"])
        elif kind in ("convert_to_draft", "converted_to_draft", "ready_for_review"):
            self.pr["draft"] = kind != "ready_for_review"
        self.timeline.append(item)
        return item

    def relay(self, args, *, timeout):
        if args == ["api", "user"]:
            return json.dumps({"type": "User", "login": "writer", "id": 81})
        self.assertEqual(args[:2], ["api", "graphql"])
        self.assertIn("viewerCanUpdate", args[3])
        self.assertNotIn("mutation", args[3])
        self.assertIn("pr=7", args)
        return json.dumps({"data": self.authority})

    def request(self, args, *, timeout):
        self.assertGreater(timeout, 0)
        if args[1] == "graphql":
            self.assertIn(f"gates={self.pr['head']['sha']}:specs/042-example/gates.md", args)
            return json.dumps({"data": {"repository": self.artifacts}})
        path = args[-1].removeprefix(f"repos/{REPO}/")
        if path == "pulls/7":
            return json.dumps(self.pr)
        if path.startswith("collaborators/"):
            login = path.split("/")[1]
            return json.dumps({"permission": self.roles[login], "user": {
                "login": login, "type": "User", "id": {"author": 33, "owner": 41, "writer": 81}[login]}})
        self.assertEqual(args[:3], ["api", "--paginate", "--slurp"])
        if path.startswith("actions/"):
            runs = self.triage if triage_sweep.TRIAGE_WORKFLOW in path else self.agents
            return json.dumps([{"total_count": len(runs), "workflow_runs": runs[:1]},
                               {"total_count": len(runs), "workflow_runs": runs[1:]}])
        rows = {"pulls/7/files": self.files, "issues/7/comments": self.comments,
                "issues/7/timeline": self.timeline, "pulls": self.owners,
                "issues/42/labels": self.issue_labels}[path.split("?")[0]]
        return json.dumps([rows[:1], rows[1:]])

    def read(self):
        return readiness_github.candidate(self.api, 7)

    def unreadable_labels(self, failure):
        request = self.api.gh

        def read(args, *, timeout):
            if args[-1].split("?")[0] == f"repos/{REPO}/issues/42/labels":
                if isinstance(failure, Exception):
                    raise failure
                return failure
            return request(args, timeout=timeout)

        return patch.object(self.api, "gh", read)


class CandidateTest(DraftFixture):
    def test_both_authors_and_session_before_final_push(self):
        result = self.read()
        self.assertEqual((result.head, result.base, result.agent_id), (HEAD, BASE, 55))
        self.assertEqual((result.node_id, result.issue, result.author_id, result.writer_id), ("PR_7", 42, 33, 81))
        self.pr["user"] = {"login": "Copilot", "type": "Bot", "id": 198982749}
        self.assertEqual(self.read().author_id, 198982749)
        self.pr["user"]["login"] = "copilot-swe-agent[bot]"
        self.assertEqual(self.read().author_id, 198982749)

    def test_eligible_request_accepts_features_and_bugs_but_not_ideas(self):
        for labels in (["sdd:feature"], ["bug"], ["bug", "sdd:triage"], ["sdd:feature", "bug"],
                       ["bug", "sdd:implement", "sdd:hold-ready"]):
            with self.subTest(labels=labels):
                self.assertTrue(readiness.eligible_request(labels))
        for labels in ([], ["sdd:triage"], ["enhancement"], ["assess:idea"], ["sdd:feature", "assess:idea"],
                       ["bug", "assess:idea"]):
            with self.subTest(labels=labels):
                self.assertFalse(readiness.eligible_request(labels))

    def test_feature_or_bug_issue_and_unique_directory_required(self):
        for labels in ([{"name": "bug"}], [{"name": "bug"}, {"name": "sdd:triage"}],
                       [{"name": "sdd:feature"}, {"name": "bug"}]):
            self.issue_labels = labels
            with self.subTest(labels=labels):
                self.assertEqual(self.read().issue, 42)
        for labels in ([], [{"name": "sdd:triage"}], [{"name": "sdd:feature"}, {"name": "assess:idea"}],
                       [{"name": "bug"}, {"name": "sdd:triage"}, {"name": "assess:idea"}]):
            self.issue_labels = labels
            with self.subTest(labels=labels), self.assertRaisesRegex(recovery.Ineligible, "eligible SDD request"):
                self.read()
        self.issue_labels = [{"name": "sdd:feature"}]
        self.files[1]["previous_filename"] = "specs/001-other/tasks.md"
        with self.assertRaises(recovery.Ineligible):
            self.read()

    def test_failed_or_incomplete_issue_label_read_is_not_an_eligibility_decision(self):
        self.issue_labels = [{"name": "bug"}]
        for failure in (subprocess.CalledProcessError(1, "gh"), "[]", '[[{"name": "bug"}]'):
            with self.subTest(failure=failure), self.unreadable_labels(failure), \
                    self.assertRaises(recovery.Ineligible) as caught:
                self.read()
            self.assertNotIn("eligible SDD request", str(caught.exception))

    def test_only_current_same_repository_feature_draft(self):
        for obj, changes in (
            (self.pr, {"state": "closed"}), (self.pr, {"draft": False}),
            (self.pr, {"labels": [{"name": "sdd:exempt"}]}), (self.pr["head"], {"ref": "feature/x"}),
            (self.pr["head"]["repo"], {"id": 44}), (self.pr["base"], {"ref": "release"}),
            (self.pr["base"], {"sha": "d" * 40}), (self.pr, {"changed_files": 3}),
            (self.artifacts["pullRequest"]["closingIssuesReferences"], {"totalCount": 2}),
            (self.artifacts["pullRequest"], {"headRefOid": BASE}),
            (self.artifacts["gates"], {"isTruncated": True}),
            (self.artifacts["gates"], {"text": GATES.replace("approval: approved", "approval: pending")}),
            (self.artifacts["gates"], {"text": GATES.replace("converged", "pending")}),
            (self.artifacts["tasks"], {"text": "- [ ] T001 incomplete"}),
            (self.artifacts["questions"], {"text": "---\nstatus: open\n---"}),
        ):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.read()

    def test_rechecks_identity_and_permissions(self):
        self.read()
        for obj, changes in (
            (self.pr["user"], {"type": "Bot", "login": "Copilot"}),
            (self.pr["user"], {"type": "Bot", "id": 198982749}),
            (self.roles, {"author": "read"}), (self.roles, {"writer": "read"}), (self.roles, {"owner": "read"}),
            (self.authority["viewer"], {"databaseId": 99}),
            (self.authority["repository"]["pullRequest"], {"viewerCanUpdate": False}),
            (self.authority["repository"]["pullRequest"], {"headRefOid": BASE}),
        ):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.read()
        self.api.blocked.add("writer")
        with self.assertRaises(recovery.Ineligible):
            self.read()
        self.api.relay = None
        with self.assertRaises(recovery.Ineligible):
            self.read()

    def test_only_attributable_completed_work(self):
        for changes in ({"head_repository": {"id": 44}}, {"pull_requests": [{"number": 8}]},
                        {"pull_requests": [{"number": 7}, {"number": 9}]},
                        {"path": "dynamic/other"}, {"status": "queued"}, {"status": "in_progress"}):
            with self.subTest(changes=changes), patch.dict(self.agent, changes), self.assertRaises(recovery.Ineligible):
                self.read()
        self.agent["pull_requests"] = []
        self.assertEqual(self.read().agent_id, 55)
        self.owners.append({"number": 9})
        with self.assertRaises(recovery.Ineligible):
            self.read()

    def test_later_page_activity_blocks_promotion(self):
        for rows, item in (
            (self.agents, dict(self.agent, id=56, status="in_progress")),
            (self.comments, {"body": "@copilot repair CI", "user": self.pr["user"],
                             "created_at": "2026-12-10T11:00:00Z"}),
            (self.timeline, {"event": "copilot_work_started", "created_at": "2026-12-10T11:00:00Z"}),
            (self.triage, {"status": "queued", "display_title": "Triage PR #7"}),
        ):
            original = rows.copy()
            if not rows:
                rows.append({"body": "", "event": "commented", "status": "completed"})
            rows.append(item)
            with self.subTest(item=item), self.assertRaises(recovery.Pending):
                self.read()
            rows[:] = original

    def test_incomplete_dynamic_pages_are_not_a_completed_session(self):
        with patch.object(self.api, "gh", side_effect=lambda args, timeout: (
                json.dumps([{"workflow_runs": self.agents, "total_count": 2}])
                if "event=dynamic" in args[-1] else self.request(args, timeout=timeout))):
            with self.assertRaises(recovery.Unavailable):
                self.read()


def gate_tree(sha, files=None):
    return {"sha": sha, "truncated": False, "tree": [
        {"path": path, "sha": blob, "type": "blob", "mode": "100644"} for path, blob in (files or {}).items()]}


class ChecksTest(unittest.TestCase):
    def setUp(self):
        self.api = github.GitHub(REPO, self.request, triage_sweep)
        self.draft = readiness_github.Candidate(18, 7, BRANCH, HEAD, BASE, "main", 42, "042-example",
                                               55, "owner", "PR_7", 33, 81)
        self.merge = "c" * 40
        self.pr = {"number": 7, "head": {"sha": HEAD}, "base": {"sha": BASE}, "merge_commit_sha": self.merge}
        self.commit = {"sha": self.merge, "parents": [{"sha": BASE}, {"sha": HEAD}]}
        self.required = [{"context": "SDD gates"}, {"context": "Project checks", "integration_id": 15368},
                         {"context": "Dependency review"}, {"context": "Harness checks"}]
        self.rules = [{"type": "required_status_checks", "parameters": {"required_status_checks": self.required}}]
        self.classic = {"contexts": []}
        self.branch = {"commit": {"sha": BASE}, "protection": {"required_status_checks": self.classic}}
        self.sources = {}
        self.trees = {}
        for path in (".github/workflows/sdd-gates.yml", ".github/workflows/ci.yml",
                     "tooling/ci", ".specify/extensions/agentic/scripts/python"):
            self.sources[path] = {"defaultBranchRef": {"target": {"oid": BASE}},
                                  "trusted": {"oid": "f" * 40, "text": "name: Verified", "isTruncated": False},
                                  "head": {"oid": "f" * 40}, "source": {"oid": "f" * 40}}
        self.registered = {}
        self.runs = {}
        self.jobs = {}
        for workflow, filename, names in (
            (10, "sdd-gates.yml", {"SDD gates": "Evaluate gates"}),
            (20, "ci.yml", {"Project checks": "Build and test", "Harness checks": "Unit tests",
                            "Dependency review": "Review dependency changes"}),
        ):
            path = ".github/workflows/" + filename
            self.registered[filename] = {"id": workflow, "state": "active", "path": path}
            link = {"number": 7, "head": {"sha": HEAD, "ref": BRANCH}, "base": {"sha": BASE, "ref": "main"}}
            run_id = workflow + 1
            self.runs[workflow] = [{
                "id": run_id, "run_number": 4, "run_attempt": 2, "workflow_id": workflow, "path": path,
                "event": "pull_request", "head_sha": HEAD, "head_branch": BRANCH, "pull_requests": [link],
                "repository": {"id": 18}, "head_repository": {"id": 18}, "check_suite_id": workflow + 2,
                "status": "completed", "conclusion": "success",
            }]
            self.jobs[run_id] = [
                {"id": workflow * 10 + i, "name": job, "status": "completed", "conclusion": "success",
                 "run_id": run_id, "run_attempt": 2, "head_sha": HEAD, "runner_id": 100,
                 "steps": [{"name": step, "status": "completed", "conclusion": "success"}]}
                for i, (job, step) in enumerate(names.items())]
        self.jobs[11][0]["steps"].append({"name": "Refresh the status block", "status": "completed",
                                          "conclusion": "failure"})

    def request(self, args, *, timeout):
        self.assertNotIn("--method", args)
        if args[1] == "graphql":
            path = next(arg.split(":", 1)[1] for arg in args if arg.startswith(f"trusted={BASE}:"))
            self.assertIn(f"head={HEAD}:{path}", args)
            self.assertIn(f"source={self.merge}:{path}", args)
            return json.dumps({"data": {"repository": self.sources[path]}})
        path = args[-1].removeprefix(f"repos/{REPO}/")
        if path.startswith("git/trees/"):
            self.assertTrue(path.endswith("?recursive=1"))
            return json.dumps(self.trees[path.split("/")[2].split("?")[0]])
        if path.startswith("rules/branches/main?"):
            return json.dumps([self.rules])
        if path.startswith("actions/workflows/"):
            if "/runs?" not in path:
                return json.dumps(self.registered[path.split("/")[-1]])
            self.assertIn("head_sha=" + HEAD, path)
            rows = self.runs[int(path.split("/")[2])]
            key = "workflow_runs"
        elif path.startswith("actions/runs/"):
            run_id = int(path.split("/")[2])
            self.assertIn(f"actions/runs/{run_id}/attempts/2/jobs?", path)
            rows = self.jobs[run_id]
            key = "jobs"
        else:
            return json.dumps({"branches/main": self.branch, "pulls/7": self.pr,
                               f"git/commits/{self.merge}": self.commit}[path])
        self.assertEqual(args[:3], ["api", "--paginate", "--slurp"])
        return json.dumps([{"total_count": len(rows), key: page} for page in (rows[:1], rows[1:])])

    def read(self):
        return readiness_github.mandatory_checks(self.api, self.draft)

    def test_exact_head_and_latest_attempt_for_all_mandatory_jobs(self):
        self.runs[20].insert(0, dict(self.runs[20][0], id=9, run_number=3, conclusion="failure"))
        checks = {check.name: check for check in self.read()}
        self.assertEqual(set(checks), {rule["context"] for rule in self.required})
        gate = checks["SDD gates"]
        self.assertEqual((gate.workflow_id, gate.run_id, gate.attempt, gate.job_id), (10, 11, 2, 100))
        self.assertEqual((gate.head, gate.base, gate.number), (HEAD, BASE, 7))

    def test_live_inventory_excludes_advisory_and_post_ready_work_but_always_requires_gates(self):
        self.required[:] = [{"context": "Project checks"}]
        self.jobs[21][1]["conclusion"] = "failure"
        self.jobs[21].append({"name": "Post-ready validation", "status": "queued"})
        self.runs[20][0]["conclusion"] = "failure"
        self.assertEqual({c.name for c in self.read()}, {"SDD gates", "Project checks"})
        self.runs[20][0].update(status="in_progress", conclusion=None)
        self.assertEqual({c.name for c in self.read()}, {"SDD gates", "Project checks"})
        self.runs[10].clear()
        with self.assertRaises(recovery.Pending):
            self.read()

    def test_rejects_unknown_required_checks_and_untrusted_sources(self):
        for obj, changes in (
            (self.required[1], {"integration_id": 123}), (self.required[1], {"context": "Other"}),
            (self.classic, {"contexts": ["Unmapped"], "checks": [{"context": "Unmapped"}]}),
            (self.branch["commit"], {"sha": HEAD}), (self.commit["parents"][0], {"sha": HEAD}),
            (self.registered["ci.yml"], {"state": "disabled_manually"}),
            (self.registered["sdd-gates.yml"], {"path": ".github/workflows/other.yml"}),
            (self.sources["tooling/ci"]["source"], {"oid": HEAD}),
            (self.sources[".specify/extensions/agentic/scripts/python"]["head"], {"oid": HEAD}),
            (self.sources[".github/workflows/sdd-gates.yml"]["head"], {"oid": HEAD}),
            (self.sources[".github/workflows/ci.yml"]["source"], {"oid": HEAD}),
        ):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.read()

    def test_wrong_pr_revision_workflow_or_attempt_never_proves_success(self):
        run = self.runs[20][0]
        link = run["pull_requests"][0]
        job = self.jobs[21][0]
        for obj, changes in (
            (run, {"workflow_id": 33}), (run, {"event": "workflow_dispatch"}), (run, {"head_sha": self.merge}),
            (run, {"path": "other"}), (run, {"head_branch": "copilot/other"}), (run, {"status": "queued"}),
            (link, {"number": 8}), (link["head"], {"sha": BASE}), (link["base"], {"sha": HEAD}),
            (job, {"head_sha": self.merge}), (job, {"run_attempt": 1}), (job, {"run_id": 13}),
            (job, {"status": "in_progress"}), (job, {"conclusion": "skipped"}), (job, {"conclusion": "failure"}),
            (self.jobs[11][0]["steps"][0], {"conclusion": "skipped"}),
            (self.jobs[11][0]["steps"][1], {"conclusion": "skipped"}),
        ):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.read()

    def test_gate_changes_compare_head_and_merge_to_trusted_trees(self):
        root = ".specify/extensions/agentic/scripts/python"
        self.sources["tooling/ci"]["head"]["oid"] = HEAD
        self.sources["tooling/ci"]["source"]["oid"] = self.merge
        self.sources[root]["head"]["oid"] = HEAD
        trusted = "f" * 40
        self.trees = {
            trusted: gate_tree(trusted, {"same.py": HEAD, "old.py": HEAD, "nested/check.py": HEAD}),
            HEAD: gate_tree(HEAD, {"same.py": HEAD, "nested/check.py": BASE}),
            self.merge: gate_tree(self.merge, {"same.py": HEAD, "nested/check.py": BASE, "new.py": BASE}),
        }
        with self.assertRaises(readiness_github.GateScriptsChanged) as caught:
            self.read()
        self.assertEqual(caught.exception.scripts, (f"{root}/nested/check.py", f"{root}/old.py",
                                                    "tooling/ci/nested/check.py", "tooling/ci/new.py",
                                                    "tooling/ci/old.py"))

    def test_invalid_tree_id_is_not_proof_of_changed_scripts(self):
        for revision in ("trusted", "head", "source"):
            with self.subTest(revision=revision), patch.dict(self.sources["tooling/ci"][revision], oid="bad"):
                with self.assertRaises(recovery.Ineligible) as caught:
                    self.read()
                self.assertNotIsInstance(caught.exception, readiness_github.GateScriptsChanged)

    def test_incomplete_directory_does_not_hide_a_separate_verified_change(self):
        trusted = "f" * 40
        self.trees = {trusted: gate_tree(trusted), HEAD: gate_tree(HEAD, {"gate.py": BASE})}
        for changed, missing in (notify.GATE_DIRECTORIES, notify.GATE_DIRECTORIES[::-1]):
            with self.subTest(changed=changed), patch.dict(self.sources[changed]["head"], oid=HEAD), \
                    patch.dict(self.sources[missing], trusted=None):
                with self.assertRaises(readiness_github.GateScriptsChanged) as caught:
                    self.read()
                self.assertEqual(caught.exception.scripts, (f"{changed}/gate.py",))

    def test_unsafe_or_incomplete_enumeration_names_only_the_verified_directory(self):
        self.sources["tooling/ci"]["source"]["oid"] = HEAD
        trusted = "f" * 40
        self.trees[trusted] = gate_tree(trusted)
        for tree in (dict(gate_tree(HEAD), truncated=True), gate_tree(BASE), gate_tree(HEAD),
                     gate_tree(HEAD, {"added.py": "bad"}), gate_tree(HEAD, {"../escape": HEAD}),
                     gate_tree(HEAD, {"x" * 150: HEAD}), gate_tree(HEAD, {"bad`\n@copilot": HEAD})):
            self.trees[HEAD] = tree
            with self.subTest(tree=tree):
                with self.assertRaises(readiness_github.GateScriptsChanged) as caught:
                    self.read()
                self.assertEqual(caught.exception.scripts, ("tooling/ci/",))

    def test_overflow_is_bounded_sorted_and_round_trips(self):
        self.sources["tooling/ci"]["head"]["oid"] = HEAD
        trusted = "f" * 40
        self.trees = {trusted: gate_tree(trusted), HEAD: gate_tree(HEAD, {f"{i}.py": HEAD for i in reversed(range(7))})}
        with self.assertRaises(readiness_github.GateScriptsChanged) as caught:
            self.read()
        item = notify.Handoff(HEAD, "returned:7", "scripts", scripts=caught.exception.scripts)
        text = notify.handoff_body(item)
        self.assertIn("`tooling/ci/4.py`", text)
        self.assertNotIn("5.py", text)
        self.assertIn("…", text)
        self.assertEqual(notify.saved_handoff(text, HEAD, item.round_id, True), item)
        for bad in ("../bad.py", "outside/check.py", "tooling/ci/../bad.py", "tooling/ci/`@copilot`"):
            self.assertIsNone(notify.saved_handoff(text.replace("tooling/ci/0.py", bad), HEAD, item.round_id, True))

    def test_review_triggered_gates_run_counts_only_for_gates(self):
        self.runs[10][0]["event"] = "pull_request_review"
        self.assertEqual(next(c for c in self.read() if c.name == "SDD gates").run_id, 11)
        for changes in ({"head_sha": self.merge}, {"head_branch": "copilot/other"}, {"pull_requests": []}):
            with self.subTest(changes=changes), patch.dict(self.runs[10][0], changes), \
                    self.assertRaises(recovery.Ineligible):
                self.read()
        self.runs[10][0]["event"] = "workflow_dispatch"
        with self.assertRaises(recovery.Ineligible):
            self.read()
        self.runs[10][0]["event"] = "pull_request"
        self.runs[20][0]["event"] = "pull_request_review"
        with self.assertRaises(recovery.Ineligible):
            self.read()

    def test_missing_duplicate_or_superseded_job_is_not_proof(self):
        self.jobs[21].append(self.jobs[21][0])
        with self.assertRaises(recovery.Ineligible):
            self.read()
        self.jobs[21].pop()
        self.jobs[21].pop()
        with self.assertRaises(recovery.Pending):
            self.read()
        self.jobs[21].append(dict(self.jobs[21][0], name="Dependency review", id=222))
        self.runs[20].append(dict(self.runs[20][0], id=22, run_number=5, status="in_progress"))
        with self.assertRaises(recovery.Pending):
            self.read()

    def test_attempt_changes_while_reading_jobs(self):
        def rerun(args, *, timeout):
            if "attempts/2/jobs?" in args[-1]:
                self.runs[10][0]["run_attempt"] = 3
            return self.request(args, timeout=timeout)

        self.api.gh = rerun
        with self.assertRaises(recovery.Pending):
            self.read()

    def test_incomplete_job_pages_are_not_success(self):
        def truncated(args, *, timeout):
            if "attempts/2/jobs?" in args[-1]:
                return json.dumps([{"total_count": 2, "jobs": self.jobs[11]}])
            return self.request(args, timeout=timeout)

        self.api.gh = truncated
        with self.assertRaises(recovery.Unavailable):
            self.read()


class HoldHistoryTest(DraftFixture):
    def holds(self):
        return readiness_github.read_holds(self.api, self.pr)

    def test_creation_and_two_returns_on_one_head_have_distinct_rounds(self):
        initial = self.holds()
        self.assertTrue(initial.clear)
        self.assertEqual(initial.round_id, "created:PR_7:2026-12-10T09:00:00Z")
        self.assertIsNone(initial.return_event)
        self.event("ready_for_review")
        self.event("convert_to_draft")
        first = self.holds()
        self.assertEqual(first.round_id, "returned:101")
        self.assertEqual(first.return_event.actor_id, 41)
        self.assertTrue(first.return_held)
        self.event("ready_for_review", login="author", actor_id=33)
        released = self.holds()
        self.assertTrue(released.clear)
        self.assertEqual(released.round_id, first.round_id)
        self.assertEqual(released.ready_actor_id, 33)
        self.event("converted_to_draft", login="author", actor_id=33)
        second = self.holds()
        self.assertEqual(second.round_id, "returned:103")
        self.assertEqual(second.return_event.actor_id, 33)
        self.assertFalse(second.clear)
        self.assertIsNone(second.ready_actor_id)

    def test_maintainer_removal_only_releases_the_label_across_pushes(self):
        self.event("converted_to_draft")
        self.event("labeled")
        both = self.holds()
        self.assertTrue(both.label_held and both.return_held)
        self.event("unlabeled")
        self.pr["head"]["sha"] = "d" * 40
        self.event("head_ref_force_pushed")
        remaining = self.holds()
        self.assertEqual(remaining.round_id, both.round_id)
        self.assertFalse(remaining.label_held)
        self.assertTrue(remaining.return_held)
        self.assertFalse(remaining.clear)
        self.event("ready_for_review", login="service[bot]", actor_type="Bot", actor_id=65)
        self.assertTrue(self.holds().return_held)

    def test_human_readiness_cannot_clear_label(self):
        self.event("converted_to_draft")
        self.event("labeled")
        self.event("ready_for_review")
        holds = self.holds()
        self.assertFalse(holds.return_held)
        self.assertTrue(holds.label_held)
        self.assertFalse(holds.clear)

    def test_removal_needs_person_maintainer_and_current_write_access(self):
        initial = self.holds()
        self.event("labeled")
        self.assertTrue(self.holds().label_held)
        removal = self.event("unlabeled")
        for actor in ({"login": "author", "id": 33}, {"type": "Bot"}, {"id": 99}):
            with self.subTest(actor=actor), patch.dict(removal["actor"], actor):
                self.assertTrue(self.holds().label_held)
        with patch.dict(self.roles, owner="read"):
            self.assertTrue(self.holds().label_held)
        with patch.dict(removal, performed_via_github_app={"id": 10}):
            self.assertTrue(self.holds().label_held)
        released = self.holds()
        self.assertTrue(released.clear)
        self.assertEqual(released.round_id, initial.round_id)
        self.assertNotEqual(released.changes, initial.changes)

    def test_same_second_reordered_events_cannot_prove_release(self):
        self.event("labeled")
        self.event("unlabeled")["id"] = 90
        with self.assertRaises(recovery.Ineligible):
            self.holds()

    def test_ambiguous_readiness_does_not_release_a_return(self):
        self.event("converted_to_draft")
        self.event("ready_for_review", login="writer", actor_id=81)
        self.event("ready_for_review")
        with self.assertRaises(recovery.Ineligible):
            self.holds()

    def test_incomplete_or_conflicting_timeline_never_clears_a_draft(self):
        self.event("labeled")
        removal = self.event("unlabeled")
        for changes in ({"id": 100}, {"actor": None}, {"actor": {"type": "User", "login": "owner"}},
                        {"created_at": "2026-12-10T10:00:00Z"}, {"label": None}, {"event": None}):
            with self.subTest(changes=changes), patch.dict(removal, changes), self.assertRaises(recovery.Ineligible):
                self.holds()
        self.timeline.pop(0)
        with self.assertRaises(recovery.Ineligible):
            self.holds()
        self.timeline.clear()
        self.event("ready_for_review")
        self.pr["draft"] = True
        self.assertFalse(self.holds().clear)

    def test_unrelated_labels_and_commits_are_not_hold_changes(self):
        initial = self.holds()
        self.timeline.extend([{"event": "committed", "sha": HEAD},
                              {"event": "labeled", "label": {"name": readiness.TRACKING_LABEL}}])
        self.assertEqual(self.holds().changes, initial.changes)
        self.assertNotEqual(self.holds().history, initial.history)


class PromotionFixture(DraftFixture):
    def setUp(self):
        super().setUp()
        self.check_reader = self.enterContext(patch.object(readiness_github, "mandatory_checks"))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.policy = self.root / ".github/sdd-readiness.json"
        self.policy.parent.mkdir()
        self.reset_draft()

    def reset_draft(self):
        self.timeline.clear()
        self.pr["draft"] = True
        self.pr["head"]["sha"] = HEAD
        self.pr["labels"] = []
        self.holds = readiness.Holds(clear=True, round_id="created:PR_7", changes=())
        self.writes = []
        self.attempts = []
        self.after_reserve = lambda: None
        self.during_write = self.accept
        self.policy.write_text('{"mode":"auto"}', encoding="utf-8")
        self.checks = (readiness_github.Check("SDD gates", 7, HEAD, BASE, 10, ".github/workflows/sdd-gates.yml",
                                            "f" * 40, 11, 2, 100),)
        self.check_reader.reset_mock()
        self.check_reader.side_effect = lambda api, draft: self.checks

    def reserve(self, evidence):
        attempt = readiness_github.ReadyAttempt(evidence, "reserved")
        self.attempts.append(attempt)
        self.after_reserve()
        return attempt

    def promote(self, reserve=None):
        return readiness_github.promote(self.api, 7, root=self.root, checkout_sha=BASE,
                                        read_holds=lambda api, pr: self.holds, reserve=reserve or self.reserve)

    def promote_with_history(self):
        return readiness_github.promote(self.api, 7, root=self.root, checkout_sha=BASE, reserve=self.reserve)

    def relay(self, args, *, timeout):
        if args[:2] != ["api", "graphql"] or "mutation" not in args[3]:
            return super().relay(args, timeout=timeout)
        self.assertIn("markPullRequestReadyForReview", args[3])
        self.assertNotIn("PR_7", args[3])
        self.assertEqual(args[4:], ["-f", "id=PR_7"])
        self.writes.append(args)
        return self.during_write()

    def accept(self):
        self.pr["draft"] = False
        event = readiness.HoldEvent(99, "ready_for_review", "2026-12-10T11:00:00Z", 81, True)
        self.holds = replace(self.holds, ready_event=event)
        return json.dumps({"data": {"markPullRequestReadyForReview": {
            "pullRequest": {"id": "PR_7", "isDraft": False, "headRefOid": HEAD}}}})


class TrackingFixture(PromotionFixture):
    def setUp(self):
        super().setUp()
        self.edits = []
        self.calls = []
        self.bot = {"type": "Bot", "login": "github-actions[bot]"}
        self.editor = {"__typename": "Bot", "login": "github-actions"}
        self.store = readiness_github.ReadinessStore(self.api, 18, 7)

    def request(self, args, *, timeout):
        if args[1] == "graphql" and "userContentEdits" in args[3]:
            history = {"nodes": self.edits, "totalCount": len(self.edits), "pageInfo": {"hasNextPage": False}}
            return json.dumps({"data": {"node": {
                "fullDatabaseId": "90", "body": self.comments[0]["body"], "author": self.editor,
                "includesCreatedEdit": False, "userContentEdits": history}}})
        if "--method" not in args:
            return super().request(args, timeout=timeout)
        _, _, method, path, _, field = args
        self.calls.append((method, path.removeprefix(f"repos/{REPO}/")))
        if path.endswith("/labels"):
            self.assertEqual(field, f"labels[]={readiness.TRACKING_LABEL}")
            label = {"name": readiness.TRACKING_LABEL}
            self.pr["labels"].append(label)
            self.timeline.append({"event": "labeled", "label": label, "actor": self.bot, "id": 87,
                                  "created_at": "2026-12-10T10:30:00Z"})
            return json.dumps(self.pr["labels"])
        body = field.removeprefix("body=")
        if method == "POST":
            self.assertFalse(self.comments)
            self.comments.append({"id": 90, "node_id": "IC90", "user": self.bot,
                                  "created_at": "2026-12-10T10:31:00Z", "body": body})
        else:
            self.assertEqual(self.calls[-1], ("PATCH", "issues/comments/90"))
            self.comments[0]["body"] = body
            self.edits.insert(0, {"id": str(len(self.edits)), "editor": self.editor, "deletedAt": None,
                                  "editedAt": "2026-12-10T10:32:00Z"})
        return json.dumps(self.comments[0])

    def tracked(self):
        return readiness_github.promote_tracked(self.store, root=self.root, checkout_sha=BASE,
                                                run_id=123, run_attempt=2)


class TrackingTest(TrackingFixture):
    def test_optional_watches_preserve_legacy_bytes_and_validate_receipts(self):
        state = self.store.open()
        encoded = state.render().split(readiness.TRACKING_MARKER)[1].removesuffix(" -->")
        self.assertNotIn("watches", json.loads(base64.b64decode(encoded)))
        key = "a" * 64
        watch = readiness.Watch("b" * 64, 1, 501)
        bound = replace(state, watches={key: watch})
        self.assertEqual(readiness.Tracking.read(bound.render(), 18, 7, 87, 90, 1), bound)
        for watches in ({"bad": watch}, {key: replace(watch, history="bad")},
                        {key: replace(watch, attempt=True)}, {key: replace(watch, run_id=0)},
                        {key: watch, "c" * 64: watch}):
            with self.subTest(watches=watches), self.assertRaises(recovery.Ineligible):
                replace(state, watches=watches).render()

    def test_timeout_consumes_ready_call_before_any_new_eligibility_pass(self):
        def timeout():
            raise TimeoutError

        self.during_write = timeout
        self.check_reader.side_effect = [self.checks] * 3 + [recovery.Pending("rerun")]
        self.assertEqual(self.tracked().result, "uncertain")
        self.assertEqual(self.check_reader.call_count, 2)
        self.assertEqual([(a.ordinal, a.result) for a in self.store.existing().attempts], [(1, "uncertain")])
        self.check_reader.side_effect = lambda api, draft: self.checks
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertEqual(len(self.writes), 1)

    def test_label_first_one_comment_per_pr_and_notice_per_round(self):
        state = self.store.open()
        self.assertEqual(self.calls[:2], [("POST", "issues/7/labels"), ("POST", "issues/7/comments")])
        self.assertEqual((state.label_event, state.comment_id), (87, 90))
        initial = readiness_github.read_holds(self.api, self.pr).round_id
        self.store.notice(initial, "waiting")
        self.pr["head"]["sha"] = BASE
        self.store.notice(initial, "manual")
        self.store.notice(initial, "manual")
        self.event("converted_to_draft")
        self.store.notice("returned:101", "held")
        self.assertEqual(len(self.edits), 4)
        self.assertEqual(len(self.comments), 1)
        self.assertNotIn("waiting", self.comments[0]["body"])
        self.assertEqual(self.store.open().notices, {initial: "manual", "returned:101": "held"})

    def test_restart_after_label_or_deleted_record_never_initializes_again(self):
        self.request(["api", "--method", "POST", f"repos/{REPO}/issues/7/labels", "-f",
                      f"labels[]={readiness.TRACKING_LABEL}"], timeout=10)
        with self.assertRaises(recovery.Ineligible):
            self.store.open()
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.comments)

    def test_damaged_history_is_not_recreated(self):
        self.store.open()
        calls = self.calls.copy()
        for obj, changes in ((self.timeline[0], {"actor": {"login": "owner", "type": "User"}}),
                             (self.timeline[0], {"id": 88}), (self.pr, {"labels": []}),
                             (self.comments[0], {"id": 91}), (self.comments[0], {"user": {"type": "User"}}),
                             (self.comments[0], {"body": "edited"}), (self.edits[0], {"deletedAt": "now"}),
                             (self.edits[0], {"editor": {"login": "owner", "__typename": "User"}})):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.store.open()
        for items, extra in ((self.comments, [self.comments[0]]), (self.edits, [self.edits[0]]),
                             (self.timeline, [dict(self.timeline[0], event="unlabeled"), self.timeline[0]])):
            items.extend(extra)
            with self.assertRaises(recovery.Ineligible):
                self.store.open()
            del items[-len(extra):]
        self.comments.clear()
        with self.assertRaises(recovery.Ineligible):
            self.store.open()
        self.assertEqual(self.calls, calls)

    def test_fork_or_orphan_never_gets_a_write(self):
        with patch.dict(self.pr["head"]["repo"], id=22), self.assertRaises(recovery.Ineligible):
            self.store.open()
        self.comments.append({"body": readiness.TRACKING_MARKER, "user": self.bot})
        with self.assertRaises(recovery.Ineligible):
            self.store.open()
        self.assertFalse(self.calls)

    def test_reservation_readback_and_crash_consume_attempt(self):
        def crash():
            attempt, = self.store.open().attempts
            self.assertEqual((attempt.operation, attempt.head, attempt.run_id, attempt.run_attempt,
                              attempt.ordinal, attempt.result), ("ready", HEAD, 123, 2, 1, "reserved"))
            with self.assertRaises(recovery.Ineligible):
                self.tracked()
            raise RuntimeError("interrupted")

        self.during_write = crash
        with self.assertRaises(RuntimeError):
            self.tracked()
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertEqual(len(self.writes), 1)

    def test_failed_reservation_readback_blocks_write(self):
        def corrupt(args, *, timeout):
            result = self.request(args, timeout=timeout)
            if len(self.edits) == 2:
                self.comments[0]["body"] = "concurrent change"
            return result

        self.api.gh = corrupt
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertFalse(self.writes)

    def test_lost_success_and_later_conversion_never_repeat(self):
        def lost():
            self.event("ready_for_review", login="writer", actor_id=81)
            raise TimeoutError

        self.during_write = lost
        self.assertEqual(self.tracked().result, "confirmed")
        self.assertEqual(self.store.open().attempts[0].result, "confirmed")
        self.event("converted_to_draft")
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertEqual(len(self.writes), 1)

    def test_denial_never_retries(self):
        self.during_write = lambda: json.dumps({"errors": [{"type": "FORBIDDEN"}]})
        self.assertEqual(self.tracked().result, "denied")
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(self.store.open().attempts[0].result, "denied")

    def test_unrecognized_response_is_not_a_transient_timeout(self):
        self.during_write = lambda: "{}"
        self.assertEqual(self.tracked().result, "uncertain")
        self.assertEqual(len(self.writes), 1)

    def test_changed_checks_after_timeout_still_require_reconciliation(self):
        def timeout():
            self.checks = (replace(self.checks[0], attempt=3),)
            raise TimeoutError

        self.during_write = timeout
        self.assertEqual(self.tracked().result, "uncertain")
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(self.store.open().attempts[0].result, "uncertain")

    def test_dispatch_reservations_are_single_use_and_event_specific(self):
        initial = self.store.open()
        op = readiness.Reservation("returned:200", HEAD, "dispatch", 33, 1, ready_event=201)
        pending = self.store.update(initial, initial.reserve(op))
        with self.assertRaises(recovery.Ineligible):
            self.store.update(initial, initial.reserve(op))
        consumed = self.store.update(pending, pending.finish(op, "uncertain"))
        with self.assertRaises(recovery.Ineligible):
            consumed.reserve(replace(op, ordinal=2))
        with self.assertRaises(recovery.Ineligible):
            consumed.reserve(replace(op, ready_event=None)).render()
        next_round = replace(op, round_id="returned:202", ready_event=203)
        self.assertEqual(len(consumed.reserve(next_round).attempts), 2)

    def test_new_ready_reservation_requires_writer_and_history(self):
        state = self.store.open()
        op = readiness.Reservation("returned:200", HEAD, "ready", 33, 1)
        for invalid in (op, replace(op, writer=81), replace(op, history="f" * 64)):
            with self.assertRaises(recovery.Ineligible):
                state.reserve(invalid)

    def test_no_retry_after_timeout_even_with_unchanged_eligibility(self):
        def timeout():
            raise TimeoutError

        self.during_write = timeout
        self.assertEqual(self.tracked().result, "uncertain")
        with self.assertRaises(recovery.Ineligible):
            self.tracked()
        self.assertEqual(len(self.writes), 1)
        state = self.store.open()
        attempt, = state.attempts
        self.assertEqual((attempt.ordinal, attempt.result), (1, "uncertain"))
        with self.assertRaises(recovery.Ineligible):
            state.reserve(replace(attempt, result="reserved", ordinal=2))

    def test_disputed_revision_stays_blocked_even_when_ready(self):
        def race():
            self.event("ready_for_review", login="writer", actor_id=81)
            self.pr["head"]["sha"] = BASE
            return self.accept()

        self.during_write = race
        self.assertEqual(self.tracked().result, "disputed")
        with self.assertRaises(recovery.Ineligible):
            self.store.open().require_undisputed(HEAD)
        with self.assertRaises(recovery.Ineligible):
            self.store.open().require_undisputed(BASE)
        self.assertEqual(len(self.writes), 1)


class HandoffFixture(TrackingFixture):
    def setUp(self):
        super().setUp()
        self.timeline.append({"event": "committed", "sha": HEAD})
        self.ready = self.event("ready_for_review")
        self.reviews = []
        self.registered = {}
        self.runs = {}
        self.jobs = {}
        self.stamp = "2026-12-10T11:00:15Z"
        self.now = "2026-12-10T11:04:59Z"
        self.add_run(10, "dynamic/agents/copilot-pull-request-reviewer",
                     {"copilot-pull-request-reviewer": "Processing Request (Linux)"})
        self.add_run(20, ".github/workflows/sdd-spec-review.lock.yml", {"agent": "Execute GitHub Copilot CLI"})
        self.add_run(30, ".github/workflows/sdd-gates.yml", {"SDD gates": "Evaluate gates"})
        self.source = self.enterContext(patch.object(self.api, "_revision", return_value=(HEAD, BASE, "e" * 40, False)))

    def add_run(self, workflow, path, steps):
        run = workflow + 1
        self.registered[path.split("/")[-1]] = {"id": workflow, "path": path, "state": "active"}
        self.runs[run] = {
            "id": run, "workflow_id": workflow, "run_attempt": 2, "path": path, "head_sha": HEAD,
            "head_branch": BRANCH, "event": "dynamic" if workflow == 10 else "pull_request",
            "head_repository": {"id": 18}, "repository": {"id": 18}, "created_at": "2026-12-10T11:00:05Z",
            "run_started_at": "2026-12-10T11:00:06Z",
            "pull_requests": [{"number": 7, "head": {"sha": HEAD, "ref": BRANCH}}],
            "status": "completed", "conclusion": "failure",
        }
        self.jobs[run] = [
            {"id": run * 10 + i, "run_id": run, "run_attempt": 2, "head_sha": HEAD, "name": name,
             "status": "completed", "conclusion": "failure", "started_at": "2026-12-10T11:00:10Z",
             "steps": [{"name": step, "status": "completed", "conclusion": "failure", "started_at": self.stamp}]}
            for i, (name, step) in enumerate(steps.items())]

    def request(self, args, *, timeout):
        path = args[-1].removeprefix(f"repos/{REPO}/").split("?")[0]
        if path == "pulls/7/reviews":
            return json.dumps([self.reviews])
        if path.startswith("actions/workflows/") and not path.endswith("/runs"):
            return json.dumps(self.registered[path.split("/")[-1]])
        if path == "actions/runs":
            rows = [run for run in self.runs.values() if run["event"] == "dynamic"]
            key = "workflow_runs"
        elif path.startswith("actions/workflows/") and path.endswith("/runs"):
            rows = [run for run in self.runs.values() if run["workflow_id"] == int(path.split("/")[2])]
            key = "workflow_runs"
        elif path.startswith("actions/runs/"):
            run = int(path.split("/")[2])
            if not path.endswith("/jobs"):
                return json.dumps(self.runs[run])
            self.assertIn(f"/attempts/{self.runs[run]['run_attempt']}/jobs", path)
            rows, key = self.jobs[run], "jobs"
        else:
            return super().request(args, timeout=timeout)
        return json.dumps([{key: page, "total_count": len(rows)} for page in (rows[:1], rows[1:])])

    def read_event(self):
        return readiness_github.ready_handoff(self.store)

    def observe(self, **kwargs):
        return readiness_github.observe_starts(self.store, self.read_event(), now=self.now, **kwargs)


class StartTest(HandoffFixture):
    def validation(self):
        self.now = "2026-12-10T11:06:00Z"
        ci = readiness.Execution(self.read_event(), "ci", self.stamp, 41, 2, (410, 411, 412))
        return self.observe(ci=ci)[2]

    def test_review_gates_require_current_pr_workflow_attempt_and_job(self):
        gates = self.runs[31]
        gates["event"] = "pull_request_review"
        self.assertEqual(self.validation().state, "started")
        with patch.dict(gates, run_attempt=1), patch.dict(self.jobs[31][0], run_attempt=1):
            self.assertEqual(self.validation().state, "started")
        for changes in ({"workflow_id": 20}, {"path": ".github/workflows/other.yml"},
                        {"head_sha": BASE}, {"head_branch": "copilot/other"},
                        {"pull_requests": []}, {"pull_requests": [{"number": 8}]},
                        {"run_attempt": 3}, {"event": "push"}):
            with self.subTest(changes=changes), patch.dict(gates, changes):
                self.assertEqual(self.validation().state, "missing")
        self.jobs[31].clear()
        self.assertEqual(self.validation().state, "missing")

    def test_rerun_requires_current_attempt_to_start_after_ready_before_job(self):
        gates = self.runs[31]
        gates["created_at"] = "2026-12-10T10:30:00Z"
        for event in ("pull_request", "pull_request_review"):
            gates["event"] = event
            self.assertEqual(self.validation().state, "started")
            for started in (None, "2026-12-10T10:59:59Z", self.ready["created_at"], self.stamp):
                with self.subTest(event=event, started=started), patch.dict(gates, run_started_at=started):
                    self.assertEqual(self.validation().state, "missing")
            with patch.dict(gates, run_attempt=1), patch.dict(self.jobs[31][0], run_attempt=1):
                self.assertEqual(self.validation().state, "missing")

    def test_recovery_dispatch_requires_matching_load_step_and_current_ready_round(self):
        gates = self.runs[31]
        gates.update(event="workflow_dispatch", pull_requests=[])
        job = self.jobs[31][0]
        self.assertEqual(self.validation().state, "missing")
        receipt = {"name": "Load the pull request (run 31, PR 7)", "status": "completed", "conclusion": "success"}
        job["steps"].insert(0, receipt)
        row = self.validation()
        self.assertEqual(row.state, "started")
        self.assertEqual((row.proofs[1].run_id, row.proofs[1].attempt, row.proofs[1].jobs), (31, 2, (310,)))
        with patch.dict(gates, run_attempt=1), patch.dict(job, run_attempt=1):
            self.assertEqual(self.validation().state, "started")
        self.assertEqual(self.observe()[2].state, "missing", "gates cannot substitute for CI")
        for changes in ({"name": "Load the pull request (run 31, PR 8)"},
                        {"name": "Load the pull request (run 32, PR 7)"}, {"conclusion": "skipped"}):
            with self.subTest(changes=changes), patch.dict(receipt, changes):
                self.assertEqual(self.validation().state, "missing")
        with patch.dict(job, steps=[receipt, *job["steps"]]):
            self.assertEqual(self.validation().state, "missing")
        with patch.dict(job, run_id=32):
            self.assertEqual(self.validation().state, "missing")
        for changes in ({"pull_requests": [{"number": 8}]}, {"head_sha": BASE},
                        {"created_at": self.ready["created_at"]}, {"run_attempt": 3}):
            with self.subTest(changes=changes), patch.dict(gates, changes):
                self.assertEqual(self.validation().state, "missing")
        self.event("converted_to_draft")["created_at"] = "2026-12-10T11:00:04Z"
        self.event("ready_for_review")["created_at"] = "2026-12-10T11:00:05Z"
        self.assertEqual(self.validation().state, "missing")

    def test_gates_workflow_exposes_dispatch_input_on_the_loading_step(self):
        workflow = (ROOT / ".github/workflows/sdd-gates.yml").read_text(encoding="utf-8")
        name = next(line for line in workflow.splitlines() if "- name: Load the pull request" in line)
        self.assertIn("github.event_name == 'workflow_dispatch'", name)
        self.assertIn("format(' (run {0}, PR {1})', github.run_id, inputs.pr)", name)

    def test_completed_skip_is_immediate_and_only_affects_its_row(self):
        ci = readiness.Execution(self.read_event(), "ci", self.stamp, 41, 2, (410, 411, 412))
        for index, run in enumerate((11, 21, 31)):
            job = self.jobs[run][0]
            for target in (job, job["steps"][0]):
                with self.subTest(run=run, target=target["name"]), patch.dict(target, conclusion="skipped"):
                    expected = ["started"] * 3
                    expected[index] = "suppressed"
                    self.assertEqual([row.state for row in self.observe(ci=ci)], expected)
                    with patch.dict(job, run_attempt=1):
                        self.assertEqual(self.observe(ci=ci)[index].state, "pending")
            self.assertEqual(self.observe(ci=ci)[index].state, "started")

    def test_skip_from_superseded_attempt_is_not_suppression(self):
        def changed(args, *, timeout):
            if args[-1].endswith("actions/runs/21"):
                self.runs[21]["run_attempt"] = 3
            return self.request(args, timeout=timeout)

        self.api.gh = changed
        self.jobs[21][0]["conclusion"] = "skipped"
        self.assertEqual(self.observe()[1].state, "pending")

    def test_no_push_failed_execution_counts_but_not_success(self):
        event = self.read_event()
        self.assertEqual((event.head, event.event.id, event.event.actor_id), (HEAD, self.ready["id"], 41))
        starts = self.observe()
        self.assertEqual([row.state for row in starts], ["started", "started", "pending"])
        self.assertEqual(starts[0].proofs[0].attempt, 2)
        self.assertEqual(starts[1].proofs[0].started_at, self.stamp)
        item = status_block.start_notice(event, starts)
        text = status_block.notify.handoff_body(item)
        for fragment in ("Code review", "Spec review", "Full validation", "/actions/runs/11/job/110"):
            self.assertIn(fragment, text)
        self.assertNotIn("success", text.lower())
        self.store.notice(event.round_id, text)
        with patch.object(triage_sweep, "gh_text", self.request):
            self.assertEqual(status_block.tracked_notice(REPO, self.pr), item)

    def test_five_minute_clock_suppression_and_late_proof(self):
        self.runs.clear()
        self.pr["requested_reviewers"] = [{"login": "Copilot"}]
        self.assertEqual([s.state for s in self.observe()], ["pending"] * 3)
        self.registered["sdd-spec-review.lock.yml"]["state"] = "disabled_manually"
        rows = self.observe()
        self.assertEqual([s.state for s in rows], ["pending", "suppressed", "pending"])
        self.assertIn("sdd:re-review", status_block.notify.handoff_body(status_block.start_notice(self.read_event(), rows)))
        for self.now in ("2026-12-10T11:05:00Z", "2026-12-10T12:00:00Z"):
            rows = self.observe()
            self.assertEqual([s.state for s in rows], ["missing", "suppressed", "missing"])
        self.reviews.append({"id": 70, "commit_id": HEAD, "state": "COMMENTED", "submitted_at": self.now,
                             "user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}})
        late = self.observe()
        self.assertEqual(late[1:], rows[1:])
        self.assertEqual(late[0].proofs[0].review_id, 70)
        self.assertFalse(self.calls)

    def test_review_identity_commit_time_and_last_footer_required(self):
        self.runs.clear()
        review = {"id": 77, "user": self.bot, "submitted_at": self.stamp, "state": "CHANGES_REQUESTED",
                  "commit_id": HEAD, "body": "<!-- gh-aw-agentic-workflow: workflow_id: sdd-spec-review -->"}
        self.reviews.append(review)
        self.assertEqual(self.observe()[1].state, "started")
        for changes in ({"user": {"type": "User", "login": "Copilot"}}, {"commit_id": BASE},
                        {"submitted_at": "2026-12-10T10:59:59Z"}, {"state": "PENDING"},
                        {"body": review["body"] + "<!-- gh-aw-agentic-workflow: workflow_id: other -->"}):
            with self.subTest(changes=changes), patch.dict(review, changes):
                self.assertEqual([s.state for s in self.observe()], ["pending"] * 3)

    def test_no_starts_from_queued_skipped_prechecks_or_draft_runs(self):
        for run in (11, 21):
            job = self.jobs[run][0]
            for obj, changes in ((job, {"status": "queued"}), (job, {"conclusion": "skipped"}),
                                 (job["steps"][0], {"name": "Set up job"}), (job["steps"][0], {"conclusion": "skipped"}),
                                 (job, {"run_attempt": 1}), (self.runs[run], {"head_sha": BASE}),
                                 (self.runs[run], {"created_at": "2026-12-10T10:59:59Z"}),
                                 (self.runs[run], {"pull_requests": [{"number": 8}]})):
                with self.subTest(run=run, changes=changes), patch.dict(obj, changes):
                    self.assertNotEqual(self.observe()[0 if run == 11 else 1].state, "started")

    def test_validation_needs_same_event_ci_and_executing_ready_gates(self):
        event = self.read_event()
        ci = readiness.Execution(event, "ci", self.stamp, 41, 2, (410, 411, 412))
        self.assertEqual(self.observe(ci=ci)[2].state, "started")
        self.jobs[31][0]["steps"][0]["status"] = "queued"
        self.assertEqual(self.observe(ci=ci)[2].state, "pending")
        self.jobs[31][0]["steps"][0]["status"] = "completed"
        self.event("converted_to_draft")["created_at"] = "2026-12-10T11:01:00Z"
        self.event("ready_for_review")["created_at"] = "2026-12-10T11:02:00Z"
        self.assertEqual([s.state for s in self.observe(ci=ci)], ["pending"] * 3)

    def test_dispute_conversions_and_later_push_invalidate_proof(self):
        event = self.read_event()
        for changes in ({"draft": True}, {"head": dict(self.pr["head"], sha=BASE)}):
            with patch.dict(self.pr, changes), self.assertRaises(recovery.Ineligible):
                self.read_event()
        self.timeline.append({"event": "committed", "sha": HEAD})
        with self.assertRaises(recovery.Ineligible):
            self.read_event()
        self.timeline.pop()
        state = self.store.open()
        op = readiness.Reservation(event.round_id, HEAD, "ready", 7, 1, writer=81, history="f" * 64)
        self.store.update(state, state.reserve(op).finish(op, "disputed"))
        with self.assertRaises(recovery.Ineligible):
            self.observe()

    def test_late_push_during_timeline_read_invalidates_event(self):
        def changing(args, *, timeout):
            response = self.request(args, timeout=timeout)
            if "issues/7/timeline?" in args[-1] and not self.pr["draft"]:
                self.pr["head"]["sha"] = BASE
            return response

        with patch.object(self.store, "existing", return_value=None):
            self.api.gh = changing
            with self.assertRaises(recovery.Ineligible):
                self.read_event()

    def test_new_attempt_and_disabled_workflow_are_independent(self):
        def changing(args, *, timeout):
            if args[-1].endswith("actions/runs/11"):
                self.runs[11]["run_attempt"] = 3
            return self.request(args, timeout=timeout)

        self.api.gh = changing
        self.registered["sdd-gates.yml"]["state"] = "disabled_manually"
        rows = self.observe()
        self.assertEqual([s.state for s in rows], ["pending", "started", "suppressed"])
        event = self.read_event()
        notice = status_block.start_notice(event, rows)
        with self.assertRaises(ValueError):
            status_block.current_handoff(notice, readiness.Holds(True, event.round_id, (),
                                                                replace(event.event, id=700)))


class DispatchTest(HandoffFixture):
    def setUp(self):
        super().setUp()
        self.add_run(40, ".github/workflows/ci.yml", {
            "Harness checks": "Unit tests (gate ledger, SDD gates, action pins, agent rules)",
            "Dependency review": "Review dependency changes",
            "Project checks": "Build and test",
        })
        self.dispatched = dict(self.runs.pop(41), event="workflow_dispatch", pull_requests=[])
        self.dispatches = []
        self.receipt = {"workflow_run_id": 41}
        self.prs = [self.pr]
        self.handoff = self.read_event()

    def request(self, args, *, timeout):
        if args[-1].startswith(f"repos/{REPO}/commits/{HEAD}/pulls?"):
            return json.dumps([self.prs])
        if any(arg.endswith("/dispatches") for arg in args):
            self.assertIn(f"repos/{REPO}/actions/workflows/ci.yml/dispatches", args)
            self.assertIn("X-GitHub-Api-Version: 2026-03-10", args)
            self.assertIn(f"ref={BRANCH}", args)
            op = self.store.existing().attempts[-1]
            self.assertEqual((op.head, op.round_id, op.operation, op.ready_event, op.result),
                             (HEAD, self.handoff.round_id, "dispatch", self.ready["id"], "reserved"))
            self.dispatches.append(args)
            self.runs[41] = self.dispatched
            if isinstance(self.receipt, Exception):
                raise self.receipt
            return json.dumps(self.receipt)
        return super().request(args, timeout=timeout)

    def verify(self, supported=True):
        return readiness_github.full_validation(self.store, self.handoff, run_id=51, run_attempt=1,
                                                receipt_supported=supported)

    def test_receipt_bound_skipped_work_reports_recovery_without_redispatch(self):
        with patch.object(readiness_github, "datetime") as clock:
            clock.now.return_value.strftime.return_value = self.now
            for job in self.jobs[41]:
                for target in (job, job["steps"][0]):
                    with self.subTest(target=target["name"]), patch.dict(target, conclusion="skipped"):
                        item = readiness_github._starts(self.store, 51, 1)
                        self.assertEqual([s.state for s in item.starts], ["started", "started", "suppressed"])
                        self.assertIn("Reconcile manually", status_block.notify.handoff_body(item))
            with patch.dict(self.jobs[41][0], status="queued", conclusion=None):
                self.assertEqual(readiness_github._starts(self.store, 51, 1).starts[2].state, "pending")
            self.assertEqual(readiness_github._starts(self.store, 51, 1).starts[2].state, "started")
        self.assertEqual(len(self.dispatches), 1)

    def test_no_push_receipt_is_persisted_and_rechecked_without_redispatch(self):
        ci = self.verify()
        self.assertEqual((ci.run_id, ci.attempt, ci.jobs), (41, 2, (410, 411, 412)))
        self.assertEqual(self.store.existing().attempts[-1].workflow_run_id, 41)
        self.runs[99] = dict(self.dispatched, id=99, run_attempt=4)
        self.assertEqual(self.verify(), ci)
        self.assertEqual(len(self.dispatches), 1)
        rows = self.observe(ci=ci)
        self.assertEqual([row.state for row in rows], ["started"] * 3)
        text = status_block.notify.handoff_body(status_block.start_notice(self.handoff, rows))
        for link in ("41/job/410", "41/job/411", "41/job/412", "31/job/310"):
            self.assertIn(link, text)
        self.assertFalse(self.writes)

    def test_observation_only_reads_prior_receipt_without_reserving_or_dispatching(self):
        def observe():
            return readiness_github.full_validation(self.store, self.handoff, run_id=52, run_attempt=1,
                                                    receipt_supported=True, allow_dispatch=False)

        self.assertIsNone(observe())
        self.assertFalse(self.dispatches or self.calls)
        ci = self.verify()
        self.assertEqual(observe(), ci)
        self.assertEqual(len(self.dispatches), 1)

    def test_queued_or_completed_equivalent_run_prevents_dispatch_not_proof(self):
        for status in ("queued", "in_progress", "completed"):
            with self.subTest(status=status):
                self.runs[99] = dict(self.dispatched, id=99, status=status)
                self.assertIsNone(self.verify())
        self.assertFalse(self.dispatches)

    def test_draft_run_does_not_block_dispatch_but_post_ready_pr_run_does(self):
        prior = dict(self.dispatched, id=99, event="pull_request",
                     pull_requests=[{"number": 7, "head": self.pr["head"]}])
        self.runs[99] = prior
        self.assertIsNone(self.verify())
        self.assertFalse(self.dispatches)
        prior["created_at"] = "2026-12-10T10:59:59Z"
        self.assertEqual(self.verify().run_id, 41)

    def test_equivalent_run_appearing_during_reservation_stops_dispatch(self):
        def race(*args):
            if len(self.edits) >= 2:
                self.runs[99] = dict(self.dispatched, id=99, status="queued")
            return HEAD, BASE, "e" * 40, False

        self.source.side_effect = race
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertFalse(self.dispatches)

    def test_no_dispatch_when_capability_target_or_workflow_is_unverified(self):
        with self.assertRaises(recovery.Ineligible):
            self.verify(supported=False)
        self.prs.append(dict(self.pr, number=8))
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.prs.pop()
        for obj, changes in ((self.pr, {"draft": True}), (self.pr["head"], {"sha": BASE}),
                             (self.registered["ci.yml"], {"state": "disabled_manually"}),
                             (self.registered["ci.yml"], {"path": ".github/workflows/other.yml"})):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(recovery.Ineligible):
                self.verify()
        self.source.side_effect = recovery.Ineligible("Changed source")
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertFalse(self.dispatches)

    def test_ready_round_change_after_reservation_stops_dispatch(self):
        def race(*args):
            if len(self.edits) >= 2:
                self.event("converted_to_draft")
                self.event("ready_for_review")
            return HEAD, BASE, "e" * 40, False

        self.source.side_effect = race
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertFalse(self.dispatches)

    def test_dispute_cannot_dispatch(self):
        state = self.store.open()
        ready = readiness.Reservation(self.handoff.round_id, HEAD, "ready", 50, 1, writer=81, history="f" * 64)
        self.store.update(state, state.reserve(ready).finish(ready, "disputed"))
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertFalse(self.dispatches)

    def test_receipt_cannot_bind_to_two_rounds_or_be_an_invalid_id(self):
        self.verify()
        state = self.store.existing()
        prior = state.attempts[-1]
        for invalid in (True, "41", 0, -1, None):
            with self.subTest(invalid=invalid), self.assertRaises(recovery.Ineligible):
                replace(state, attempts=(replace(prior, workflow_run_id=invalid),)).render()
        other = replace(prior, round_id="returned:200", ready_event=201)
        with self.assertRaises(recovery.Ineligible):
            replace(state, attempts=(prior, other)).render()

    def test_lost_receipt_is_never_filled_from_competing_run(self):
        self.receipt = {}
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(self.store.existing().attempts[-1].result, "uncertain")
        self.runs[99] = dict(self.dispatched, id=99)
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(len(self.dispatches), 1)

    def test_timeout_consumes_reservation_even_when_no_run_is_visible(self):
        self.receipt = TimeoutError()
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.runs.pop(41)
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(len(self.dispatches), 1)

    def test_crash_before_receipt_persistence_does_not_repeat(self):
        self.receipt = RuntimeError("crash")
        with self.assertRaises(RuntimeError):
            self.verify()
        self.runs.pop(41)
        self.assertEqual(self.store.existing().attempts[-1].result, "reserved")
        self.assertEqual([row.state for row in self.observe()], ["started", "started", "pending"])
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(len(self.dispatches), 1)

    def test_failed_receipt_save_leaves_only_a_consumed_reservation(self):
        update = self.store.update

        def fail_save(previous, state):
            if state.attempts[-1].workflow_run_id:
                raise recovery.Unavailable("Write failed")
            return update(previous, state)

        with patch.object(self.store, "update", fail_save), self.assertRaises(recovery.Unavailable):
            self.verify()
        self.assertIsNone(self.store.existing().attempts[-1].workflow_run_id)
        with self.assertRaises(recovery.Ineligible) as error:
            self.verify()
        self.assertEqual(error.exception.stop, recovery.Stop.UNCERTAIN)
        self.assertEqual(len(self.dispatches), 1)

    def test_new_ready_event_during_job_read_cannot_publish_old_proof(self):
        def changed(args, *, timeout):
            result = self.request(args, timeout=timeout)
            if "runs/41/attempts/2/jobs" in args[-1]:
                self.event("converted_to_draft")
                self.event("ready_for_review")
            return result

        self.api.gh = changed
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(len(self.dispatches), 1)

    def test_wrong_receipt_run_or_pr_cannot_supply_a_start(self):
        self.verify()
        for changes in ({"id": 99}, {"workflow_id": 31}, {"event": "pull_request"}, {"head_sha": BASE},
                        {"head_branch": "other"}, {"repository": {"id": 19}}, {"pull_requests": [{"number": 8}]},
                        {"created_at": "2026-12-10T10:59:59Z"}, {"path": ".github/workflows/other.yml"}):
            with self.subTest(changes=changes), patch.dict(self.dispatched, changes), self.assertRaises(recovery.Ineligible):
                self.verify()
        self.prs.append(dict(self.pr, number=8))
        with self.assertRaises(recovery.Ineligible):
            self.verify()
        self.assertEqual(len(self.dispatches), 1)

    def test_receipt_alone_queued_skipped_mixed_or_superseded_jobs_do_not_count(self):
        with patch.dict(self.dispatched, status="queued", conclusion=None):
            self.assertIsNone(self.verify())
        with patch.dict(self.jobs[41][1], id=self.jobs[41][0]["id"]):
            self.assertIsNone(self.verify())
        for job in self.jobs[41]:
            for changes in ({"status": "queued"}, {"conclusion": "skipped"}, {"run_attempt": 1},
                            {"run_id": 99}, {"head_sha": BASE}, {"steps": []}):
                with self.subTest(changes=changes), patch.dict(job, changes):
                    self.assertIsNone(self.verify())
        self.jobs[41].clear()
        self.assertIsNone(self.verify())
        self.assertEqual(len(self.dispatches), 1)

    def test_changed_attempt_while_fetching_jobs_is_not_published(self):
        def changed(args, *, timeout):
            result = self.request(args, timeout=timeout)
            if "runs/41/attempts/2/jobs" in args[-1]:
                self.dispatched["run_attempt"] = 3
            return result

        self.api.gh = changed
        self.assertIsNone(self.verify())
        self.assertEqual(len(self.dispatches), 1)


class SweepFixture(TrackingFixture):
    def setUp(self):
        super().setUp()
        self.pr["body"] += f"\n{status_block.START}\n### SDD status\n\nGate details\n{status_block.END}"
        self.timeline.append({"event": "committed", "sha": HEAD})
        self.summary = StringIO()
        self.during_write = self.ready
        self.watches = []
        self.reviews = []

    def request(self, args, *, timeout):
        if args[1:4] == ["--method", "POST", f"repos/{REPO}/actions/workflows/sdd-triage-sweep.yml/dispatches"]:
            self.assertIn("ref=main", args)
            self.watches.append(dict(arg[7:].split("]=", 1) for arg in args if arg.startswith("inputs[")))
            return json.dumps({"workflow_run_id": 501})
        if args[1:4] == ["--method", "PATCH", f"repos/{REPO}/pulls/7"]:
            self.pr["body"] = args[-1].removeprefix("body=")
            return json.dumps(self.pr)
        if args[-1].startswith(f"repos/{REPO}/pulls/7/reviews?"):
            return json.dumps([self.reviews])
        if args[-1] == f"repos/{REPO}":
            return json.dumps({"id": 18, "default_branch": "main"})
        if args[-1] == f"repos/{REPO}/branches/main":
            return json.dumps({"commit": {"sha": BASE}})
        return super().request(args, timeout=timeout)

    def ready(self):
        self.event("ready_for_review", login="writer", actor_id=81)
        return self.accept()

    def sweep(self, checkout=BASE):
        readiness_github.sweep(self.api, 7, root=self.root, branch="main", checkout_sha=checkout,
                               run_id=12, run_attempt=1, summary=self.summary)

    def start_watch(self):
        self.store.open()
        self.agent.update(status="in_progress", conclusion=None, run_attempt=1)
        self.event("copilot_work_started")

    def finish_watch(self):
        self.agent.update(status="completed", conclusion="success", updated_at="2026-12-10T11:00:08Z")
        self.event("copilot_work_finished")["created_at"] = "2026-12-10T11:00:10Z"

    def observe(self, **changes):
        import readiness_wait

        inputs = self.watches[0]
        output = self.root / "output"
        output.unlink(missing_ok=True)
        env = dict(GITHUB_REPOSITORY=REPO, GITHUB_SERVER_URL="https://github.com", DEFAULT_BRANCH="main",
                   GITHUB_REF="refs/heads/main", GITHUB_SHA=BASE, CHECKOUT_SHA=BASE, GITHUB_RUN_ID="501",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_EVENT_NAME="workflow_dispatch", AGENTIC_WORKFLOWS="on",
                   GH_TOKEN="test", GITHUB_OUTPUT=str(output), PR=inputs["pr"], READINESS=inputs["readiness"])
        with patch.dict(os.environ, env | changes, clear=True), \
                patch.object(readiness_wait, "_transport", return_value=self.request):
            readiness_wait.main()
        return output.exists() and "idle=true" in output.read_text().splitlines()

    def resume_watch(self):
        inputs = self.watches[0]
        readiness_github.sweep(self.api, int(inputs["pr"]), root=self.root, branch="main", checkout_sha=BASE,
                               run_id=501, run_attempt=1, summary=self.summary, readiness_key=inputs["readiness"])


class SweepTest(SweepFixture):
    def setUp(self):
        super().setUp()
        self.ci = self.enterContext(patch.object(readiness_github, "full_validation", return_value=None))
        self.enterContext(patch.object(readiness_github, "_workflow_start", return_value=None))

    def late_finish(self):
        self.start_watch()

        def changed_sources(api, draft):
            trusted = "f" * 40
            trees = {trusted: gate_tree(trusted), HEAD: gate_tree(HEAD, {"readiness_github.py": BASE})}

            def request(args, *, timeout):
                if args[1] == "graphql":
                    head = HEAD if f"head={HEAD}:tooling/ci" in args else trusted
                    return json.dumps({"data": {"repository": {
                        "trusted": {"oid": trusted}, "head": {"oid": head}, "source": {"oid": trusted}}}})
                return json.dumps(trees[args[-1].split("/")[-1].split("?")[0]])

            with patch.object(api, "gh", request):
                readiness_github._gate_sources(api, draft, "c" * 40)
            return self.checks

        self.check_reader.side_effect = changed_sources
        self.sweep()
        for text in (self.pr["body"], self.comments[0]["body"]):
            self.assertIn("author activity", text)
        self.finish_watch()
        self.triage.append({"status": "completed", "pull_requests": [{"number": 8}]})
        self.check_reader.assert_not_called()

    def assert_manual_stop(self):
        self.assertTrue(self.pr["draft"])
        self.assertFalse(self.writes)
        self.ci.assert_not_called()
        self.assertEqual([c["id"] for c in self.comments], [90])
        with patch.object(triage_sweep, "gh_text", self.request):
            item = status_block.tracked_notice(REPO, self.pr)
        self.assertIsNotNone(item)
        refreshed = status_block.with_handoff(self.pr["body"], item)
        self.assertEqual(refreshed, self.pr["body"])
        for text in (refreshed, self.comments[0]["body"]):
            self.assertIn("Manual action required", text)
            self.assertIn("Maintainer:", text)
            self.assertNotIn("author activity", text)
            self.assertEqual(text.count("**Changed gate scripts:**"), 1)
            self.assertIn("\n\n**Changed gate scripts:** `tooling/ci/readiness_github.py`\n", text)

    def test_late_finish_manual_control(self):
        self.late_finish()
        self.sweep()
        self.assert_manual_stop()

    def test_hold_or_unverified_failure_supersedes_script_guidance(self):
        self.late_finish()
        self.sweep()
        self.event("labeled")
        with patch.object(triage_sweep, "gh_text", self.request):
            item = status_block.tracked_notice(REPO, self.pr)
        self.assertEqual((item.kind, item.scripts), ("hold", ()))
        self.assertNotIn("Changed gate scripts", status_block.with_handoff(self.pr["body"], item))
        self.sweep()
        self.event("unlabeled")
        self.check_reader.side_effect = recovery.Ineligible("Gate scripts differ from the trusted default branch")
        self.sweep()
        for text in (self.pr["body"], self.comments[0]["body"]):
            self.assertIn("mandatory checks or workflow sources", text)
            self.assertNotIn("Changed gate scripts", text)
        self.assertFalse(self.writes)

    def test_script_notice_denial_keeps_check_guidance_without_replacement(self):
        self.late_finish()
        with patch.object(readiness_github.ReadinessStore, "notice", side_effect=PermissionError("unsafe @copilot")):
            self.sweep()
        self.assertIn("**Changed gate scripts:** `tooling/ci/readiness_github.py`", self.summary.getvalue())
        self.assertNotIn("@copilot", self.summary.getvalue())
        self.assertEqual([c["id"] for c in self.comments], [90])
        self.assertFalse(self.writes)

    def test_late_finish_without_push_or_scheduled_sweep(self):
        self.late_finish()
        self.assertEqual(len(self.watches), 1, "missing targeted readiness recheck")
        self.assertEqual(self.watches[0]["pr"], "7")
        self.assertRegex(self.watches[0]["readiness"], r"^[a-f0-9]{64}$")
        self.assertTrue(self.observe())
        self.resume_watch()
        self.assert_manual_stop()
        self.assertEqual(len(self.watches), 1)

    def test_author_finishes_while_activity_notice_is_being_published(self):
        self.start_watch()

        def finish(args, *, timeout):
            response = self.request(args, timeout=timeout)
            if args[1:4] == ["--method", "PATCH", f"repos/{REPO}/pulls/7"]:
                self.finish_watch()
            return response

        with patch.object(self.api, "gh", finish):
            self.sweep()
        self.assertEqual(len(self.watches), 1)
        self.assertFalse(self.writes)
        with patch("time.sleep", side_effect=AssertionError("already idle")):
            self.assertTrue(self.observe())
        self.resume_watch()
        self.assertEqual(len(self.writes), 1)

    def test_author_session_starting_during_authority_read_arms_watch(self):
        self.store.open()

        def start(api, draft):
            self.agent.update(status="in_progress", conclusion=None, run_attempt=1)
            self.event("copilot_work_started")
            return self.checks

        self.check_reader.side_effect = start
        self.sweep()
        self.assertIn("author activity", self.pr["body"])
        self.assertEqual(len(self.watches), 1, "late author session left without a targeted recheck")
        self.assertFalse(self.writes)
        self.check_reader.side_effect = lambda api, draft: self.checks
        self.finish_watch()
        self.assertTrue(self.observe())
        self.resume_watch()
        self.assertEqual(len(self.writes), 1)

    def test_unattributed_activity_during_authority_read_arms_no_watch(self):
        self.store.open()

        def start(api, draft):
            self.triage.append({"status": "queued", "display_title": "Triage PR #7"})
            self.event("copilot_work_started")
            return self.checks

        self.check_reader.side_effect = start
        self.sweep()
        self.assertFalse(self.watches)
        self.assertFalse(self.writes)

    def idle_watch(self):
        self.start_watch()
        self.sweep()
        self.finish_watch()
        self.assertTrue(self.observe())

    def test_new_writer_or_triage_invalidates_observation_and_queued_return(self):
        self.idle_watch()
        before = self.store.existing(), self.pr["body"]
        for runs, writer in (
                (self.agents, dict(self.agent, id=56, status="in_progress", created_at="2026-12-10T11:00:11Z")),
                (self.triage, {"status": "queued", "display_title": "Triage PR #7"})):
            with self.subTest(writer=writer), patch("time.sleep", side_effect=AssertionError("stale wait")):
                runs.append(writer)
                self.assertFalse(self.observe())
                self.resume_watch()
                runs.pop()
                self.assertEqual((self.store.existing(), self.pr["body"]), before)
        self.check_reader.assert_not_called()
        self.assertFalse(self.writes)
        self.ci.assert_not_called()

    def test_closed_or_manually_advanced_draft_gets_no_delayed_prompt(self):
        self.idle_watch()
        before = self.calls.copy(), self.pr["body"]
        with patch.dict(self.pr, state="closed"):
            self.resume_watch()
        self.event("ready_for_review")
        self.resume_watch()
        self.assertEqual((self.calls, self.pr["body"]), before)
        self.assertFalse(self.writes)
        self.ci.assert_not_called()

    def test_late_return_preserves_current_hold_and_human_return_guidance(self):
        self.idle_watch()
        self.event("labeled")
        self.sweep()
        self.assertIn("sdd:hold-ready", self.pr["body"])
        held = self.store.existing(), self.pr["body"]
        self.resume_watch()
        self.assertEqual((self.store.existing(), self.pr["body"]), held)
        self.event("unlabeled")
        self.event("ready_for_review")
        self.event("convert_to_draft")
        self.event("labeled")
        self.event("unlabeled")
        self.sweep()
        before = self.store.existing()
        self.resume_watch()
        self.assertEqual(self.store.existing(), before)
        for text in (self.pr["body"], self.comments[0]["body"]):
            self.assertIn("returned to draft", text)
        self.assertFalse(self.writes or before.attempts)
        self.ci.assert_not_called()

    def test_approval_revoked_after_idle_blocks_readiness(self):
        self.idle_watch()
        self.artifacts["gates"]["text"] = GATES.replace("approval: approved", "approval: pending")
        self.resume_watch()
        self.assertIn("check approval", self.summary.getvalue())
        self.check_reader.assert_not_called()
        self.assertFalse(self.writes or self.store.existing().attempts)

    def test_disabled_policy_after_idle_requires_manual_action(self):
        self.idle_watch()
        self.policy.write_text('{"mode":"manual"}', encoding="utf-8")
        self.resume_watch()
        self.check_reader.assert_not_called()
        self.assertIn("policy requires a manual handoff", self.pr["body"])
        self.assertFalse(self.writes or self.store.existing().attempts)

    def test_failed_final_check_releases_unsent_reservation_for_recovery(self):
        self.idle_watch()
        self.check_reader.side_effect = [self.checks, recovery.Pending("failed"), self.checks, self.checks]
        self.resume_watch()
        self.assertFalse(self.writes or self.store.existing().attempts)
        self.assertIn("restore successful mandatory checks", self.pr["body"])
        self.resume_watch()
        self.assertEqual(self.check_reader.call_count, 2)
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.watches), 1)

    def test_lost_ready_response_is_not_retried_by_either_route(self):
        self.idle_watch()

        def lost():
            raise TimeoutError

        self.during_write = lost
        self.resume_watch()
        self.resume_watch()
        self.sweep()
        attempt, = self.store.existing().attempts
        self.assertEqual((attempt.run_id, attempt.result), (501, "uncertain"))
        self.assertEqual(len(self.writes), 1)
        self.assertIn("do not repeat", self.pr["body"])
        self.ci.assert_not_called()

    def test_no_watch_for_ambiguous_sessions_triage_or_requests(self):
        self.start_watch()
        for changes in ({"pull_requests": [{"number": 8}]}, {"head_repository": {"id": 88}},
                        {"pull_requests": [{"number": 7}, {"number": 8}]}, {"run_attempt": False}):
            with self.subTest(changes=changes), patch.dict(self.agent, changes):
                self.sweep()
        self.triage.append({"status": "queued", "display_title": "Triage PR #7"})
        self.sweep()
        self.triage.clear()
        self.comments.append({"body": "@copilot continue", "user": self.pr["user"],
                              "created_at": "2026-12-10T11:00:01Z"})
        self.sweep()
        self.assertFalse(self.watches or self.writes)

    def test_missing_receipt_consumes_reservation_without_resend(self):
        self.start_watch()

        def lost(args, *, timeout):
            response = self.request(args, timeout=timeout)
            return "{}" if "workflow_run_id" in response else response

        with patch.object(self.api, "gh", lost):
            self.sweep()
        self.sweep()
        self.assertEqual(len(self.watches), 1)
        state = self.store.existing()
        self.assertIsNone(state.watches[self.watches[0]["readiness"]].run_id)
        self.assertFalse(state.attempts)

    def test_wait_for_persisted_receipt_and_timeline_not_just_completed_run(self):
        self.start_watch()
        self.agent.update(status="completed", conclusion="success", pull_requests=[])
        self.sweep()
        state = self.store.existing()
        key = self.watches[0]["readiness"]
        reserved = replace(state, watches={key: replace(state.watches[key], run_id=None)})
        seconds = 0

        def advance(delay):
            nonlocal seconds
            seconds += delay
            if seconds == 60:
                self.event("copilot_work_finished")["created_at"] = "2026-12-10T11:01:00Z"

        with patch.object(readiness_github.ReadinessStore, "existing", side_effect=[reserved, state, state]), \
                patch("time.monotonic", side_effect=lambda: seconds), patch("time.sleep", side_effect=advance):
            self.assertTrue(self.observe())
        self.assertEqual(seconds, 60)

    def test_malformed_activity_is_not_proof_of_inactivity(self):
        self.late_finish()
        self.timeline.append({"event": "copilot_work_started"})
        self.assertFalse(self.observe())

    def test_observer_rejects_untrusted_inputs_and_changed_ownership(self):
        self.late_finish()
        calls = self.calls.copy()
        for changes in ({"GITHUB_RUN_ID": "502"}, {"GITHUB_RUN_ATTEMPT": "2"}, {"PR": "07"},
                        {"GITHUB_EVENT_NAME": "schedule"}, {"GITHUB_REF": "refs/heads/topic"},
                        {"AGENTIC_WORKFLOWS": "off"}, {"CHECKOUT_SHA": HEAD}, {"WAIT": "true"},
                        {"REQUESTED_AT": "now"}, {"HANDOFF": "other"}, {"READINESS": ""},
                        {"READINESS": "b" * 64}, {"READINESS": "a" * 64 + "\nidle=true"}):
            with self.subTest(changes=changes):
                self.assertFalse(self.observe(**changes))
        self.edits[0]["editor"] = {"__typename": "User", "login": "author"}
        self.assertFalse(self.observe())
        self.assertEqual(self.calls, calls)

    def test_observer_expires_off_lock_without_rearming(self):
        self.start_watch()
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.watches), 1)
        calls = self.calls.copy()
        seconds = 0

        def advance(delay):
            nonlocal seconds
            self.assertEqual(delay, 30)
            seconds += delay
            self.assertLessEqual(seconds, 300)
            if seconds == 150:
                self.sweep()
                self.assertEqual(len(self.watches), 1)

        with patch("time.monotonic", side_effect=lambda: seconds), patch("time.sleep", side_effect=advance):
            self.assertFalse(self.observe())
        self.assertEqual(seconds, 300)
        self.assertEqual(self.calls, calls)
        self.assertFalse(self.writes)
        self.sweep()
        self.assertEqual(len(self.watches), 1)
        self.agent.update(status="completed", conclusion="success")
        self.event("copilot_work_finished")["created_at"] = "2026-12-10T11:05:01Z"
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.watches), 1)

    def test_slow_reads_must_confirm_idle_strictly_before_deadline(self):
        self.start_watch()
        self.sweep()
        request = self.request

        def slow(args, *, timeout):
            nonlocal seconds
            self.assertGreater(timeout, 0)
            self.assertLessEqual(timeout, 300 - seconds)
            if seconds >= 270:
                if "actions/runs?" in args[-1]:
                    seconds += 17
                elif triage_sweep.TRIAGE_WORKFLOW in args[-1]:
                    self.assertEqual(timeout, 13)
                    seconds += last_read
            return request(args, timeout=timeout)

        def advance(delay):
            nonlocal seconds
            seconds += delay
            self.assertLessEqual(seconds, 270)
            if seconds == 270:
                self.agent.update(status="completed", conclusion="success")
                self.event("copilot_work_finished")["created_at"] = "2026-12-10T11:04:30Z"

        for last_read in (12, 13):
            seconds = 0
            with self.subTest(last_read=last_read), patch.dict(self.agent), \
                    patch.object(self, "timeline", self.timeline.copy()), patch.object(self, "request", slow), \
                    patch("time.monotonic", side_effect=lambda: seconds), patch("time.sleep", side_effect=advance):
                self.assertEqual(self.observe(), last_read == 12)
                self.assertEqual(seconds, 287 + last_read)
        self.assertFalse(self.writes)

    def test_locked_return_rechecks_history_and_session_after_idle(self):
        self.late_finish()
        self.assertTrue(self.observe())
        calls = self.calls.copy()
        for obj, changes in ((self.agent, {"run_attempt": 2}), (self.agent, {"id": 56}),
                             (self.pr["head"], {"sha": "d" * 40}), (self.pr, {"draft": False})):
            with self.subTest(changes=changes), patch.dict(obj, changes):
                self.resume_watch()
        self.event("labeled")
        self.event("unlabeled")
        self.resume_watch()
        self.assertEqual(self.calls, calls)
        self.assertIn("author activity", self.pr["body"])
        self.check_reader.assert_not_called()
        self.assertFalse(self.writes)

    def test_watch_cannot_reserve_for_a_different_completed_session(self):
        self.late_finish()
        self.assertTrue(self.observe())
        self.check_reader.side_effect = lambda api, draft: self.checks
        feature = self.api.feature

        def changed(pr):
            self.agent["id"] += 1
            return feature(pr)

        with patch.object(self.api, "feature", side_effect=changed):
            self.resume_watch()
        self.assertFalse(self.store.existing().attempts or self.writes)
        self.assertIn("author activity", self.pr["body"])

    def test_promote_then_reobserve_without_duplicate_notice_or_mutation(self):
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.comments), 1)
        self.assertEqual(self.ci.call_count, 2)
        for text in (self.pr["body"], self.comments[0]["body"]):
            for part in ("**Ready**", HEAD[:12], "Code review", "Spec review", "Full validation"):
                self.assertIn(part, text)
        self.assertFalse(self.summary.getvalue())

    def test_converged_bug_draft_is_promoted_like_a_feature(self):
        self.issue_labels = [{"name": "bug"}, {"name": "sdd:triage"}]
        self.sweep()
        self.assertFalse(self.pr["draft"])
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.comments), 1)
        for text in (self.pr["body"], self.comments[0]["body"]):
            for part in ("**Ready**", HEAD[:12], "Code review", "Spec review", "Full validation"):
                self.assertIn(part, text)

    def outcome(self, labels, scenario):
        case = type(self)(self._testMethodName)
        case.setUp()
        try:
            case.issue_labels = labels
            scenario(case)
            case.sweep()
            return {"draft": case.pr["draft"], "body": case.pr["body"], "summary": case.summary.getvalue(),
                    "writes": len(case.writes), "comments": [row["body"] for row in case.comments],
                    "validation": [call.kwargs for call in case.ci.call_args_list],
                    "checks": case.check_reader.call_count, "watches": case.watches}
        finally:
            case.doCleanups()

    def test_bug_draft_gets_the_feature_outcome_in_every_readiness_state(self):
        def returned(case):
            case.sweep()
            case.event("converted_to_draft")

        def failing(case):
            case.check_reader.side_effect = recovery.Ineligible("Mandatory check failed")

        def revoked(case):
            case.artifacts["gates"]["text"] = GATES.replace("approval: approved", "approval: pending")

        def active(case):
            case.agents[0]["status"] = "in_progress"

        scenarios = {
            "hold": lambda case: case.event("labeled"),
            "returned": returned,
            "failing checks": failing,
            "open question": lambda case: case.artifacts["questions"].update(text="---\nstatus: open\n---"),
            "revoked approval": revoked,
            "author activity": active,
            "already ready": lambda case: case.ready(),
        }
        bugs = ([{"name": "bug"}], [{"name": "bug"}, {"name": "sdd:triage"}],
                [{"name": "sdd:feature"}, {"name": "bug"}])
        for name, scenario in scenarios.items():
            feature = self.outcome([{"name": "sdd:feature"}], scenario)
            self.assertTrue(feature["summary"] or feature["body"] != self.pr["body"] or feature["validation"], name)
            for labels in bugs:
                with self.subTest(scenario=name, labels=labels):
                    self.assertEqual(self.outcome(labels, scenario), feature)

    def test_ineligible_converged_draft_names_the_reason_and_the_maintainer(self):
        for labels in ([], [{"name": "sdd:triage"}], [{"name": "enhancement"}], [{"name": "assess:idea"}],
                       [{"name": "sdd:feature"}, {"name": "assess:idea"}], [{"name": "bug"}, {"name": "assess:idea"}]):
            with self.subTest(labels=labels):
                result = self.outcome(labels, lambda case: None)
                self.assertTrue(result["draft"])
                self.assertFalse(result["writes"] or result["validation"] or result["checks"])
                self.assertEqual(len(result["comments"]), 1)
                for text in (result["summary"], result["body"], result["comments"][0]):
                    for part in ("**Manual action required**", HEAD[:12], "Maintainer:", "**Ready for review**",
                                 "isn't an eligible SDD request type", "`sdd:feature` or `bug`"):
                        self.assertIn(part, text)

    def test_ineligible_draft_keeps_hold_and_dispute_and_ready_pr_stays_silent(self):
        held = self.outcome([], lambda case: case.event("labeled"))
        self.assertIn("**Held**", held["body"])
        self.assertIn("**Held**", held["summary"])
        self.assertNotIn("eligible SDD request", held["body"] + held["summary"])
        self.assertFalse(held["writes"] or held["checks"])

        def disputed(case):
            state = case.store.open()
            round_id = readiness_github.read_holds(case.api, case.pr).round_id
            ready = readiness.Reservation(round_id, HEAD, "ready", 50, 1, writer=81, history="f" * 64)
            case.store.update(state, state.reserve(ready).finish(ready, "disputed"))

        result = self.outcome([], disputed)
        self.assertIn("racing change", result["body"])
        self.assertIn("racing change", result["summary"])
        self.assertNotIn("eligible SDD request", result["body"] + result["summary"])
        self.assertFalse(result["writes"] or result["checks"])

        ready = self.outcome([{"name": "sdd:triage"}], lambda case: case.ready())
        self.assertFalse(ready["summary"] or ready["comments"] or ready["writes"] or ready["validation"])
        self.assertNotIn("sdd-handoff", ready["body"])

    def test_ineligible_draft_made_ready_during_sweep_stays_silent(self):
        def transition_during_hold_read(case):
            if returned:
                case.event("ready_for_review")
                case.event("convert_to_draft")
            read_holds = readiness_github.read_holds

            def mark_ready(api, pr):
                holds = read_holds(api, pr)
                if reader.call_count == hold_read:
                    case.ready()
                return holds

            reader = case.enterContext(patch.object(readiness_github, "read_holds", side_effect=mark_ready))

        stages = ((1, "before sweep guard"), (2, "before publication"), (3, "before status write"))
        for returned in (False, True):
            for hold_read, stage in stages:
                with self.subTest(stage=stage, returned=returned):
                    result = self.outcome([{"name": "sdd:triage"}], transition_during_hold_read)
                    self.assertFalse(result["draft"])
                    self.assertEqual(result["body"], self.pr["body"])
                    self.assertEqual(result["summary"], "")
                    self.assertFalse(result["comments"] or result["writes"] or result["validation"])

    RACE_LINE = (f"**Manual action required** · `{HEAD[:12]}` · Maintainer: this pull request became ready while the "
                 "sweep published the draft-only notice about its ineligible closing issue (shown as **Manual action "
                 "required** or **Held**), so that notice no longer applies. Remove it from the pull request status; "
                 "the sweep doesn't remove it.\n")
    NEUTRAL_LINE = (f"**Manual action required** · `{HEAD[:12]}` · Maintainer: the sweep tried to publish the draft-only "
                    "notice about this pull request's ineligible closing issue (shown as **Manual action required** or "
                    "**Held**) but couldn't confirm the result. If the pull request is ready, remove that notice from "
                    "its status if it's there; if it's still a draft, a later sweep rechecks it while it stays in "
                    "scope.\n")

    def publication(self, during_patch=None, *, setup=None, readback=None, tracked=False, labels=None):
        """Sweep an ineligible draft, logging every body PATCH and the tracking writes made after fixture setup."""
        case = type(self)(self._testMethodName)
        case.setUp()
        try:
            case.issue_labels = [{"name": "sdd:triage"}] if labels is None else labels
            if setup:
                setup(case)
            if tracked:
                case.store.open()
            calls, comments = len(case.calls), [row.copy() for row in case.comments]
            patches, after_write = [], []
            request = case.api.gh

            def gh(args, *, timeout):
                if args[1:4] == ["--method", "PATCH", f"repos/{REPO}/pulls/7"]:
                    patches.append(args[-1].removeprefix("body="))
                    write = lambda: request(args, timeout=timeout)  # noqa: E731
                    try:
                        return during_patch(case, write) if during_patch else write()
                    finally:
                        after_write.append(True)
                if after_write == [True] and readback and args[-1] == f"repos/{REPO}/pulls/7":
                    after_write.append(False)
                    return readback(case, lambda: request(args, timeout=timeout))
                return request(args, timeout=timeout)

            with patch.object(case.api, "gh", gh):
                case.sweep()
            return {"draft": case.pr["draft"], "body": case.pr["body"], "summary": case.summary.getvalue(),
                    "patches": patches, "writes": len(case.writes), "tracking": case.calls[calls:],
                    "comments": [row["body"] for row in case.comments], "before": [row["body"] for row in comments],
                    "validation": case.ci.call_count, "tracked": tracked}
        finally:
            case.doCleanups()

    def assert_race_report(self, result, line, *, patches=1):
        self.assertEqual(len(result["patches"]), patches)
        self.assertEqual(result["summary"], line)
        self.assertEqual(result["tracking"], [])
        self.assertEqual(result["comments"], result["before"])
        self.assertFalse(result["writes"] or result["validation"])

    @staticmethod
    def made_ready(case, write, *, edit=None):
        response = write()
        case.event("ready_for_review")
        case.pr["body"] += "\n\nAuthor edit after the write."
        if edit:
            edit(case)
        return response

    def test_draft_made_ready_at_the_issue_write_gets_only_the_race_line(self):
        for tracked in (False, True):
            with self.subTest(tracked=tracked):
                result = self.publication(self.made_ready, tracked=tracked)
                self.assert_race_report(result, self.RACE_LINE)
                self.assertFalse(result["draft"])
                self.assertEqual(result["body"], result["patches"][0] + "\n\nAuthor edit after the write.")
                self.assertIn("isn't an eligible SDD request type", status_block.handoff_slice(result["body"]))

    def test_race_line_covers_hold_return_and_crlf_renderings(self):
        def returned(case):
            case.event("ready_for_review")
            case.event("convert_to_draft")

        def crlf(case):
            case.pr["body"] = case.pr["body"].replace("\n", "\r\n")

        renderings = {"hold": (lambda case: case.event("labeled"), "sdd:hold-ready"),
                      "return": (returned, "returned to draft"),
                      "crlf": (crlf, "\r\n<!-- sdd-handoff:end -->\r\n\r\n")}
        for name, (setup, written) in renderings.items():
            for tracked in (False, True):
                with self.subTest(rendering=name, tracked=tracked):
                    result = self.publication(self.made_ready, setup=setup, tracked=tracked)
                    self.assert_race_report(result, self.RACE_LINE)
                    self.assertIn(written, result["patches"][0])

    def test_each_race_guard_alone_gets_the_neutral_line(self):
        def retarget_ref(case):
            case.pr["base"]["ref"] = "release"

        def retarget_sha(case):
            case.pr["base"]["sha"] = "d" * 40

        def exempt(case):
            case.pr["labels"].append({"name": "sdd:exempt"})

        def edited(case):
            case.pr["body"] = case.pr["body"].replace("isn't an eligible SDD request type", "isn't eligible")

        def moved(case):
            region = status_block.handoff_slice(case.pr["body"])
            body = case.pr["body"].replace(region, "")
            case.pr["body"] = body.replace("Gate details\n", "Gate details\n" + region)

        for name, edit in (("base ref", retarget_ref), ("base sha", retarget_sha), ("exempt", exempt),
                           ("edited region", edited), ("moved region", moved)):
            for tracked in (False, True):
                with self.subTest(guard=name, tracked=tracked):
                    result = self.publication(lambda case, write: self.made_ready(case, write, edit=edit),
                                              tracked=tracked)
                    self.assert_race_report(result, self.NEUTRAL_LINE)

    def test_unconfirmed_issue_write_gets_the_neutral_line(self):
        def failed(case, read):
            raise subprocess.CalledProcessError(1, "gh")

        def without(*path):
            def read(case, original):
                live = json.loads(original())
                parent = live
                for key in path[:-1]:
                    parent = parent[key]
                del parent[path[-1]]
                return json.dumps(live)
            return read

        def replaced(**changes):
            return lambda case, original: json.dumps({**json.loads(original()), **changes})

        def raised(case, write):
            raise subprocess.CalledProcessError(1, "gh")

        def applied_then_raised(case, write):
            write()
            raise subprocess.CalledProcessError(1, "gh")

        readbacks = {"failed read": failed, "list": lambda case, original: "[]",
                     "not json": lambda case, original: "{", "no draft": without("draft"),
                     "draft not bool": replaced(draft="true"), "closed": replaced(state="closed"),
                     "no head sha": without("head", "sha"), "no body": without("body"),
                     "body not str": replaced(body=None), "no title": without("title"),
                     "no labels": without("labels"), "no base ref": without("base", "ref")}
        for name, readback in readbacks.items():
            for tracked in (False, True):
                with self.subTest(readback=name, tracked=tracked):
                    result = self.publication(readback=readback, tracked=tracked)
                    self.assert_race_report(result, self.NEUTRAL_LINE)
                    self.assertTrue(result["draft"])
        for name, during in (("raised", raised), ("applied then raised", applied_then_raised)):
            for tracked in (False, True):
                with self.subTest(patch=name, tracked=tracked):
                    result = self.publication(during, tracked=tracked)
                    self.assert_race_report(result, self.NEUTRAL_LINE)
                    self.assertEqual(result["body"] == result["patches"][0], name == "applied then raised")

    def test_return_to_draft_during_the_write_keeps_the_draft_fallback(self):
        def bounce(case, write):
            response = write()
            case.event("ready_for_review")
            case.event("convert_to_draft")
            return response

        issue = self.publication()["summary"]
        self.assertIn("isn't an eligible SDD request type", issue)
        for tracked in (False, True):
            with self.subTest(tracked=tracked):
                result = self.publication(bounce, tracked=tracked)
                self.assert_race_report(result, issue)
                self.assertTrue(result["draft"])

    def test_race_report_controls(self):
        first = self.publication()
        self.assertEqual(len(first["patches"]), 1)
        self.assertEqual(len(first["comments"]), 1)
        self.assertIn("isn't an eligible SDD request type", first["summary"])

        def published(case):
            case.sweep()
            case.summary = StringIO()

        again = self.publication(setup=published)
        self.assertEqual(again["patches"], [])
        self.assertEqual(again["summary"], first["summary"])
        self.assertEqual(again["comments"], first["comments"])

        def ready_before_write(case):
            read_holds = readiness_github.read_holds

            def mark_ready(api, pr):
                holds = read_holds(api, pr)
                if reader.call_count == 3:
                    case.event("ready_for_review")
                return holds

            reader = case.enterContext(patch.object(readiness_github, "read_holds", side_effect=mark_ready))

        for tracked in (False, True):
            with self.subTest(tracked=tracked):
                ready = self.publication(setup=ready_before_write, tracked=tracked)
                self.assert_race_report(ready, "", patches=0)

    def test_disputed_and_uncertain_handoffs_keep_their_race_behavior(self):
        def disputed(case):
            state = case.store.open()
            round_id = readiness_github.read_holds(case.api, case.pr).round_id
            ready = readiness.Reservation(round_id, HEAD, "ready", 50, 1, writer=81, history="f" * 64)
            case.store.update(state, state.reserve(ready).finish(ready, "disputed"))

        def uncertain(case):
            case.issue_labels = [{"name": "bug"}]
            case.during_write = lambda: "{}"
            case.sweep()
            case.issue_labels = [{"name": "sdd:triage"}]
            case.summary = StringIO()
            case.pr["body"] = status_block.with_handoff(case.pr["body"], None)

        for name, setup, text in (("disputed", disputed, "racing change"),
                                  ("uncertain", uncertain, "do not repeat the operation")):
            with self.subTest(kind=name):
                quiet = self.publication(setup=setup)
                raced = self.publication(self.made_ready, setup=setup)
                self.assertIn(text, raced["summary"])
                self.assertNotIn("couldn't confirm", raced["summary"])
                self.assertNotIn("became ready while", raced["summary"])
                self.assertEqual(raced["summary"], quiet["summary"])
                self.assertEqual(raced["patches"], quiet["patches"])
                self.assertEqual(raced["tracking"], [])
                self.assertEqual(raced["comments"], raced["before"])
                self.assertEqual(status_block.handoff_slice(raced["body"]), status_block.handoff_slice(quiet["body"]))
                self.assertEqual(len(raced["patches"]), 1)

    def test_corrected_issue_label_promotes_and_replaces_the_notice(self):
        self.issue_labels = [{"name": "sdd:triage"}]
        self.sweep()
        self.assertIn("eligible SDD request", self.pr["body"])
        self.assertTrue(self.pr["draft"])
        self.issue_labels = [{"name": "bug"}, {"name": "sdd:triage"}]
        self.sweep()
        self.assertFalse(self.pr["draft"])
        self.assertEqual(len(self.writes), 1)
        self.assertIn("**Ready**", self.pr["body"])
        self.assertNotIn("eligible SDD request", self.pr["body"])
        self.assertNotIn("eligible SDD request", self.comments[-1]["body"])

    def test_unconverged_or_ledgerless_ineligible_drafts_behave_as_before(self):
        def paused(case):
            case.artifacts["tasks"]["text"] = "- [ ] T001 example\n"

        def ledgerless(case):
            case.files[:] = [{"filename": "README.md"}, {"filename": "docs/setup.md"}]

        for name, scenario in (("paused", paused), ("ledgerless", ledgerless)):
            with self.subTest(name):
                result = self.outcome([{"name": "sdd:triage"}], scenario)
                self.assertEqual(result, self.outcome([{"name": "sdd:feature"}], scenario))
                self.assertNotIn("eligible SDD request", result["body"] + result["summary"])
                self.assertFalse(result["comments"] or result["writes"])

    def test_failed_or_incomplete_issue_label_read_promotes_and_publishes_nothing(self):
        self.issue_labels = [{"name": "bug"}]
        body = self.pr["body"]
        for failure in (subprocess.CalledProcessError(1, "gh"), "[]", '[[{"name": "bug"}]'):
            with self.subTest(failure=failure), self.unreadable_labels(failure), \
                    self.assertRaises(recovery.Ineligible):
                self.sweep()
        self.assertTrue(self.pr["draft"])
        self.assertEqual(self.pr["body"], body)
        self.assertFalse(self.writes or self.comments or self.summary.getvalue())
        self.ci.assert_not_called()

    def test_pending_final_check_allows_fresh_sweep_after_completion(self):
        self.check_reader.side_effect = [self.checks, recovery.Pending("rerun"), self.checks, self.checks]
        self.sweep()
        self.assertFalse(self.writes)
        self.assertIn("Waiting for evidence", self.pr["body"])
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.comments), 1)

    def test_hold_after_reservation_can_be_released_on_same_head(self):
        def checks(api, draft):
            if self.check_reader.call_count == 2:
                self.event("labeled")
            return self.checks

        self.check_reader.side_effect = checks
        self.sweep()
        self.sweep()
        self.assertFalse(self.writes)
        self.assertIn("**Held**", self.pr["body"])
        self.event("unlabeled")
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.comments), 1)

    def test_crashed_reservation_notice_survives_a_gates_refresh(self):
        def crash():
            raise RuntimeError("interrupted")

        self.during_write = crash
        with self.assertRaises(RuntimeError):
            self.sweep()
        self.sweep()
        self.assertIn("uncertain", self.comments[0]["body"])
        with patch.object(triage_sweep, "gh_text", self.request):
            item = status_block.tracked_notice(REPO, self.pr)
        self.assertEqual((item.kind, item.head), ("uncertain", HEAD))
        self.assertEqual(len(self.writes), 1)

    def uncertain(self):
        self.during_write = lambda: "{}"
        self.sweep()
        self.ci.assert_not_called()
        self.assertEqual(self.store.existing().attempts[0].result, "uncertain")

    def test_uncertain_notice_survives_issue_becoming_ineligible(self):
        self.issue_labels = [{"name": "bug"}]
        self.uncertain()
        self.issue_labels = [{"name": "sdd:triage"}]
        self.summary = StringIO()
        self.sweep()

        self.assertTrue(self.pr["draft"])
        self.assertEqual(len(self.writes), 1)
        self.ci.assert_not_called()
        for text in (self.pr["body"], self.summary.getvalue()):
            self.assertIn("do not repeat the operation", text)
            self.assertNotIn("**Ready for review**", text)
        with patch.object(triage_sweep, "gh_text", self.request):
            item = status_block.tracked_notice(REPO, self.pr)
        self.assertEqual((item.kind, item.head), ("uncertain", HEAD))

    def test_late_confirmation_requires_persisted_original_writer_and_history(self):
        self.event("labeled")
        self.event("unlabeled")
        self.uncertain()
        self.ready()
        self.api.relay = None
        self.sweep()
        attempt, = self.store.existing().attempts
        self.assertEqual((attempt.writer, attempt.result), (81, "confirmed"))
        self.assertIn("Full validation", self.pr["body"])
        self.ci.assert_called_once()
        self.assertEqual(len(self.writes), 1)

    def assert_manual(self):
        self.sweep()
        self.sweep()
        self.ci.assert_not_called()
        self.assertEqual(len(self.writes), 1)
        self.assertIn("Manual action required", self.pr["body"])
        self.assertNotIn("Full validation", self.pr["body"])
        with self.assertRaises(recovery.Ineligible):
            readiness_github.ready_handoff(self.store)

    def test_uncertain_different_actor_is_not_manual_readiness(self):
        self.uncertain()
        self.event("ready_for_review")
        self.assert_manual()

    def test_legacy_uncertain_record_without_writer_or_boundary_stays_manual(self):
        self.uncertain()
        state = self.store.existing()
        legacy = replace(state.attempts[0], writer=None, history=None)
        self.store.update(state, replace(state, attempts=(legacy,)))
        self.ready()
        self.assert_manual()

    def test_uncertain_removed_hold_is_still_an_intervening_change(self):
        self.uncertain()
        self.event("labeled")
        self.event("unlabeled")
        self.ready()
        self.assert_manual()

    def test_uncertain_conversion_and_new_ready_round_stay_manual(self):
        self.uncertain()
        self.ready()
        self.event("converted_to_draft")
        self.ready()
        self.assert_manual()

    def test_uncertain_push_back_to_same_head_stays_manual(self):
        self.uncertain()
        self.timeline.extend([{"event": "committed", "sha": sha} for sha in (BASE, HEAD)])
        self.ready()
        self.assert_manual()

    def test_uncertain_new_head_stays_manual(self):
        self.uncertain()
        self.pr["head"]["sha"] = self.artifacts["pullRequest"]["headRefOid"] = "d" * 40
        self.timeline.append({"event": "committed", "sha": "d" * 40})
        self.ready()
        self.assert_manual()

    def test_uncertain_missing_history_cannot_confirm_even_with_event_commit(self):
        self.uncertain()
        self.timeline.pop(0)
        self.ready()
        self.timeline[-1]["commit_id"] = HEAD
        self.assert_manual()

    def test_uncertain_missing_timeline_page_never_starts_work(self):
        self.uncertain()
        self.ready()

        def incomplete(args, *, timeout):
            if "/timeline?" in args[-1]:
                return json.dumps([self.timeline, None])
            return self.request(args, timeout=timeout)

        self.api.gh = incomplete
        with self.assertRaises(recovery.Ineligible):
            self.sweep()
        self.ci.assert_not_called()
        self.assertEqual(len(self.writes), 1)

    def test_manual_ready_observes_even_without_relay_and_uncertain_ci_is_actionable(self):
        self.ready()
        self.api.relay = None
        self.ci.side_effect = recovery.Ineligible("raw diagnostic", recovery.Stop.UNCERTAIN)
        self.sweep()
        self.assertFalse(self.writes)
        self.assertIn("Reconcile manually; do not resend", self.pr["body"])
        self.assertNotIn("raw diagnostic", self.pr["body"])

    def test_manual_ready_during_triage_observes_then_resumes_when_idle(self):
        self.ready()
        self.triage.append({"status": "queued", "display_title": "Triage PR #7"})
        with patch.object(readiness_github, "datetime") as clock:
            clock.now.return_value.strftime.return_value = "2026-12-10T11:05:00Z"
            self.sweep()
            self.assertFalse(self.ci.call_args.kwargs["allow_dispatch"])
            for row in ("Code review", "Spec review", "Full validation"):
                self.assertIn(f"**{row}**: missing", self.pr["body"])
            self.triage.clear()
            self.sweep()
            self.assertTrue(self.ci.call_args.kwargs["allow_dispatch"])
        self.assertEqual(len(self.comments), 1)
        self.assertFalse(self.writes)

    def test_ready_replay_during_author_activity_never_dispatches(self):
        self.sweep()
        self.comments.append({"body": "@copilot continue", "user": self.pr["user"],
                              "created_at": "2026-12-10T11:01:00Z"})
        self.sweep()
        self.assertFalse(self.ci.call_args.kwargs["allow_dispatch"])
        self.agents.append(dict(self.agent, id=56, status="in_progress"))
        self.sweep()
        self.assertFalse(self.ci.call_args.kwargs["allow_dispatch"])
        self.assertEqual(self.ci.call_count, 3)
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(len(self.comments), 2)
        self.assertIn("Full validation", self.comments[0]["body"])

    def test_active_run_without_attributable_completed_session_cannot_publish(self):
        self.ready()
        self.agent["status"] = "in_progress"
        with self.assertRaises(recovery.Ineligible):
            self.sweep()
        self.assertFalse(self.writes or self.calls)
        self.ci.assert_not_called()

    def test_hold_manual_policy_checks_activity_author_and_access_fallback(self):
        self.event("labeled")
        self.sweep()
        self.assertIn("**Held**", self.pr["body"])
        self.event("unlabeled")
        self.policy.write_text('{"mode":"manual"}')
        self.sweep()
        self.assertIn("Repository policy", self.pr["body"])
        self.policy.write_text('{"mode":"auto"}')
        self.agents[0]["status"] = "in_progress"
        self.sweep()
        self.assertIn("author activity", self.pr["body"])
        self.agents[0]["status"] = "completed"
        self.check_reader.side_effect = recovery.Pending("no checks")
        self.sweep()
        self.assertIn("mandatory checks", self.pr["body"])
        self.roles["author"] = "read"
        self.sweep()
        self.assertIn("author is not eligible", self.pr["body"])
        self.roles["author"] = "write"
        self.api.relay = None
        self.sweep()
        self.assertIn("existing permissions", self.pr["body"])
        self.assertIn("Ready for review", self.pr["body"])
        self.assertEqual(len(self.comments), 1)
        self.assertFalse(self.writes)

    def test_denial_does_not_repeat_and_return_never_prompts(self):
        self.during_write = lambda: json.dumps({"errors": [{"type": "FORBIDDEN"}]})
        self.sweep()
        self.sweep()
        self.assertIn("denied", self.pr["body"])
        self.ready()
        self.event("converted_to_draft")
        self.sweep()
        self.assertIn("returned to draft", self.pr["body"])
        self.assertNotIn("Ready for review", self.comments[0]["body"])
        self.assertEqual(len(self.writes), 1)
        self.ci.assert_not_called()

    def cli_failure(self, output):
        raise subprocess.CalledProcessError(1, "gh", output=output, stderr="raw diagnostic FORBIDDEN")

    def test_nonzero_graphql_denial_reports_manual_action_once(self):
        self.during_write = lambda: self.cli_failure(json.dumps({
            "data": {"markPullRequestReadyForReview": None},
            "errors": [{"type": "FORBIDDEN", "message": "raw diagnostic"}]}))
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(self.store.existing().attempts[0].result, "denied")
        for body in (self.pr["body"], self.comments[0]["body"]):
            self.assertIn("GitHub denied", body)
            self.assertIn("Ready for review", body)
            self.assertNotIn("raw diagnostic", body)

    def test_nonzero_ambiguous_output_is_not_a_denial(self):
        self.during_write = lambda: self.cli_failure('{"errors":[{"type":"FORBIDDEN"}')
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertIn("uncertain", self.pr["body"])
        self.assertNotIn("Ready for review", self.pr["body"])
        self.assertNotIn("raw diagnostic", self.comments[0]["body"])

    def test_nonzero_exit_after_success_uses_readback(self):
        def lost_response():
            self.ready()
            self.cli_failure(None)

        self.during_write = lost_response
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.writes), 1)
        self.assertIn("**Ready**", self.pr["body"])
        self.assertNotIn("Ready for review", self.comments[0]["body"])

    def test_unsupported_check_scope_and_unattributed_session_are_manual(self):
        self.check_reader.side_effect = recovery.Ineligible("unknown scope")
        self.sweep()
        self.assertIn("manual verification", self.pr["body"])
        self.agents.clear()
        self.sweep()
        self.assertIn("Copilot involvement", self.pr["body"])
        self.assertIn("Ready for review", self.pr["body"])
        self.assertFalse(self.writes)

    def test_cloud_author_on_unsupported_branch_gets_manual_guidance(self):
        self.pr["user"] = {"login": "Copilot", "id": 198982749, "type": "Bot"}
        self.pr["head"]["ref"] = "other/feature"
        self.sweep()
        self.assertIn("outside automatic readiness", self.summary.getvalue())
        self.assertFalse(self.calls or self.writes)

    def test_push_during_mutation_reports_actual_revision_and_stops_on_replay(self):
        def race():
            self.pr["head"]["sha"] = "d" * 40
            return self.ready()

        self.during_write = race
        self.sweep()
        self.assertIn("racing change", self.pr["body"])
        self.assertIn("d" * 12, self.pr["body"])
        self.sweep()
        self.assertIn("racing change", self.summary.getvalue())
        self.ci.assert_not_called()

    def test_racing_hold_alerts_on_replay_without_dispatch(self):
        def race():
            self.event("labeled")
            return self.ready()

        self.during_write = race
        self.sweep()
        self.sweep()
        self.assertIn("racing change", self.pr["body"])
        self.assertIn("GitHub shows **ready**", self.pr["body"])
        self.assertNotIn("Full validation", self.pr["body"])
        self.ci.assert_not_called()

    def test_fork_stale_checkout_ambiguous_status_and_damaged_history_never_write(self):
        with patch.dict(self.pr["head"]["repo"], full_name="other/fork"):
            self.sweep()
        self.assertIn("fork", self.summary.getvalue())
        self.sweep(checkout="d" * 40)
        with patch.dict(self.pr, body="Closes #42"):
            self.sweep()
        self.assertIn("status block", self.summary.getvalue())
        self.assertNotIn("tracking history", self.summary.getvalue())
        self.pr["labels"].append({"name": readiness.TRACKING_LABEL})
        self.sweep()
        self.assertIn("tracking history", self.summary.getvalue())
        self.assertFalse(self.writes or self.calls)

    def test_excluded_targets_do_not_receive_notices(self):
        for changes in ({"state": "closed"}, {"head": dict(self.pr["head"], ref="feature/local")},
                        {"labels": [{"name": "sdd:exempt"}]}):
            with patch.dict(self.pr, changes):
                self.sweep()
        self.assertFalse(self.writes or self.calls or self.summary.getvalue())
        self.issue_labels = [{"name": "assess:idea"}]
        self.sweep()
        self.assertFalse(self.writes)
        self.assertIn("isn't an eligible SDD request type", self.summary.getvalue())
        self.assertIn("isn't an eligible SDD request type", self.pr["body"])

    def test_environment_rejects_nondefault_wait_callback_and_noncanonical_targets(self):
        env = {"AGENTIC_WORKFLOWS": "on", "GITHUB_REF": "refs/heads/main", "DEFAULT_BRANCH": "main",
               "GITHUB_EVENT_NAME": "schedule", "GITHUB_REPOSITORY": REPO, "GITHUB_SERVER_URL": "https://github.com",
               "GITHUB_RUN_ID": "51", "GITHUB_RUN_ATTEMPT": "1", "PR": "7", "GH_TOKEN": "fixture",
               "RELAY_TOKEN": "other-fixture", "CHECKOUT_SHA": BASE, "GITHUB_SHA": BASE}
        with patch.object(readiness_github, "sweep") as run:
            for change in ({"GITHUB_REF": "refs/heads/topic"}, {"GITHUB_EVENT_NAME": "pull_request"},
                           {"GITHUB_EVENT_NAME": "merge_group"}, {"HANDOFF": "callback"}, {"WAIT": "true"},
                           {"REQUESTED_AT": "now"}, {"AGENTIC_WORKFLOWS": "off"}, {"PR": "07"}, {"PR": "7;exit"},
                           {"CHECKOUT_SHA": HEAD}, {"GITHUB_HEAD_REF": "fork"}, {"READINESS": HEAD},
                           {"READINESS": "a" * 64}, {"GITHUB_EVENT_NAME": "workflow_dispatch", "READINESS": "bad"},
                           {"GITHUB_EVENT_NAME": "workflow_dispatch", "READINESS": "a" * 64, "GITHUB_RUN_ATTEMPT": "2"}):
                with patch.dict(os.environ, env | change, clear=True):
                    readiness_github.main()
                    run.assert_not_called()
            for event in ("schedule", "workflow_run", "issue_comment", "workflow_dispatch", "check_run"):
                with patch.dict(os.environ, env | {"GITHUB_EVENT_NAME": event}, clear=True):
                    readiness_github.main()
            self.assertEqual(run.call_count, 5)


class PromotionTest(PromotionFixture):
    def test_verified_release_can_promote_and_only_expected_ready_event_is_accepted(self):
        self.event("labeled")
        self.event("unlabeled")

        def ready():
            self.event("ready_for_review", login="writer", actor_id=81)
            return self.accept()

        self.during_write = ready
        self.assertEqual(self.promote_with_history().result, "confirmed")
        self.assertEqual(len(self.writes), 1)

    def test_missing_timeline_page_after_reservation_blocks_write(self):
        def incomplete(args, *, timeout):
            if self.attempts and "issues/7/timeline?" in args[-1]:
                return json.dumps([[], None])
            return self.request(args, timeout=timeout)

        self.api.gh = incomplete
        with self.assertRaises(recovery.Unavailable):
            self.promote_with_history()
        self.assertEqual(len(self.attempts), 1)
        self.assertFalse(self.writes)

    def test_work_started_during_final_authority_read_blocks_write(self):
        relay = self.api.relay

        def start_work(args, *, timeout):
            response = relay(args, timeout=timeout)
            if self.attempts and "viewerCanUpdate" in " ".join(args):
                self.timeline.append({"event": "copilot_work_started", "id": 120, "created_at": "2026-12-10T11:00:00Z",
                                      "actor": {"type": "Bot", "id": 198982749, "login": "Copilot"}})
            return response

        self.api.relay = start_work
        with self.assertRaises(recovery.Pending) as raised:
            self.promote_with_history()
        self.assertEqual(raised.exception.stage, "activity")
        self.assertEqual(len(self.attempts), 1)
        self.assertFalse(self.writes)

    def test_hold_label_on_last_read_is_case_insensitive(self):
        def changed(api, pr):
            holds = readiness_github.read_holds(api, pr)
            if self.attempts:
                self.pr["labels"] = [{"name": readiness.HOLD_LABEL.upper()}]
            return holds

        with self.assertRaises(recovery.Ineligible):
            readiness_github.promote(self.api, 7, root=self.root, checkout_sha=BASE, reserve=self.reserve,
                                     read_holds=changed)
        self.assertFalse(self.writes)

    def test_hold_added_and_removed_before_or_during_write(self):
        def toggle():
            self.event("labeled")
            self.event("unlabeled")

        self.after_reserve = toggle
        with self.assertRaises(recovery.Ineligible):
            self.promote_with_history()
        self.assertFalse(self.writes)
        self.reset_draft()

        def race():
            self.event("ready_for_review", login="writer", actor_id=81)
            toggle()
            return self.accept()

        self.during_write = race
        result = self.promote_with_history()
        self.assertEqual((result.result, result.state), ("disputed", "ready"))
        self.assertTrue(result.alert)
        self.assertEqual(len(self.writes), 1)

    def test_timeout_and_return_cannot_be_undone_on_replay(self):
        def race():
            self.event("ready_for_review", login="writer", actor_id=81)
            self.event("convert_to_draft")
            raise TimeoutError

        self.during_write = race
        result = self.promote_with_history()
        self.assertEqual((result.result, result.state), ("disputed", "draft"))
        self.event("labeled")
        self.event("unlabeled")
        with self.assertRaises(recovery.Ineligible):
            self.promote_with_history()
        self.assertEqual(len(self.writes), 1)

    def test_push_while_reading_the_last_timeline_page_blocks_the_write(self):
        timeline_reads = 0

        def changed(args, *, timeout):
            nonlocal timeline_reads
            response = self.request(args, timeout=timeout)
            if self.attempts and "issues/7/timeline?" in args[-1]:
                timeline_reads += 1
                if timeline_reads == 3:  # After the candidate's and the final activity checks.
                    self.pr["head"]["sha"] = "d" * 40
            return response

        self.api.gh = changed
        with self.assertRaises(recovery.Ineligible):
            self.promote_with_history()
        self.assertEqual(timeline_reads, 3)
        self.assertFalse(self.writes)

    def test_human_return_while_reading_ready_history_reports_actual_draft(self):
        def changed(args, *, timeout):
            response = self.request(args, timeout=timeout)
            if self.writes and "issues/7/timeline?" in args[-1]:
                self.event("converted_to_draft")
            return response

        def ready():
            self.event("ready_for_review", login="writer", actor_id=81)
            return self.accept()

        self.api.gh = changed
        self.during_write = ready
        result = self.promote_with_history()
        self.assertEqual((result.result, result.state), ("disputed", "draft"))
        self.assertTrue(result.alert)
        self.assertEqual(len(self.writes), 1)

    def test_either_completion_order_waits_then_writes_once(self):
        for last in ("agent", "checks"):
            with self.subTest(last=last):
                self.reset_draft()
                if last == "agent":
                    self.agent["status"] = "in_progress"
                else:
                    self.check_reader.side_effect = recovery.Pending("Waiting for checks")
                with self.assertRaises(recovery.Pending):
                    self.promote()
                self.assertFalse(self.attempts or self.writes)
                self.agent["status"] = "completed"
                self.check_reader.side_effect = lambda api, draft: self.checks
                self.check_reader.reset_mock()
                result = self.promote()
                self.assertEqual((result.result, result.state, result.head), ("confirmed", "ready", HEAD))
                self.assertFalse(result.alert)
                self.assertEqual(self.attempts[0].result, "confirmed")
                self.assertEqual(self.check_reader.call_count, 2)
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
                self.assertEqual(len(self.writes), 1)

    def test_closed_ready_held_or_unverified_never_reserve(self):
        for changes in ({"state": "closed"}, {"draft": False}, {"labels": [{"name": readiness.HOLD_LABEL}]}):
            with self.subTest(changes=changes), patch.dict(self.pr, changes), self.assertRaises(recovery.Ineligible):
                self.promote()
        for clear in (False, None, 1):
            self.holds = replace(self.holds, clear=clear)
            with self.subTest(clear=clear), self.assertRaises(recovery.Ineligible):
                self.promote()
        self.assertFalse(self.attempts or self.writes)

    def test_requires_matching_fresh_reservation(self):
        for reserve in (lambda e: None, lambda e: True,
                        lambda e: readiness_github.ReadyAttempt(e, "denied"),
                        lambda e: readiness_github.ReadyAttempt(replace(e, checks=()), "reserved")):
            with self.subTest(reserve=reserve), self.assertRaises(recovery.Ineligible):
                self.promote(reserve)
        self.assertFalse(self.writes)

    def test_rechecks_design_activity_actor_and_live_pr_after_reservation(self):
        for obj, changes in (
            (self.pr, {"draft": False}), (self.pr, {"state": "closed"}),
            (self.pr["head"], {"sha": BASE}), (self.pr["user"], {"id": 99}),
            (self.roles, {"author": "read"}), (self.roles, {"owner": "read"}), (self.roles, {"writer": "read"}),
            (self.authority["repository"]["pullRequest"], {"viewerCanUpdate": False}),
            (self.authority["repository"]["defaultBranchRef"]["target"], {"oid": HEAD}),
            (self.artifacts["gates"], {"text": GATES.replace("approval: approved", "approval: pending")}),
            (self.artifacts["questions"], {"text": "---\nstatus: open\n---"}),
            (self.agent, {"status": "queued"}), (self.agent, {"id": 56}),
            (self.pr, {"labels": [{"name": readiness.HOLD_LABEL}]}),
        ):
            with self.subTest(changes=changes), patch.dict(obj):
                self.after_reserve = lambda: obj.update(changes)
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
        self.assertFalse(self.writes)

    def test_rechecks_policy_on_disk(self):
        for text in ('{"mode":"manual"}', 'invalid'):
            with self.subTest(text=text):
                self.reset_draft()
                self.after_reserve = lambda: self.policy.write_text(text, encoding="utf-8")
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
                self.assertEqual(len(self.attempts), 1)
                self.assertFalse(self.writes)

    def test_rechecks_checks_and_hold_clearance(self):
        for field, value in (
            ("checks", (replace(self.checks[0], attempt=3),)),
            ("holds", replace(self.holds, changes=(45, 46))), ("holds", replace(self.holds, clear=False)),
        ):
            with self.subTest(field=field), patch.object(self, field, getattr(self, field)):
                self.after_reserve = lambda: setattr(self, field, value)
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
        self.assertFalse(self.writes)

    def test_change_during_last_check_read_blocks_the_call(self):
        for obj, changes in ((self.pr["head"], {"sha": "d" * 40}), (self.roles, {"writer": "read"}),
                             (self.pr, {"labels": [{"name": "sdd:needs-input"}]})):
            def check(api, draft):
                if self.attempts:
                    obj.update(changes)
                return self.checks

            with self.subTest(changes=changes), patch.dict(obj):
                self.reset_draft()
                self.check_reader.side_effect = check
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
        self.assertFalse(self.writes)

    def test_last_pr_read_catches_retarget_or_exemption_without_a_push(self):
        for obj, changes in ((self.pr["base"], {"ref": "release"}),
                             (self.pr, {"labels": [{"name": "sdd:exempt"}]})):
            def relay(args, *, timeout):
                response = self.relay(args, timeout=timeout)
                if self.attempts and args[:2] == ["api", "graphql"] and "viewerCanUpdate" in args[3]:
                    obj.update(changes)
                return response

            with self.subTest(changes=changes), patch.dict(obj):
                self.reset_draft()
                self.api.relay = relay
                with self.assertRaises(recovery.Ineligible):
                    self.promote()
                self.assertFalse(self.writes)

    def test_in_flight_push_or_hold_reports_actual_state_and_alerts(self):
        for race in ("push", "push restored", "label", "return", "other actor"):
            with self.subTest(race=race):
                self.reset_draft()

                def race_write():
                    response = self.accept()
                    if race == "push":
                        self.pr["head"]["sha"] = "d" * 40
                    elif race == "push restored":
                        return response.replace(HEAD, "d" * 40)
                    elif race == "label":
                        self.pr["labels"] = [{"name": readiness.HOLD_LABEL}]
                    elif race == "return":
                        self.pr["draft"] = True
                        self.holds = replace(self.holds, clear=False, round_id="returned:34")
                        raise TimeoutError
                    else:
                        self.holds = replace(self.holds, ready_event=replace(self.holds.ready_event, actor_id=82))
                    return response

                self.during_write = race_write
                result = self.promote()
                self.assertEqual(result.result, "disputed")
                self.assertEqual(result.head, self.pr["head"]["sha"])
                self.assertEqual(result.state, "draft" if race == "return" else "ready")
                self.assertIn("maintainer", result.alert.lower())
                self.assertEqual(self.attempts[0].result, "disputed")
                self.assertEqual(len(self.writes), 1)

    def test_lost_response_reconciles_from_github_instead_of_retrying(self):
        def timeout():
            self.accept()
            raise TimeoutError

        self.during_write = timeout
        self.assertEqual(self.promote().result, "confirmed")
        self.assertEqual(len(self.writes), 1)

    def test_ready_flag_without_verified_actor_is_not_confirmation(self):
        def missing_event():
            response = self.accept()
            self.holds = replace(self.holds, ready_event=None)
            return response

        self.during_write = missing_event
        result = self.promote()
        self.assertEqual((result.result, result.state, result.head), ("uncertain", "ready", HEAD))
        self.assertTrue(result.alert)
        self.assertEqual(len(self.writes), 1)

    def test_denied_or_unconfirmed_attempt_is_not_repeated(self):
        for reply, expected in (({"errors": [{"type": "FORBIDDEN"}]}, "denied"), ({}, "uncertain")):
            with self.subTest(expected=expected):
                self.reset_draft()
                self.during_write = lambda: json.dumps(reply)
                result = self.promote()
                self.assertEqual((result.result, result.state, result.head), (expected, "draft", HEAD))
                with self.assertRaises(recovery.Ineligible):
                    self.promote(lambda evidence: self.attempts[0])
                self.assertEqual(len(self.writes), 1)

    def test_missing_readback_does_not_confirm_the_mutation(self):
        def lost_readback():
            response = self.accept()
            self.api.gh = lambda args, timeout: "not JSON"
            return response

        self.during_write = lost_readback
        result = self.promote()
        self.assertEqual((result.result, result.state, result.head), ("uncertain", "unknown", None))
        self.assertTrue(result.alert)
        self.assertEqual(len(self.writes), 1)
