"""Offline Git and Actions fixtures for validation tiers."""

from contextlib import chdir, redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from tooling.ci import validation, validation_drivers as drivers
from tooling.tests.test_supply_chain import CI, job_block, run_script, step_block


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tooling/ci/validation.py"
LATENCY = "tooling/repo/actions_latency.py"
PR_REF = "refs/pull/7/merge"
sys.path.insert(0, str(ROOT / "tooling/ci"))


class SuiteRunnerTest(unittest.TestCase):
    def test_count_only_completion_cannot_prove_either_suite(self):
        claimed = subprocess.CompletedProcess([], 0, stdout=b"1\n")
        with patch.object(validation.subprocess, "run", return_value=claimed):
            self.assertNotEqual(validation.run_suites(validation.FULL), 0)

    def test_inventory_covers_only_the_reviewed_projection(self):
        for suite, expected, excluded in (("latency", 439, 4), ("duration", 413, 1)):
            path = ROOT / (validation.SUITES[suite].replace(".", "/") + ".py")
            source = path.read_text(encoding="utf-8")
            inventory = drivers.inventory(suite, source)
            self.assertEqual(len(inventory.project), expected)
            self.assertEqual(len(inventory.harness), excluded)
            self.assertIn("repr(evidence)" if suite == "latency" else "options['check']",
                          "\n".join(inventory.project.values()))
            with self.assertRaises(ValueError):
                drivers.inventory(suite, source.replace("assertNotIn", "assertIn", 1))

    def full(self, root):
        return subprocess.run([sys.executable, "-I", "-B", RUNNER, "full"], cwd=root,
                              capture_output=True, text=True, timeout=240)

    def test_full_runs_both_shipped_suites(self):
        result = self.full(ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        for suite in ("latency", "duration"):
            self.assertRegex(result.stdout, rf"(?m)^{suite}: [1-9]\d* tests passed$")

    def test_full_requires_completion_of_each_suite_without_a_mapping(self):
        from validation_evidence import INVENTORIES

        passing = "import unittest\nclass Tests(unittest.TestCase):\n    def test_one(self): pass\n"
        cases = {
            "failure": passing.replace("pass", "self.fail()"),
            "skipped": passing.replace("pass", "self.skipTest('not run')"),
            "empty": "",
            "load error": "raise ImportError('unavailable')",
            "partial": passing + "    def test_two(self): pass\n"
                       "    def run(self, result):\n        super().run(result)\n        result.stop()\n",
            "early success": passing.replace("pass", "raise SystemExit(0)"),
            "interrupted": "import os\nos.write(1, b'1\\n')\nos._exit(0)\n",
        }
        for name, source in cases.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                drivers.inventory("duration", source)
        _, count, digest = INVENTORIES["latency"]
        good = subprocess.CompletedProcess([], 0, stdout=f"{count} {digest}\n".encode())
        for code, data in ((1, good.stdout), (0, b""), (0, b"0\n"), (0, b"1\n"),
                           (0, good.stdout), (0, good.stdout * 2)):
            failed = subprocess.CompletedProcess([], code, stdout=data)
            out, err = StringIO(), StringIO()
            with (self.subTest(code=code, size=len(data)), patch.object(validation, "MAPPING", {}),
                  patch.object(validation.subprocess, "run", side_effect=[good, failed]),
                  redirect_stdout(out), redirect_stderr(err)):
                self.assertNotEqual(validation.run_suites(validation.FULL), 0)
                self.assertIn(f"latency: {count} tests passed", out.getvalue())
                self.assertIn("duration", err.getvalue())
                self.assertNotIn("duration:", out.getvalue())

    def test_malformed_observation_cannot_satisfy_expected_exception(self):
        driver = drivers.Driver(ROOT, ROOT, "latency")
        with patch.object(driver, "exchange", side_effect=ValueError("missing data")):
            with self.assertRaises(drivers.ObservationError):
                driver.call("latency.parse_args", [])

    def test_missing_destination_writes_or_replayed_observations_cannot_pass(self):
        driver = drivers.Driver(ROOT, ROOT, "latency")
        driver.api()
        driver.stream = Mock()
        driver.captures = []
        dest = drivers.wire.Record("Evidence", {"events": [], "actions": [], "gaps": []})
        data = ["record", "Evidence", drivers.wire.encode(dest.values), ["dict", []], "same"]
        for seq in (1, 1):
            with patch.object(drivers.wire, "receive", return_value=[seq, "value", data]):
                with self.assertRaises(drivers.ObservationError):
                    driver.call("reader.add_to", 1, dest)


def pr_run(run_id, action, base, head, candidate):
    pr = {
        "number": 7, "state": "open", "draft": action != "ready_for_review", "merge_commit_sha": candidate,
        "base": {"ref": "main", "sha": base, "repo": {"id": 42}},
        "head": {"ref": "topic", "sha": head, "repo": {"id": 42}},
    }
    return {
        "run_id": run_id, "run_attempt": 1, "sha": candidate, "ref": PR_REF,
        "repository_id": 42, "event_name": "pull_request",
        "event": {"action": action, "number": 7, "pull_request": pr},
    }


class ValidationFixture(unittest.TestCase):
    base_files = (LATENCY, RUNNER.relative_to(ROOT))

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def tree(self, run):
        return self.git("rev-parse", run["sha"] + "^{tree}")

    def prepare_base(self):
        for path in self.base_files:
            dest = self.repo / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / path).read_bytes())

    def setUp(self):
        self.repo = Path(self.enterContext(TemporaryDirectory()))
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.prepare_base()
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("checkout", "-qb", "topic")
        with (self.repo / LATENCY).open("a", encoding="utf-8") as source:
            source.write("\n# Isolated draft change\n")
        self.git("commit", "-qam", "edit latency")
        self.head = self.git("rev-parse", "HEAD")

        self.git("checkout", "-q", "--detach", self.base)
        (self.repo / "other.txt").write_text("unrelated base change\n", encoding="utf-8")
        self.git("add", "other.txt")
        self.git("commit", "-qm", "advance base")
        new_base = self.git("rev-parse", "HEAD")
        self.updated = pr_run(103, "synchronize", new_base, self.head, self.merge_topic(new_base))

        candidate = self.merge_topic(self.base)
        self.git("update-ref", PR_REF, candidate)
        self.draft = pr_run(101, "opened", self.base, self.head, candidate)
        self.ready = pr_run(102, "ready_for_review", self.base, self.head, candidate)

        # A squash queue build can share the candidate's tree but not its commit.
        queued = self.git("commit-tree", "HEAD^{tree}", "-p", self.base, "-m", "queue entry")
        ref = f"refs/heads/gh-readonly-queue/main/pr-7-{self.head}"
        self.git("update-ref", ref, queued)
        group = {"head_ref": ref, "head_sha": queued, "base_ref": "refs/heads/main", "base_sha": self.base}
        self.queue = {
            "run_id": 104, "run_attempt": 1, "sha": queued, "ref": ref,
            "event_name": "merge_group", "event": {"action": "checks_requested", "merge_group": group},
        }

    def merge_topic(self, base):
        self.git("checkout", "-q", "--detach", base)
        self.git("merge", "-q", "--no-ff", "-m", "test merge", "topic")
        return self.git("rev-parse", "HEAD")


