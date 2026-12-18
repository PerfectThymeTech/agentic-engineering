# Verify risk-based evidence

Use a clean checkout with Python 3, Git and the repository's configured
Spec Kit and gh-aw tools. Run from the root **after implementation**.
Use temporary fixture directories and isolated history, never change a
different feature's artifacts or grant real approvals for a test.

1. Run `python3 -m unittest discover -s tooling/tests -p 'test_lightweight_sdd.py' -v`
   for the planned fixtures. Each case supplies independent expected track,
   required, omitted and due items, not expected values from the evaluator.
2. Exercise the installed commands on the same examples. At each stage,
   with `D` the fixture's repository-relative feature directory and
   `G=.specify/extensions/agentic/scripts/python/gates.py`, inspect
   `python3 "$G" status --feature-dir "$D" --format json` and
   `python3 "$G" check --feature-dir "$D" --require any`. Compare generated
   outputs, CI evaluation, review expectations and local/PR summary with
   the [contract](contracts/evidence.md). Remove and then restore each due
   item: validation fails then succeeds. Omissions never cause a failure.
3. Use the following cases:

   | Fixture | Expected result |
   | --- | --- |
   | Count-once repair against approved requirement, then binding versioned manual/contract | Lightweight. First task fails with two instead of one; same test passes with one. Delete either observation or mismatch the test ID: completion fails. Label only, unknown source or changed intent: no lightweight. |
   | Keyboard navigation change | Standard. Require visual clarification, layout, reading order and accessible use; group any required diagram with its index. |
   | Compatible shared format addition | Standard. Require contract and compatibility. Empty contract fails. Breaking variant requires high risk and rollout evidence. |
   | Irreversible record overwrite after approval | High risk, model and recovery plan required. Try on resume and again before completion. Old approval cannot advance either. Unchanged repeat causes no further reset; shrinking scope never lowers approved requirements. |

4. Run the repair through specify, clarify, plan, tasks, analyze, separate
   approval, implement and converge with human decisions or isolated recorded
   fixture inputs. `python3 "$G" check --feature-dir "$D" --require merge`
   must reject an open gate and pass a complete fixture. Check PR history
   and queue evaluation independently. Do not merge or promote a live PR.
5. Compare with the pre-change commands at `da21287` using the identical
   issue, requirement, validator rules and answers. List final feature files
   (including checklist and question files if created, excluding directories)
   and distinct clarification IDs across rounds, excluding analysis and
   approval. Record both lists, totals and differences in ledger history.
   Expect fewer files, no placeholders and no questions about omissions;
   report actual question counts even if equal. Don't claim savings from
   a hand-written example alone.
6. Run `python3 -m unittest discover -s tooling/tests -v` and the
   [plan's CI checks](plan.md#technical-context). Expect green checks,
   matching generated sources and no unexpected workflow lock changes.
