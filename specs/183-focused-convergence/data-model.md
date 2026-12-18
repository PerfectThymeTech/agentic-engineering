# Convergence records

These are projections of the existing artifacts and evidence, not new ledger
fields or a store of model decisions.

| Record | Identity and content | Invariant |
| --- | --- | --- |
| Snapshot | Feature, authenticated approval revision, head, base and actual tree, exact versions of spec, plan, tasks, constitution, implementation, tests and check configuration | Include local differences or stop if the tested state cannot be identified. Approval and comparison baselines are distinct. |
| Obligation | Unique source key (requirement, scenario, success criterion, plan decision, task, applicable principle or test), input references, dependent keys and related checks | Include original and corrective tasks regardless of state. Follow edges toward consumers, deduplicating shared paths and cycles. |
| Gap | Source obligation plus unmet outcome; severity, evidence and matching task ID if known | Wording and pass-local finding labels are not identity. Resolve only on fresh evidence. A recurrence retains its ID. |
| Pass | Feature and lifetime ordinal, type, reason, previous and current snapshots, checked and omitted keys, resolved and outstanding gaps, evidence links, next action | Each key is checked or omitted, never both. Count once per actual comparison per pass. Preserve older coverage as context only. |
| Check | Name, scope, environment, tested inputs, run/attempt when applicable, outcome and reference | Distinguish local, restored, PR head, candidate merge and queue evidence. Success is distinct from failure, skipped, cancelled, pending and unavailable. |

## Transitions

Approved and implemented → full comparison → repair if gaps remain → focused
or full comparison. A clean focused result requires a fresh full pass. A full
comparison, including an initial or fallback pass, may finish only if it checks
the entire current feature and all applicable validation succeeds on that
same state. A change mid-pass invalidates completion.

Record each completed comparison once in `converge_passes`. Increment
`converge_gap_passes` once per unsuccessful pass, not per gap; a clean
focused pass awaiting final verification neither increments nor resets it.
Pauses and skipped passes change neither count. Preserve a pending final
pass on resume. A fifth unsuccessful pass stops for a human before any
repair or pause. Only a new explicit decision allows another set.
