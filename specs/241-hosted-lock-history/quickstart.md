# Verify the tracking baseline

From the repository root with Python 3 and Node, run existing offline
checks without contacting #185:

```bash
python3 -m unittest -v \
  tooling.tests.test_gates.TriageWorkflowTest.test_history_diagnostics_distinguish_conflict_from_real_end_and_restoration \
  tooling.tests.test_gates.TriageWorkflowTest.test_gates_block_when_clean_timeline_end_contradicts_label_history \
  tooling.tests.test_gates.TriageWorkflowTest.test_sweep_verifies_history_before_dispatch_or_no_work \
  tooling.tests.test_gates.TriageWorkflowTest.test_history_failure_preserves_cleanup_without_retriage_advice
```

Expect agreement on complete controls and refusal on conflicting evidence.
These tests do **not** reproduce #185 or prove hosted recovery.

## Future validation, only after separate authorization

1. Check the [reference](data-model.md) first. Reject one missing trace,
   unverified reconstruction, wrong actor or ambiguous order. Never make
   up the remaining entries from counts.
2. Replay sanitized input with the first and decisive omissions. Check
   five mismatches and two matches by reply, then seven matches on the
   control. Shift page breaks and confirm unchanged decisions and read counts.
3. Apply the [stage checks](contracts/incident-reference.md) to partial
   pages, changed head and equal totals with substituted events. Confirm
   no action on incomplete evidence and no leaked lock. Check budget refusal
   offline; do not start a repository scan.
4. Compare separately authorized actual hosted results with the reference.
   If any stage lacks proof, leave #185 on hold. Record sanitized outcomes
   in ledger history, not in the task list. Never trigger triage as a test.

[Harness CI](../../.github/workflows/ci.yml) uses `python3 -m unittest discover -s tooling/tests -v`
with its dependency-review fixture, `python3 tooling/ci/check_action_pins.py`,
ShellCheck, PSScriptAnalyzer, pinned actionlint and
`gh aw compile --validate --no-check-update` with a generated-file drift check.