class ValidationFixtureTest(ValidationFixture):
    def test_draft_and_ready_test_the_same_isolated_merge(self):
        self.assertEqual(self.git("diff", "--name-status", f"{self.base}...{self.head}"), f"M\t{LATENCY}")
        self.assertEqual(self.git("show", "-s", "--format=%P", "HEAD"), f"{self.base} {self.head}")
        self.assertEqual(self.draft["event"]["action"], "opened")
        self.assertTrue(self.draft["event"]["pull_request"]["draft"])
        self.assertEqual(self.ready["event"]["action"], "ready_for_review")
        self.assertFalse(self.ready["event"]["pull_request"]["draft"])
        self.assertNotEqual(self.draft["run_id"], self.ready["run_id"])
        self.assertEqual(self.tree(self.draft), self.tree(self.ready))
        for run in (self.draft, self.ready):
            pr = run["event"]["pull_request"]
            self.assertEqual((pr["base"]["sha"], pr["head"]["sha"]), (self.base, self.head))
            self.assertEqual(self.git("rev-parse", run["ref"]), run["sha"])
            self.assertEqual(run["sha"], self.git("rev-parse", "HEAD"))
            self.assertEqual(self.git("diff", "--name-status", self.base, run["sha"]), f"M\t{LATENCY}")

    def test_new_base_invalidates_the_old_candidate_even_with_the_same_head(self):
        old, new = self.ready["sha"], self.updated["sha"]
        pr = self.updated["event"]["pull_request"]
        self.assertEqual(pr["head"]["sha"], self.head)
        self.assertNotEqual(self.git("rev-parse", f"{old}^1"), pr["base"]["sha"])
        self.assertEqual(self.git("show", "-s", "--format=%P", new), f'{pr["base"]["sha"]} {self.head}')
        self.assertNotEqual(self.tree(self.ready), self.tree(self.updated))

    def test_queue_checks_its_own_commit_even_for_an_identical_tree(self):
        group = self.queue["event"]["merge_group"]
        self.assertEqual(self.queue["event"]["action"], "checks_requested")
        self.assertEqual(group["base_sha"], self.base)
        self.assertEqual(self.queue["sha"], group["head_sha"])
        self.assertEqual(self.git("rev-parse", group["head_ref"]), group["head_sha"])
        self.assertEqual(self.git("rev-parse", f'{group["head_sha"]}^1'), self.base)
        self.assertNotIn(group["head_sha"], (self.head, self.ready["sha"]))
        self.assertEqual(self.tree(self.ready), self.tree(self.queue))


