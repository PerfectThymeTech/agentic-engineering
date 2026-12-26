# Matched replay model

These are test records, not new stored data or workflow inputs.

| Record | Identity and fields | Rules |
| --- | --- | --- |
| Workload | Case, policy revision, ordered times and sequence numbers, cutoff, enabled modes, PR histories, expected actions | Start both sides from independent copies. Preserve all external state transitions, including a result whose notification is suppressed. Recompute downstream effects. |
| Delivery | Unique occurrence, producer, run/check ID and attempt where known, activity, head SHA and branch, conclusion, PR hints, delivery time | Separate duplicate deliveries from distinct work on one SHA. Unknown is not empty or false. Never authorize from hints. |
| Obligation | Repository, PR number, current revision, action kind and originating decision/review/session/incident ID, eligible time and applicable deadline | Independent of delivery ID. Match each expected effect once. A batch can discharge multiple obligations; count its dispatch once. A new revision or manual stop invalidates pending writes. |
| Execution | Workflow/run ID, attempt, job, PR if resolved, creation, allocation, completion, cancellation and request counts | Count one creation per run, not per attempt. Count jobs separately. Track skipped, replaced, held, queued, running and cancelled-before/after-start cases. Preserve unknown allocation. |
| Outcome | Obligation, triggering delivery, action time, result and dispatch identity | Record attempts before deduplication. Separate justified retries, duplicates, no-ops, unmet obligations and incomplete observations. |

## Transitions

1. Apply external facts in order. At delivery, apply subscription before
   creation, then concurrency and job admission. Preserve the active writer.
   An excluded event cannot replace a pending useful event.
2. Resolve every page of open same-repository heads for a valid revision.
   Empty or failed discovery cannot become an all-PR scan or direct write.
   At each read observe only then-visible state. Recheck the live head,
   permissions, opt-ins, active work and decisions under the existing PR lock.
3. Count actual modeled attempts and their effects, including waits and
   optional recovery. A hold with no jobs is not completed triage. Keep
   ineligible writes forbidden even when they would produce the expected count.
4. Join expected and observed actions by obligation, not just totals.
   Missing endpoints at a partial cutoff stay unknown. A complete trace
   with no eligible follow-up records a miss. Either blocks a change if
   timely coverage is unproven.

## Timing

Compare action time minus eligibility time on the same simulated clock,
with external runner queues excluded from both sides. Keep processing,
serialization and in-job waits. An earlier action must still be eligible.
For unbounded actions require candidate minus control ≤60 seconds **each**.
For bounded actions apply the original clock and endpoint instead; no
extra grace. Preserve the first applicable CI observation after its deadline,
not a new deadline calculated from a later surviving signal.
