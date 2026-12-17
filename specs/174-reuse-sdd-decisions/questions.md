---
feature: 174-reuse-sdd-decisions
gate: analyze
round: 1
status: answered
---

# Answered questions: analyze pass 1

[@marvinbuss selected Q4 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/222#issuecomment-7806447451)
at 59c0f31c. This resolves C1 through the independent scan inventory,
not risk acceptance or implementation approval.

## Q4: Detect a missing finding

**Question:** How should analysis catch a finding that disappears when questions are grouped? (C1, HIGH)

Why it matters: If a scan finds F1 and F2 but the grouped list contains only F1, checking that list alone can wrongly report complete coverage.

**Recommended:** Option A - Compare the grouped results with a separate list of finding IDs captured before grouping. This keeps the original scan intact and makes omissions testable across a restart.

| Option | Description |
| --- | --- |
| A | Pass the current scan's revision and complete set of pass-specific finding IDs alongside the proposed groups. Require a disposition for every original finding and reject unknown or conflicting entries. |
| B | Pass every original finding as a separate input row and group only inside the checker. Require each row to retain its own disposition even when several share one decision. |
| Short | Propose a different completeness check in ten words or fewer. |

**Affected:** [FR-009](spec.md#functional-requirements) and [SC-003](spec.md#measurable-outcomes).
At [f7f1644](https://github.com/PerfectThymeTech/agentic-engineering/commit/f7f16442ed2a93f7ab164cd4d65d993f80596f1b),
the [input contract](contracts/decisions.md#reconciliation-boundary)
supplies findings only through candidates. Update that contract and
[T001](tasks.md#phase-2-foundation--record-integrity),
[T005](tasks.md#phase-5-us3--resume-safely-after-change-p1) and
[T007](tasks.md#phase-6-cross-cutting-validation).
Replay F1 and F2 with only F1 mapped: the pass must stop or expose F2
as unresolved, never advance to approval. Mapping both to one valid
decision must retain both links without a duplicate prompt.

## Settled context

[Round 1 decisions and source](spec.md#clarifications): Q1 B (exact rule
approval), Q2 A (ready, blocked, then sourced), Q3 A (display limits only).
None needs another answer.
