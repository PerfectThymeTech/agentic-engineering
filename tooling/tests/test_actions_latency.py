"""Exercise the Actions latency CLI without reading GitHub or local evidence."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest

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
