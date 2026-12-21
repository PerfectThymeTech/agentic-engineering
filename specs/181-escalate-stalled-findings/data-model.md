# Review history and transitions

All identities are scoped to repository and PR. Read original GitHub
objects, not quoted text. Validate actor, source, ordering, coverage and
revision before deriving state. Do not expose unreadable reviewer content.

| Record | Identity and evidence | Transition |
| --- | --- | --- |
| Report | Thread and `root` IDs or verified #185 finding reference; original `revision`, cited requirement and failing case | Link to one finding; retain all original threads and their independent decisions. |
| Finding | Stable `reference` or proven common requirement **and** failing behavior | New → eligible, stopped or awaiting proof. A confirmed recurrence reopens the same history. |
| Evaluation | Finding, preceding assessment and `cause` (substantive input change or retry); `source_run` and `attempt` for audit | `state`: reserved → assessed with or without correction. Never use a new head, run or event ID alone as a new cause. |
| Correction | Finding, normalized `change` and supporting patch/check references | `outcome`: proposed → verified failed, verified fixed or unknown. A repeated check, push or second report of that change is not a distinct correction. |
| Decision | Thread, latest eligible `instruction`, evidence, `disposition` and `next_actor` | Needs person → needs triage → verified outcome or explicit obstacle. Preserve resolved rejections, explanations and grouped claims under existing rules. |
| Effect | `target`, `decision_version`, `action` and observed GitHub object | Pending → confirmed by read-back. Record push, reply, resolution, index and notification separately. |

## Identity and accounting

1. Prefer a validated shared reference. Otherwise compare evidence such
   as the same regression case, its expected result and observed failure
   under the same requirement, following a verified move. A shared path,
   generic test name, model assertion or similar words are insufficient.
   Independent defects at one line remain separate. Ambiguity stops both
   automatic merging and granting a new allowance.
2. Reconstruct prior evaluations and failures from verified summaries,
   thread receipts, patches and check outcomes, including pre-rollout work.
   Never infer failures from PR age or count old cutoff-only escalations
   as repairs. Keep outstanding escalations pending. Incomplete history
   is not an empty PR. If the total cannot be bounded, block new automatic
   work PR-wide; if only an identity is uncertain, isolate those reports.
3. Use the serialized lock writer to maintain one compact, non-mentioning
   bot checkpoint in existing PR comment history, not a second decision
   list. Keep up to 30 evaluation entries with source references, not raw
   diffs or logs. Bind entries to the verified opening run, lock window,
   triage run/attempt, head and admitted findings. Check prior entries
   against history and reread the exact write before activation. A copied,
   missing, edited inconsistently or duplicate checkpoint cannot grant
   budget. No checkpoint plus prior activity requires reconstruction.
4. Reserve one slot per distinct automatic assessment, in stable root
   order after deduplication. Include no-fix assessments and real retries.
   A reservation occupies capacity until confirmed spent or proven never
   started. Replaying an effect uses no slot. Reconcile interrupted runs
   before another evaluation; unknown execution holds its slot and blocks
   repeat repair. Never assume a new run is a safe retry.
5. Associate a correction with its evaluation and affected finding. Count
   failure once on an [independent check of that exact change](contracts/triage.md#admission-and-proof)
   before push, or verified persistence after push. A later report
   against an older head is not proof. No refund on rename, resolution,
   reopening or bookkeeping. Preserve history when an explicit decision
   is carried out; it is not another automatic evaluation.

## Pending state

Evaluate current authorized decisions independently of both budgets.
For automatic work, stop before acting on a safety or intent conflict,
uncertain match, missing proof, protected path or a return to a known
failing state. Stop at three distinct failures or the aggregate ceiling.
Escalation-only work must not send over-budget findings for assessment.
Show the blocker and required action even when output capacity runs out.

For stops outside the agent's admitted work, the sweep, index and gates
derive the same pending decision directly from verified history, even
before any reply exists. The serialized sweep writes the audit separately
from the mutable index, including when **no** agent runs. Batch compact,
non-mentioning bot records in PR history, keyed by thread root and stop
transition. Link the original thread and retain the reason, attempts,
evidence or gap, next actor and one action. Recheck before writing and
verify by read-back. Reuse confirmed records; surface uncertain writes
for reconciliation. Keep overflow pending for the next sweep. Neither a
missing audit nor a closed thread implies success. Do not synthesize a
triage reply or spend another evaluation to publish a stop.

Fresh authorization and matching evidence are required for each thread.
A human instruction, an unanswered escalation or an unconfirmed required
effect blocks even if the conversation is closed. Only actual completion
or an existing valid dismissal clears the corresponding obligation.
Unrelated work can advance within the remaining allowance. A notice or a
reminder never contributes to completion.
