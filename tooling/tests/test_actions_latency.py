"""Exercise the Actions latency CLI with synthetic evidence and mocked GitHub reads."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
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
