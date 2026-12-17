"""Offline checks for the read-only discovery benchmark."""

import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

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
