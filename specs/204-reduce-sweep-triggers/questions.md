---
feature: 204-reduce-sweep-triggers
gate: analyze
round: 1
status: open
---

# Open questions: analyze pass 1

Reply on [PR #227](https://github.com/PerfectThymeTech/agentic-engineering/pull/227)
with `@copilot Q1: A`, `@copilot Q1: B` or a short alternative. This resolves
the finding only; implementation requires a separate approval after a clean pass.

## Q1: Distinguishing separate actions when event details are missing

**Question:** How should the replay tasks distinguish two decisions on the same PR revision from a repeated notification when some event details are missing? (C1, HIGH)

Why it matters: Counting two different replies as one could make a trigger removal look safe even when one reply goes unanswered.

The [model](data-model.md#matched-replay-model) (lines 8–10) allows unknown
run/check IDs and attempts, and jobs without a resolved PR. It identifies
work by its original decision, review, session or incident, not the delivery.
[Tasks](tasks.md) T002 (lines 19–24), T004 (40–43) and T005 (54–59) cite
only part of those rules. The task-generation rule requires explicit links
to the constrained fields in the tasks that implement them.

**Recommended:** Option A - Keep the model and add the missing field references and regression case to the existing tasks. No change to the [clarified requirements](spec.md#clarifications) is needed.

| Option | Description |
| --- | --- |
| A | Cite `Delivery.run/check ID` and `Delivery.attempt` in T002, `Execution.PR` in T004 and `Obligation.originating decision/review/session/incident ID` in T005. Require two distinct replies plus a duplicate delivery to yield two actions, with missing metadata still unknown. |
| B | First give these fields separate named rows and explicit optionality in `data-model.md`, then link the same tasks and require the same regression case. |
| Short | Another resolution in ten words or fewer. |
