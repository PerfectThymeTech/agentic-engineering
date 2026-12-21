# Contract: recovery rules

Runs in the sweep's claim branch for any eligible routine or targeted sweep
(Q1), after the existing routine history read and target check. Evaluate in
order; the first matching row decides. Only `rotate_*` writes, once.

| # | Condition | Outcome | Write |
| --- | --- | --- | --- |
| 1 | The lock-sequence read is incomplete or the sources disagree | `blocked(lock_incomplete / lock_disagrees)` | none |
| 2 | Lock held, or a #N triage run created at or after `claimed_at` is not completed | `waiting` (`lock_held` if held) | none |
| 3 | Run or job data for those runs is incomplete | `blocked(run_unverifiable)` | none |
| 4 | Exactly one grouped run; its `safe_outputs` succeeded in some attempt and never ran without success in any attempt | `rotate_completed` (today's behavior) | index refresh |
| 5 | A grouped or unclassifiable run's `safe_outputs` ran without success in any attempt, or a trusted triage reply cites the claimed response | `blocked(publication_possible)` | none |
| 6 | `now - claimed_at` < three hours | `waiting` | none |
| 7 | No grouped run | `blocked(run_missing)` | none |
| 8 | More than one grouped run | `blocked(run_ambiguous)` | none |
| 9 | Lock sequence is not one or more acquire/release pairs | `blocked(lock_missing)` | none |
| 10 | The grouped run's conclusion is not `failure`, `cancelled`, `timed_out` or `startup_failure` | `blocked(run_unverifiable)` | none |
| 11 | Otherwise | Re-read the index; if its body and `updated_at` are unchanged, `rotate_recovered`; otherwise skip | index refresh with a new code and the existing notice |

- Non-grouped runs since the claim whose publisher ran are other rounds'
  inline work. They do not block (Q3). Neither do changes to the head, the
  response or access.
- Never dispatch, retry, replay, unlock, resolve or change findings.
- After `rotate_*`, the old response is never selectable; a repeated or
  delayed sweep finds no claim and writes nothing.
- Blocked and waiting outcomes print the [status line](grouped-status.md)
  and do not fail the sweep job. Routine `HistoryIncomplete` keeps its
  existing behavior.
