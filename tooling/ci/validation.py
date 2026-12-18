"""Run the template's fixed project suites from the checkout being tested."""

from dataclasses import dataclass
import os
import re
import subprocess
import sys
import unittest


SUITES = {
    "latency": "tooling.tests.test_actions_latency",
    "duration": "tooling.tests.test_sdlc_duration",
}


@dataclass(frozen=True)
class Selection:
    suite_ids: tuple[str, ...]
    deferred_ids: tuple[str, ...]


FULL = Selection(tuple(SUITES), ())


def worker(suite_id: str) -> int:
    # Reserve the pipe for completion before importing checkout code. Even
    # subprocesses and direct writes to fd 1 must not supply a test count.
    with os.fdopen(os.dup(1), "w") as completion:
        os.dup2(2, 1)
        sys.path.insert(0, os.getcwd())
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromName(SUITES[suite_id])
        expected = suite.countTestCases()
        if loader.errors or not expected:
            return 1
        result = unittest.TestResult()
        suite.run(result)
        if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                or result.shouldStop or result.testsRun != expected):
            return 1
        print(result.testsRun, file=completion)
    return 0


def run_suites(selection: Selection) -> int:
    if not selection.suite_ids:
        return 1
    failed = False
    for suite_id in selection.suite_ids:
        # An early exit (even with status zero) is not a completed suite.
        run = subprocess.run(
            [sys.executable, "-I", "-B", __file__, "--worker", suite_id],
            env={"PATH": os.environ["PATH"]}, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        if run.returncode or not re.fullmatch(rb"[1-9]\d*\n", run.stdout):
            print(f"{suite_id} failed or incomplete; rerun python3 -m unittest {SUITES[suite_id]}", file=sys.stderr)
            failed = True
        else:
            print(f"{suite_id}: {run.stdout.decode().strip()} tests passed")
    return int(failed)


if __name__ == "__main__":
    if sys.argv[1:] == ["full"]:
        sys.exit(run_suites(FULL))
    if len(sys.argv) == 3 and sys.argv[1] == "--worker" and sys.argv[2] in SUITES:
        sys.exit(worker(sys.argv[2]))
    sys.exit("Usage: python3 -I tooling/ci/validation.py full")
