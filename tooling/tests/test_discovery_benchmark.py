"""Offline checks for the read-only discovery benchmark."""

import json
import os
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

CI = Path(__file__).resolve().parents[1] / "ci"
sys.path.insert(0, str(CI))
import discovery_benchmark as benchmark  # noqa: E402
import triage_sweep  # noqa: E402


class ReplayTest(unittest.TestCase):
    def test_cli_is_repeatable_without_tools_or_credentials(self):
        command = [sys.executable, str(CI / "discovery_benchmark.py"), "replay"]
        first, second = [subprocess.run(command, env={"PATH": ""}, capture_output=True,
                                        text=True, check=True).stdout for _ in range(2)]
        self.assertEqual(first, second)
        result = json.loads(first)
        self.assertRegex(result["digest"], r"^[0-9a-f]{64}$")
        self.assertEqual(result["outputs"], [[], [7], [7, 9]])

    def test_real_resolver_is_isolated_from_workflow_inputs_and_outputs(self):
        inherited = {"PR": "999", "HANDOFF": "invalid", "GITHUB_OUTPUT": "unused",
                     "GITHUB_REPOSITORY": "other/repo", "GH_TOKEN": "unused"}
        resolve = triage_sweep.main

        def inspect():
            self.assertEqual(sys.argv[1:], ["--resolve"])
            self.assertEqual(set(os.environ), {"GITHUB_REPOSITORY", "HEAD_SHA"})
            self.assertNotEqual(os.environ["GITHUB_REPOSITORY"], inherited["GITHUB_REPOSITORY"])
            return resolve()

        with patch.dict(os.environ, inherited, clear=True), patch.object(sys, "argv", ["test", "--sweep-one"]), \
                patch.object(triage_sweep, "main", side_effect=inspect) as main, \
                patch.object(triage_sweep, "gh_text", side_effect=AssertionError("unexpected GitHub call")), \
                patch("builtins.open", side_effect=AssertionError("unexpected file access")):
            self.assertEqual(benchmark.replay()["outputs"], [[], [7], [7, 9]])
            self.assertEqual(main.call_count, 3)
            self.assertEqual(dict(os.environ), inherited)
            self.assertEqual(sys.argv, ["test", "--sweep-one"])

    def test_digest_covers_excluded_records_too(self):
        original = benchmark.replay()
        cases = benchmark.fixtures()
        cases[1]["pages"][0].append({"number": 12, "state": "closed"})
        with patch.object(benchmark, "fixtures", return_value=cases):
            changed = benchmark.replay()
        self.assertEqual(changed["outputs"], original["outputs"])
        self.assertNotEqual(changed["digest"], original["digest"])

    def test_rejects_unexpected_discovery_or_subprocess(self):
        resolve = triage_sweep.main
        for action in (lambda: triage_sweep.gh_pages("repos/other/repo/pulls"),
                       lambda: triage_sweep.gh_text(["--version"])):
            def extra_call():
                action()
                return resolve()

            with self.subTest(action=action), patch.object(triage_sweep, "main", side_effect=extra_call), \
                    patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected process")), \
                    self.assertRaises(RuntimeError):
                benchmark.replay()

    def test_resolver_errors_and_wrong_answers_never_emit_success(self):
        for target, action, reason in (("main", lambda: 1, "resolver failed"),
                                       ("write_output", lambda line: print("prs=[42]"), "unexpected resolver output")):
            with self.subTest(target=target), patch.object(triage_sweep, target, side_effect=action), \
                    patch.object(sys, "argv", ["benchmark", "replay"]), \
                    redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                self.assertNotEqual(benchmark.main(), 0)
                self.assertEqual(out.getvalue(), "")
                self.assertIn(f"replay failed: {reason}", err.getvalue())


