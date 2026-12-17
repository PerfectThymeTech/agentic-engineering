# Execution contract

This increment covers checkpoints for SDD implementation and convergence.
Preserve gate commands, task syntax, CI checks, review ownership and settings.
No implementation or convergence relay or new continuation wait is eligible
in #176. This restriction does not disable review triage or unrelated workflows.

## Observation and authority

Use the [observation](../data-model.md) at each explicit decision boundary.
Read GitHub records and Git objects by immutable ID, then check the live PR,
tips, writer/run/attempt, approval, trusted relays and applicable checks again.
An edited or untrusted approval, missing page, timeout, ambiguous writer or
revision change cannot establish authority. Do not trust branch-supplied
flags, timer files, rendered status or a run ID without corroboration.

For each applicable check require the expected app/workflow, PR, head,
latest applicable attempt, matching job and check IDs and a completed
success on the intended revision. For a tested merge verify the ordered
base and head parents. Reject superseded, pending, missing, conflicting or
stale results as unknown; an actual failure is a failure. A changed base
requires reassessment, not an unconditional merge. Local task results
must cover the exact changes tested and cannot replace required CI.

| Operation | With unavailable session telemetry |
| --- | --- |
| `status` | Return success for a readable ledger. Report independently confirmed facts, unknowns, one primary reason and next actor. No admission or publication side effects. |
| `budget --event resume` / `--event before` | Return nonzero for blocked work, identifying the missing resource and field after higher-priority stops. No new task, convergence pass or automatic restart. |
| Checkpoint / manual recovery | Inspect the remote and reconcile inclusion. A verified batch can return `publish=due` alongside nonzero exit and `next=human`. Only the existing authorized publisher may save it. Recheck ownership and tips before saving. No credit until confirmed. |
| Manual continuation | Re-enter the same resume preflight. No bypass, budget reset or reuse of an earlier positive decision. |
| Automatic continuation | No new wait, reservation, relay comment or restart, even with verified progress, available capacity or a returning waiter. Report the stop, never suggest a blind retry. |
| `budget --format hook` | Local timer and reminders only, no network, dispatch or authorization. |

If a session reading is missing, accept only the [verified fallback](../data-model.md#capacity).
If neither is available, name the missing live input and any missing fallback
proof in details. A human can reconcile a checkpoint, not waive a hard stop.

**Save predicate.** Require unchanged approved scope, no hold, open question,
triage, takeover or duplicate writer, verified caller and current owner on
the same branch/run/attempt, clean tree and an exact fast-forward of one to
three tested task commits from the expected remote head to the local tip.
Check task identity, checkbox, issue, evidence and applicable validation for
those exact changes. Unknown or negative save evidence forbids a push.
Required post-push CI cannot exist yet for a local tip; it gates subsequent
work, not the first publication needed to obtain that CI. Missing or failed
applicable **pre-save** checks still block. A shutdown or convergence stop
allows only preservation of already tested work under these guards.

## Local and cloud action loop

1. `gates.py progress --feature-dir DIR --format json` retains `done`, `total`,
   `phase`, `phase_open` and `next`. `scope` lists ordered open candidates
   without the ten-task or phase cut. Re-read after each action, including
   appended follow-ups. Check dependencies before selecting work.
2. Extend `gates.py budget` with an execution preflight using the active
   feature, event, current [evidence](../data-model.md) and conservative
   duration of the next action. Return separate `publish` (none, due,
   reconcile) and `next` (work, handoff, human, complete) decisions, one
   primary `reason`, next `actor` and checkpoint/budget details in JSON.
   Text mirrors JSON. Only exit 0 with `next=work` and `publish=none` from
   an explicit work preflight can admit an action. Status, timer and save
   results never do. Nonzero blocks new work, not a separately verified save.
   The existing post-tool hook reports due or stop decisions; it does not
   push or replace the preflight. Preserve non-execution behavior.
3. Start the pending clock at the first unpublished tested commit, not
   first edit. Publish by task three or 600 seconds, whichever is first.
   Check between actions; flush before an action could reach the remaining
   window, including uncertain duration. If timing, recovery tracking or
   clean publication cannot be guaranteed, choose immediate per-task pushes
   before starting another task. Never let a dirty tree be auto-committed
   by a push tool; isolate unfinished work or stop and report it separately.
4. Coalesce coincident triggers: phase end, required evidence, human
   decision, risk transition, handoff, reserve or completion. Flush before
   changing shared state. Reversible local dependency changes alone and
   routine tests may batch. Rerun affected checks after either kind of change.
   Never push an empty batch. Commit ledger-only handoffs separately as
   needed; they are not task completions.
5. For a safe pending batch, publish committed changes by normal fast-forward
   push locally or `report_progress` on a clean cloud branch. Verify remote
   inclusion of the intended tip. A rejection, missing acknowledgement or
   mismatch freezes batching. Re-read the remote: if included, never replay;
   if unchanged and owned, retry the same commits or resume lost work from
   the last checkpoint. If another writer advanced, a person took over or
   ownership is uncertain, yield without writing. Never force, reset a
   writer's branch or count unconfirmed work.
6. On resume and before handoff, fetch base and compare ancestry, conflicts,
   affected dependency paths and applicable freshness/final policy.
   Integrate only when one requires it, then rerun affected checks. If
   impact cannot be determined, stop for inspection. Unrelated base drift
   and session end alone do not justify a merge.

## Decision and status

Reassess after a flush. A human hold, changed scope or open gate overrides
automatic work. Respect the five-pass convergence stop across sessions.
Protect writer ownership and triage priority before any write. Otherwise
report the first applicable blocker: unconfirmed publication, failed
validation or dependency, unknown/exhausted capacity, then lack of eligible
work. Complete only after the existing convergence checks. A reserve stop
may preserve an eligible batch, never start a successor.

Keep the automatic stop at waiter eligibility, completion and immediately
before posting under existing serialization. A duplicate is a no-op. Preserve
existing accounting, manual recovery and deduplicated stop notices. When no
higher-priority blocker applies, name missing native evidence and direct
the maintainer to #228, not `continue`. Even an otherwise eligible candidate
stays blocked pending separate review. #228 must retain branch eligibility,
verified approval, no competing session, remaining work, verified progress,
the 16-request ceiling and [capacity rules](../data-model.md#capacity).

`gates.py status` and the managed PR block use confirmed facts. Retain
the compact Field / Status summary with **Next** naming one stop reason
and next actor, then expanded Gate / State / Notes with icons, loop
counts, last published task, open work, at most three completed tasks at
risk, unfinished work separately, restarts used/16 and remaining capacity.
Show unknown rather than zero for missing evidence. Escape untrusted
values and preserve author text, revision links and other gate states.
