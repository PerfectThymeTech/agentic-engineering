---
feature: 183-focused-convergence
gate: clarify
round: 1
status: open
presentation_id: P183a
---

# Open questions: clarify round 1

**P183a** — Reply on [PR #235](https://github.com/PerfectThymeTech/agentic-engineering/pull/235)
with the presentation ID and any ready choices. To select all recommendations:
`@copilot P183a Q1: A, Q2: A, Q3: A, Q4: A`. Omitted questions stay open.
This is not approval to implement.

## Ready

## Q1: Report layout

**Question:** What should a returning maintainer see first in the existing convergence report? (FR-004)

Why it matters: Readers need to distinguish fresh checks from earlier context.

**Recommended:** Option A. A summary shows what changed even when there are no findings.

| Option | Description |
| --- | --- |
| A | Lead with pass type, revisions, coverage changes, open gaps and next action, then the findings table. |
| B | Lead with the findings table, then show the same pass details in a chronological history. |

## Q2: Recurring repair

**Question:** When a completed fix is undone, how should the same task return to work? (FR-005)

Why it matters: The original or follow-up task is checked, but its outcome is unmet again and the repair must be visible after a restart.

**Recommended:** Option A. The normal task list would show the repair without a duplicate.

| Option | Description |
| --- | --- |
| A | Reopen only its checkbox and check it again after repair. |
| B | Keep the checkbox as history and track the pending repair by the same ID in the ledger. |

## Q3: Bounded shared impact

**Question:** If a shared component changes and every affected use is known and limited, what should be rechecked? (FR-002, FR-003)

Why it matters: This sets the coverage for a shared dependency; broad or uncertain impact always requires a full pass.

**Recommended:** Option A. Bounded impact allows focused work without omitting a known consumer.

| Option | Description |
| --- | --- |
| A | Check all affected uses, dependents and tests alongside open gaps and likely regressions. |
| B | Always check the whole feature for any shared component change. |

## Q4: Savings measure

**Question:** Which check count must decrease for a sequence of narrow repairs to demonstrate savings? (SC-001)

Why it matters: A focused pass can add work immediately before full verification.

**Recommended:** Option A. Counting the final pass prevents extra checks from hiding behind a smaller intermediate count.

| Option | Description |
| --- | --- |
| A | Require fewer total obligation checks across the same multi-repair sequence, including the initial and final passes. |
| B | Require fewer repeated intermediate checks only, reporting totals without requiring a net reduction. |

## Round record

Each question is independent, with no prerequisites, prior decisions, findings
or replies. Q1–Q3 cover the [functional requirements](spec.md#functional-requirements);
Q4 covers [measurable outcomes](spec.md#measurable-outcomes). All options
require full verification on the final inputs.

```json
{
  "presentation": {
    "gate": "clarify",
    "revision": "84378b3854b38209f6f09a4cd4f6db2c16fd4556",
    "presentation_id": "P183a",
    "ready_ids": ["Q1", "Q2", "Q3", "Q4"],
    "prior_ids": []
  },
  "presented": {
    "Q1": "ready",
    "Q2": "ready",
    "Q3": "ready",
    "Q4": "ready"
  }
}
```
