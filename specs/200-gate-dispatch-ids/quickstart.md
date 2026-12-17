# Offline validation after approval

From the repository root, use Python 3, Bash, jq and the gh-aw release
pinned in `.github/workflows/ci.yml` (currently v1.4.8). Use only mocked
GitHub responses. Do not run live workflows or change repository settings.

```bash
python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest -v
python3 -m unittest tooling.tests.test_gates.SddGatesTest tooling.tests.test_gates.TriageSweepTest -v
```

1. Run the new tests before and after the change. Replay two same-second
   runs in both orders; only the returned ID may be watched and linked.
   Compare request logs and simulated time through ID discovery against
   the original loop. Count verification reads and completion separately.
2. Check the [summary examples](contracts/dispatch.md) against captured
   output. Replay missing and malformed receipts, conflicting fields,
   timeouts, cancellation, reruns and moved heads. Require no blind retry,
   agent activation or unsafe link; verify normal lock release.
3. Confirm verified success and expected failure retain snapshot routing.
   Compare pre-lock evidence, finish rerun/skip behavior, protections and
   merge-group checks. If #185 is present, include default-off and both
   flags on, preserving the sweep's responsibility for eligible refreshes.

Regenerate the lock from source, inspect the diff, then repeat compilation
on a clean commit and expect no generated drift. Run the harness checks
with the same dependency-review action fixture as CI where available:

```bash
gh aw compile --validate --no-check-update
git status --short -- .github/workflows .github/aw
python3 tooling/ci/check_action_pins.py
python3 -m unittest discover -s tooling/tests -v
git diff --check
```

Record observed counts, timings, test results and any unavailable checks
in the gate history or [research](research.md), not in task text.