class DraftSelectionTest(ValidationFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(chdir(self.repo))
        self.live = deepcopy(self.draft["event"]["pull_request"])

    def assertFull(self, run, live):
        selection = validation.select(run, live)
        self.assertEqual(selection.tier, "full")
        self.assertEqual(selection.suite_ids, ("latency", "duration"))
        self.assertEqual(selection.deferred_ids, ())
        self.assertTrue(selection.reason)
        return selection

    def test_isolated_first_attempt_binds_the_actual_candidate_and_inputs(self):
        for action in ("opened", "reopened", "synchronize"):
            self.draft["event"]["action"] = action
            result = validation.select(self.draft, self.live)
            self.assertEqual((result.tier, result.suite_ids, result.deferred_ids),
                             ("focused", ("latency",), ("duration",)))
            target = result.target
            self.assertEqual((target.repository_id, target.number, target.event, target.action, target.draft),
                             (42, 7, "pull_request", action, True))
            self.assertEqual((target.head, target.base, target.policy_revision), (self.head, self.base, self.base))
            self.assertEqual((target.checkout_kind, target.tested_commit, target.tree_sha),
                             ("candidate-merge", self.draft["sha"], self.tree(self.draft)))
            self.assertRegex(target.input_digest, r"^[a-f0-9]{64}$")
        ready = self.assertFull(self.ready, self.ready["event"]["pull_request"])
        self.assertEqual(ready.target.input_digest, target.input_digest)
        with patch.dict(validation.SUITES, {"duration": "other.module"}):
            self.assertNotEqual(validation.select(self.draft, self.live).target.input_digest, target.input_digest)

    def test_missing_mapping_or_unconfirmed_identity_never_narrows(self):
        with patch.object(validation, "MAPPING", {}):
            self.assertFull(self.draft, self.live)
        for live in (None, {}, dict(self.live, draft=False), dict(self.live, state="closed"),
                     dict(self.live, number=8), dict(self.live, number=7.0), dict(self.live, merge_commit_sha=self.head),
                     dict(self.live, base=dict(self.live["base"], sha=self.head)),
                     dict(self.live, head=dict(self.live["head"], repo={"id": 99}))):
            with self.subTest(live=live):
                self.assertFull(self.draft, live)
        for change in ({"run_attempt": 2}, {"run_attempt": True}, {"repository_id": 99},
                       {"event_name": "workflow_dispatch"}, {"ref": "refs/pull/8/merge"},
                       {"event": dict(self.draft["event"], action="ready_for_review")}, {"event": {}}):
            self.assertFull(dict(self.draft, **change), self.live)
        self.assertFull(self.queue, self.live)
        self.git("checkout", "-q", "--detach", self.head)
        self.assertFull(self.draft, self.live)

    def test_each_diff_must_be_complete_and_ancestry_unambiguous(self):
        git = validation._git
        for command, output in (("merge-base", f"{self.base}\n{self.head}\n".encode()),
                                ("diff-tree", b""), ("diff-tree", b"truncated")):
            def incomplete(*args):
                if args[0] != command:
                    return git(*args)
                return git(*args)[:-1] if output == b"truncated" else output

            with self.subTest(command=command, output=output), patch.object(validation, "_git", incomplete):
                self.assertFull(self.draft, self.live)
        with patch.object(validation, "_git", side_effect=subprocess.CalledProcessError(1, "git")):
            self.assertFull(self.draft, self.live)

    def test_candidate_cannot_hide_a_shared_change_on_the_branch(self):
        self.git("checkout", "-q", "topic")
        Path("shared").touch()
        self.git("add", "shared")
        self.git("commit", "-qm", "shared input")
        head = self.git("rev-parse", "HEAD")
        candidate = self.git("commit-tree", self.tree(self.draft), "-p", self.base, "-p", head, "-m", "omit shared")
        self.git("checkout", "-q", "--detach", candidate)
        run = pr_run(107, "synchronize", self.base, head, candidate)
        self.assertFull(run, run["event"]["pull_request"])
        only_latency = validation._changes(self.base, candidate)
        with patch.object(validation, "_changes", return_value=only_latency):
            self.assertFull(run, run["event"]["pull_request"])

    def test_unreviewed_controller_or_dirty_checkout_does_not_focus(self):
        with patch.object(validation, "__file__", str(self.repo / LATENCY)):
            self.assertFull(self.draft, self.live)
        Path("extra").touch()
        self.assertFull(self.draft, self.live)

    def test_two_parent_claim_is_not_enough(self):
        for tree, first, second in ((self.head, self.head, self.base), (self.base, self.base, self.head),
                                    (self.updated["sha"], self.base, self.head)):
            candidate = self.git("commit-tree", tree + "^{tree}", "-p", first, "-p", second, "-m", "candidate")
            self.git("checkout", "-q", "--detach", candidate)
            run = pr_run(106, "synchronize", self.base, self.head, candidate)
            self.assertFull(run, run["event"]["pull_request"])

    def test_whole_pr_including_both_rename_paths_and_hostile_text(self):
        self.draft["event"]["pull_request"]["title"] = "$(touch executed)"
        self.assertEqual(validation.select(self.draft, self.live).tier, "focused")
        for change in ("unknown\n$(touch executed)", "tooling/repo/sdlc_github.py", ".github/workflows/ci.yml",
                       "tooling/ci/validation.py", "tooling/tests/test_actions_latency.py",
                       "rename", "delete", "symlink", "mode"):
            with self.subTest(change=change):
                self.git("checkout", "-q", "-B", "topic", self.head)
                path = self.repo / LATENCY
                if change == "rename":
                    path.rename(self.repo / "renamed")
                elif change in ("delete", "symlink"):
                    path.unlink()
                    if change == "symlink":
                        path.symlink_to("other.py")
                elif change == "mode":
                    path.chmod(0o755)
                else:
                    extra = self.repo / change
                    extra.parent.mkdir(parents=True, exist_ok=True)
                    extra.write_text("changed\n", encoding="utf-8")
                self.git("add", "-A")
                self.git("commit", "-qm", "additional change")
                head = self.git("rev-parse", "HEAD")
                run = pr_run(106, "synchronize", self.base, head, self.merge_topic(self.base))
                self.assertFull(run, run["event"]["pull_request"])
                self.assertFalse((self.repo / "executed").exists())


class PairedExecutionTest(ValidationFixture):
    base_files = ValidationFixture.base_files + (
        "tooling/tests/test_actions_latency.py", "tooling/tests/test_sdlc_duration.py",
        "tooling/tests/fixtures/actions_latency/comparison.json", "tooling/repo/sdlc_duration.py",
        "tooling/repo/sdlc_github.py", "tooling/ci/triage_sweep.py", "tooling/ci/auto_continue.py",
        "tooling/ci/continuation_wait.py", "tooling/ci/triage_decisions.py",
    )

    def execute(self, run, expected):
        out, err = StringIO(), StringIO()
        with chdir(self.repo), redirect_stdout(out), redirect_stderr(err):
            status = validation.validate(run, deepcopy(run["event"]["pull_request"]))
        self.assertEqual(status, expected, out.getvalue() + err.getvalue())
        return out.getvalue(), err.getvalue()

    def test_paired_draft_is_a_strict_subset_with_visible_remaining_work(self):
        draft, _ = self.execute(self.draft, 0)
        ready, _ = self.execute(self.ready, 0)
        self.assertIn("focused", draft)
        self.assertIn("deferred: duration", draft)
        self.assertIn("full", ready)
        self.assertNotIn("deferred: duration", ready)
        results = r"(?m)^(\w+): ([1-9]\d*) tests passed$"
        subset, full = dict(re.findall(results, draft)), dict(re.findall(results, ready))
        self.assertEqual(set(subset), {"latency"})
        self.assertEqual(set(full), {"latency", "duration"})
        self.assertEqual(subset["latency"], full["latency"])

    def test_passing_suites_cannot_validate_the_wrong_checkout(self):
        wrong = deepcopy(self.draft)
        wrong["event"]["pull_request"]["base"]["sha"] = self.head
        with patch.object(validation, "run_suites", return_value=0):
            self.execute(wrong, 1)

        def move_checkout(selection):
            self.git("checkout", "-q", "--detach", self.head)
            return 0

        with patch.object(validation, "run_suites", side_effect=move_checkout):
            self.execute(self.draft, 1)

    def inject_failure(self, module):
        self.git("checkout", "-q", "main")
        path = self.repo / f"tooling/repo/{module}.py"
        source = path.read_text(encoding="utf-8")
        signature = next(line for line in source.splitlines() if line.startswith("def parse_args("))
        path.write_text(source.replace(signature, signature + "\n    raise ValueError('injected failure')"),
                        encoding="utf-8")
        self.git("commit", "-qam", "failing test in both tiers' base")
        base = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "-B", "topic")
        self.git("cherry-pick", self.head)
        head = self.git("rev-parse", "HEAD")
        candidate = self.merge_topic(base)
        self.draft = pr_run(108, "opened", base, head, candidate)
        self.ready = pr_run(109, "ready_for_review", base, head, candidate)

    def test_mapped_failure_fails_both_tiers(self):
        self.inject_failure("actions_latency")
        for run in (self.draft, self.ready):
            out, err = self.execute(run, 1)
            self.assertIn("latency failed", err)
            self.assertEqual("duration:" in out, run is self.ready)

    def test_deferred_failure_fails_only_full_work(self):
        self.inject_failure("sdlc_duration")
        draft, _ = self.execute(self.draft, 0)
        self.assertIn("deferred: duration", draft)
        _, err = self.execute(self.ready, 1)
        self.assertIn("duration failed", err)
        with patch.object(validation, "MAPPING", {}):
            _, err = self.execute(self.draft, 1)
            self.assertIn("duration failed", err)

    def test_subject_is_read_only_and_has_no_runner_environment(self):
        probe = """
import os, pathlib, sys
assert not any(k.startswith(("GH_", "GITHUB_", "RUNNER_")) for k in os.environ)
assert not pathlib.Path("/subject/.git").exists()
assert not pathlib.Path(sys.argv[1]).exists()
assert os.statvfs("/subject/tooling").f_flag & os.ST_RDONLY
assert os.statvfs("/").f_flag & os.ST_RDONLY
assert not os.statvfs("/tmp").f_flag & os.ST_RDONLY
"""
        with TemporaryDirectory() as jail:
            result = subprocess.run(drivers.isolated(jail, self.repo, "-c", probe, str(ROOT)),
                                    capture_output=True, text=True, timeout=30,
                                    env=drivers.Driver(self.repo, ROOT, "latency").env)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_interrupted_subject_cannot_complete_the_driver_or_expose_output(self):
        (self.repo / LATENCY).write_text("print('private fixture')\nraise SystemExit(0)\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-B", RUNNER, "focused"], cwd=self.repo,
                                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("private fixture", result.stdout + result.stderr)
        self.assertNotIn("tests passed", result.stdout)


