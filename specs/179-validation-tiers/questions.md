---
feature: 179-validation-tiers
gate: clarify
round: 1
status: open
presentation_id: P179a
---

# Clarification round 1 · P179a

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with the presentation ID and any named choices. To select all recommendations:
`@copilot P179a Q1: A, Q2: A, Q3: A`. You can also use `yes` for a named
recommendation or give a different answer in five words or fewer per question.
Omitted questions stay open. These choices do not approve implementation.

## Ready

## Q1: Draft scope

**Question:** Which checks may run less work on an isolated draft? (FR-001, FR-004)

Why it matters: Deferring more work can save runner time but delays feedback on problems outside the mapped change.

**Recommended:** Option A — Narrow only Project checks to keep all template safeguards intact.

| Option | Description |
| --- | --- |
| A | Narrow only Project checks; keep Harness checks complete. |
| B | Narrow both Project checks and Harness checks to affected work plus mandatory safeguards. |

Both options keep Dependency review and SDD gates unchanged, retain every
required check name and restore all applicable work at readiness. The
choice determines what to compare on the same fixture.

Depends on: none. Covers: [FR-001, FR-004, FR-009](spec.md#functional-requirements)
and [SC-001](spec.md#measurable-outcomes).

## Q2: Template project validation

**Question:** What should Project checks test before an adopter adds a build? (FR-005)

Why it matters: The [current placeholder](https://github.com/PerfectThymeTech/agentic-engineering/blob/b0da2234705fd02ffae3461d3f1a4d11f003db1b/.github/workflows/ci.yml#L155-L169) succeeds without testing anything.

**Recommended:** Option A — Test shipped template behavior so adopters need not maintain a sample application.

| Option | Description |
| --- | --- |
| A | Test existing template behavior with a mapped subset and a broader full suite. |
| B | Test a small self-contained sample project with focused and full suites. |

This determines what must execute for a valid project result in the
uncustomized template. Consumers still own their project commands.

Depends on: none. Covers: [FR-005](spec.md#functional-requirements)
and [SC-001, SC-003](spec.md#measurable-outcomes).

## Q3: Status layout

**Question:** What should reviewers see first in the existing PR status? (FR-007, FR-008)

Why it matters: A reviewer must be able to spot missing validation even when the draft checks passed.

**Recommended:** Option A — Show coverage and remaining work up front, with links and expandable check details for mobile readers.

| Option | Description |
| --- | --- |
| A | Show tier, tested revision, coverage, evidence links and remaining work in a summary; expand for individual checks. |
| B | Show a visible row per check with its evidence and outstanding work. |

Both options keep the [existing status](https://github.com/PerfectThymeTech/agentic-engineering/issues/155)
and the same evidence fields. The choice changes which details are visible
without expanding the status.

Depends on: none. Covers: [FR-007, FR-008](spec.md#functional-requirements)
and [SC-004](spec.md#measurable-outcomes).

## Blocked

None.

## Settled

None. No earlier decisions, findings or replies for this feature.

<!-- Frozen presentation. The headings, prompts, option tables, recommendations,
scope, premises, consequences and linked requirements above are part of this record.
{
  "presentation": {
    "gate": "clarify",
    "revision": "b0da2234705fd02ffae3461d3f1a4d11f003db1b",
    "presentation_id": "P179a",
    "ready_ids": ["Q1", "Q2", "Q3"],
    "prior_ids": []
  },
  "presented": {
    "Q1": {"gate":"clarify","revision":"b0da2234705fd02ffae3461d3f1a4d11f003db1b","presentation_id":"P179a","status":"ready"},
    "Q2": {"gate":"clarify","revision":"b0da2234705fd02ffae3461d3f1a4d11f003db1b","presentation_id":"P179a","status":"ready"},
    "Q3": {"gate":"clarify","revision":"b0da2234705fd02ffae3461d3f1a4d11f003db1b","presentation_id":"P179a","status":"ready"}
  }
}
-->
