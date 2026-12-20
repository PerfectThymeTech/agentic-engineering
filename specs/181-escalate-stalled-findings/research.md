# Research: where to enforce the limits

Design baseline: `7f46fc7`. These are source observations, not measured
outcomes. The [clarifications](spec.md#clarifications) settle policy.

## Count findings, not workflow runs

**Decision.** Keep the review pre-check as a cheap candidate filter.
Reserve evaluations under the existing per-PR triage lock, before sending
work to the agent. Count verified unsuccessful corrections independently.

**Evidence.** In [triage](../../.github/workflows/sdd-review-triage.md),
the pre-check can race with a writer. The lock verifies an opening gate run
and takes a fresh snapshot. `route` currently uses `ROUND_LIMIT` for tier
selection and `round_limit_reached` also drives the escalation prompt.
The snapshot artifact expires after one day and is overwritten on rerun.
`TriageWorkflowTest` in [test_gates.py](../../tooling/tests/test_gates.py)
exercises the embedded readers and the separate safe-output guard.

**Rejected.** Neither a round summary nor a push proves how many findings
were assessed or which local corrections failed. An expiring artifact
alone loses the budget on long-lived PRs. Counting by filename, thread
number alone or prose similarity can conflate defects or reset a retry.

## Preserve evidence across updates

**Decision.** Reconstruct from authenticated review, timeline and run
history. Retain compact reservation and outcome references on the PR
so interruption before a reply is detectable. Keep instructions and
proof scoped to their original threads. Treat missing coverage as unknown.

**Evidence.** [The sweep](../../tooling/ci/triage_sweep.py) already verifies
author and final workflow footer, paginated history, round boundaries,
writer eligibility and original grouped responses. [SDD gates](../../.github/workflows/sdd-gates.yml)
uses its `--count-review-threads` path. Preserve [#215's coverage rules](../215-fix-review-history/spec.md).
[PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185)
is still open at design time. Its candidate `e4da6d6` adds `spec_findings.py`
and changes both isolated helper bundles. Verify the actual merged interface
before implementation; a body/inline mirror must not cost two evaluations
or lose an outstanding body finding. Coordinate with [#180](https://github.com/PerfectThymeTech/agentic-engineering/issues/180)
without implementing its acknowledgment fast path.

**Rejected.** A mutable index, model assertion or label is not evidence
of success. A second database, extra credentials or a branch commit per
evaluation would change the trust boundary or invalidate grouped replies.

## Separate a notice from the question it describes

**Decision.** Reuse `View.render` and `refresh_index` for the one current
list. Compute changes against confirmed notifications, not index edits.
Use an exact standalone inline request outside the `triage:` grammar.

**Evidence.** [View](../../tooling/ci/triage_decisions.py) derives the
selection code from the entries, including comments. An incidental edit
can change selection state. [cmd_waiting](../../tooling/ci/notify.py)
currently checks thread IDs since label removal before fetching fresh
detail. This can miss a changed reason on the same thread or repeat older
IDs with a new one. `pull_request_review: submitted` already runs SDD gates;
the [sweep](../../.github/workflows/sdd-triage-sweep.yml) provides recovery.

**Rejected.** `triage: remind` risks being parsed as free-form instructions.
Periodic reminders, notification on every label cycle and a second list
would contradict the one-reminder and current-index requirements.
