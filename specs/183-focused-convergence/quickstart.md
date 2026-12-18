# Validate focused convergence

After implementation, from a Git checkout with Python 3, run:

```sh
python3 -m unittest tooling.tests.test_convergence -v
python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest -v
git diff --check
```

Use temporary feature fixtures, never change a real approval or ledger to test.
Exercise the [pass contract](contracts/convergence.md) through stdin as well
as the Python functions. These are expected outcomes, not measured results.

1. **Local repairs:** Use twelve obligations, with one open outcome, one
   consumer and its affected test forming a three-key impact set. First repair
   only partially, then fully. Compare the same snapshots and outcomes.
   Full every time: 12 + 12 + 12 = 36. Focused: 12 + 3 + 3 + 12 = 30,
   counting the extra clean focused comparison and final pass. Assert actual
   visited keys, total reduction, and equal initial and final inventories.
2. **Shared and uncertain:** Change a shared input with known direct and
   indirect uses, a cycle and an unrelated obligation. Expect focused coverage
   of all consumers and tests once. Remove a mapping or baseline, or broaden
   the change: require full with reason. Pure progress logging alone must not
   expand a bounded repair. Mixed material drift must stop for approval.
3. **Revert:** Undo a completed original task and separately a follow-up.
   Expect only the matching checkbox to reopen, progress to select its phase
   and the same ID to be checked after repair. A distinct new gap gets one
   new ID. Pause and resume; the fifth unsuccessful pass requires a human.
4. **Hidden failure:** Keep focused checks green but break an unrelated
   obligation. Require full assessment to find it and block completion. Repeat
   with a failed linter, a missing test, a superseded green attempt and a
   changed tested tree. Only a clean full rerun on repaired inputs qualifies.
5. **Report:** Inspect the composed command and a resumed report. Verify
   summary before findings, compared revisions, current versus prior evidence,
   gaps and next action even on a clean result. Check the installed helper
   matches its source and changed skill bytes match their manifest digests.

Run full [Harness checks](../../.github/workflows/ci.yml) with its prerequisites
for final verification. Record actual results in ledger history or the PR.
