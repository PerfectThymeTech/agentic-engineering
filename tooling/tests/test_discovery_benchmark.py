"""Offline checks for the read-only discovery benchmark."""

import json
import os
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from decimal import Decimal
from functools import cache
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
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
        self.assertIn("      - name: Check Python compatibility\n"
                      "        run: python3 -c ", text.split("      - name: Check PR read access once")[0])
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
                        "versions": {"python": "3.12", **dict.fromkeys(benchmark.TOOLS, "1.2")},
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
        report = benchmark.report([record], WINDOWS[:1])
        self.assertEqual(report.count("| 1 | 1 | 7 / 7 | 4 / 4 |"), 2)
        self.assertIn("Retain `ubuntu-latest`", report)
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

    def test_fractional_timestamps_with_python_310_parser(self):
        def fromisoformat(value):
            fraction = re.search(r"\.(\d+)", value)
            if fraction and len(fraction[1]) not in (3, 6):
                raise ValueError("unsupported fractional precision")
            return datetime.fromisoformat(value)

        with patch.object(benchmark, "datetime") as parser:
            parser.fromisoformat.side_effect = fromisoformat
            record = self.collect()
            for job in record["slots"].values():
                self.assertIsNotNone(job["probe"])
            for width in range(1, 10):
                digits = "123456789"[:width]
                with self.subTest(width=width):
                    actual = benchmark.seconds(f"1970-01-01T00:00:01.{digits}Z")
                    self.assertEqual(actual, Decimal(f"1.{digits}"))

    def test_utc_midnight_boundary_preserves_nanoseconds(self):
        last = benchmark.seconds("2026-12-17T23:59:59.999999999Z")
        midnight = benchmark.seconds("2026-12-18T00:00:00Z")
        self.assertEqual(midnight - last, Decimal("0.000000001"))

    def test_invalid_utc_timestamps_are_rejected(self):
        for value in ("2026-02-29T08:00:10.1234567Z", "2026-12-17T24:00:00Z", "2026-12-17T24:00:00.1Z",
                      "2026-12-17T08:00:10.Z", "2026-12-17T08:00:10.1234567890Z",
                      "2026-12-17T08:00:10.123456xZ", "2026-12-17T08:00:10.1+00:00"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                benchmark.seconds(value)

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

    def test_python_failure_without_marker_is_not_a_failed_pr_read(self):
        self.jobs[1].update(conclusion="failure", steps=[
            {"name": "Check Python compatibility", "conclusion": "failure"},
            {"name": "Check PR read access once", "conclusion": "skipped"}])
        self.logs[21] = "2026-12-17T08:00:09Z private: python3: command not found\n"
        record = self.collect()
        self.assertIsNone(record["slots"][SLIM]["probe"])
        self.assertEqual(record["slots"][BASE]["probe"]["outputs"], [[], [7], [7, 9]])
        report = benchmark.report([record], WINDOWS[:1])
        self.assertIn("failed: Check Python compatibility", report)
        self.assertIn("| unknown | fail |", report)
        self.assertNotIn("failed: Check PR read access once", report)
        self.assertNotIn("private", report)
        self.assertIn("Retain `ubuntu-latest`", report)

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


WINDOWS = ["2026-12-17T08:00:00Z/2026-12-17T09:00:00Z", "2026-12-17T09:00:00Z/2026-12-17T10:00:00Z"]
BASE, SLIM = benchmark.LABELS


@cache
def replay_json():
    return json.dumps(benchmark.replay())


def sample(run=1, window=0, pickup=(20, 18), attempt=1):
    start = datetime(2026, 12, 17, 8 + window)

    def at(seconds):
        return (start + timedelta(seconds=seconds)).isoformat() + "Z"

    sha = "a" * 40
    slots = {}
    for i, label in enumerate(benchmark.LABELS):
        job_id = run * 100 + attempt * 2 + i
        probe = {"run_id": run, "attempt": attempt, "label": label, "sha": sha, "read_ok": True, "read_ms": 125,
                 "versions": {"python": "3.12", **dict.fromkeys(benchmark.TOOLS, "1.2")}, **json.loads(replay_json())}
        slots[label] = {"label": label, "job_id": job_id, "sha": sha, "status": "completed", "conclusion": "success",
                        "url": f"https://github.com/o/r/actions/runs/{run}/job/{job_id}", "limitations": [],
                        "created_at": at(0), "started_at": at(pickup[i]), "completed_at": at(pickup[i] + 4),
                        "probe": probe}
    return {"repository": "o/r", "branch": "main", "sha": sha, "workflow": benchmark.WORKFLOW,
            "event": "workflow_dispatch", "created_at": at(0), "run_id": run, "attempt": attempt,
            "slots": slots, "limitations": []}


class MetricsTest(unittest.TestCase):
    def test_dependency_wait_real_zero_and_eligibility_offset(self):
        record = sample(pickup=(37, 0))
        record["slots"][BASE]["prerequisite_completed_at"] = "2026-12-17T08:00:30Z"
        windows, outside = benchmark.analyze([record], WINDOWS)
        self.assertEqual(outside, [])
        baseline = windows[0].rows[BASE].samples[0]
        self.assertEqual((baseline.wait, baseline.pickup, baseline.execution), (30, 7, 4))
        self.assertEqual(windows[0].rows[SLIM].samples[0].pickup, 0)
        self.assertEqual(windows[0].offsets, [30])
        self.assertFalse(windows[1].rows[SLIM].samples)

    def test_median_and_nearest_rank_do_not_round_before_comparison(self):
        self.assertEqual(benchmark.distribution([]), (None, None))
        self.assertEqual(benchmark.distribution([9, 3, 5]), (5, 9))
        self.assertEqual(benchmark.distribution(list(range(20, 0, -1))), (10.5, 19))
        records = [sample(1, pickup=(1.000001, 0)), sample(2, pickup=(2, 200))]
        windows, _ = benchmark.analyze(records, WINDOWS)
        times = [t.pickup for t in windows[0].rows[BASE].samples]
        self.assertEqual(benchmark.distribution(times), (Decimal("1.5000005"), 2))
        self.assertEqual(len(windows[0].rows[SLIM].samples), 2)

    def test_failed_attempts_stay_in_denominator_and_reruns_do_not_replace_them(self):
        records = [sample(i) for i in range(1, 7)]
        for record, conclusion in zip(records, ("failure", "timed_out", "cancelled", "skipped", None, "success")):
            record["slots"][SLIM]["conclusion"] = conclusion
        records[1]["slots"][SLIM]["started_at"] = None
        records.append(sample(1, attempt=2))
        windows, _ = benchmark.analyze(records, WINDOWS)
        latest, slim = (windows[0].rows[label] for label in benchmark.LABELS)
        self.assertEqual((slim.failed, slim.total, latest.total), (2, 4, 7))
        self.assertEqual([slim.counts[k] for k in ("cancelled", "skipped", "unknown")], [1, 1, 1])
        self.assertEqual(len(slim.samples), 1)
        self.assertEqual(len(latest.samples), 1)
        self.assertIn("rerun", " ".join(windows[0].problems))

    def test_pair_exclusions_do_not_drop_successes_from_reliability(self):
        for change in ({"completed_at": None}, {"completed_at": "2026-12-17T08:00:01Z"},
                       {"created_at": "2026-12-17T07:59:59Z"}, {"prerequisite_completed_at": None},
                       {"prerequisite_completed_at": "2026-12-17T08:00:40Z"}, {"probe": None}):
            with self.subTest(change=change):
                record = sample()
                record["slots"][BASE].update(change)
                windows, _ = benchmark.analyze([record], WINDOWS)
                self.assertTrue(windows[0].problems)
                for row in windows[0].rows.values():
                    self.assertEqual(row.total, 1)
                    self.assertFalse(row.samples)

    def test_skew_partial_windows_and_output_or_fixture_drift(self):
        records = [sample(i) for i in range(1, 4)]
        records[0]["slots"][SLIM].update(created_at="2026-12-17T09:00:00Z", started_at="2026-12-17T09:00:01Z",
                                         completed_at="2026-12-17T09:00:05Z")
        records[1]["slots"][BASE]["probe"]["digest"] = "b" * 64
        records[2]["slots"][SLIM]["probe"]["outputs"][1] = [8]
        windows, outside = benchmark.analyze(records + [sample(4, window=2)], WINDOWS)
        self.assertEqual([r["run_id"] for r in outside], [4])
        self.assertFalse(windows[0].rows[BASE].samples)
        self.assertFalse(windows[1].rows[SLIM].total)
        for reason in ("skew", "digest", "outputs"):
            self.assertIn(reason, " ".join(windows[0].problems))

    def test_rejects_invalid_windows_duplicated_or_unrelated_evidence(self):
        for bounds in (WINDOWS * 2, [WINDOWS[0], "2026-12-17T08:59:59Z/2026-12-17T10:00:00Z"],
                       [WINDOWS[0].replace("08:", "09:")], [WINDOWS[0].replace("Z", "")]):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                benchmark.analyze([sample()], bounds)
        with self.assertRaises(ValueError):
            benchmark.analyze([sample(), sample()], WINDOWS)
        for change in ({"event": "push"}, {"workflow": "other"}, {"repository": "other/repo"},
                       {"sha": "b" * 40}, {"branch": "other"}, {"attempt": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                benchmark.analyze([sample(), dict(sample(2), **change)], WINDOWS)
        for change in ({"label": SLIM}, {"sha": "b" * 40}, {"job_id": True}, {"url": "https://invalid/"},
                       {"conclusion": ["success"]}, {"status": "made-up"}, {"extra": "invalid"},
                       {"job_id": 102, "url": "https://github.com/o/r/actions/runs/2/job/102"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                second = sample(2)
                second["slots"][BASE].update(change)
                benchmark.analyze([sample(), second], WINDOWS)

    def test_versions_can_differ_but_python_must_be_compatible(self):
        records = [sample(1), sample(2), sample(3)]
        for record, version in zip(records, ("3.10", "2.7", "3.9.9")):
            record["slots"][SLIM]["probe"]["versions"]["python"] = version
        windows, _ = benchmark.analyze(records, WINDOWS)
        self.assertEqual(len(windows[0].rows[BASE].samples), 1)
        self.assertIn("tool versions differ", " ".join(windows[0].notes))
        self.assertEqual(" ".join(windows[0].problems).count("python failed"), 2)


def paired_windows(second=(20, 18)):
    # Two slow jobs per label put p95 exactly at the same 40 s in both windows.
    return [sample(20 * w + i + 1, w, (40, 40) if i >= 18 else ((20, 18) if w == 0 else second))
            for w in range(2) for i in range(20)]


class ReportTest(unittest.TestCase):
    def test_exact_thresholds_and_deterministic_linked_rows(self):
        records = paired_windows()
        result = benchmark.report(records, WINDOWS)
        self.assertEqual(result, benchmark.report(records[::-1], WINDOWS[::-1]))
        rows = [line for line in result.splitlines() if line.startswith("| 2026")]
        self.assertEqual(len(rows), 4)
        for index, row in enumerate(rows):
            self.assertIn(WINDOWS[index // 2], row)
            self.assertIn(benchmark.LABELS[index % 2], row)
            self.assertIn("20 / 40" if index % 2 == 0 else "18 / 40", row)
            self.assertIn("4 / 4", row)
            self.assertIn("0/20 (0%)", row)
            self.assertIn("pass", row)
            self.assertEqual(row.count("https://github.com/"), 20)
        self.assertIn("[1/1](https://github.com/o/r/actions/runs/1/job/102)", rows[0])
        self.assertIn("nearest-rank", result)
        self.assertIn("125", rows[0])
        self.assertIn("Consider `ubuntu-slim` for discovery only", result)
        self.assertEqual(result.count("**Recommendation:**"), 1)

    def test_no_pooling_rounding_or_execution_substitution(self):
        for second, reason in (((20, 19), "2 s"), ((30, 28), "10%"), ((0, 0), "zero baseline"),
                               ((20, 18.000001), "2 s"), ((20.000001, 18.000001), "10%")):
            with self.subTest(second=second):
                records = paired_windows(second)
                records[-3]["slots"][BASE]["completed_at"] = "2026-12-17T09:03:30Z"
                text = benchmark.report(records, WINDOWS)
                self.assertIn("Retain `ubuntu-latest`", text)
                self.assertIn(reason, text.split("## Limitations")[1].split("## Method")[0])

    def test_regressions_despite_twenty_good_pairs(self):
        cases = [
            ({"conclusion": "failure"}, "higher failure rate"),
            ({"probe": None}, "missing probe"),
            ({"conclusion": "cancelled"}, "cancelled"),
            ({"status": "queued", "conclusion": None}, "unknown"),
        ]
        for change, reason in cases:
            with self.subTest(change=change):
                extra = sample(41, 1)
                extra["slots"][SLIM].update(change)
                text = benchmark.report(paired_windows() + [extra], WINDOWS)
                self.assertIn("Retain `ubuntu-latest`", text)
                self.assertIn(reason, text)
                if reason == "higher failure rate":
                    self.assertIn("1/21 (4.76%)", text)
        records = paired_windows()
        for record in records[-2:]:
            record["slots"][SLIM].update(started_at="2026-12-17T09:00:41Z", completed_at="2026-12-17T09:00:45Z")
        result = benchmark.report(records, WINDOWS)
        self.assertIn("worse pickup p95", result)
        self.assertIn("Retain `ubuntu-latest`", result)

    def test_parity_compatibility_and_missing_evidence_block_adoption(self):
        for key, value, reason in (("outputs", [[], [8], [7, 9]], "outputs mismatch"),
                                   ("read_ok", False, "PR read failed"), ("digest", "b" * 64, "digest mismatch")):
            with self.subTest(key=key):
                extra = sample(41)
                extra["slots"][BASE]["probe"][key] = value
                result = benchmark.report(paired_windows() + [extra], WINDOWS)
                self.assertIn("Retain `ubuntu-latest`", result)
                self.assertIn(reason, result)
        extra = sample(41)
        extra["slots"][SLIM] = benchmark.job_slot(extra, SLIM, [])
        text = benchmark.report(paired_windows() + [extra], WINDOWS)
        self.assertIn("Retain `ubuntu-latest`", text)
        self.assertIn("missing job", text)
        self.assertIn("skew", text)

    def test_sparse_or_outside_samples_and_escaped_limitations(self):
        for records, bounds in ((paired_windows()[:-1], WINDOWS), (paired_windows()[:20], WINDOWS[:1])):
            result = benchmark.report(records, bounds)
            self.assertIn("insufficient evidence", result)
            self.assertIn("Retain `ubuntu-latest`", result)
        extra = sample(41, 2)
        result = benchmark.report(paired_windows() + [extra], WINDOWS)
        self.assertIn("outside", result)
        self.assertIn("/runs/41/job/4102", result)
        self.assertIn("Retain `ubuntu-latest`", result)
        record = sample()
        record["limitations"] = ["gap | <b>\n[link](https://invalid/)"]
        text = benchmark.report([record], WINDOWS)
        self.assertNotIn("gap |", text)
        self.assertNotIn("<b>", text)
        self.assertNotIn("[link](", text)
        self.assertIn("gap", text)
        self.assertIn("0/0 (N/A)", text)

    def test_cli_is_offline_and_rejects_invalid_input_without_partial_output(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            args = [sys.executable, str(CI / "discovery_benchmark.py"), "report", "--window", WINDOWS[0], str(path)]
            path.write_text(json.dumps(sample()))
            result = subprocess.run(args, capture_output=True, text=True, env={"PATH": ""}, check=True)
            self.assertEqual(result.stdout, benchmark.report([sample()], WINDOWS[:1]) + "\n")
            bad_probe = sample()
            bad_probe["slots"][SLIM]["probe"] = []
            for data in ("{}", '{"x":1,"x":2}', "private", " " * benchmark.MAX_BYTES + json.dumps(sample()),
                         json.dumps(dict(sample(), slots=[])), json.dumps(dict(sample(), event="push")),
                         json.dumps(bad_probe)):
                path.write_text(data)
                result = subprocess.run(args, capture_output=True, text=True, env={"PATH": ""})
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
                self.assertIn("report failed", result.stderr)
                self.assertNotIn("private", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
