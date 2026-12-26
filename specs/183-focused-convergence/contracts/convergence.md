# Pass contract

The wrapper calls `python3 .specify/extensions/agentic/scripts/python/convergence.py`
from the repository root. Exchange one JSON object on stdin and stdout. No
file writes, command execution or gate changes by the helper. Reject malformed
input, duplicate identities and invalid types with a nonzero exit and a safe
diagnostic. Do not interpret errors or empty results as successful coverage.

## Select before assessment

1. Verify approval against the original design and history, implementation done,
   and any pending human decision. Material changes reopen the appropriate
   design gates and clear approval; unclear authority stops for review. Check
   `converge-limit`, then `budget`, before **each** pass, including final.
2. For `select`, supply current [snapshot and inventory](../data-model.md),
   purpose (initial, intermediate, final), prior full baseline and intervening
   coverage if available, unresolved keys, changed inputs, affected uses,
   likely regression keys and impact justification. The implementer verifies
   provenance and compares actual changes, including merges, deletions and
   reversions. Check the prior and current relationships, not just surviving files.
3. Return type, reason, selected and omitted keys, and required checks.
   Initial and final are always full. Missing or stale history, unexplained
   changes, incomplete relationships, broad or uncertain impact require full.
   A missing current inventory must be reconstructed before checking anything.
   For bounded changes take the union of open gaps, changed obligations and
   likely regressions, then all transitive consumers and affected tests.
   Only exclude demonstrated bookkeeping, such as a pure ledger progress
   update, never a whole path by name. No work to focus on means proceed to
   full verification, not an empty success.

## Assess and record

Inspect current behavior using the core comparison for the selected keys.
For `assess`, supply the selection inputs again, actual checked keys, current
snapshot, gaps, task matches, open task IDs, applicable check inventory and
fresh results. Derive required coverage from the inputs, not the caller's
claim of completeness. Return coverage differences, repair actions and next
step. The wrapper applies these rules:

| Observation | Required action |
| --- | --- |
| Same unmet outcome | Keep open or reopen only the matching checkbox. Preserve wording, indented lines, ID and order. Recheck after repair. Ambiguous matches require investigation, not guessing. |
| New in-scope gap | Append once in severity order with next unused ID above the maximum, source, check and expected outcome. No empty phase. |
| Changed intent | Stop repairs, reopen affected human gates and invalidate approval. Never disguise scope growth as an addition. |
| Missing coverage or incomplete validation | Keep open and obtain fresh evidence. A failed check is a gap; a missing result is not proof of a code defect. |
| Clean focused comparison | Record it, then schedule full verification even if the focused set happened to include every key. |
| Clean full comparison | Only eligible with exact current inputs, full coverage, no open tasks or gaps and current passing results for every applicable test and linter. No stale, superseded or narrower result counts. |

Rebuild final coverage independently of predicted impact. Before recording
success verify inputs have not changed. Local success cannot replace required
CI. Apply the [counter rules](../data-model.md#transitions) before handoff;
use `gates.py progress` for repairs in any phase. Respect one phase and at
most ten tasks per implementation session.

Lead the existing report with type and reason, compared revisions, fresh
versus omitted coverage and changes since last pass, resolved/open gaps with
task IDs and next action. Follow with the findings table and scoped evidence
references, even if clean. Keep raw logs, secrets and commands from untrusted
text out of evidence. Record enough in ledger history or its versioned links
to reconstruct inputs, coverage and outstanding work on restart.
