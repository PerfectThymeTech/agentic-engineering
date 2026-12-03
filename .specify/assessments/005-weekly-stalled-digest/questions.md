---
feature: 005-weekly-stalled-digest
gate: assess
round: 1
status: open
---

# Open questions: assess round 1

Proposed verdict: **needs-clarification**. No decision has been accepted.
Answer on PR #6 from any device with one comment starting with `@copilot`,
for example `@copilot Q1: B, Q2: C because ..., Q3: A`.
`yes` or `recommended` selects the recommended option. Add facts in your own
words where requested; the agent will cite your answer and refine the
artifacts, not rerun stages. None of these blockers is answered by default.

## Q1: Demand and success

**Question:** Is there a real missed-decision or unmet weekly-check need beyond
the harness exercise, and what outcome would justify addressing it?
(decision.md blocker 1; research.md and problem.md)

Why it matters: The record verifies existing behavior, not incremental demand.

**Recommended:** Option A if this is only a disposable harness test; do not
manufacture product evidence. Choose B if a real need exists.

| Option | Description |
| --- | --- |
| A | Harness only; no real unmet need established. |
| B | Supply a real example or explicit unmet need and a pilot success target. |
| C | Need may exist, but more evidence is required before choosing. |

## Q2: Existing visibility versus a weekly comment

**Question:** Which reporting surface is necessary for your weekly Mobile
routine, and why? (decision.md blocker 2; concept.md)

Why it matters: The existing dashboard already lists blocked items and next
actions, but does not post weekly comments.

**Recommended:** Option A as the lowest-cost baseline unless you have evidence
that a pull-based weekly check is insufficient.

| Option | Description |
| --- | --- |
| A | Weekly saved-filter inspection is sufficient; no new reporting. |
| B | Enable/read the existing daily dashboard; its body update is sufficient. |
| C | A weekly digest comment is essential; explain why A/B fail. |
| D | Another approach; describe the need rather than an implementation. |

## Q3: Three-day eligibility

**Question:** What does “waited on a human for more than three days” mean?
(decision.md blocker 3; problem.md and concept.md)

Why it matters: Last activity can change without ending a human wait.

**Recommended:** Option A most closely matches the issue's wording; confirm
it explicitly rather than treating general inactivity as equivalent.

| Option | Description |
| --- | --- |
| A | Currently needs input for over 72 continuous hours since latest entry; unrelated activity does not reset age; leaving/re-entering restarts it. |
| B | Currently needs input and has no activity for over 72 hours, matching the existing inactivity concept. |
| C | Another rule; describe it. |

## Verdict acceptance and continuation

For this `needs-clarification` verdict, answer Q1–Q3 to continue. A resulting
`go` or `kill` will receive a separate explicit acceptance question before
approval. No feature issue or digest implementation is authorized now.

Reply `park` to stop here; the idea is closed as not planned and can be reopened later.
Parking first records your acceptance; closure occurs only after you merge
the accepted assessment PR through the outcome workflow.
