# Validate verified decision reuse

After implementation, run from the repository root with Python 3. The
tests use temporary feature directories, not the active ledger.

```bash
python3 -m unittest tooling.tests.test_sdd_decisions tooling.tests.test_pr_state.StatusBlockTest
python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_gates.SddGatesTest tooling.tests.test_auto_continue tooling.tests.test_reapproval
git diff --check
```

Expect all checks to pass. Verify the [contract](contracts/decisions.md)
in a continuous session and with a new process loading only persisted
records between steps. Compare with the [baseline](research.md#who-decides)
using identical inputs and reply grouping wherever possible.

1. Present six independent clarify choices including Q1 (encoding), a
   rephrasing of Q1, and a seventh choice waiting on Q1. Answer Q2 and Q6
   by name, replay the reply, restart. Only four original ready choices
   remain. Answer those together. Check the dependent choice after a fresh
   scan. Confirm only one sourced Q1 remains after resolution.
2. Finish clarification, supply a plan and tasks and run analysis. Repeat
   the encoding choice with a new finding ID, add a separate similar but
   differently scoped finding and enough independent findings for eleven
   ready decisions. Expect eleven answerable IDs across two groups, full
   coverage including the sourced fix, no duplicate prompt for Q1 and one
   reply accepted across groups.
3. Compare an exact approved rule outside designated standards against
   a quotation, unapproved document, changed scope, missing link, hostile
   text and contradictory answers. Only verified matches settle; conflicts
   ask for a human. Explicitly replace Q1 and restart. Its dependents,
   including indirect ones, reopen; Q2 survives. Late options cannot apply.
4. Introduce a HIGH gap and constitutional conflict. Attempt acceptance,
   silence and premature approval. No advancement. Require remediation,
   recheck the regenerated design, and verify only a fresh clean pass
   offers approval alone. A stale approval cannot authorize changed tasks.
5. Capture F1 and F2 with distinct source links before grouping. Restart
   with that scan revision, pass and inventory. Map only F1: expect a
   diagnostic naming F2 and no advancement. Substitute unknown F3 for F2
   or give F1 conflicting dispositions: both must stop. Reject a stale
   pass or revision. With the original inventory and one verified decision
   covering both, expect two dispositions, both source links, one settled
   choice and zero repeat prompts. Still require a fresh clean pass.

Count **prompts / individual answers / human reply messages** per stage,
separately from approval. For the isolated repeated choice first answered
in clarify and repeated as one analyze finding, expect **2/2/2** in the
baseline versus **1/1/1** with reuse, in both modes. Count the sourced
resolution as context, not a prompt. For the full sequence report actual
counts and coverage in the PR or research, not in tasks. Require no lost
findings or unrelated answers and no bypassed gates.
