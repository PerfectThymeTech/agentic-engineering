---
feature: 186-compact-sdd-status-table
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply on the draft pull request with `@copilot Q1: A` to confirm the
proposed layout, or give another choice. A live session can also take
your answer. This confirms the layout only, not approval to implement.

## Q1: Reading the status on a phone

**Question:** Should readers see Stage, Tasks, Next and Changes in that order in a two-column table, with evidence and questions below it and the full ledger folded under Gate details? (FR-001, FR-004)

Why it matters: The first rows determine what a maintainer sees before
scrolling on a phone.

**Recommended:** Option A - Keep progress and the next action together at the top, as in the issue example, without expanding the ledger.

| Option | Description |
| --- | --- |
| A | Show Field and Status columns, with Stage, Tasks, Next and Changes in order. Keep supporting information below and Gate details collapsed. |
| B | Use the same two columns but lead with Next, followed by Stage, Tasks and Changes. Keep supporting information below and Gate details collapsed. |
| Short | Provide another layout in five words or fewer. |