class LifecycleTest(ValidationFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(chdir(self.repo))
        self.api = Mock(repo="org/project")
        self.pr = self.ready["event"]["pull_request"]
        self.api.request.return_value = self.pr
        self.transition = dict(event="ready_for_review", id=45, created_at="2026-12-18T01:00:00Z")
        self.api.pages.return_value = [self.transition]
        self.created = "2026-12-18T01:00:01Z"

    def target(self, run):
        return validation.current_target(self.api, run, self.created)

    def test_prepared_draft_rechecks_live_state_and_scope_before_success(self):
        live = deepcopy(self.draft["event"]["pull_request"])
        self.api.request.return_value = live
        self.api.pages.return_value = []
        binding, tier = validation.prepare(self.api, self.draft, self.created)
        self.assertEqual(tier, "focused")
        validation.confirm(self.api, self.draft, self.created, binding, tier)
        with patch.object(validation, "MAPPING", {}):
            self.assertEqual(validation.prepare(self.api, self.draft, self.created), (binding, "full"))
            with self.assertRaises(ValueError):
                validation.confirm(self.api, self.draft, self.created, binding, tier)
        live["draft"] = False
        self.api.pages.return_value = [self.transition]
        for previous in ("focused", "full"):
            with self.assertRaises(ValueError):
                validation.confirm(self.api, self.draft, self.created, binding, previous)
        with patch("readiness_github.ready_route", return_value="native"):
            ready, tier = validation.prepare(self.api, self.ready, self.created)
            self.assertNotEqual(ready, binding)
            self.assertEqual(tier, "full")

    def test_draft_retry_and_delayed_completion_after_redraft(self):
        self.api.request.return_value = self.draft["event"]["pull_request"]
        self.api.pages.return_value = []
        binding, tier = validation.prepare(self.api, self.draft, self.created)
        retry = dict(self.draft, run_attempt=2)
        self.assertEqual(validation.prepare(self.api, retry, self.created), (binding, "full"))
        self.api.pages.return_value = [self.transition, dict(event="converted_to_draft", id=46,
                                                            created_at="2026-12-18T01:02:00Z")]
        self.assertEqual(validation.prepare(self.api, retry, self.created), ("unconfirmed", "full"))
        with self.assertRaises(ValueError):
            validation.confirm(self.api, self.draft, self.created, binding, tier)

    def test_synchronize_binds_the_actual_candidate_not_the_webhook_merge_hint(self):
        run = deepcopy(self.ready)
        run["event"]["action"] = "synchronize"
        run["event"]["pull_request"]["merge_commit_sha"] = self.updated["sha"]
        self.assertEqual(self.target(run).commit, self.ready["sha"])
        self.api.request.return_value = dict(self.pr, merge_commit_sha=self.updated["sha"])
        with self.assertRaises(ValueError):
            self.target(run)

    def test_open_reopen_synchronize_and_native_ready(self):
        with patch("readiness_github.ready_route", return_value="native") as route:
            for action in ("opened", "reopened", "synchronize", "ready_for_review"):
                run = deepcopy(self.ready)
                run["event"]["action"] = action
                self.assertEqual(self.target(run).ready_event, 45)
                self.assertEqual(validation.select(run, self.pr).tier, "full")
            route.assert_called_once()
            route.return_value = "sweep"
            with self.assertRaises(ValueError):
                self.target(self.ready)
            route.return_value = "native"
            self.api.pages.return_value.append(dict(self.transition, id=46, created_at="2026-12-18T01:01:00Z"))
            with self.assertRaises(ValueError):
                self.target(self.ready)
            self.created = "2026-12-18T01:01:01Z"
            self.assertEqual(self.target(self.ready).ready_event, 46)
            self.api.request.return_value = self.updated["event"]["pull_request"]
            with self.assertRaises(ValueError):
                self.target(self.ready)

    def test_dispatch_is_unique_and_main_is_not_a_pr(self):
        self.git("checkout", "-q", "--detach", self.head)
        self.git("update-ref", "refs/remotes/origin/main", self.base)
        run = dict(self.ready, event_name="workflow_dispatch", event={}, sha=self.head, ref="refs/heads/topic")
        self.api.pages.side_effect = [[self.pr], [self.transition]]
        self.assertEqual(self.target(run).commit, self.head)
        self.api.pages.side_effect = [[self.pr, self.pr]]
        with self.assertRaises(ValueError):
            self.target(run)
        push = self.target(dict(run, event_name="push", ref="refs/heads/main"))
        self.assertEqual((push.number, push.commit), (0, self.head))

    def test_partial_retries_must_rerun_all_jobs(self):
        run = dict(self.ready, run_attempt=2)
        jobs = [dict(name=name, id=i, run_id=102, run_attempt=2, head_sha=self.head,
                     status="completed", conclusion="success",
                     steps=[dict(name=s, status="completed", conclusion="success") for s in steps])
                for i, (name, steps) in enumerate([
                    ("Harness checks", ["Unit tests (gate ledger, SDD gates, action pins, agent rules)",
                                        "Check that agentic workflow lock files are up to date"]),
                    ("Dependency review", ["Review dependency changes"])], 1)]
        for subset in ([], jobs[:1], jobs[1:], [jobs[0], dict(jobs[1], run_attempt=1)]):
            self.api.pages.return_value = subset
            with self.assertRaisesRegex(ValueError, "Re-run all jobs"):
                validation.require_attempt(self.api, run, self.head)
        self.api.pages.return_value = jobs
        with self.assertRaisesRegex(ValueError, "Re-run all jobs"):
            validation.require_attempt(self.api, run, self.head)
        ordinary = dict(run, event=dict(run["event"], action="synchronize"))
        validation.require_attempt(self.api, ordinary, self.head)
        route = dict(jobs[0], name="Determine validation owner", id=3,
                     steps=[dict(name="Check readiness ownership", status="completed", conclusion="success")])
        for invalid in (dict(route, run_attempt=1), dict(route, steps=[]), dict(route, conclusion="skipped")):
            self.api.pages.return_value = [invalid, *jobs]
            with self.assertRaisesRegex(ValueError, "Re-run all jobs"):
                validation.require_attempt(self.api, run, self.head)
        self.api.pages.return_value = [route, *jobs]
        validation.require_attempt(self.api, run, self.head)
        self.api.pages.assert_called_with("actions/runs/102/attempts/2/jobs", "jobs")

    def test_queue_resolves_each_named_entry_and_tests_the_exact_group(self):
        a = self.queue["sha"]
        b_head = self.git("commit-tree", "HEAD^{tree}", "-p", self.base, "-m", "B")
        combined = self.git("commit-tree", "HEAD^{tree}", "-p", a, "-m", "A+B")
        with patch("validation_evidence.require_ready") as verify:
            for number, head, commit in [(7, self.head, a), (8, b_head, combined)]:
                self.git("checkout", "-q", "--detach", commit)
                ref = f"refs/heads/gh-readonly-queue/main/pr-{number}-{head}"
                run = dict(self.queue, sha=commit, ref=ref, repository_id=42)
                run["event"] = dict(self.queue["event"], merge_group=dict(
                    self.queue["event"]["merge_group"], head_ref=ref, head_sha=commit))
                pr = dict(self.pr, number=number, head=dict(self.pr["head"], sha=head))
                self.api.request.side_effect = lambda args: (pr if args[0].endswith(f"pulls/{number}")
                                                             else {"object": {"sha": commit}})
                target = self.target(run)
                self.assertEqual((target.number, target.head, target.commit), (number, commit, commit))
                self.assertEqual(verify.call_args.args[1], pr)
                self.assertEqual(validation.select(run, pr), validation.FULL)
            self.assertEqual(verify.call_count, 2)
            verify.side_effect = ValueError("missing ready proof")
            with self.assertRaisesRegex(ValueError, "missing ready"):
                self.target(run)
            with self.assertRaises(ValueError):
                self.target(dict(run, sha=a))

    def test_new_queue_run_cannot_use_pre_reopen_ready_proof(self):
        self.git("checkout", "-q", "--detach", self.queue["sha"])
        self.api.request.side_effect = lambda args: (self.pr if args[0].endswith("pulls/7")
                                                     else {"object": {"sha": self.queue["sha"]}})
        self.api.pages.return_value.append(dict(event="reopened", id=46, created_at="2026-12-18T01:01:00Z"))
        run = dict(id=102, run_attempt=1, created_at=self.created)
        self.created = "2026-12-18T01:02:00Z"
        with (patch("validation_evidence._pr_selection", return_value=(Mock(), run, None)),
              patch("validation_evidence._with_tree"), patch("validation_evidence._latest", return_value=run),
              patch("validation_evidence.verify", return_value=Mock(passed=True, run_id=102, attempt=1))):
            with self.assertRaises(ValueError):
                self.target(dict(self.queue, repository_id=42))

    def test_queue_ref_and_named_head_must_be_unambiguous(self):
        self.git("checkout", "-q", "--detach", self.queue["sha"])
        for ref in (self.queue["ref"] + "/pr-8-abcd", self.queue["ref"].replace("main", "other"),
                    self.queue["ref"].replace(self.head, self.base)):
            run = dict(deepcopy(self.queue), ref=ref, repository_id=42)
            run["event"]["merge_group"]["head_ref"] = ref
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.target(run)


class ProjectWorkflowTest(ValidationFixture):
    project = job_block("Project execution")

    def setUp(self):
        super().setUp()
        self.temp = Path(self.enterContext(TemporaryDirectory()))

    def step(self, name, run, **extra):
        event = run["event"]
        pr = event.get("pull_request", {})
        group = event.get("merge_group", {})
        env = {
            "PATH": os.environ["PATH"], "RUNNER_TEMP": str(self.temp),
            "GITHUB_SHA": run["sha"], "GITHUB_EVENT_NAME": run["event_name"], "GITHUB_REF": run["ref"],
            "BASE_SHA": pr["base"]["sha"] if pr else group.get("base_sha", ""),
            "HEAD_SHA": pr["head"]["sha"] if pr else group.get("head_sha", ""),
            "QUEUE_REF": group.get("head_ref", ""), "DEFAULT_BRANCH": "main",
            **extra,
        }
        script = run_script(step_block(self.project, name))
        return subprocess.run(["bash", "-eo", "pipefail", "-c", script], cwd=self.repo,
                              env=env, capture_output=True, text=True, timeout=30)

    def test_project_keeps_start_signal_and_marks_completed_suites_only_after_success(self):
        self.assertIn("\nrun-name: sdd-ci-merge-${{ github.sha }}\n", CI)
        checkout = step_block(self.project, "Check out")
        self.assertIn("persist-credentials: false", checkout)
        self.assertIn("fetch-depth: 0", checkout)
        self.assertNotIn("github.token", step_block(self.project, "Build and test"))
        final = job_block("Project checks")
        self.assertIn("if: always()", final)
        self.assertIn("needs: [prepare, harness, dependency-review, execution]", final)
        self.assertNotIn("Confirm current validation target", self.project)
        self.assertIn("Confirm current validation target", final)
        self.assertNotIn("continue-on-error", self.project)
        for suite, name in (("latency", "Build and test"), ("duration", "Duration suite")):
            self.assertIn(f'validation.py" {suite}', step_block(self.project, name))
            self.assertGreater(self.project.index(f"- name: Suite proof {suite}"), self.project.index("- name: " + name))
            self.assertIn(f"!cancelled() && steps.{suite}.outcome == 'success'", self.project)
        self.assertIn("github.event.pull_request.draft", CI.split("concurrency:")[1].split("jobs:")[0])
        for name in ("Harness checks", "Dependency review"):
            self.assertNotIn("focused", job_block(name))

    def test_duration_runs_after_latency_failure_but_not_after_bad_setup(self):
        step = step_block(self.project, "Duration suite")
        self.assertIn("!cancelled() && steps.verified.outcome == 'success' && env.TIER != 'focused'", step)
        self.assertNotIn("steps.latency", step)
        self.assertIn("github.run_attempt > 1 && 'full'", self.project)

    def test_assertion_rejects_stale_checkout_parents_and_dirty_files(self):
        verify = "Verify project checkout"
        self.assertEqual(self.step(verify, self.draft).returncode, 0)
        self.assertNotEqual(self.step(verify, self.updated).returncode, 0)
        self.assertNotEqual(self.step(verify, dict(self.updated, sha=self.ready["sha"])).returncode, 0)
        self.assertNotEqual(self.step(verify, self.queue).returncode, 0)
        self.git("checkout", "-q", "--detach", self.queue["sha"])
        self.assertEqual(self.step(verify, self.queue).returncode, 0)
        (self.repo / LATENCY).write_text("changed\n", encoding="utf-8")
        self.assertNotEqual(self.step(verify, self.queue).returncode, 0)
        self.git("restore", "--", LATENCY)
        (self.repo / "tooling/__init__.py").touch()
        self.assertNotEqual(self.step(verify, self.queue).returncode, 0)

    def test_first_install_never_loads_a_candidate_runner(self):
        self.git("checkout", "-q", "--detach", self.base)
        runner = RUNNER.relative_to(ROOT)
        self.git("rm", "-q", str(runner))
        self.git("commit", "-qm", "base without project runner")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "topic")
        run = {"event": {}, "event_name": "workflow_dispatch", "ref": "refs/heads/topic", "sha": self.head}
        verify = self.step("Verify project checkout", run)
        self.assertNotEqual(verify.returncode, 0)
        self.assertFalse((self.temp / "validation.py").read_bytes())
        (self.repo / runner).write_text("raise SystemExit(0)\n", encoding="utf-8")
        self.git("commit", "-qam", "replace first-install runner")
        run["sha"] = self.git("rev-parse", "HEAD")
        self.assertNotEqual(self.step("Verify project checkout", run).returncode, 0)

    def test_queue_checks_lifecycle_with_only_independently_installed_controls(self):
        controls = self.repo / "tooling/ci"
        self.git("rm", "-q", str(RUNNER.relative_to(ROOT)))
        controls.mkdir(exist_ok=True)
        for module in RUNNER.parent.glob("*.py"):
            if module.name not in ("validation.py", "validation_evidence.py"):
                (controls / module.name).write_bytes(module.read_bytes())
        self.git("add", ".")
        self.git("commit", "-qm", "base before validation tiers")
        policy = self.git("rev-parse", "HEAD")
        for name in ("validation.py", "validation_evidence.py"):
            (controls / name).write_bytes((RUNNER.parent / name).read_bytes())
        for path in ("tooling/tests/test_actions_latency.py", "tooling/tests/test_sdlc_duration.py",
                     "tooling/tests/fixtures/actions_latency/comparison.json"):
            dest = self.repo / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / path).read_bytes())
        self.git("add", ".")
        self.git("commit", "-qm", "install validation tiers")
        (controls / "validation.py").write_text("raise AssertionError('untrusted checkout')\n")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", """
