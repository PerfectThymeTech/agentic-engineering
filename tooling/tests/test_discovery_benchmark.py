"""Offline checks for the read-only discovery benchmark."""

import json
import os
import re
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
                        "sparse-checkout: tooling/ci", "shell: bash", 'git rev-parse HEAD'):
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