class WorkflowTest(unittest.TestCase):
    def test_one_guarded_pair_only(self):
        workflows = CI.parents[1] / ".github/workflows"
        text = (workflows / "discovery-benchmark.yml").read_text()
        self.assertEqual(re.findall(r"^  ([\w-]+):", text, re.M),
                         ["workflow_dispatch", "contents", "pull-requests", "discover"])
        self.assertIn("name: Discovery runner benchmark\n", text)
        self.assertNotIn("Discovery runner benchmark", (workflows / "sdd-triage-sweep.yml").read_text())
        self.assertIn("confirm:", text)
        self.assertIn("type: boolean\n        default: false", text)
        guard = text.split("    if: ", 1)[1].split("    strategy:", 1)[0]
        self.assertEqual(" ".join(guard.split()).removeprefix(">- "), (
            "inputs.confirm && github.run_attempt == '1' && "
            "github.ref == format('refs/heads/{0}', github.event.repository.default_branch) && "
            "vars.SDD_BENCHMARK_ACTOR_ID != '' && github.actor_id == vars.SDD_BENCHMARK_ACTOR_ID"))
        self.assertIn("fail-fast: false\n      matrix:\n        runner: [ubuntu-latest, ubuntu-slim]\n"
                      "    runs-on: ${{ matrix.runner }}\n    timeout-minutes: 5\n", text)
        self.assertNotRegex(text, r"needs:|concurrency:|environment:|max-parallel:|write|--sweep|dispatches")
        self.assertIn("permissions:\n  contents: read\n  pull-requests: read", text)
        self.assertEqual(text.count("permissions:"), 1)
        self.assertEqual(text.count("uses:"), 1)
        self.assertRegex(text, r"uses: actions/checkout@[0-9a-f]{40} # v\d+\.\d+\.\d+")
        for setting in ("ref: ${{ github.sha }}", "persist-credentials: false",
                        "sparse-checkout: tooling/ci", "shell: bash", 'test "$HOSTING" = github-hosted',
                        'test "$(git rev-parse HEAD)" = "$GITHUB_SHA"', *benchmark.STEPS):
            self.assertIn(setting, text)
        self.assertEqual(text.count("github.token"), 1)
        self.assertEqual(text.count("discovery_benchmark.py permission"), 1)
        self.assertIn('permission >> "$GITHUB_OUTPUT"', text)
        self.assertIn("discovery_benchmark.py probe", text.split("GH_TOKEN:")[1].split("\n      - ")[1])

    def test_permission_discards_response_and_diagnostics_even_on_timeout(self):
        for result in (0, 1, FileNotFoundError(), subprocess.TimeoutExpired("gh", 10)):
            with self.subTest(result=result), patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r"}, clear=True), \
                    patch.object(sys, "argv", ["benchmark", "permission"]), \
                    patch.object(subprocess, "run") as run, redirect_stdout(StringIO()) as out, \
                    redirect_stderr(StringIO()) as err:
                if isinstance(result, Exception):
                    run.side_effect = result
                else:
                    run.return_value = subprocess.CompletedProcess([], result, "private", "diagnostic")
                self.assertEqual(benchmark.main(), 0)
                run.assert_called_once_with(["gh", "api", "--method", "GET", "repos/o/r/pulls?per_page=1"],
                                            timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.assertRegex(out.getvalue(), rf"^ok={str(result == 0).lower()}\nelapsed_ms=\d+\n$")
                self.assertEqual(err.getvalue(), "")

    def test_probe_records_failures_without_skipping_replay(self):
        for denied, missing, mismatch in ((False, False, False), (True, False, False),
                                          (False, True, False), (False, False, True)):
            env = {"GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": "b" * 40,
                   "LABEL": "ubuntu-slim", "READ_OK": str(not denied).lower(), "READ_MS": "125"}

            def version(cmd, **kwargs):
                if missing and cmd[0] == "jq":
                    raise FileNotFoundError()
                return subprocess.CompletedProcess(cmd, 0, f"{cmd[0]} 2.3.4\nprivate")

            with self.subTest(env=env, missing=missing, mismatch=mismatch), patch.dict(os.environ, env, clear=True), \
                    patch.object(subprocess, "run", side_effect=version), patch.object(sys, "argv", ["test", "probe"]), \
                    patch.object(triage_sweep, "main", wraps=triage_sweep.main) as resolve, \
                    redirect_stdout(StringIO()) as out:
                if mismatch:
                    resolve.return_value = 1
                self.assertEqual(benchmark.main(), int(denied or missing or mismatch))
                self.assertEqual(len(out.getvalue().splitlines()), 1)
                self.assertTrue(out.getvalue().startswith("DISCOVERY_RESULT="))
                self.assertNotIn("private", out.getvalue())
                evidence = json.loads(out.getvalue().split("=", 1)[1])
                self.assertEqual((evidence["label"], evidence["run_id"], evidence["attempt"], evidence["sha"]),
                                 ("ubuntu-slim", 42, 1, env["GITHUB_SHA"]))
                self.assertEqual(evidence["read_ok"], not denied)
                self.assertEqual(evidence["read_ms"], 125)
                self.assertEqual(set(evidence["versions"]), {"python", "git", "gh", "jq", "bash", "timeout"})
                self.assertEqual(evidence["versions"]["jq"] is None, missing)
                self.assertEqual(evidence["outputs"], None if mismatch else [[], [7], [7, 9]])
                self.assertEqual(resolve.call_count, 1 if mismatch else 3)


class CollectionTest(unittest.TestCase):
    def setUp(self):
        self.repo = {"full_name": "o/r", "default_branch": "main"}
        self.run = {"id": 42, "run_attempt": 1, "repository": self.repo, "head_repository": self.repo,
                    "path": ".github/workflows/discovery-benchmark.yml", "event": "workflow_dispatch",
                    "head_sha": "a" * 40, "head_branch": "main", "created_at": "2026-12-17T08:00:00Z"}
        self.jobs = []
        self.logs = {}
        for job_id, label in enumerate(("ubuntu-latest", "ubuntu-slim"), 20):
            self.jobs.append({"id": job_id, "name": f"Discovery ({label})", "labels": [label],
                              "run_id": 42, "run_attempt": 1, "head_sha": self.run["head_sha"],
                              "status": "completed", "conclusion": "success",
                              "created_at": "2026-12-17T08:00:01Z", "started_at": "2026-12-17T08:00:08Z",
                              "completed_at": "2026-12-17T08:00:12Z", "html_url": "https://invalid/private"})
            evidence = {"label": label, "sha": self.run["head_sha"], "run_id": 42, "attempt": 1,
                        "versions": {tool: "1.2" for tool in ("python", *benchmark.TOOLS)},
                        "read_ok": True, "read_ms": 125, **benchmark.replay()}
            self.logs[job_id] = self.marker(evidence)

    @staticmethod
    def marker(data):
        return "2026-12-17T08:00:10.1234567Z DISCOVERY_RESULT=" + json.dumps(data) + "\n"

    def collect(self, *, repo="o/r", run="42", attempt="1", count=None, invalid=False):
        self.calls = []
        endpoint = f"repos/o/r/actions/runs/42/attempts/{attempt}"
        responses = {
            "repos/o/r": self.repo,
            endpoint: self.run,
            f"{endpoint}/jobs": {
                "total_count": len(self.jobs) if count is None else count, "jobs": self.jobs},
            **{f"repos/o/r/actions/jobs/{k}/logs": v for k, v in self.logs.items()},
        }

        def get(command, **kwargs):
            self.assertEqual(command[:-1], ["gh", "api", "--hostname", "github.com", "--method", "GET"])
            self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
            self.calls.append(command[-1])
            data = responses[command[-1]]
            if isinstance(data, dict):
                data = json.dumps(data)
            process = MagicMock()
            process.__enter__.return_value = process
            process.stdout = BytesIO((data or "private diagnostic").encode())
            process.wait.return_value = int(data is None)
            return process

        args = ["test", "collect", "--repo", repo, "--run", run, "--attempt", attempt]
        with patch.object(sys, "argv", args), patch.object(subprocess, "Popen", side_effect=get), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            status = benchmark.main()
        self.assertNotIn("private", out.getvalue() + err.getvalue())
        if invalid:
            self.assertNotEqual(status, 0)
            self.assertTrue(err.getvalue().strip())
            self.assertEqual(out.getvalue(), "")
            return
        self.assertEqual(status, 0, err.getvalue())
        return json.loads(out.getvalue())

    def test_collect_exact_attempt_and_timestamped_markers_only(self):
        self.jobs.reverse()
        self.logs[20] = ("2026-12-17T08:00:09Z echo DISCOVERY_RESULT=private\n"
                         "DISCOVERY_RESULT=private\n" + self.logs[20])
        record = self.collect()
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(record["event"], "workflow_dispatch")
        self.assertEqual(record["workflow"], self.run["path"])
        self.assertEqual(record["created_at"], self.run["created_at"])
        self.assertEqual((record["repository"], record["run_id"], record["attempt"]), ("o/r", 42, 1))
        self.assertEqual((record["branch"], record["sha"]), ("main", self.run["head_sha"]))
        self.assertEqual(record["limitations"], [])
        for raw in self.jobs:
            label = raw["labels"][0]
            job = record["slots"][label]
            self.assertEqual(job["url"], f"https://github.com/o/r/actions/runs/42/job/{raw['id']}")
            self.assertEqual(job["job_id"], raw["id"])
            self.assertEqual(job["label"], label)
            self.assertEqual(job["sha"], self.run["head_sha"])
            for key in ("created_at", "started_at", "completed_at", "status", "conclusion"):
                self.assertEqual(job[key], raw[key])
            self.assertEqual(job["probe"]["outputs"], [[], [7], [7, 9]])
            self.assertEqual(job["limitations"], [])

    def test_missing_job_expired_log_and_failure_remain_visible(self):
        self.jobs.pop()
        self.jobs[0].update(conclusion="timed_out", started_at=None)
        self.logs[20] = None
        slots = self.collect()["slots"]
        self.assertIsNone(slots["ubuntu-slim"]["job_id"])
        self.assertIn("missing job", slots["ubuntu-slim"]["limitations"])
        self.assertEqual(slots["ubuntu-latest"]["conclusion"], "timed_out")
        self.assertIsNone(slots["ubuntu-latest"]["started_at"])
        self.assertIsNone(slots["ubuntu-latest"]["probe"])
        self.assertIn("log unavailable", slots["ubuntu-latest"]["limitations"])
        self.assertEqual(len(self.calls), 4)

    def test_rerun_is_not_a_new_sample_and_cannot_reuse_original_logs(self):
        self.run["run_attempt"] = 2
        for job in self.jobs:
            job["run_attempt"] = 2
        record = self.collect(attempt="2")
        self.assertEqual(record["attempt"], 2)
        self.assertIn("rerun", record["limitations"])
        self.assertIn("repos/o/r/actions/runs/42/attempts/2/jobs", self.calls)
        for slot in record["slots"].values():
            self.assertIsNone(slot["probe"])
            self.assertIn("missing or invalid probe", slot["limitations"])

    def test_checkout_failure_without_marker_identifies_check_not_arbitrary_step_text(self):
        self.jobs[0].update(conclusion="failure", steps=[
            {"name": "Verify hosted checkout", "conclusion": "failure"},
            {"name": "private", "conclusion": "failure"}])
        self.logs[20] = "2026-12-17T08:00:09Z checkout error: private\n"
        job = self.collect()["slots"]["ubuntu-latest"]
        self.assertIn("failed: Verify hosted checkout", job["limitations"])
        self.assertIsNone(job["probe"])

    def test_never_select_a_favorable_duplicate_or_follow_extra_jobs(self):
        self.jobs.append(dict(self.jobs[0], id=22))
        record = self.collect()
        self.assertTrue(record["limitations"])
        self.assertIsNone(record["slots"]["ubuntu-latest"]["probe"])
        self.assertIsNotNone(record["slots"]["ubuntu-slim"]["probe"])
        self.assertEqual(len(self.calls), 4)

    def test_untrusted_or_missing_markers_cannot_supply_evidence(self):
        original = self.logs[20]
        data = json.loads(original.split("=", 1)[1])
        bad = ["", original * 2, self.marker({"invalid": "private"}), original.replace("1.2", "private"),
               original.replace('"attempt": 1', '"attempt": 2, "attempt": 1')]
        for change in ({"label": "ubuntu-slim"}, {"sha": "b" * 40}, {"attempt": 2}, {"run_id": 43},
                       {"read_ok": 1}, {"read_ms": -1}, {"versions": {}}, {"digest": "private"},
                       {"outputs": [[], [True], [7, 9]]}, {"extra": "private"}):
            bad.append(self.marker(dict(data, **change)))
        for log in bad:
            with self.subTest(log=log):
                self.logs[20] = log
                slots = self.collect()["slots"]
                self.assertIsNone(slots["ubuntu-latest"]["probe"])
                self.assertTrue(slots["ubuntu-latest"]["limitations"])
                self.assertIsNotNone(slots["ubuntu-slim"]["probe"])

    def test_invalid_requests_never_reach_gh(self):
        for args in ({"repo": "../r"}, {"repo": "a/r?x"}, {"repo": "a/b/c"}, {"repo": "a/."},
                     {"run": "0"}, {"run": "42/logs"}, {"attempt": "+1"}, {"attempt": "0"}):
            with self.subTest(args=args):
                self.collect(invalid=True, **args)
                self.assertEqual(self.calls, [])

    def test_rejects_unverified_identity_before_log_download(self):
        for record, changes in (
            (self.run, [{"event": "push"}, {"path": "other.yml"}, {"head_branch": "other"},
                        {"id": 21}, {"head_sha": "bad"}, {"run_attempt": 2}, {"repository": {"full_name": "x/y"}},
                        {"created_at": "private"}, {"head_repository": {"full_name": "fork/r"}}]),
            (self.jobs[1], [{"run_id": 1}, {"run_attempt": 2}, {"head_sha": "b" * 40}, {"id": 20},
                            {"id": True}, {"labels": ["ubuntu-latest"]}, {"head_branch": "other"}]),
        ):
            for change in changes:
                with self.subTest(change=change), patch.dict(record, change):
                    self.collect(invalid=True)
                    self.assertFalse(any(path.endswith("/logs") for path in self.calls))
        self.collect(invalid=True, count=3)

    def test_bound_log_bytes_and_time(self):
        self.logs[20] += "x" * (1024 * 1024)
        with patch.object(benchmark, "Timer", wraps=benchmark.Timer) as timer:
            self.assertIsNone(self.collect()["slots"]["ubuntu-latest"]["probe"])
            self.assertEqual(timer.call_count, 5)
            self.assertLessEqual(timer.call_args.args[0], 30)
