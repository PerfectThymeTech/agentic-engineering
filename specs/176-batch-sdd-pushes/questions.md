---
feature: 176-batch-sdd-pushes
gate: clarify
round: 2
status: open
---

# Open questions: clarify round 2

The [round 1 decisions](spec.md#session-2026-12-17) stand. Reply in one
comment on [PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221),
for example `@copilot Q1: A, Q2: A`, or answer in a live session.
`yes` accepts the recommendation for that question.

## Q1: Early publication before a risky step

**Question:** After a routine test passes, which upcoming actions should force an early push even if the plan does not flag them as risky? (FR-003)

Why it matters: Waiting until after an action that changes shared state or invalidates earlier checks can leave no published recovery point.

**Recommended:** Option A - Publish before an action that can change shared state or invalidate prior checks. Ordinary local tests can still batch; explicitly required evidence always triggers publication.

| Option | Description |
| --- | --- |
| A | Include changes to shared state and local changes that invalidate prior checks, such as switching a dependency version. |
| B | Include only changes to shared state, such as updating an external service. Keep reversible local dependency changes in the batch unless another trigger applies. |

## Q2: Distinguishing failures under one requirement

**Question:** If two checks fail under one requirement, what makes the second failure a different gap that can count toward another automatic restart? (FR-006)

Why it matters: A failed push and a competing writer can break different recovery guarantees, while two tests can also expose the same defect.

**Recommended:** Option A - Compare the expected behavior and the observed failure. This distinguishes independent problems without giving extra credit for renaming a test or task.

| Option | Description |
| --- | --- |
| A | Count distinct reproducible failures of the expected behavior separately, even if their root causes are not yet known. |
| B | Count a second failure only after showing that it has a different root cause. |

Both choices require a new in-scope follow-up task and allow credit only
once per gap per approval. Neither changes the 16-restart limit.
