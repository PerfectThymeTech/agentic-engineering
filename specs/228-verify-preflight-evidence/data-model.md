# Ordinary checkpoint facts

Reconstruct on each invocation. No new ledger fields, durable grants or
branch-controlled configuration. Preserve partial facts with source,
observation time and an unavailable reason. Never persist raw responses.

| Record | Identity and validation |
| --- | --- |
| Approval | Repository, PR, feature, human decision permalink, reviewed revision, actual approval `transition` and `round`. Compare the spec, plan and existing tasks including verification lines. Only ticks and genuinely new in-scope work leave intent unchanged. |
| Session | Approval, cloud host invocation, dynamic `run`, `attempt`, `job`, runner, launch SHA and setup `start`. One active writer; a new attempt invalidates prior observations. Freeze `scope` at the first open phase and up to ten IDs at launch, subtract completed IDs without refilling. |
| Action | Session, `event`, `task` if applicable, exact `head` and `base` (repository, full ref and SHA), local tip, `prerequisites`, policy and required `validation` records. Re-read after changes. Optional readings cannot decide eligibility. |
| Checkpoint | Approval, intended branch, confirmed `tip` and ordered task `transitions` since approval. For each task retain the introducing commit, matching result and current open/closed state. A reopened task keeps its ID; revalidate it and count it once only when closed. |

## Recovery transitions

1. Verify complete history from approval to the exact observed remote
   head, including base integrations. Attribute task ticks to unique
   tested commits, not merge parents or unrelated ledger pushes. Reject
   duplicate IDs, unexplained reversals, altered wording or missing history.
   A base integration counts only as the exact clean merge of its parents.
   Other content is an unexplained advance; a conflict awaits maintainer
   reconciliation. Either stops: tasks confirmed before it stay
   **confirmed**, and nothing from it onward is credited ([D1](spec.md#session-2026-12-23)).
2. A dirty tree is **unfinished**. A clean, tested single-task commit
   directly above the unchanged remote is **pending**, not completed.
   Preserve its SHA and recheck all save guards before publication.
3. Read the exact remote again after any response, including timeout.
   Inclusion with matching history is **confirmed**. An unexpected
   descendant may confirm inclusion but stops further work pending
   reconciliation. An ambiguous response is **unknown**, never a retry.
4. On restart discard old grants. Rebuild from remote. Skip confirmed
   IDs even after acknowledgement or checkout loss. For a surviving
   pending commit require verified non-inclusion and fresh ownership,
   checks and tips before a single save. If lost, restart only the first
   still-open eligible task. For uncertain prior effects or takeover,
   yield for human reconciliation, never overwrite or replay blindly.

## Comparison

For each labeled replay or observed approval window, use the same ordered
workload, validation and policy. Report origin, boundaries, covered and
expected records, plus each value or `unavailable` with reason:

- Completed tasks: distinct approved IDs confirmed closed at the final
  remote tip. Exclude lost, pending and reopened work.
- Restarts: distinct subsequent started writer sessions (run, attempt)
  after the first. Separate automatic from manual and count trusted relay
  requests separately, including those that never start. Duplicate
  notices are not starts; lost sessions do not refund requests.
- Elapsed seconds: first writer start to last confirmed result, including
  waits and interruptions. Runner-seconds: sum end minus start over all
  attributable started writer and validation jobs, once per run, attempt
  and job ID, including retries and overlaps. Report the included job
  groups; exclude queue time and jobs proven never to have started.
- Missing boundaries, coverage or attribution invalidate the affected
  total, not independent facts. A complete empty set can give zero.
  Synthetic times test arithmetic only. Never claim live savings from
  simulation, unequal workloads or incomplete evidence.
