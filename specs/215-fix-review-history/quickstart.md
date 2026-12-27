# Validate review history

From the repository root on Linux with Python 3 and Node available,
use the existing offline workflow adapters. Do not contact the consumer PR.

```bash
PYTHONPATH=tooling/tests python3 -m unittest -v \
  test_gates.TriageSweepTest test_gates.TriageWorkflowTest
```

1. Replay the [synthetic pages](research.md) with fixed writers and
   comments. Check provisional 5/2/0 counts and matching identities.
   Verified full history must skip the agent; a later instruction must
   block once. An undecided escalation still needs a person.
2. Cross 100 to 101 label additions. The current short window misses the
   in-round instruction; the corrected readers must both find it.
3. Compare a legitimate 600-event history against a silently short one,
   then supply equal totals with conflicting decisive locks. Assert the
   [failure contract](contracts/review-history.md) and restoration on
   complete evidence. Count corroborating traversals: one per sensitive
   observation, zero for invariant cases. Inspect only safe diagnostics.

After implementation, use the gh-aw version from `.github/workflows/ci.yml`
to regenerate the lock and validate the committed tree:

```bash
gh aw compile --validate --no-check-update
git diff --exit-code -- .github/workflows .github/aw
python3 tooling/ci/check_action_pins.py
python3 -m unittest discover -s tooling/tests -v
```

Run the existing Harness checks for the CI-pinned actionlint on non-lock
workflows, ShellCheck, PSScriptAnalyzer and the dependency review fixture.
Record observed results in the ledger or PR, never in the task list.
