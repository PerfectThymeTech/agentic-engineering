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
   | Count-once repair against approved requirement, then versioned manual/contract | Approved spec: lightweight. Manual or contract (any authority text, including an arbitrary self-asserted note): valid link, standard track. Spec case: First task fails with two instead of one; same test passes with one. Delete either observation or mismatch the test ID: completion fails. Label only, unknown source or changed intent: no lightweight. |
   | Keyboard navigation change | Standard. Require visual clarification, layout, reading order and accessible use. `Diagram decision: not required` omits the diagram; `required`, missing, duplicate or unknown keeps `diagram` and `diagram index` due at plan and blocks without them; group both in one task. |
   | Compatible shared format addition | Standard. Require contract and compatibility. Empty contract fails. Breaking variant requires high risk and rollout evidence. |
   | Irreversible record overwrite after approval | High risk, model and recovery plan required. Try on resume and again before completion. Old approval cannot advance either. Unchanged repeat causes no further reset; shrinking scope never lowers approved requirements. |
   | Substantive-design validation | Empty `Decision:` or `Rationale:` labels, a header-only table, and bracketed clarification placeholders each remain missing. One valid contract plus one invalid contract still fails. A symlinked spec or ledger and an external resolved path both fail. |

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

## Review regression cases

Run each fixture through both source and installed checks after regeneration.

1. Queue two verified PRs. Add unrelated code in the earlier entry: the
   later PR's regression and pre-scope reassessment remain valid. Break
   the combined tree without changing that head: the queue must fail.
   Repeat with overlap, rename, deletion, missing base, absent membership,
   a stale head and ambiguous attribution; none may pass on old proof.
2. Reset an approval without scope before any reassessment. Reapprove with
   a narrower design: repair, interface and high-risk obligations must all
   remain until historical facts are verified. Repeat with verified facts
   and check that established impacts still survive.
3. Remove a list-wide constraint while preserving task blocks. Reject
   reapproval after approval-only or analysis-only resets. Verify a complete
   tasks-onward reset and fresh approval; ticks or in-scope additions alone
   must not reset gates. Then change a task, reapprove without the required
   reset, and change the spec. An analysis-only reset cannot clear the
   clarification requirement. Test the reverse order too, both between
   grants and against the working design. Only a subsequent complete reset
   and valid new approval restore eligibility.
4. On each track, finish the tasks with all due evidence but no final proof.
   `check --through implementation` must pass and allow `implement=done`,
   `check --require any` and the first convergence pass. Missing repair
   results still block implementation readiness. Before a full pass supplies
   proof, `check --through completion` and merge must fail, even after a
   clean focused pass. Verify the full pass can record fresh proof and pass
   the completion check before setting `converge=converged`.
   Change code after a clean pass. Confirm that stale evidence blocks
   completion for a scoped non-repair as well as a repair, locally and in
   PR checks. An initial scope entry is not final proof. After all fixes and
   regeneration, compare the final snapshot with the approved design,
   rerun full convergence and applicable checks, and record fresh proof
   during that pass before claiming completion.
   Verify unrelated queue entries retain member proof and overlapping changes
   require new evidence, with combined validation still independent.
5. Add an independent test to a repair's reproducer module after the failed
   run. Confirm the old failure is rejected under whole-file pinning; move the
   reproducer to a stable file or record a fresh failing run, then verify the
   matching pass. Exercise both source and installed checks.
6. Replay an approval history containing malformed or incomplete `Evidence:`
   metadata followed by a complete reset and a fresh valid approval. Verify
   that earlier plausible obligations remain through the invalid entry and
   that the fresh valid approval can repair metadata without authorizing a
   downgrade or erasing any established impact.
