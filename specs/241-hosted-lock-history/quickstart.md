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

1. **Stop before T001** unless the revised design has fresh approval and
   [Q7](questions.md#q7-verified-incident-reference--stop) is satisfied.
   Do not repeat the private comparison. Check the [independent report](contracts/incident-reference.md#offline-reference-acceptance)
   for passing automated and source review results covering 19 ordered starts
   and seven boundaries, with each observation separate. Verify explicit
   maintainer sign-off on its exact ID. Match the sanitized input version,
   recomputed digest, #185 head and observation keys. Missing input,
   self-review, uncertain evidence or a mismatch means stop. Any change
   requires renewed verification and approval. Never post private traces,
   identities or raw records to GitHub or logs.
2. Replay sanitized input with the first and decisive omissions. Check
   five mismatches and two matches by reply, then seven matches on the
   control. Shift page breaks and confirm unchanged decisions and read counts.
3. Apply the [stage checks](contracts/incident-reference.md) to partial
   pages, changed head and equal totals with substituted events. Confirm
   no action on incomplete evidence and no leaked lock. Check budget refusal
   offline; do not start a repository scan.
4. Offline results are not runtime proof. Record the
   [hosted stage status](contracts/incident-reference.md#hosted-identity-proof)
   in ledger history, not in the task list: all five stages unverified,
   with gates, sweep and pre-check owned by #254 / #257 and the locked
   snapshot and publication by #258. Run no diagnostic, lock or triage
   here; each level needs its own separate authorization. If any stage
   lacks proof, leave #185 on hold.

[Harness CI](../../.github/workflows/ci.yml) uses `python3 -m unittest discover -s tooling/tests -v`
with its dependency-review fixture, `python3 tooling/ci/check_action_pins.py`,
ShellCheck, PSScriptAnalyzer, pinned actionlint and
`gh aw compile --validate --no-check-update` with a generated-file drift check.
