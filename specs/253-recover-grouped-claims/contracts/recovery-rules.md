# Contract: recovery rules

Runs in the sweep's claim branch for any routine or targeted sweep, after
the existing routine history read and target check, and before any response
is chosen or its original looked up (E8). Evaluate in order; the first
matching row decides. Only row 5 writes, once. The sweep never retires a
failed claim (Q18); automatic retirement is
[#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).

| # | Condition | Outcome | Write |
| --- | --- | --- | --- |
| 1 | The lock-sequence read is incomplete or the sources disagree | `blocked(lock_incomplete / lock_disagrees)` | none |
| 2 | Lock held, or a #N triage run created at or after `claimed_at` is not completed | `waiting` (`lock_held` if held) | none |
| 3 | The run listing, or any attempt's job listing for those runs, is incomplete | `blocked(run_unverifiable)` | none |
| 4 | A run of unknown kind ran `safe_outputs` in any attempt, success included (Q19). Each attempt is classified on its own: a run is of unknown kind when no attempt shows the binding step run or skipped, or when an attempt without that step ran `safe_outputs`; another attempt's step never classifies it | `blocked(publication_possible)` | none |
| 5 | Exactly one grouped run; its `safe_outputs` succeeded in some attempt and never ran without success in any attempt | `rotate_completed` after the index reread below | index refresh |
| 6 | A grouped run's `safe_outputs` ran without success in any attempt, or a trusted triage reply cites the claimed response | `blocked(publication_possible)` | none |
| 7 | `now - claimed_at` < three hours | `waiting` with the UTC recheck time | none |
| 8 | No grouped run | `blocked(run_missing)` | none |
| 9 | More than one grouped run | `blocked(run_ambiguous)` | none |
| 10 | Lock sequence is not one or more acquire/release pairs | `blocked(lock_missing)` | none |
| 11 | The grouped run's conclusion is not `failure`, `cancelled`, `timed_out` or `startup_failure` | `blocked(run_unverifiable)` | none |
| 12 | Otherwise | `blocked(reset_required)` | none |

**Index reread (row 5, E6).** Immediately before the write, read the live
index comment:

- Same body and `updated_at` as the evaluated index: rotate once.
- Readable but different (a verified replacement): write nothing and report
  nothing; the next sweep evaluates the newer index.
- Read error, or a response without a string body and `updated_at`:
  `blocked(index_unreadable)`; keep the claim and write nothing.

Notes:

- Row 5 alone relies on a binding: the live-decision check inside
  `safe_outputs` refuses any locator other than the live claim, so a
  grouped run created after the claim whose publisher succeeded, with the
  index unchanged since, belongs to this claim. A failed run has no such
  proof, which is why rows 8–12 never retire (E3, E5, E9).
- Rows 8–11 name the most specific reason for the manual reset; they are
  diagnostics, not steps towards retirement.
- Non-grouped (inline) runs since the claim, whose binding step was skipped,
  are other rounds' work and do not block.
- The original response's current state is never read here (E8). Changes by
  others (head, response, access) neither block nor enable anything.
- Never dispatch, retry, replay, unlock, resolve or change findings.
- After row 5, the old response is never selectable; a repeated or delayed
  sweep finds no claim and writes nothing.
- Blocked and waiting outcomes print the [status line](grouped-status.md)
  and do not fail the sweep job. Routine `HistoryIncomplete` keeps its
  existing behavior.
