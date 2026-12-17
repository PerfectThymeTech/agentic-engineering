"""Exercise the Actions latency CLI with synthetic evidence and mocked GitHub reads."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from tooling.repo import actions_latency


REPO = "example-org/.github"
START = "2024-02-29T10:00:00Z"
END = "2024-02-29T11:00:00Z"
NOW = datetime(2024, 2, 29, 12, tzinfo=timezone.utc)
BASE = ["--repo", REPO, "--window", START, END]


class ArgumentsTest(unittest.TestCase):
    def test_single_live_window(self):
        args = actions_latency.parse_args(BASE, observed_at=NOW)
        self.assertEqual(args.repo, REPO)
        self.assertEqual(args.window, [NOW.replace(hour=10), NOW.replace(hour=11)])
        self.assertEqual(args.observed_at, NOW)
        self.assertIsNone(args.compare)
        self.assertIsNone(args.replay)
        self.assertIsNone(args.evidence)

    def test_compare_through_observation_with_either_file_mode(self):
        for mode in ("replay", "evidence"):
            with self.subTest(mode=mode):
                args = actions_latency.parse_args(
                    BASE + ["--compare", END, "2024-02-29T12:00:00Z", f"--{mode}", "fixtures/input.json"],
                    observed_at=NOW)
                self.assertEqual(args.compare, [args.window[1], args.observed_at])
                self.assertEqual(getattr(args, mode), Path("fixtures/input.json"))

    def assert_invalid(self, argv):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            actions_latency.parse_args(argv, observed_at=NOW)
        self.assertEqual(raised.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertTrue(err.getvalue())
        for value in (REPO, START, END, "PRIVATE"):
            self.assertNotIn(value, err.getvalue())

    def test_invalid_repository(self):
        for repo in ("", "owner", "a/b/c", "a/..", "a/.", "../repo", "a/-option", "-owner/repo",
                     "https://github.com/a/b", "a/b?PRIVATE", "a/%2e%2e", "a/b\n", "a/b;PRIVATE"):
            with self.subTest(repo=repo):
                self.assert_invalid(["--repo", repo, "--window", START, END])

    def test_invalid_dates_and_bounds_in_either_window(self):
        for start, end in ((END, START), (START, START), (START, "2024-02-29T12:00:00.001Z"),
                           ("2023-02-29T00:00:00Z", END), ("2024-02-29", END),
                           (START[:-1], END), (START[:-1] + "+00:00", END),
                           (START.replace("T", " "), END), ("PRIVATE", END)):
            with self.subTest(start=start, end=end):
                self.assert_invalid(["--repo", REPO, "--window", start, end])
                self.assert_invalid(BASE + ["--compare", start, end])

    def test_invalid_modes_paths_and_syntax(self):
        for argv in ([], BASE[:2], BASE[2:], BASE + ["--compare", START],
                     BASE + ["--replay", "a.json", "--evidence", "b.json"],
                     BASE + ["--replay", "fixtures/../PRIVATE"], BASE + ["--evidence", ""],
                     BASE + ["--evidence=--PRIVATE"], BASE + ["--replay", "https://example.org/PRIVATE"],
                     BASE + ["--PRIVATE"], BASE + ["--comp", START, END]):
            with self.subTest(argv=argv):
                self.assert_invalid(argv)

    def test_repeated_options_cannot_replace_earlier_values(self):
        for argv in (BASE + ["--repo=other/project"],
                     ["--window", END, START] + BASE,
                     BASE + ["--compare", START, END, "--compare", START, END],
                     BASE + ["--replay", "PRIVATE.json", "--replay", "other.json"]):
            with self.subTest(argv=argv):
                self.assert_invalid(argv)

    def test_script_does_not_echo_unknown_arguments(self):
        result = subprocess.run([sys.executable, actions_latency.__file__, *BASE, "--PRIVATE"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("PRIVATE", result.stderr)


def response(payload):
    return subprocess.CompletedProcess([], 0, json.dumps(payload).encode(), b"")


PAGE = [{"id": i} for i in range(1, 101)]
JOBS = "actions/runs/42/attempts/2/jobs"


@patch("tooling.repo.actions_latency.subprocess.run")
class GitHubPagesTest(unittest.TestCase):
    def test_get_only_with_fixed_host_bounds_and_page_numbers(self, run):
        run.side_effect = [response({"total_count": 101, "workflow_runs": records})
                           for records in (PAGE, [{"id": 101}])]
        result = actions_latency.read_pages(REPO, "actions/runs", created=f"{START}..{END}")
        self.assertIsNone(result.gap)
        self.assertEqual(result.records, PAGE + [{"id": 101}])
        self.assertEqual(run.call_count, 2)
        for page, call in enumerate(run.call_args_list, 1):
            command, = call.args
            self.assertEqual(command[:-1], ["gh", "api", "--method", "GET", "--hostname", "github.com"])
            url = urlsplit(command[-1])
            self.assertEqual(url.path, f"repos/{REPO}/actions/runs")
            self.assertEqual(parse_qs(url.query), {"created": [f"{START}..{END}"],
                                                   "per_page": ["100"], "page": [str(page)]})
            self.assertFalse(call.kwargs.get("shell"))
            self.assertEqual(call.kwargs["stdin"], subprocess.DEVNULL)
            self.assertEqual(call.kwargs["env"]["GH_PROMPT_DISABLED"], "1")
            self.assertTrue(0 < call.kwargs["timeout"] <= 60)

    def test_no_untrusted_endpoint_or_repository(self, run):
        for repo, path in ((REPO, "actions/runs/42/logs"), (REPO, "https://example.org"),
                           (REPO, "pulls/1/reviews?x=1"), ("../repo", JOBS), ("a/b/../../x", "events")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                actions_latency.read_pages(repo, path)
        run.assert_not_called()

    def test_empty_and_inconsistent_totals(self, run):
        run.return_value = response({"total_count": 0, "jobs": []})
        empty = actions_latency.read_pages(REPO, JOBS)
        self.assertEqual(empty.records, [])
        self.assertIsNone(empty.gap)
        for total, records in ((101, PAGE), (102, [{"id": 101}]), (101, [])):
            with self.subTest(total=total, size=len(records)):
                run.side_effect = [response({"total_count": 101, "jobs": PAGE}),
                                   response({"total_count": total, "jobs": records})]
                result = actions_latency.read_pages(REPO, JOBS)
                self.assertEqual(result.records, PAGE)
                self.assertEqual(result.gap, "inconsistent pages")

    def test_capped_search_and_limited_events_feed(self, run):
        run.side_effect = [response({"total_count": 1001, "workflow_runs":
                                     [{"id": i + offset} for i in range(1, 101)]})
                           for offset in range(0, 1000, 100)]
        result = actions_latency.read_pages(REPO, "actions/runs", created=f"{START}..{END}")
        self.assertEqual(result.gap, "capped")
        self.assertTrue(result.records)
        self.assertLessEqual(run.call_count, 10)
        run.side_effect = [response([{"id": str(i + offset)} for i in range(1, 101)])
                           for offset in (0, 100, 200)]
        events = actions_latency.read_pages(REPO, "events")
        self.assertEqual(len(events.records), 300)
        self.assertEqual(events.gap, "capped")

    def test_list_pages_and_repeated_page_without_total(self, run):
        for last, gap in (([{"id": 101}], None), (PAGE, "inconsistent pages")):
            run.side_effect = [response(PAGE), response(last)]
            result = actions_latency.read_pages(REPO, "pulls/12/reviews")
            self.assertEqual(result.gap, gap)
            self.assertEqual(len(result.records), 100 if gap else 101)

    def test_updated_listing_stops_after_the_cutoff(self, run):
        cutoff = actions_latency.utc_instant(START)
        for updated, calls in ((END, 2), ("2024-02-29T09:59:59Z", 1)):
            with self.subTest(updated=updated):
                run.reset_mock()
                run.side_effect = [response([dict(row, updated_at=updated) for row in PAGE]),
                                   response([{"id": 101, "updated_at": START}])]
                result = actions_latency.read_pages(REPO, "pulls", updated_since=cutoff)
                self.assertIsNone(result.gap)
                self.assertEqual(run.call_count, calls)

    def test_failure_preserves_good_pages_without_raw_diagnostics(self, run):
        for failure, gap in (
            (subprocess.TimeoutExpired("PRIVATE", 1), "timeout"),
            (FileNotFoundError("PRIVATE"), "unavailable"),
            (subprocess.CompletedProcess([], 1, b"PRIVATE", b"PRIVATE HTTP 403"), "denied"),
            (subprocess.CompletedProcess([], 1, b"PRIVATE", b"rate limit exceeded HTTP 403"), "rate limited"),
            (subprocess.CompletedProcess([], 1, b"", b"PRIVATE HTTP 429"), "rate limited"),
            (subprocess.CompletedProcess([], 0, b"PRIVATE", b""), "invalid response"),
            (response([{"id": True}]), "invalid response"),
        ):
            with self.subTest(gap=gap):
                run.side_effect = [response(PAGE), failure]
                out, err = StringIO(), StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    result = actions_latency.read_pages(REPO, "issues/42/comments")
                self.assertEqual(result.records, PAGE)
                self.assertEqual(result.gap, gap)
                self.assertEqual(out.getvalue() + err.getvalue(), "")

    def test_malformed_first_page_is_not_an_empty_success(self, run):
        for payload in ([], {"jobs": []}, {"jobs": [None], "total_count": 1},
                        {"jobs": [], "total_count": False}, {"jobs": None, "total_count": 0}):
            run.return_value = response(payload)
            result = actions_latency.read_pages(REPO, JOBS)
            self.assertEqual(result.records, [])
            self.assertEqual(result.gap, "invalid response")


SOURCE = f"https://github.com/{REPO}"
REVIEW = {"kind": "review", "id": "12", "pr": 7, "eligible": True, "at": START,
          "source": SOURCE + "/pull/7#pullrequestreview-12"}
ACTION = {"kind": "dispatch", "id": "34", "pr": 7, "at": END, "trigger_kind": "review",
          "trigger_id": "12", "obligation": "triage", "source": SOURCE + "/actions/runs/34"}
COVERAGE = {"kind": "review", "start": START, "end": END, "complete": True, "source": REVIEW["source"]}
RUN = {"id": 42, "workflow_id": 1, "run_attempt": 2, "created_at": START}
JOB = {"id": 88, "run_id": 42, "run_attempt": 2, "started_at": None}
REPLAY = {"repo": REPO, "observed_at": "2024-02-29T11:30:00Z", "runs": [RUN], "jobs": [JOB]}


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "PRIVATE.json"

    def load(self, data, *, live=None):
        mode = "--replay" if live is None else "--evidence"
        self.path.write_text(json.dumps(data), encoding="utf-8")
        args = actions_latency.parse_args(BASE + [mode, str(self.path)], observed_at=NOW)
        return actions_latency.load_evidence(args, live=live)

    @patch("tooling.repo.actions_latency.subprocess.run")
    def test_replay_is_offline_deduplicated_and_uses_file_observation(self, run):
        result = self.load(dict(REPLAY, runs=[RUN, RUN], jobs=[JOB, JOB], actions=[ACTION, ACTION],
                                events=[REVIEW, REVIEW], coverage=[COVERAGE, COVERAGE]))
        run.assert_not_called()
        self.assertEqual(result.observed_at, NOW.replace(hour=11, minute=30))
        self.assertEqual(result.runs, [RUN])
        self.assertEqual(result.jobs, [JOB])
        self.assertEqual(result.events, [dict(REVIEW, origin="replay")])
        self.assertEqual(result.actions, [dict(ACTION, origin="replay")])
        self.assertEqual(result.coverage, [dict(COVERAGE, origin="replay")])
        self.assertFalse(result.gaps)

    def test_missing_history_and_late_endpoints_are_not_fabricated(self):
        result = self.load(dict(REPLAY, runs=[RUN, {"id": 9, "conclusion": "action_required"}],
                                jobs=[dict(JOB, started_at=END, completed_at="2024-02-29T11:45:00Z",
                                           status="completed", conclusion="cancelled"),
                                      dict(JOB, run_id=8), dict(JOB, id=89, created_at="2024-02-29T11:45:00Z")],
                                events=[REVIEW],
                                actions=[dict(ACTION, at="2024-02-29T11:30:01Z")]))
        self.assertEqual(len(result.runs), 2)
        self.assertEqual(len(result.jobs), 1)
        self.assertEqual(result.jobs[0]["started_at"], END)
        self.assertIsNone(result.jobs[0].get("completed_at"))
        self.assertIsNone(result.jobs[0].get("conclusion"))
        self.assertNotEqual(result.jobs[0].get("status"), "completed")
        self.assertFalse(result.actions)
        self.assertTrue(result.gaps)

    def test_jobs_crossing_observation_keep_only_verified_starts(self):
        later = "2024-02-29T11:45:00Z"
        crossing = dict(EXECUTED, completed_at=later, conclusion="cancelled")
        by_step = dict(crossing, runner_id=None, steps=[dict(POLL, completed_at=later)])
        for job, verified in ((crossing, 1), (by_step, 1), (dict(crossing, runner_id=0), 0),
                              (dict(crossing, started_at=later), 0)):
            with self.subTest(job=job):
                evidence = self.load(dict(REPLAY, jobs=[job]))
                observed = evidence.jobs[0]
                result = actions_latency.measure_jobs([actions_latency.Observation(RUN, observed, False)])
                for key in ("running", "outstanding", "started"):
                    self.assertEqual(result.counts[key], verified, key)
                self.assertFalse(result.counts["cancelled"])
                self.assertIsNone(observed.get("conclusion"))
                self.assertIsNone(result.runner_seconds)
                if verified:
                    self.assertEqual(result.samples["pickup"][0][1], 30)
                    self.assertEqual(result.samples["execution"][0][1], "incomplete")

    def test_run_state_follows_its_jobs_at_the_observation_cutoff(self):
        later = "2024-02-29T11:45:00Z"
        final = dict(RUN, run_attempt=1, status="completed", conclusion="success")
        done = dict(EXECUTED, status="completed", conclusion="success")
        running = dict(done, id=89, completed_at=later)
        queued = dict(WAIT, id=90, status="queued")
        for jobs, state in (([done, running], "running"), ([done, queued], "queued"),
                            ([done, dict(done, id=91, started_at=later, completed_at=later)], "unknown"),
                            ([done, dict(done, conclusion="failure")], "unknown"), ([done], "completed")):
            with self.subTest(state=state, jobs=jobs):
                evidence = self.load(dict(REPLAY, runs=[final], jobs=jobs))
                counts = actions_latency.count_runs(evidence.runs)
                self.assertEqual(counts[state], 1)
                self.assertEqual(counts["outstanding"], int(state in ("running", "queued")))
                if state != "completed":
                    self.assertIsNone(evidence.runs[0].get("conclusion"))
                    self.assertEqual(counts["completed"], 0)
        evidence = self.load(dict(REPLAY, runs=[final], jobs=[running]))
        self.assertEqual(evidence.jobs[0]["started_at"], EXECUTED["started_at"])

    def test_future_latest_attempt_reconciles_only_observable_attempts(self):
        later = "2024-02-29T11:45:00Z"
        final = dict(RUN, id=42, run_attempt=2, status="completed", conclusion="success")
        earlier_running = dict(EXECUTED, id=89, run_id=42, run_attempt=1,
                               completed_at=later)
        future_job = dict(EXECUTED, id=90, run_id=42, run_attempt=2,
                          created_at=later, started_at=later, completed_at=later)
        evidence = self.load(dict(REPLAY, runs=[final],
                                  jobs=[earlier_running, future_job]))
        counts = actions_latency.count_runs(evidence.runs)
        self.assertEqual(counts["running"], 1)
        self.assertEqual(counts["outstanding"], 1)
        self.assertEqual(counts["completed"], 0)
        self.assertIsNone(evidence.runs[0].get("conclusion"))

        evidence = self.load(dict(REPLAY, runs=[final], jobs=[future_job]))
        counts = actions_latency.count_runs(evidence.runs)
        self.assertEqual(counts["unknown"], 1)
        self.assertEqual(counts["completed"], 0)
        self.assertIsNone(evidence.runs[0].get("conclusion"))

    def test_complete_empty_job_list_keeps_final_state_at_the_cutoff(self):
        jobs_covered = dict(COVERAGE, kind="jobs", end=REPLAY["observed_at"])
        final = dict(RUN, run_attempt=1, updated_at=END)
        for run, state in ((dict(final, status="completed", conclusion="cancelled"), "cancelled"),
                           (dict(final, status="completed", conclusion="skipped"), "skipped"),
                           (dict(final, status="completed", conclusion="success"), "completed")):
            with self.subTest(state=state):
                evidence = self.load(dict(REPLAY, runs=[run], jobs=[], coverage=[jobs_covered]))
                counts = actions_latency.count_runs(evidence.runs)
                self.assertEqual((counts[state], counts["unknown"]), (1, 0))
        cancelled = dict(final, status="completed", conclusion="cancelled")
        future_job = dict(EXECUTED, run_id=42, run_attempt=1, created_at="2024-02-29T11:45:00Z")
        for run, jobs, coverage in ((cancelled, [future_job], [jobs_covered]), (cancelled, [], []),
                                    (dict(cancelled, updated_at="2024-02-29T11:45:00Z"), [], [jobs_covered]),
                                    (dict(cancelled, run_attempt=2, attempt_created_at="2024-02-29T11:45:00Z"),
                                     [], [jobs_covered])):
            with self.subTest(run=run, jobs=jobs, coverage=coverage):
                evidence = self.load(dict(REPLAY, runs=[run], jobs=jobs, coverage=coverage))
                counts = actions_latency.count_runs(evidence.runs)
                self.assertEqual((counts["cancelled"], counts["unknown"]), (0, 1))

    def test_supplement_preserves_live_facts_and_can_link_to_live_triggers(self):
        live = {"events": [REVIEW], "coverage": [dict(COVERAGE, complete=False)]}
        data = {"repo": REPO, "events": [dict(REVIEW, eligible=False)],
                "coverage": [dict(COVERAGE, start=START[:-1] + ".000Z")], "actions": [ACTION]}
        result = self.load(data, live=live)
        self.assertEqual(result.observed_at, NOW)
        self.assertEqual(result.events, [dict(REVIEW, origin="live")])
        self.assertEqual(result.coverage, [dict(COVERAGE, complete=False, origin="live")])
        self.assertEqual(result.actions, [dict(ACTION, origin="supplied")])
        self.assertEqual(len(result.gaps), 2)
        self.assertNotIn("origin", live["events"][0])
        for key in ("runs", "jobs", "observed_at"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.load({"repo": REPO, key: REPLAY[key]}, live=live)

    def test_replay_discards_extraneous_payload_and_scopes_requests_by_pr(self):
        other = dict(REVIEW, kind="pause", id="session", source=SOURCE + "/actions/runs/9")
        result = self.load(dict(REPLAY, runs=[dict(RUN, head_commit={"message": "PRIVATE"})],
                                events=[dict(other, origin="live", body="PRIVATE"), dict(other, pr=8)],
                                actions=[dict(ACTION, kind="continue", trigger_kind="pause", trigger_id="session")]))
        self.assertNotIn("PRIVATE", repr(result))
        self.assertEqual(len(result.events), 2)
        self.assertEqual(result.events[0]["origin"], "replay")
        self.assertEqual(len(result.actions), 1)
        self.assertFalse(result.gaps)

    def test_strict_json_and_comparison_cutoff(self):
        args = actions_latency.parse_args(BASE + ["--replay", str(self.path)], observed_at=NOW)
        for value in ('"jobs": []', '"coverage": NaN'):
            self.path.write_text(json.dumps(REPLAY)[:-1] + ", " + value + "}", encoding="utf-8")
            with self.assertRaises(ValueError):
                actions_latency.load_evidence(args)
        args.compare = [args.window[1], NOW]
        self.path.write_text(json.dumps(REPLAY), encoding="utf-8")
        with self.assertRaises(ValueError):
            actions_latency.load_evidence(args)

    def test_conflicts_do_not_depend_on_order_or_resurrect_on_redelivery(self):
        for first, second in ((ACTION, dict(ACTION, at=START)), (dict(ACTION, at=START), ACTION)):
            result = self.load(dict(REPLAY, events=[REVIEW], actions=[first, second, first],
                                    jobs=[JOB, dict(JOB, started_at=START)],
                                    coverage=[COVERAGE, dict(COVERAGE, complete=False)]))
            self.assertFalse(result.actions or result.jobs or result.coverage)
            self.assertEqual(len(result.gaps), 3)
            self.assertEqual(len(result.events), 1)

    def test_repository_identity_ignores_case_but_not_other_repositories(self):
        run = dict(RUN, repository={"full_name": REPO.upper()})
        self.assertEqual(actions_latency._history(run, "runs", REPO, NOW)["id"], 42)
        with self.assertRaises(ValueError):
            actions_latency._history(dict(run, repository={"full_name": "example-org/other"}), "runs", REPO, NOW)

    def test_missing_conflicting_or_unrelated_links_leave_gaps(self):
        for change in ({"pr": 8}, {"trigger_id": "unknown"}, {"trigger_kind": "pause", "kind": "start"},
                       {"kind": "miss"}, {"kind": "miss", "final": False}, {"at": None},
                       {"at": "2024-02-29T09:59:59Z"}):
            with self.subTest(change=change):
                result = self.load(dict(REPLAY, events=[REVIEW], actions=[dict(ACTION, **change)]))
                self.assertFalse(result.actions)
                self.assertTrue(result.gaps)
        result = self.load(dict(REPLAY, events=[REVIEW, dict(REVIEW, at=END)], actions=[ACTION]))
        self.assertFalse(result.events or result.actions)
        self.assertTrue(result.gaps)

    def test_task_revision_pause_and_final_record(self):
        pause = dict(REVIEW, kind="pause", id="session", source=SOURCE + "/actions/runs/9")
        task = {"kind": "task", "id": "201:T002", "at": START, "source": SOURCE + "/commit/" + "a" * 40}
        miss = dict(ACTION, kind="miss", trigger_kind="pause", trigger_id="session", final=True,
                    source=SOURCE + "/pull/7#issuecomment-22", obligation="next-session")
        result = self.load(dict(REPLAY, events=[pause, task], actions=[miss]))
        self.assertFalse(result.gaps)
        self.assertEqual(result.actions, [dict(miss, origin="replay")])
        for invalid in (dict(task, id="T002"), dict(task, source=SOURCE + "/pull/7")):
            with self.assertRaises(ValueError):
                self.load(dict(REPLAY, events=[invalid]))

    def test_untrusted_fields_types_and_sources(self):
        for field, row, changes in (
            ("runs", RUN, ({"id": True}, {"workflow_id": -1}, {"created_at": "yesterday"},
                           {"repository": {"full_name": "other/project"}})),
            ("jobs", JOB, ({"run_id": 0}, {"run_attempt": None}, {"steps": {}}, {"started_at": []})),
            ("events", REVIEW, ({"kind": "run"}, {"id": " "}, {"pr": True}, {"eligible": 1},
                                {"source": SOURCE + "-other/pull/7"}, {"source": SOURCE + "/pull/8"},
                                {"source": SOURCE + "/../pull/7"}, {"source": SOURCE + "/pull/7?PRIVATE"},
                                {"source": "https://github.com@invalid.example/" + REPO + "/pull/7"})),
            ("actions", ACTION, ({"kind": "finish"}, {"trigger_kind": "push"}, {"trigger_id": []},
                                 {"obligation": ""}, {"final": "true"}, {"pr": 0})),
            ("coverage", COVERAGE, ({"kind": "random"}, {"complete": 1}, {"start": END},
                                    {"end": "2024-02-29T12:00:00Z"})),
        ):
            for change in changes:
                with self.subTest(field=field, change=change), self.assertRaises(ValueError):
                    self.load(dict(REPLAY, **{field: [dict(row, **change)]}))

    def test_cli_rejects_invalid_files_without_echo_or_traceback(self):
        for raw in (None, b"\xff", b"PRIVATE", b'{"repo":"PRIVATE","repo":"example-org/.github"}',
                    *[json.dumps(item).encode() for item in (
                        [], {"repo": REPO}, dict(REPLAY, repo="other/project"), dict(REPLAY, events={}),
                        dict(REPLAY, jobs=[None]), dict(REPLAY, observed_at=START), dict(REPLAY, runs=None),
                        dict(REPLAY, observed_at="PRIVATE"), dict(REPLAY, actions=[dict(ACTION, id=True)]))]):
            with self.subTest(raw=raw):
                if raw is not None:
                    self.path.write_bytes(raw)
                result = subprocess.run([sys.executable, actions_latency.__file__, *BASE, "--replay", str(self.path)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "error: invalid or unreadable evidence file\n")


SWEEP = dict(RUN, path=".github/workflows/sdd-triage-sweep.yml", event="workflow_dispatch", run_attempt=1)
WAIT = dict(JOB, run_attempt=1, name="Wait for Copilot's review", created_at=START)


class CollectionTest(unittest.TestCase):
    def setUp(self):
        self.args = actions_latency.parse_args(BASE, observed_at=NOW)

    @patch("tooling.repo.actions_latency.subprocess.run")
    def test_paginate_filter_and_keep_attempts_with_their_original_run(self, run):
        outside = [dict(SWEEP, id=i, created_at=END) for i in range(100, 200)]
        first = [dict(WAIT, id=i) for i in range(1, 101)]
        run.side_effect = [
            response({"total_count": 101, "workflow_runs": outside}),
            response({"total_count": 101, "workflow_runs": [dict(SWEEP, run_attempt=2)]}),
            response({"total_count": 101, "jobs": first}),
            response({"total_count": 101, "jobs": [dict(WAIT, id=101)]}),
            response({"total_count": 1, "jobs": [dict(JOB, name=WAIT["name"], created_at=END)]}),
        ]
        evidence = actions_latency.collect_history(self.args)
        self.assertEqual(run.call_count, 5)
        self.assertEqual(len(evidence.runs), 1)
        self.assertEqual(len(evidence.jobs), 102)
        self.assertFalse(evidence.gaps)
        self.assertIn("/attempts/1/jobs?", run.call_args_list[2].args[0][-1])
        self.assertIn("/attempts/2/jobs?", run.call_args_list[4].args[0][-1])
        groups = actions_latency.group_jobs(evidence, self.args.window)
        self.assertEqual(sorted(len(rows) for rows in groups.values()), [1, 101])
        self.assertEqual(sum(row.spillover for rows in groups.values() for row in rows), 1)
        self.assertFalse(actions_latency.group_jobs(evidence, [self.args.window[1], NOW]))

    @patch("tooling.repo.actions_latency.read_pages")
    def test_split_capped_range_at_seconds_and_reuse_attempts(self, pages):
        pages.side_effect = [
            actions_latency.Pages([SWEEP], "capped"),
            actions_latency.Pages([SWEEP]),
            actions_latency.Pages([dict(SWEEP, id=55, created_at="2024-02-29T10:30:00Z")]),
            actions_latency.Pages([]), actions_latency.Pages([]),
        ]
        cache = {}
        result = actions_latency.collect_history(self.args, job_cache=cache)
        self.assertEqual([r["id"] for r in result.runs], [42, 55])
        self.assertFalse(result.gaps)
        self.assertEqual([c.kwargs["created"] for c in pages.call_args_list[:3]], [
            START + "..2024-02-29T10:59:59Z", START + "..2024-02-29T10:29:59Z",
            "2024-02-29T10:30:00Z..2024-02-29T10:59:59Z"])
        pages.side_effect = [actions_latency.Pages([SWEEP])]
        actions_latency.collect_history(self.args, job_cache=cache)
        self.assertEqual(pages.call_count, 6)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_indivisible_cap_and_denied_attempt_keep_independent_evidence(self, pages):
        self.args.window[1] = self.args.window[0].replace(microsecond=500000)
        pages.side_effect = [actions_latency.Pages([RUN], "capped"),
                             actions_latency.Pages([], "denied"),
                             actions_latency.Pages([JOB, dict(JOB, id=2, run_id=7)])]
        result = actions_latency.collect_history(self.args)
        self.assertEqual(result.jobs, [JOB])
        self.assertEqual({g[-1] for g in result.gaps}, {"capped", "denied", "unlinked"})
        self.assertEqual(pages.call_count, 3)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_missing_origins_bad_metadata_and_held_run(self, pages):
        held = dict(SWEEP, conclusion="action_required")
        pages.side_effect = [actions_latency.Pages([held, {"id": 9}, dict(SWEEP, id=8, created_at="bad")]),
                             actions_latency.Pages([])]
        result = actions_latency.collect_history(self.args)
        self.assertEqual(result.runs, [held])
        self.assertFalse(result.jobs)
        self.assertEqual(len(result.gaps), 2)
        self.assertEqual(pages.call_count, 2)

    def test_group_by_stable_identity_not_titles_or_arbitrary_numeric_suffixes(self):
        runs = [dict(SWEEP, id=1, display_title="SDD triage sweep: wait for PR #9"),
                dict(SWEEP, id=2, display_title="SDD triage sweep: wait for PR #8 requested " + START),
                dict(SWEEP, id=3, path="other.yml", workflow_id=2),
                dict(SWEEP, id=4, event="push")]
        jobs = [dict(WAIT, run_id=i, id=i) for i in (1, 2, 4)]
        jobs += [dict(WAIT, run_id=i, id=100*i+n, name=f"Start review triage for PR #{n}")
                 for i in (1, 3) for n in (8, 9)]
        evidence = actions_latency.load_evidence(self.args, live={"runs": runs, "jobs": jobs})
        groups = actions_latency.group_jobs(evidence, self.args.window)
        self.assertEqual(sorted(len(rows) for rows in groups.values()), [1, 1, 1, 2, 2])
        self.assertEqual(sum(len(rows) for rows in groups.values()), 7)

    def test_skipped_wait_does_not_turn_an_ordinary_sweep_into_a_waiter(self):
        runs = [SWEEP, dict(SWEEP, id=43)]
        jobs = [WAIT, dict(WAIT, run_id=43, id=89, conclusion="skipped")]
        jobs.extend(dict(WAIT, run_id=i, id=i, name="Resolve the pull requests to check") for i in (42, 43))
        evidence = actions_latency.load_evidence(self.args, live={"runs": runs, "jobs": jobs})
        groups = actions_latency.group_jobs(evidence, self.args.window)
        self.assertEqual(len(groups), 4)


COMPARISON = Path(__file__).parent / "fixtures/actions_latency/comparison.json"
PAIRED = ["--repo", "example/project", "--window", "2026-12-16T10:00:00Z", "2026-12-16T11:00:00Z",
          "--compare", "2026-12-16T11:00:00Z", "2026-12-16T12:00:00Z"]


class ComparisonTest(unittest.TestCase):
    def replay(self, data=None):
        with TemporaryDirectory() as tmp:
            path = COMPARISON
            if data is not None:
                path = Path(tmp) / "comparison.json"
                path.write_text(json.dumps(data), encoding="utf-8")
            return subprocess.check_output([sys.executable, actions_latency.__file__, *PAIRED,
                                            "--replay", str(path)], text=True)

    def test_quickstart_has_one_paired_summary_matched_groups_and_safe_outliers(self):
        report = self.replay()
        data = json.loads(COMPARISON.read_text())
        for stream in ("events", "runs", "jobs", "actions", "coverage"):
            data[stream].reverse()
        self.assertEqual(report, self.replay(data))
        self.assertEqual(report.count("# Actions latency"), 1)
        summary, groups = report.split("## Runs", 1)
        for text in ("| Metric | Baseline | Comparison |", "| Created runs | 3 | 1 |",
                     "| Started jobs | 12 | 6 |", "| Runner-seconds | 116 | 58 |",
                     "| Pushes | 4 | 2 |", "| Started jobs per push | 3 | 3 |",
                     "| Runs per push | 0.75 | 0.5 |", "| Runner-seconds per push | 29 | 29 |",
                     "| Started jobs per review | 12 | 6 |", "| Started jobs per completed task | 12 | 6 |",
                     "| Spillover jobs | 1 | 0 |", "14/15", "1/1; median 180 s", "1/1; median 480 s",
                     "1/1; median 60 s", "1/1; median 300 s", "caller-supplied", "workload", "unmatched"):
            self.assertIn(text, summary)
        self.assertIn("| Test | 2 | Baseline | 1 | 1 | 1 |", groups)
        self.assertNotIn("| Test | 2 | Comparison |", groups)
        self.assertIn("https://github.com/example/project/actions/runs/10/job/106)", groups)
        self.assertIn("https://github.com/example/project/actions/runs/20/job/206)", groups)
        self.assertIn("https://github.com/example/project/pull/5#discussion_r53)", groups)
        self.assertLess(groups.index("| Test | 1 | Comparison |"), groups.index("| Test | 2 | Baseline |"))

    def test_conflicting_push_affects_only_possible_windows(self):
        for extra, comparison in (([], "3"), ([PAIRED[4]], "unavailable (partial evidence)"),
                                  ([None], "unavailable (partial evidence)")):
            with self.subTest(extra=extra):
                data = json.loads(COMPARISON.read_text())
                push = next(e for e in data["events"] if e["kind"] == "push")
                data["events"].extend(dict(push, at=t) for t in ["2026-12-16T10:01:00Z", *extra])
                report = self.replay(data)
                self.assertIn(f"| Started jobs per push | unavailable (partial evidence) | {comparison} |", report)
                self.assertIn("| Started jobs per review | 12 | 6 |", report)
                if not extra:
                    self.assertEqual(report.count("events: ambiguous"), 1)
                    self.assertIn("| Runner-seconds per push | unavailable (partial evidence) | 29 |", report)
                data["events"].reverse()
                self.assertEqual(self.replay(data), report)

    def test_action_gap_follows_trigger_and_missing_source_follows_event(self):
        data = json.loads(COMPARISON.read_text())
        start = next(a for a in data["actions"] if a["kind"] == "start")
        data["actions"].append(dict(start, at=PAIRED[-1]))
        push = next(e for e in data["events"] if e["kind"] == "push")
        del push["source"]
        report = self.replay(data)
        self.assertEqual(report.count("actions: ambiguous"), 1)
        self.assertEqual(report.count("events: unavailable"), 1)
        self.assertIn("| Started jobs per push | unavailable (partial evidence) | 3 |", report)

    def test_conflicting_run_and_unlinked_jobs_follow_possible_creation_windows(self):
        data = json.loads(COMPARISON.read_text())
        data["runs"].append(dict(data["runs"][0], created_at="2026-12-16T10:01:00Z"))
        report = self.replay(data)
        self.assertIn("| Runs per push | unavailable (partial evidence) | 0.5 |", report)
        self.assertIn("| Started jobs per push | unavailable (partial run history) | 3 |", report)
        self.assertEqual(report.count("jobs: unlinked"), 1)

    def test_no_denominator_or_partial_history_is_not_an_improvement(self):
        data = json.loads(COMPARISON.read_text())
        data["coverage"] = [c for c in data["coverage"] if c["kind"] != "review"]
        data["events"] = [e for e in data["events"] if e["kind"] != "task"]
        report = self.replay(data)
        for text in ("| Started jobs per push | 3 | 3 |", "| Started jobs per review | unavailable",
                     "coverage unavailable", "zero denominator", "inconclusive"):
            self.assertIn(text, report)
        data["coverage"].append(dict(data["coverage"][1], start=PAIRED[4], complete=False))
        report = self.replay(data)
        self.assertIn("| Started jobs per push | 3 | unavailable", report)
        self.assertIn("| Runs per push | 0.75 | 0.5 |", report)
        self.assertIn("jobs: replay partial", report)
        self.assertNotIn("improved", report)

    def test_hostile_group_labels_and_untrusted_outlier_urls(self):
        data = json.loads(COMPARISON.read_text())
        data["jobs"][5].update(name="a|[bad](https://evil)\n<script>@team", html_url="https://evil/PRIVATE")
        data["runs"][0].update(event="push|\n@team")
        report = self.replay(data)
        for unsafe in ("|[bad]", "](https://evil)", "<script>", "@team", "PRIVATE"):
            self.assertNotIn(unsafe, report)
        self.assertIn("https://github.com/example/project/actions/runs/10/job/106)", report)

    def test_missing_interval_and_changed_mix_warn_even_with_matching_group_keys(self):
        data = json.loads(COMPARISON.read_text())
        data["runs"] = [dict(data["runs"][0], run_attempt=1), data["runs"][-1]]
        data["jobs"] = [data["jobs"][0], data["jobs"][1], dict(data["jobs"][15], created_at=None),
                        data["jobs"][16], data["jobs"][17]]
        data["events"] = [e for e in data["events"] if e["kind"] == "push" and e["id"] in (1, 5)]
        data["actions"] = []
        report = self.replay(data)
        self.assertNotIn("unmatched", report)
        self.assertIn("different workload counts", report)
        self.assertIn("partial or unavailable coverage", report)
        self.assertIn("| Started jobs per push | 2 | 3 |", report)
        self.assertIn("2/3; median 2.5 s; p95 5 s; incomplete 1", report)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_live_windows_share_review_discovery_and_label_supplemental_coverage(self, pages):
        def read(repo, path, **kwargs):
            if path == "actions/runs" and kwargs["created"].startswith(END):
                return actions_latency.Pages([dict(SWEEP, created_at=END, pull_requests=[{"number": 7}])])
            if path == "pulls/7/reviews":
                return actions_latency.Pages([SUBMISSION])
            return actions_latency.Pages([])

        pages.side_effect = read
        out = StringIO()
        with TemporaryDirectory() as tmp, redirect_stdout(out):
            path = Path(tmp) / "extra.json"
            path.write_text(json.dumps({"repo": REPO, "coverage": [COVERAGE, dict(COVERAGE, kind="task")],
                                        "events": [TASK]}))
            code = actions_latency.main(BASE + ["--compare", END, "2024-02-29T12:00:00Z", "--evidence", str(path)])
        self.assertEqual(code, 0)
        report = out.getvalue()
        self.assertIn("| Reviews | 1 | coverage unavailable |", report)
        self.assertIn("| Runs per review | 0 | unavailable", report)
        self.assertIn("caller-supplied", report)
        self.assertIn("completed task: 1 supplied", report)
        paths = [call.args[1] for call in pages.call_args_list]
        for path in ("events", "pulls", "pulls/7/reviews"):
            self.assertEqual(paths.count(path), 1)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_denied_comparison_keeps_readable_baseline_and_does_not_invent_zero(self, pages):
        def read(repo, path, **kwargs):
            if path == "actions/runs":
                if kwargs["created"].startswith(START):
                    return actions_latency.Pages([SWEEP])
                return actions_latency.Pages([], "denied")
            return actions_latency.Pages([EXECUTED] if path.endswith("/jobs") else [])

        pages.side_effect = read
        out = StringIO()
        with redirect_stdout(out):
            code = actions_latency.main(BASE + ["--compare", END, "2024-02-29T12:00:00Z"])
        self.assertEqual(code, 0)
        self.assertIn("| Created runs | 1 | unavailable |", out.getvalue())
        self.assertIn("| Started jobs | 1 | unavailable |", out.getvalue())
        self.assertIn("runs: denied", out.getvalue())


def at(second):
    return f"2024-02-29T10:00:{second:02}Z"


EXECUTED = dict(WAIT, created_at=at(12), started_at=at(42), completed_at=at(50),
                runner_id=7, status="completed", conclusion="success")
POLL = {"name": "Wait until Copilot's review lands", "started_at": at(43), "completed_at": at(46),
        "status": "completed", "conclusion": "success"}


class TimingTest(unittest.TestCase):
    def measure(self, *jobs, run=SWEEP):
        rows = [actions_latency.Observation(run, job, False) for job in jobs]
        return actions_latency.measure_jobs(rows)

    def test_creation_pickup_execution_and_union_of_evidenced_waits(self):
        job = dict(EXECUTED, steps=[dict(POLL, started_at=at(45), completed_at=at(48)), POLL,
                                    dict(POLL, name="Dispatch review triage"), dict(POLL, conclusion="skipped")])
        result = self.measure(job, run=dict(SWEEP, run_started_at=at(2)))
        self.assertEqual({key: samples[0][1] for key, samples in result.samples.items()},
                         {"creation": 12, "pickup": 30, "execution": 8, "wait": 5})
        self.assertEqual(result.runner_seconds, 8)
        self.assertEqual(result.counts["started"], 1)

    def test_wait_requires_exact_workflow_job_and_executed_step_within_job(self):
        for step, gap in ((dict(POLL, completed_at=at(51)), "ambiguous"),
                          (dict(POLL, started_at=at(47)), "ambiguous"),
                          (dict(POLL, completed_at=None), "incomplete"),
                          (dict(POLL, name="Wait for review"), "unavailable"),
                          (dict(POLL, conclusion="skipped"), "unavailable")):
            result = self.measure(dict(EXECUTED, steps=[step]))
            self.assertEqual(result.samples["wait"][0][1], gap)
            self.assertEqual(result.runner_seconds, 8)
        for job, run in ((dict(EXECUTED, name="other"), SWEEP), (EXECUTED, dict(SWEEP, path="other.yml"))):
            self.assertFalse(self.measure(dict(job, steps=[POLL]), run=run).samples["wait"])

    def test_run_counts_include_holds_only_with_explicit_evidence(self):
        counts = actions_latency.count_runs([{"conclusion": c} for c in
                                            ("action_required", "failure", "cancelled", "skipped")]
                                           + [{"status": "queued"}, {"status": "in_progress"}])
        self.assertEqual(counts["created"], 6)
        for key in ("held", "cancelled", "skipped", "queued", "running"):
            self.assertEqual(counts[key], 1)
        self.assertEqual(counts["outstanding"], 2)

    def test_separate_non_starts_running_and_cancellation_evidence(self):
        result = self.measure(
            dict(EXECUTED, conclusion="skipped"), dict(WAIT, status="queued", started_at=at(2)),
            dict(WAIT, status="waiting"), dict(EXECUTED, status="in_progress", conclusion=None, completed_at=None),
            dict(EXECUTED, conclusion="cancelled", runner_id=0, steps=[]),
            dict(WAIT, conclusion="cancelled"), dict(EXECUTED, conclusion="cancelled"),
            dict(EXECUTED, runner_id=None, steps=[POLL]))
        for status in ("skipped", "queued", "held", "running", "cancelled before start",
                       "cancelled after start", "cancelled unknown"):
            self.assertEqual(result.counts[status], 1, status)
        self.assertEqual(result.counts["cancelled"], 3)
        self.assertEqual(result.counts["started"], 3)
        self.assertEqual(result.counts["outstanding"], 2)
        self.assertEqual(result.runner_seconds, 16)
        self.assertEqual([v for _, v in result.samples["execution"] if not isinstance(v, str)], [8, 8])
        self.assertEqual(result.samples["execution"][0][1], "incomplete")

    def test_retry_uses_own_origin_only_and_preserves_independent_intervals(self):
        retry = dict(EXECUTED, run_attempt=2)
        for origin, expected in ((None, "incomplete"), (at(10), 2), (at(13), "ambiguous")):
            result = self.measure(dict(retry, attempt_created_at=origin), run=RUN)
            self.assertEqual(result.samples["creation"][0][1], expected)
            self.assertEqual(result.runner_seconds, 8)
        result = self.measure(dict(EXECUTED, created_at=at(44)), dict(EXECUTED, completed_at=at(40)))
        self.assertEqual([v for _, v in result.samples["pickup"]], ["ambiguous", 30])
        self.assertEqual([v for _, v in result.samples["execution"]], [8, "ambiguous"])

    def test_cancelled_before_start_requires_explicit_zero_runner(self):
        for runner, state in ((0, "cancelled before start"), (None, "cancelled unknown")):
            result = self.measure(dict(WAIT, conclusion="cancelled", runner_id=runner, steps=[]))
            self.assertEqual(result.counts[state], 1, runner)

    def test_parallel_jobs_accumulate_runner_seconds_only(self):
        result = self.measure(dict(EXECUTED, created_at=START, started_at=START, completed_at=at(10)),
                              dict(EXECUTED, id=89, created_at=START, started_at=at(5), completed_at=at(15)))
        self.assertEqual(result.runner_seconds, 20)
        self.assertEqual(result.samples["pickup"][0][1], 0)
        self.assertEqual(result.counts["started"], 2)
        self.assertIsNone(self.measure(dict(WAIT, status="queued")).runner_seconds)

    def test_conflicting_retry_origins_affect_only_creation(self):
        result = self.measure(dict(EXECUTED, run_attempt=2, attempt_created_at=at(10)),
                              run=dict(RUN, attempt_created_at=at(11)))
        self.assertEqual(result.samples["creation"][0][1], "ambiguous")
        self.assertEqual(result.runner_seconds, 8)

    def test_unrecognized_state_cannot_supply_runner_or_status_evidence(self):
        result = self.measure(dict(WAIT, status="started"), dict(WAIT, conclusion="jobs"))
        self.assertEqual(result.counts["started"], 0)
        self.assertEqual(result.counts["jobs"], 2)
        self.assertIsNone(result.runner_seconds)


class ReportTest(unittest.TestCase):
    def invoke(self, args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = actions_latency.main(args)
        return code, out.getvalue(), err.getvalue()

    def replay(self, **changes):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(json.dumps(dict(REPLAY, **changes)), encoding="utf-8")
            code, out, err = self.invoke(BASE + ["--replay", str(path)])
        self.assertEqual((code, err), (0, ""))
        return out

    @patch("tooling.repo.actions_latency.subprocess.run")
    def test_replay_summary_and_group_use_valid_samples_and_safe_slowest_link(self, run):
        starts = [START, at(10), at(20), "2024-02-29T10:01:30Z", None]
        jobs = [dict(EXECUTED, id=i, created_at=START, started_at=t, completed_at=t,
                     html_url="https://invalid.example/PRIVATE") for i, t in enumerate(starts, 1)]
        report = self.replay(runs=[SWEEP], jobs=jobs)
        self.assertEqual(report, self.replay(runs=[SWEEP], jobs=jobs[::-1]))
        run.assert_not_called()
        for text in (REPO, START, END, REPLAY["observed_at"], "replay", "Baseline", "id:1", "workflow_dispatch",
                     "Pickup", "Execution", "Created runs | 1", "Started jobs | 4", "Runner-seconds | 0",
                     "median 0 s", "incomplete 1", SOURCE + "/actions/runs/42/job/4"):
            self.assertIn(text, report)
        self.assertGreaterEqual(report.count("4/5; median 15 s; p95 90 s"), 2)
        self.assertNotIn("PRIVATE", report)

    def test_nearest_rank_and_outlier_tie_break_on_id(self):
        jobs = [dict(EXECUTED, id=i, started_at=START, created_at=START, completed_at=at(i))
                for i in range(1, 21)]
        report = self.replay(runs=[SWEEP], jobs=jobs[::-1])
        self.assertIn("20/20; median 10.5 s; p95 19 s", report)
        self.assertIn(SOURCE + "/actions/runs/42/job/1)", report)
        self.assertIn(SOURCE + "/actions/runs/42/job/20)", report)

    def test_hostile_labels_gaps_and_spillover(self):
        job = dict(EXECUTED, name="job|[bad](https://evil)\n<script>\u202e@team", started_at=START, completed_at=END)
        report = self.replay(runs=[SWEEP], jobs=[job], coverage=[dict(COVERAGE, kind="jobs", complete=False)])
        for unsafe in ("|[bad]", "](https://evil)", "<script>", "\u202e", "@team", "\n<script>"):
            self.assertNotIn(unsafe, report)
        self.assertIn("ambiguous 1", report)
        self.assertIn("Spillover jobs | 1", report)
        self.assertIn("partial", report)
        self.assertIn("jobs", report)
        self.assertIn("median 3600 s", report)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_live_empty_partial_and_unreadable_are_distinct(self, pages):
        pages.return_value = actions_latency.Pages([])
        code, report, err = self.invoke(BASE)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Created runs | 0", report)
        self.assertIn("0/0; unavailable", report)
        self.assertIn("Runner-seconds | unavailable", report)
        self.assertNotIn("median 0", report)
        pages.side_effect = [actions_latency.Pages([SWEEP], "timeout"), actions_latency.Pages([], "denied"),
                             actions_latency.Pages([]), actions_latency.Pages([])]
        code, report, err = self.invoke(BASE)
        self.assertEqual((code, err), (0, ""))
        for text in ("partial", "runs: timeout", "jobs: denied", "Created runs | 1", "Started jobs | unavailable"):
            self.assertIn(text, report)
        pages.side_effect = [actions_latency.Pages([], "denied")]
        code, report, err = self.invoke(BASE)
        self.assertEqual((code, report), (1, ""))
        self.assertIn("unavailable", err)

    @patch("tooling.repo.actions_latency.subprocess.run")
    def test_live_partial_jobs_report_verified_subset(self, run):
        run.side_effect = [response({"total_count": 1, "workflow_runs": [SWEEP]}),
                           response({"total_count": 2, "jobs": [dict(EXECUTED, steps=[POLL])]}),
                           response([]), response([])]
        code, report, err = self.invoke(BASE)
        self.assertEqual((code, err), (0, ""))
        for text in ("jobs: inconsistent pages", "Started jobs | 1", "Runner-seconds | 8",
                     "median 12 s", "median 30 s", "median 3 s", "polling"):
            self.assertIn(text, report)

    def test_status_breakdown_keeps_run_only_holds_and_distinguishes_cancellations(self):
        report = self.replay(runs=[SWEEP, dict(SWEEP, id=9, conclusion="action_required")],
                             jobs=[dict(EXECUTED, conclusion="cancelled"),
                                   dict(WAIT, id=100, conclusion="cancelled", runner_id=0)])
        self.assertIn("Created runs | 2", report)
        self.assertIn("held 1", report)
        self.assertIn("cancelled before start 1", report)
        self.assertIn("cancelled after start 1", report)
        self.assertIn("Started jobs | 1", report)

    def test_unknown_run_status_is_rendered_overall_and_per_workflow(self):
        later = "2024-02-29T11:45:00Z"
        job = dict(EXECUTED, started_at=later, completed_at=later)
        report = self.replay(runs=[SWEEP], jobs=[job])
        self.assertIn("unknown 1", report)

    def test_unattributed_history_is_not_a_verified_empty_window(self):
        report = self.replay(runs=[{"id": 42}], jobs=[])
        self.assertIn("runs: unattributed", report)
        self.assertIn("Created runs | unavailable", report)
        self.assertIn("Started jobs | unavailable", report)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_rate_limit_stops_job_stream_without_losing_runs(self, pages):
        pages.side_effect = [actions_latency.Pages([RUN, dict(SWEEP, id=43)]),
                             actions_latency.Pages([], "rate limited")]
        code, report, err = self.invoke(BASE)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(pages.call_count, 2)
        self.assertIn("Created runs | 2", report)
        self.assertIn("jobs: rate limited", report)

    def test_missing_step_list_preserves_job_measurements(self):
        report = self.replay(runs=[SWEEP], jobs=[dict(EXECUTED, steps=None)])
        self.assertIn("Runner-seconds | 8", report)
        self.assertIn("0/1; unavailable", report)


COPILOT = {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}
SUBMISSION = {"id": 12, "user": COPILOT, "submitted_at": START, "state": "COMMENTED"}
ROOT = {"id": 21, "user": COPILOT, "pull_request_review_id": 12, "created_at": START}
FOOTER = f"<!-- gh-aw-agentic-workflow: workflow_id: sdd-review-triage, run: {SOURCE}/actions/runs/34 -->"
REPLY = {"id": 22, "user": {"login": "github-actions[bot]", "type": "Bot"}, "in_reply_to_id": 21,
         "pull_request_review_id": 98, "created_at": "2024-02-29T10:08:00Z", "body": "PRIVATE\n" + FOOTER}
DISPATCH = dict(SWEEP, id=34, path=".github/workflows/sdd-review-triage.lock.yml",
                created_at="2024-02-29T10:03:00Z")
RELAY = {"id": 77, "created_at": END, "user": {"login": "writer", "type": "User"},
         "body": "@copilot continue: PRIVATE\n<!-- sdd-auto-continue:relay after=42 approval=1 session=1 tasks=3 passes=0 -->"}
SESSION = dict(SWEEP, path="dynamic/copilot-swe-agent/copilot", pull_requests=[{"number": 7}])


class LiveHandoffTest(unittest.TestCase):
    def setUp(self):
        self.args = actions_latency.parse_args(BASE, observed_at=NOW)
        self.pages = {"events": [], "pulls": [{"number": 7, "updated_at": END}],
                      "pulls/7/reviews": [SUBMISSION], "pulls/7/comments": [REPLY, ROOT],
                      "issues/7/comments": []}
        self.read = self.enterContext(patch.object(actions_latency, "read_pages", side_effect=self.page))
        self.get = self.enterContext(patch.object(actions_latency, "_get_page", return_value=(DISPATCH, None)))

    def page(self, repo, path, **kwargs):
        self.assertEqual(repo, REPO)
        value = self.pages.get(path, [])
        return value if isinstance(value, actions_latency.Pages) else actions_latency.Pages(value)

    def collect(self, **data):
        evidence = actions_latency.load_evidence(self.args, live=data)
        reader = actions_latency.HandoffReader(self.args)
        reader.add_to(evidence)
        self.assertNotIn("PRIVATE", repr(evidence))
        self.assertNotIn("PRIVATE", repr(vars(reader)))
        return evidence

    def test_out_of_order_thread_links_original_review_and_direct_dispatch(self):
        result = self.collect()
        self.assertEqual(result.events, [dict(REVIEW, origin="live")])
        by_kind = {a["kind"]: a for a in result.actions}
        self.assertEqual(by_kind["outcome"]["trigger_id"], "12")
        self.assertEqual(by_kind["outcome"]["source"], SOURCE + "/pull/7#discussion_r22")
        self.assertEqual(by_kind["dispatch"]["at"], DISPATCH["created_at"])
        self.get.assert_called_once_with(f"repos/{REPO}/actions/runs/34")
        self.assertFalse(result.gaps)

    def test_spoofs_unrelated_and_late_replies_do_not_prove_either_endpoint(self):
        for change in ({"user": dict(REPLY["user"], type="User")}, {"user": COPILOT},
                       {"body": FOOTER + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"},
                       {"in_reply_to_id": 99}, {"created_at": "2024-02-29T12:00:01Z"}):
            with self.subTest(change=change):
                self.pages["pulls/7/comments"] = [ROOT, dict(REPLY, **change)]
                result = self.collect(runs=[DISPATCH])
                self.assertFalse(result.actions)
                self.assertTrue(result.events[0]["eligible"])
        self.get.assert_not_called()

    def test_unverified_dispatch_keeps_publication_and_denied_threads_are_gaps(self):
        for response_data in ((None, "denied"), (dict(DISPATCH, event="push"), None),
                              (dict(DISPATCH, path=SWEEP["path"]), None), (dict(DISPATCH, id=35), None)):
            self.get.return_value = response_data
            result = self.collect()
            self.assertEqual([a["kind"] for a in result.actions], ["outcome"])
            self.assertTrue(result.gaps)
        self.pages["pulls/7/comments"] = actions_latency.Pages([], "denied")
        result = self.collect()
        self.assertFalse(result.events[0]["eligible"])
        self.assertIn("denied", [gap[-1] for gap in result.gaps])

    def test_rate_limit_during_handoffs_records_each_skipped_pr_stream(self):
        self.pages["pulls"].append({"number": 8, "updated_at": END})
        self.pages.update({"pulls/7/comments": [], "pulls/8/comments": actions_latency.Pages([], "rate limited")})
        result = self.collect(events=[PUSH], coverage=FULL)
        paths = [call.args[1] for call in self.read.call_args_list]
        self.assertIn("pulls/8/comments", paths)
        self.assertNotIn("pulls/8/reviews", paths)
        self.assertNotIn("issues/8/comments", paths)
        for stream in ("review comments", "reviews", "issue comments"):
            self.assertIn((stream, (8,), "rate limited"), result.gaps)
        measurements = actions_latency.measure_jobs([])
        workload = actions_latency.measure_workload(result, self.args.window, {}, measurements, replay=False)
        self.assertEqual(workload.rate("runs", "push"), 0)
        self.assertIsNone(workload.rate("runs", "review"))

    def test_rate_limit_skips_uncached_run_and_permission_but_reuses_cached_permission(self):
        reader = actions_latency.HandoffReader(self.args)
        reader.limited = True
        reader.permissions["known"] = True
        self.assertTrue(reader._writer({"login": "known", "type": "User"}))
        self.assertFalse(reader._writer({"login": "unknown", "type": "User"}))
        self.assertFalse(reader._run(34))
        self.assertIn(("permission", ("unknown",), "rate limited"), reader.gaps)
        self.assertIn(("actions", (34,), "rate limited"), reader.gaps)
        self.get.assert_not_called()

    def test_discover_pr_sources_once_and_skip_old_unrelated_or_invalid_prs(self):
        self.pages["events"] = [{"payload": {"pull_request": {"number": 8}}},
                                {"payload": {"issue": {"number": 9, "pull_request": {}}}},
                                {"payload": {"pull_request": {"number": "../PRIVATE"}}}]
        self.pages["pulls"].append({"number": 3, "updated_at": "2024-02-28T00:00:00Z"})
        reader = actions_latency.HandoffReader(self.args)
        for _ in range(2):
            evidence = actions_latency.load_evidence(self.args, live={"runs": [SESSION, dict(SWEEP, id=4,
                                                       pull_requests=[{"number": 10}])]})
            reader.add_to(evidence)
        paths = [call.args[1] for call in self.read.call_args_list]
        self.assertEqual(sorted(p for p in paths if p.endswith("/reviews")),
                         sorted(f"pulls/{pr}/reviews" for pr in (7, 8, 9, 10)))
        self.assertEqual(paths.count("events"), 1)
        self.assertEqual(paths.count("pulls"), 1)

    def test_capped_live_feed_keeps_review_rates_only_with_complete_independent_sources(self):
        self.pages["events"] = actions_latency.Pages([], "capped")
        for missing in (None, "pulls", "pulls/7/reviews", "pulls/7/comments", "issues/7/comments"):
            with self.subTest(missing=missing):
                original = self.pages.get(missing)
                if missing:
                    self.pages[missing] = actions_latency.Pages([], "denied")
                result = self.collect(events=[PUSH], coverage=FULL)
                workload = actions_latency.measure_workload(
                    result, self.args.window, {}, actions_latency.measure_jobs([]), replay=False)
                self.assertIsNone(workload.rate("runs", "push"))
                if missing:
                    self.assertIsNone(workload.rate("runs", "review"))
                    self.pages[missing] = original
                else:
                    self.assertEqual(workload.rate("runs", "review"), 0)
        self.pages["pulls"] = [{"number": None, "updated_at": END}]
        result = self.collect(events=[PUSH], coverage=FULL)
        self.assertIn(("pulls", (None,), "incomplete"), result.gaps)

    def test_write_verified_relay_links_only_the_named_session_and_keeps_spillover(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        job = dict(EXECUTED, name="copilot")
        result = self.collect(runs=[SESSION, dict(SESSION, id=84, created_at=END)], jobs=[job])
        self.get.assert_called_once_with(f"repos/{REPO}/collaborators/writer/permission")
        self.assertEqual(result.events[0]["at"], job["completed_at"])
        self.assertEqual([(a["kind"], a["trigger_id"], a["at"]) for a in result.actions],
                         [("continue", "42", END)])
        for response_data in ((None, "denied"), ({"permission": "read"}, None)):
            self.get.return_value = response_data
            result = self.collect(runs=[SESSION], jobs=[job])
            self.assertFalse(result.actions or result.events)
            self.assertTrue(result.gaps)

    def test_no_session_inference_from_updated_time_wrong_pr_or_quoted_marker(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"role_name": "maintain"}, None)
        for run, jobs in ((dict(SESSION, updated_at=at(50)), []),
                          (dict(SESSION, pull_requests=[{"number": 8}]), [dict(EXECUTED, name="copilot")]),
                          (SWEEP, [dict(EXECUTED, name="copilot")])):
            result = self.collect(runs=[run], jobs=jobs)
            self.assertFalse(result.events or result.actions)
            self.assertTrue(result.gaps)
        self.pages["issues/7/comments"] = [dict(RELAY, body="> " + RELAY["body"])]
        self.assertFalse(self.collect(runs=[SESSION], jobs=[dict(EXECUTED, name="copilot")]).actions)

    def test_session_before_window_uses_linked_job_end_and_supplied_start(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY],
                           "actions/runs/42/attempts/1/jobs": [dict(EXECUTED, name="copilot")]})
        self.get.side_effect = [({"permission": "write"}, None),
                                (dict(SESSION, created_at="2024-02-29T09:58:00Z"), None)]
        action = dict(ACTION, kind="start", trigger_kind="pause", trigger_id="42", obligation="next-session",
                      at="2024-02-29T11:01:00Z")
        with TemporaryDirectory() as tmp:
            self.args.evidence = Path(tmp) / "supplement.json"
            self.args.evidence.write_text(json.dumps({"repo": REPO, "actions": [action]}))
            result = actions_latency.load_evidence(self.args, defer_links=True)
            actions_latency.HandoffReader(self.args).add_to(result)
        self.assertEqual([(a["kind"], a["origin"]) for a in result.actions],
                         [("continue", "live"), ("start", "supplied")])
        self.assertFalse(result.runs or result.jobs)

    def test_relay_matches_unique_earlier_attempt_and_caches_all_attempts(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        earlier = dict(EXECUTED, name="copilot")
        later = dict(earlier, id=89, run_attempt=2, started_at="2024-02-29T11:30:00Z",
                     completed_at="2024-02-29T11:35:00Z")
        self.pages["actions/runs/42/attempts/1/jobs"] = [earlier]
        reader = actions_latency.HandoffReader(self.args)
        for _ in range(2):
            evidence = actions_latency.load_evidence(self.args, live={"runs": [dict(SESSION, run_attempt=2)],
                                                                       "jobs": [later]})
            reader.add_to(evidence)
            self.assertEqual([(e["kind"], e["at"]) for e in evidence.events], [("pause", earlier["completed_at"])])
            self.assertEqual([a["kind"] for a in evidence.actions], ["continue"])
            self.assertFalse(evidence.gaps)
        paths = [call.args[1] for call in self.read.call_args_list]
        self.assertEqual(paths.count("actions/runs/42/attempts/1/jobs"), 1)
        self.assertEqual(paths.count("actions/runs/42/attempts/2/jobs"), 0)

    def test_relay_skips_retry_proven_later_than_the_relay(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        earlier = dict(EXECUTED, name="copilot")
        self.pages["actions/runs/42/attempts/1/jobs"] = [earlier]
        future = dict(earlier, id=89, run_attempt=2, created_at="2024-02-29T12:05:00Z",
                      started_at=None, completed_at=None)
        after_relay = "2024-02-29T11:30:00Z"
        cases = (("retry created after cutoff", dict(SESSION, run_attempt=2), [future], []),
                 ("retry created after the relay without a copilot job yet",
                  dict(SESSION, run_attempt=2, attempt_created_at=after_relay),
                  [dict(earlier, id=90, run_attempt=2, name="setup", created_at=after_relay,
                        attempt_created_at=after_relay)], None),
                 ("live retry page with only future jobs", dict(SESSION, run_attempt=2), [],
                  [future]),
                 ("retry attempt created after cutoff", dict(SESSION, run_attempt=2,
                                                            attempt_created_at="2024-02-29T12:05:00Z"), [], []))
        for name, run, jobs, page in cases:
            with self.subTest(name):
                self.get.side_effect = None
                self.get.return_value = ({"permission": "write"}, None)
                if page is None:
                    self.pages.pop("actions/runs/42/attempts/2/jobs", None)
                    live = {"runs": [run], "jobs": jobs}
                elif page:
                    self.pages["actions/runs/42/attempts/2/jobs"] = page
                    live = {"runs": [], "jobs": []}
                    self.get.side_effect = [({"permission": "write"}, None), (run, None)]
                else:
                    self.pages.pop("actions/runs/42/attempts/2/jobs", None)
                    live = {"runs": [run], "jobs": jobs}
                result = self.collect(**live)
                self.assertEqual([(e["kind"], e["at"]) for e in result.events],
                                 [("pause", earlier["completed_at"])])
                self.assertNotIn(("pause", (7,), "incomplete"), result.gaps)
        for retry in (dict(earlier, id=90, run_attempt=2, name="setup", created_at=after_relay),
                      dict(earlier, id=90, run_attempt=2, name="setup", created_at=after_relay,
                           attempt_created_at="2024-02-29T10:30:00Z")):
            with self.subTest(retry=retry):
                self.get.side_effect = None
                result = self.collect(runs=[dict(SESSION, run_attempt=2)], jobs=[retry])
                self.assertFalse(result.events)
                self.assertIn(("pause", (7,), "incomplete"), result.gaps)

    def test_relay_rejects_multiple_matches_or_incomplete_attempts(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        earlier = dict(EXECUTED, name="copilot")
        later = dict(earlier, id=89, run_attempt=2)
        for page, reason in ((actions_latency.Pages([earlier]), "ambiguous"),
                             (actions_latency.Pages([], "denied"), "incomplete"),
                             (actions_latency.Pages([earlier], "capped"), "ambiguous"),
                             (actions_latency.Pages([], "capped"), "incomplete")):
            with self.subTest(page=page):
                self.pages["actions/runs/42/attempts/1/jobs"] = page
                result = self.collect(runs=[dict(SESSION, run_attempt=2)], jobs=[later])
                self.assertFalse(result.events or result.actions)
                self.assertIn(("pause", (7,), reason), result.gaps)

    def test_relay_does_not_infer_uniqueness_from_incomplete_job_metadata(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        valid = dict(EXECUTED, name="copilot")
        for malformed in (dict(valid, id=90, name=None), dict(valid, id=None)):
            with self.subTest(job=malformed):
                result = self.collect(runs=[SESSION], jobs=[valid, malformed])
                self.assertFalse(result.events or result.actions)
                self.assertIn(("pause", (7,), "incomplete"), result.gaps)

    def test_relay_cannot_use_partial_cached_job_history_as_complete(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        reader = actions_latency.HandoffReader(self.args)
        evidence = actions_latency.load_evidence(
            self.args, live={"runs": [SESSION], "jobs": [dict(EXECUTED, name="copilot")]})
        evidence.gaps.append(("jobs", (42, 1), "denied"))
        reader.add_to(evidence)
        self.assertFalse(evidence.events or evidence.actions)
        self.assertIn(("pause", (7,), "incomplete"), evidence.gaps)
        self.assertNotIn("actions/runs/42/attempts/1/jobs",
                         [call.args[1] for call in self.read.call_args_list])

    def test_cli_collects_optional_pr_evidence_even_without_window_runs(self):
        self.pages["issues/7/comments"] = actions_latency.Pages([], "denied")
        self.read.side_effect = lambda repo, path, **kwargs: self.page(repo, path)
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(actions_latency.main(BASE), 0)
        self.assertIn("issue comments: denied", out.getvalue())
        self.assertNotIn("PRIVATE", out.getvalue())

    def test_submission_not_draft_comment_selects_review_window(self):
        self.pages["pulls/7/comments"] = [dict(ROOT, created_at="2024-02-29T09:59:59Z"), REPLY]
        self.assertEqual(len(self.collect().actions), 2)

    def test_review_before_window_still_links_its_later_triage_actions(self):
        self.pages["pulls/7/reviews"] = [dict(SUBMISSION, submitted_at="2024-02-29T09:59:00Z")]
        result = self.collect()
        self.assertEqual(sorted(a["kind"] for a in result.actions), ["dispatch", "outcome"])
        self.assertFalse(result.gaps)
        self.assertEqual(actions_latency.measure_handoffs(result, self.args.window).counts["requests"], 0)

    def test_unallocated_cancelled_job_does_not_establish_session_end(self):
        self.pages.update({"pulls/7/comments": [], "pulls/7/reviews": [], "issues/7/comments": [RELAY]})
        self.get.return_value = ({"permission": "write"}, None)
        job = dict(EXECUTED, name="copilot", runner_id=0, conclusion="cancelled")
        result = self.collect(runs=[SESSION], jobs=[job])
        self.assertFalse(result.events or result.actions)
        self.assertTrue(result.gaps)

    def test_follow_up_after_human_input_is_a_gap_but_repeats_stay_duplicates(self):
        runs = {34: DISPATCH, 35: dict(DISPATCH, id=35, created_at="2024-02-29T10:20:00Z")}
        self.get.side_effect = lambda endpoint: (runs[int(endpoint.rsplit("/", 1)[1])], None)
        later = dict(REPLY, id=24, created_at="2024-02-29T10:25:00Z", body=FOOTER.replace("/34", "/35"))
        person = {"id": 23, "user": {"login": "writer", "type": "User"}, "in_reply_to_id": 21,
                  "created_at": "2024-02-29T10:15:00Z", "body": "PRIVATE"}
        for body in ("triage: apply", "triage: explain why"):
            with self.subTest(body=body):
                self.pages["pulls/7/comments"] = [later, dict(person, body=body), REPLY, ROOT]
                result = self.collect()
                self.assertEqual(sorted((a["kind"], a["id"]) for a in result.actions),
                                 [("dispatch", "34"), ("outcome", "22")])
                self.assertIn(("actions", (7, "review", "12", "follow-up"), "ambiguous follow-up"), result.gaps)
                counts = actions_latency.measure_handoffs(result, self.args.window).counts
                self.assertEqual((counts["duplicates"], counts["actionable"]), (0, 1))
        self.pages["pulls/7/comments"] = [later, REPLY, ROOT]
        result = self.collect()
        self.assertEqual(len(result.actions), 4)
        self.assertEqual(actions_latency.measure_handoffs(result, self.args.window).counts["duplicates"], 2)

    def test_disjoint_overflow_batches_are_ambiguous_but_repeated_threads_are_duplicates(self):
        runs = {34: DISPATCH, 35: dict(DISPATCH, id=35, created_at="2024-02-29T10:20:00Z")}
        self.get.side_effect = lambda endpoint: (runs[int(endpoint.rsplit("/", 1)[1])], None)
        second = dict(ROOT, id=25)
        batch = dict(REPLY, id=26, in_reply_to_id=25, created_at="2024-02-29T10:25:00Z",
                     body=FOOTER.replace("/34", "/35"))
        for comments in ([ROOT, second, REPLY, batch], [batch, REPLY, second, ROOT]):
            with self.subTest(order=[c["id"] for c in comments]):
                self.pages["pulls/7/comments"] = comments
                result = self.collect()
                self.assertEqual(sorted((a["kind"], a["id"]) for a in result.actions),
                                 [("dispatch", "34"), ("outcome", "22"), ("outcome", "26")])
                self.assertIn(("actions", (7, "review", "12", "batch"), "ambiguous batch"), result.gaps)
                counts = actions_latency.measure_handoffs(result, self.args.window).counts
                self.assertEqual((counts["duplicates"], counts["actionable"]), (0, 2))
        repeat = dict(batch, id=27, in_reply_to_id=21, created_at="2024-02-29T10:26:00Z")
        self.pages["pulls/7/comments"] = [ROOT, second, REPLY, batch, repeat]
        result = self.collect()
        self.assertEqual(sorted((a["kind"], a["id"]) for a in result.actions if a["kind"] == "dispatch"),
                         [("dispatch", "34"), ("dispatch", "35")])
        self.assertFalse([gap for gap in result.gaps if gap[-1] == "ambiguous batch"])
        counts = actions_latency.measure_handoffs(result, self.args.window).counts
        self.assertEqual((counts["duplicates"], counts["actionable"]), (2, 2))

    def test_verified_spec_review_threads_are_timed_but_other_bot_comments_are_not(self):
        bot = {"login": "github-actions[bot]", "type": "Bot"}
        footer = "<!-- gh-aw-agentic-workflow: SDD spec review, workflow_id: sdd-spec-review, run: x -->"
        review = dict(SUBMISSION, user=bot, body="PRIVATE\n" + footer)
        self.pages["pulls/7/comments"] = [REPLY, dict(ROOT, user=bot, body="PRIVATE\n" + footer)]
        self.pages["pulls/7/reviews"] = [review]
        result = self.collect()
        self.assertEqual(result.events, [dict(REVIEW, origin="live")])
        self.assertEqual(sorted(a["kind"] for a in result.actions), ["dispatch", "outcome"])
        self.assertFalse(result.gaps)
        samples = actions_latency.measure_handoffs(result, self.args.window).samples
        self.assertEqual((samples["dispatch"][0][1], samples["outcome"][0][1]), (180, 480))
        other = "<!-- gh-aw-agentic-workflow: workflow_id: sdd-review-triage -->"
        for change in ({"user": dict(bot, type="User")}, {"user": dict(bot, login="other[bot]")},
                       {"body": footer + "\n" + other}, {"body": footer.replace("spec-review", "spec-reviewer")},
                       {"body": None}):
            with self.subTest(change=change):
                self.pages["pulls/7/reviews"] = [dict(review, **change)]
                result = self.collect()
                self.assertFalse(result.events[0]["eligible"])
                self.assertFalse(result.actions)
                self.assertIn(("outcome", (7,), "unlinked"), result.gaps)
        self.pages["pulls/7/reviews"] = [review]
        for reply in (dict(REPLY, user=COPILOT), dict(REPLY, body=footer)):
            self.pages["pulls/7/comments"] = [reply, dict(ROOT, user=bot)]
            self.assertFalse(self.collect().actions)

    def test_dispatch_link_ignores_repository_capitalization(self):
        footer = FOOTER.replace(REPO, REPO.upper())
        self.pages["pulls/7/comments"] = [ROOT, dict(REPLY, body=footer)]
        result = self.collect()
        self.assertEqual(sorted(a["kind"] for a in result.actions), ["dispatch", "outcome"])
        self.assertFalse(result.gaps)

    def test_pull_discovery_stops_at_the_earliest_bound(self):
        self.collect()
        calls = [call for call in self.read.call_args_list if call.args[1] == "pulls"]
        self.assertEqual([call.kwargs for call in calls],
                         [{"updated_since": actions_latency.utc_instant(START)}])


PAUSE = dict(REVIEW, kind="pause", id="42", at="2024-02-29T10:59:00Z", source=SOURCE + "/actions/runs/42")
REQUEST = dict(ACTION, kind="continue", trigger_kind="pause", trigger_id="42", id="77",
               obligation="continuation", source=SOURCE + "/pull/7#issuecomment-77")
NEXT = dict(REQUEST, kind="start", id="78", at="2024-02-29T11:04:00Z", source=SOURCE + "/actions/runs/78")
INIT = dict(ACTION, at=DISPATCH["created_at"])
OUTCOME = dict(ACTION, kind="outcome", id="22", obligation="thread:21", at=REPLY["created_at"],
               source=SOURCE + "/pull/7#discussion_r22")


class HandoffReportTest(unittest.TestCase):
    def setUp(self):
        self.args = actions_latency.parse_args(BASE, observed_at=NOW)

    def measure(self, events, actions, coverage=()):
        result = actions_latency.load_evidence(self.args, live={"events": events, "actions": actions,
                                                                "coverage": list(coverage)})
        return actions_latency.measure_handoffs(result, self.args.window)

    def test_four_independent_endpoints_deduplicate_delivery_and_keep_trigger_window(self):
        result = self.measure([PAUSE, REVIEW, REVIEW], [NEXT, REQUEST, INIT, OUTCOME, INIT, OUTCOME])
        self.assertEqual({k: [v for _, v in samples] for k, samples in result.samples.items()},
                         {"dispatch": [180], "outcome": [480], "continue": [60], "start": [300]})
        self.assertEqual(result.counts["requests"], 2)
        self.assertEqual(result.counts["spillover"], 2)
        self.assertEqual(result.counts["duplicates"], 0)
        self.args.window = [self.args.window[1], NOW]
        self.assertEqual(self.measure([PAUSE], [NEXT, REQUEST]).counts["requests"], 0)

    def test_earliest_action_and_duplicates_are_per_stage_and_obligation(self):
        extra = dict(OUTCOME, id="23", at=END, source=SOURCE + "/pull/7#discussion_r23")
        separate = dict(extra, id="24", obligation="thread:25", source=SOURCE + "/pull/7#discussion_r24")
        result = self.measure([REVIEW], [separate, extra, extra, OUTCOME, INIT])
        self.assertEqual(result.counts["duplicates"], 1)
        self.assertEqual(result.counts["actionable"], 2)
        self.assertEqual(result.samples["outcome"][0][1], 480)
        self.assertEqual(result.samples["dispatch"][0][1], 180)
        self.assertEqual(result.counts["missed"], 0)

    def test_unknown_missing_and_reversed_evidence_do_not_erase_good_samples(self):
        result = self.measure([REVIEW, PAUSE], [OUTCOME, REQUEST])
        self.assertEqual(result.samples["continue"][0][1], 60)
        self.assertEqual(result.samples["outcome"][0][1], 480)
        self.assertEqual(result.samples["start"][0][1], "unavailable")
        self.assertEqual(result.samples["dispatch"][0][1], "unavailable")
        self.assertEqual(result.counts["unknown"], 1)
        self.assertEqual(result.counts["missed"], 0)
        reversed_start = self.measure([PAUSE], [REQUEST, dict(NEXT, at=START)])
        self.assertEqual(reversed_start.samples["start"][0][1], "ambiguous")
        self.assertEqual(reversed_start.samples["continue"][0][1], 60)

    def test_noop_explicit_miss_and_pending_require_independent_evidence(self):
        end = "2024-02-29T12:00:00Z"
        coverage = dict(COVERAGE, kind="actions", end=end)
        noop = dict(OUTCOME, kind="noop")
        miss = dict(NEXT, kind="miss", final=True)
        result = self.measure([REVIEW, PAUSE], [noop, miss])
        self.assertEqual(result.counts["no-op"], 1)
        self.assertEqual(result.counts["missed"], 1)
        self.assertEqual(result.counts["actionable"], 0)
        self.assertEqual(result.counts["unknown"], 0)
        result = self.measure([REVIEW, PAUSE], [INIT, dict(miss, final=False)], [coverage])
        self.assertEqual(result.counts["missed"], 0)
        self.assertEqual(result.counts["outstanding"], 1)
        self.assertEqual(result.counts["unknown"], 1)
        self.assertEqual(self.measure([REVIEW], [], [dict(coverage, end=END)]).counts["unknown"], 1)
        self.assertEqual(self.measure([REVIEW], [], [coverage]).counts["outstanding"], 1)

    def test_contradictory_final_record_cannot_turn_a_result_into_a_miss(self):
        result = self.measure([REVIEW], [OUTCOME, dict(OUTCOME, kind="miss", id="30", final=True), INIT])
        self.assertEqual(result.counts["missed"], 0)
        self.assertEqual(result.counts["actionable"], 0)
        self.assertEqual(result.counts["unknown"], 1)
        self.assertEqual(result.samples["outcome"][0][1], "ambiguous")
        self.assertEqual(result.samples["dispatch"][0][1], 180)

    def test_posted_continuation_can_coexist_with_confirmed_missed_start(self):
        miss = dict(NEXT, kind="miss", id="79", final=True)
        result = self.measure([PAUSE], [REQUEST, miss])
        self.assertEqual((result.counts["started"], result.counts["missed"], result.counts["unknown"]), (0, 1, 0))
        self.assertEqual(result.samples["continue"][0][1], 60)
        self.assertEqual(result.samples["start"][0][1], "unavailable")

    def test_verified_start_and_final_miss_for_one_pause_are_ambiguous(self):
        miss = dict(NEXT, kind="miss", id="79", final=True)
        for order in ([REQUEST, NEXT, miss], [miss, NEXT, REQUEST]):
            with self.subTest(order=[a["kind"] for a in order]):
                result = self.measure([PAUSE], order)
                self.assertEqual((result.counts["started"], result.counts["missed"], result.counts["unknown"]),
                                 (0, 0, 1))
                self.assertEqual(result.samples["continue"][0][1], 60)
                self.assertEqual(result.samples["start"][0][1], "ambiguous")

    def test_disputed_publication_invalidates_only_its_own_final_miss(self):
        miss = dict(OUTCOME, kind="miss", id="30", final=True)
        other = dict(OUTCOME, id="32", obligation="thread:31")
        records = [INIT, OUTCOME, dict(OUTCOME, at=END), miss, OUTCOME]
        for order in (records, records[::-1]):
            for extra in ([], [other]):
                with self.subTest(reversed=order is not records, other=bool(extra)):
                    result = self.measure([REVIEW], order + extra)
                    self.assertEqual(result.counts["missed"], 0)
                    self.assertEqual(result.counts["unknown"], 1)
                    self.assertEqual(result.counts["actionable"], len(extra))
                    self.assertEqual(result.samples["dispatch"][0][1], 180)
                    self.assertEqual(result.samples["outcome"][0][1], 480 if extra else "ambiguous")

    def test_disputed_start_keeps_request_for_same_obligation(self):
        result = self.measure([PAUSE], [REQUEST, NEXT, dict(NEXT, at=END)])
        self.assertEqual(result.samples["continue"][0][1], 60)
        self.assertEqual(result.samples["start"][0][1], "ambiguous")
        self.assertEqual(result.counts["unknown"], 1)

    def test_offline_cli_links_both_sources_labels_spillover_and_is_order_independent(self):
        reports = []
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            actions = [REQUEST, NEXT, OUTCOME, INIT]
            for order in (actions, actions[::-1]):
                data = dict(REPLAY, events=[PAUSE, REVIEW], actions=order)
                path.write_text(json.dumps(data), encoding="utf-8")
                reports.append(subprocess.check_output([sys.executable, actions_latency.__file__, *BASE,
                                                        "--replay", str(path)], text=True))
        self.assertEqual(reports[0], reports[1])
        for text in ("Review → dispatch", "Review → published outcome", "Pause → continuation request",
                     "Pause → next session start", "median 180 s", "median 480 s", "median 60 s", "median 300 s",
                     "spillover", "replay", "actionable 1", "missed 0", "duplicates 0"):
            self.assertIn(text, reports[0])
        for record in [PAUSE, REVIEW, *actions]:
            self.assertIn("](" + record["source"] + ")", reports[0])

    def test_conflicting_delivery_and_denied_followup_do_not_imply_pending(self):
        coverage = dict(COVERAGE, kind="actions", end="2024-02-29T12:00:00Z")
        result = self.measure([REVIEW], [OUTCOME, dict(OUTCOME, at=END)], [coverage])
        self.assertEqual(result.counts["unknown"], 1)
        self.assertEqual(result.samples["outcome"][0][1], "ambiguous")
        evidence = actions_latency.load_evidence(self.args, live={"events": [REVIEW], "coverage": [coverage]})
        evidence.gaps.append(("review comments", (7,), "denied"))
        result = actions_latency.measure_handoffs(evidence, self.args.window)
        self.assertEqual(result.counts["outstanding"], 0)
        self.assertEqual(result.counts["unknown"], 1)

    def test_followup_coverage_rejects_disputed_overlaps_and_joins_adjacent_records(self):
        full = dict(COVERAGE, kind="actions", end="2024-02-29T12:00:00Z")
        first, second = dict(full, end=END), dict(full, start=END)
        disputed = [first, dict(first, complete=False)]
        self.assertEqual(self.measure([REVIEW], [], [full, *disputed]).counts["unknown"], 1)
        self.assertEqual(self.measure([REVIEW], [], [first, second]).counts["outstanding"], 1)
        self.assertEqual(self.measure([REVIEW], [], [dict(first, end=at(30)), second]).counts["unknown"], 1)

    def test_links_for_extra_distinct_results_and_duplicate_actions(self):
        extra = dict(OUTCOME, id="23", at=END, source=SOURCE + "/pull/7#discussion_r23")
        separate = dict(extra, id="24", obligation="thread:25", source=SOURCE + "/pull/7#discussion_r24")
        data = {"events": [REVIEW], "actions": [OUTCOME, extra, separate, extra]}
        evidence = actions_latency.load_evidence(self.args, live=data)
        report = actions_latency.render_baseline(self.args, evidence)
        self.assertIn("duplicates 1", report)
        self.assertIn("](" + extra["source"] + ")", report)
        self.assertIn("](" + separate["source"] + ")", report)

    def test_same_dispatch_delivered_live_and_supplied_is_not_an_extra_action(self):
        with TemporaryDirectory() as tmp:
            self.args.evidence = Path(tmp) / "extra.json"
            self.args.evidence.write_text(json.dumps({"repo": REPO, "actions": [INIT]}))
            evidence = actions_latency.load_evidence(self.args, defer_links=True)
            pages = [actions_latency.Pages([]), actions_latency.Pages([{"number": 7, "updated_at": END}]),
                     actions_latency.Pages([REPLY, ROOT]), actions_latency.Pages([SUBMISSION]), actions_latency.Pages([])]
            with patch.object(actions_latency, "read_pages", side_effect=pages), \
                    patch.object(actions_latency, "_get_page", return_value=(DISPATCH, None)):
                actions_latency.HandoffReader(self.args).add_to(evidence)
            self.assertEqual(len(evidence.actions), 2)
            self.assertFalse(evidence.gaps)
            self.assertEqual(actions_latency.measure_handoffs(evidence, self.args.window).counts["duplicates"], 0)


PUSH = {"kind": "push", "id": "31", "at": START, "source": SOURCE + "/commit/" + "a" * 40}
TASK = dict(PUSH, kind="task", id="201:T001")
FULL = [dict(COVERAGE, kind=k) for k in ("runs", "jobs", "push", "review", "task")]


class WorkloadTest(unittest.TestCase):
    def setUp(self):
        self.args = actions_latency.parse_args(BASE, observed_at=NOW)

    def measure(self, events, *, coverage=FULL, jobs=(EXECUTED,), gaps=(), window=None):
        data = dict(runs=[SWEEP], jobs=list(jobs), events=events, coverage=coverage)
        evidence = actions_latency.load_evidence(self.args, live=data)
        evidence.gaps.extend(gaps)
        window = window or self.args.window
        groups = actions_latency.group_jobs(evidence, window)
        measurements = actions_latency.measure_jobs(row for rows in groups.values() for row in rows)
        return actions_latency.measure_workload(evidence, window, actions_latency.window_runs(evidence, window),
                                                measurements, replay=True)

    def test_all_nine_rates_count_events_not_deliveries_or_eligible_handoffs(self):
        events = [PUSH, PUSH, dict(PUSH, id=32), dict(PUSH, id=33, at=END),
                  REVIEW, REVIEW, dict(REVIEW, id=13, eligible=False), TASK, TASK]
        jobs = [dict(EXECUTED, id=i) for i in range(1, 7)] + [dict(WAIT, status="queued")]
        result = self.measure(events, jobs=jobs)
        for kind, denominator in (("push", 2), ("review", 2), ("task", 1)):
            self.assertEqual(result.counts[kind], denominator)
            self.assertEqual(result.rate("runs", kind), 1 / denominator)
            self.assertEqual(result.rate("jobs", kind), 6 / denominator)
            self.assertEqual(result.rate("seconds", kind), 48 / denominator)

    def test_first_task_transition_across_revisions_and_windows_is_order_independent(self):
        again = dict(TASK, at=END, source=SOURCE + "/commit/" + "b" * 40)
        events = [again, dict(again, id="202:T001"), TASK]
        for order in (events, events[::-1]):
            self.assertEqual(self.measure(order).counts["task"], 1)
            self.assertEqual(self.measure(order, window=[self.args.window[1], NOW]).counts["task"], 1)
        self.assertIsNone(self.measure([TASK, dict(TASK, at=at(1))]).rate("jobs", "task"))

    def test_disputed_task_times_still_precede_a_later_repeat(self):
        repeat = dict(TASK, at="2024-02-29T11:30:00Z", source=SOURCE + "/commit/" + "b" * 40)
        later = [self.args.window[1], NOW]
        result = self.measure([TASK, dict(TASK, at=at(1)), repeat], window=later)
        self.assertEqual(result.counts["task"], 0)
        self.assertIsNone(result.rate("jobs", "task"))
        straddling = self.measure([TASK, dict(TASK, at=END), repeat], window=later)
        self.assertEqual(straddling.gaps["task"], "partial evidence")

    def test_adjacent_windows_and_job_conflicts_are_scoped_to_original_run(self):
        jobs = [dict(EXECUTED, id=i, run_id=42 if i <= 12 else 43) for i in range(1, 19)]
        for job in jobs[12:]:
            job.update(created_at=END, started_at=END, completed_at=END)
        events = [dict(PUSH, id=i, at=START if i <= 4 else END) for i in range(1, 7)]
        data = dict(runs=[SWEEP, dict(SWEEP, id=43, created_at=END)], jobs=jobs, events=events,
                    coverage=[dict(c, end="2024-02-29T12:00:00Z") for c in FULL])
        for conflict in (False, True):
            if conflict:
                jobs.append(dict(jobs[-1], name="other"))
            evidence = actions_latency.load_evidence(self.args, live=data)
            for index, window in enumerate((self.args.window, [self.args.window[1], NOW])):
                groups = actions_latency.group_jobs(evidence, window)
                measurements = actions_latency.measure_jobs(row for rows in groups.values() for row in rows)
                workload = actions_latency.measure_workload(
                    evidence, window, actions_latency.window_runs(evidence, window), measurements, replay=True)
                self.assertEqual(workload.rate("jobs", "push"), None if conflict and index else 3)
                self.assertEqual(workload.counts["push"], (4, 2)[index])

    def test_partial_history_and_conflicting_coverage_do_not_become_measured_zero(self):
        result = self.measure([PUSH], gaps=[("runs", (), "timeout")])
        self.assertIsNone(result.rate("runs", "push"))
        self.assertIsNone(result.rate("jobs", "push"))
        result = self.measure([PUSH], coverage=FULL + [dict(COVERAGE, kind="jobs", complete=False)])
        self.assertIsNone(result.rate("jobs", "push"))
        self.assertEqual(result.rate("runs", "push"), 1)
        partial = dict(COVERAGE, kind="push", complete=False, start=END, end="2024-02-29T12:00:00Z")
        self.assertEqual(self.measure([PUSH], coverage=FULL + [partial]).rate("jobs", "push"), 1)

    def test_partial_unknown_and_zero_denominators_do_not_affect_other_rates(self):
        coverage = [FULL[0], FULL[1], dict(COVERAGE, kind="push", end=at(10)),
                    dict(COVERAGE, kind="push", start=at(10)), COVERAGE]
        result = self.measure([PUSH, TASK], coverage=coverage)
        self.assertEqual(result.rate("seconds", "push"), 8)
        self.assertIsNone(result.rate("jobs", "review"))
        self.assertIsNone(result.rate("runs", "task"))
        self.assertEqual(result.counts["task"], 1)
        for extra in (dict(COVERAGE, start=at(1), complete=False), dict(COVERAGE, complete=False)):
            result = self.measure([PUSH, REVIEW], coverage=coverage + [extra])
            self.assertIsNone(result.rate("runs", "review"))
            self.assertEqual(result.rate("jobs", "push"), 1)
        result = self.measure([PUSH, REVIEW, dict(PUSH, at=at(1))])
        self.assertIsNone(result.rate("jobs", "push"))
        self.assertEqual(result.rate("jobs", "review"), 1)

    def test_capped_events_feed_does_not_hide_independently_complete_reviews(self):
        events = [PUSH, REVIEW]
        capped = [("events", (None,), "capped")]
        result = self.measure(events, gaps=capped)
        self.assertIsNone(result.rate("jobs", "push"))
        self.assertEqual(result.rate("jobs", "review"), 1)
        for gap in (("pulls", (None,), "denied"), ("reviews", (7,), "denied"),
                    ("review comments", (7,), "denied"), ("issue comments", (7,), "denied"),
                    ("handoffs", (), "rate limited")):
            with self.subTest(gap=gap):
                self.assertIsNone(self.measure(events, gaps=capped + [gap]).rate("jobs", "review"))
        self.assertIsNone(self.measure(events, coverage=[c for c in FULL if c["kind"] != "review"],
                                       gaps=capped).rate("jobs", "review"))

    def test_suppress_only_unsupported_numerators(self):
        for gaps in ([("jobs", (42, 1), "denied")], [("jobs", (), "capped")]):
            result = self.measure([PUSH], gaps=gaps)
            self.assertEqual(result.rate("runs", "push"), 1)
            self.assertIsNone(result.rate("jobs", "push"))
            self.assertIsNone(result.rate("seconds", "push"))
        result = self.measure([PUSH], jobs=[EXECUTED, dict(EXECUTED, id=99, completed_at=None)])
        self.assertEqual(result.rate("jobs", "push"), 2)
        self.assertIsNone(result.rate("seconds", "push"))
        self.assertIsNone(self.measure([PUSH], coverage=FULL[2:]).rate("runs", "push"))
        self.assertIsNone(self.measure([PUSH], jobs=[dict(EXECUTED, started_at=None)]).rate("jobs", "push"))
        self.assertEqual(self.measure([PUSH], jobs=[dict(WAIT, status="queued")]).rate("jobs", "push"), 0)

    @patch("tooling.repo.actions_latency.read_pages")
    def test_live_push_identity_and_time_not_commit_or_feed_delivery(self, pages):
        event = {"type": "PushEvent", "id": "1", "created_at": START,
                 "payload": {"push_id": 31, "head": "a" * 40, "private": "PRIVATE"}}
        pages.side_effect = [actions_latency.Pages([event, dict(event, id="2"),
                                                     dict(event, id="3", payload={"push_id": 32, "head": "bad"}),
                                                     dict(event, id="4", created_at="2024-02-29T12:00:01Z")]),
                             actions_latency.Pages([])]
        reader = actions_latency.HandoffReader(self.args)
        for _ in range(2):
            evidence = actions_latency.load_evidence(self.args)
            reader.add_to(evidence)
            self.assertEqual(evidence.events, [dict(PUSH, origin="live")])
            self.assertTrue(evidence.gaps)
            self.assertNotIn("PRIVATE", repr(evidence))
        self.assertEqual(pages.call_count, 2)