import runpy, sys
from unittest.mock import Mock, patch

runner, policy, directory = sys.argv[1:]
controller = runpy.run_path(runner)
extract = controller["_controls"]
try:
    extract(policy, directory)
except ValueError:
    pass
else:
    raise AssertionError("Absent base controls must block")
scripts = extract("HEAD", directory)
controller["check_inventory"]("HEAD", scripts)
import validation_evidence as evidence

api = Mock()
api.pages.return_value = [dict(event="ready_for_review", id=42, created_at="2026-12-18T11:00:00Z")]
run = dict(id=11, run_attempt=1, created_at="2026-12-18T11:01:00Z")
proof = Mock(passed=True, run_id=11, attempt=1)
with (patch.object(evidence, "_pr_selection", return_value=(Mock(), run, None)),
      patch.object(evidence, "_with_tree"), patch.object(evidence, "_latest", return_value=run),
      patch.object(evidence, "verify", return_value=proof)):
    assert evidence.require_ready(api, {"number": 7}, 42).passed
    api.pages.return_value.append(dict(event="reopened", created_at="2026-12-18T11:02:00Z"))
    try:
        evidence.require_ready(api, {"number": 7}, 42)
    except ValueError:
        pass
    else:
        raise AssertionError("stale proof accepted")
""", RUNNER, policy, self.temp], cwd=self.repo, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_project_loads_base_controller_and_rejects_missing_driver(self):
        self.git("checkout", "-q", "topic")
        (self.repo / RUNNER.relative_to(ROOT)).write_text("raise SystemExit(0)\n", encoding="utf-8")
        tests = self.repo / "tooling/tests"
        tests.mkdir()
        for module in ("test_actions_latency", "test_sdlc_duration"):
            (tests / f"{module}.py").write_text(
                "import os, unittest\nclass Test(unittest.TestCase):\n"
                "    def test_isolated(self): self.assertNotIn('GITHUB_SHA', os.environ)\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "replace controller and provide candidate tests")
        run = pr_run(105, "opened", self.base, self.git("rev-parse", "HEAD"), self.merge_topic(self.base))
        verify = self.step("Verify project checkout", run)
        self.assertEqual(verify.returncode, 0, verify.stderr)
        self.assertEqual((self.temp / "validation.py").read_bytes(), RUNNER.read_bytes())
        with chdir(self.repo), self.assertRaisesRegex(ValueError, "not installed"):
            validation._controls(self.base, self.temp)
