---
feature: 253-recover-grouped-claims
gate: clarify
round: 1
status: answered
presentation_id: P5250f46e
---

# Open questions: clarify round 1

**Presentation P5250f46e**. In the live session, name your choices in one
reply, for example `P5250f46e Q1: A, Q2: B`. Omitted items stay open.
`yes` accepts the named recommendation. These are not implementation approval.

## Ready

## Q1: Recovery trigger

**Question:** Once every safety check passes for an expired failed request, which sweep may offer a fresh decision? (FR-005, FR-006)

Why it matters: A routine check could end the wait without asking a maintainer to start a special check.

**Recommended:** Option A. The existing sweep can offer a fresh choice without replaying the request.

| Option | Description |
| --- | --- |
| A | The next eligible routine or targeted sweep. |
| B | Only a maintainer-requested sweep for this PR. |
| Short | Another trigger in five words or fewer. |

Depends on: none. Covers: [FR-005 and FR-006](spec.md#functional-requirements), [SC-003](spec.md#measurable-outcomes).
The original request expired and proof of no publication is complete.
All ownership and writer checks pass. A avoids a manual step; B requires a
maintainer to request a check. Neither option permits a replay.

## Q2: Blocked status layout

**Question:** How should the existing run summary show a blocked grouped decision at a glance? (FR-003, FR-004)

Why it matters: Maintainers need to see whether to wait, restore evidence or reconcile possible writes.

**Recommended:** Option A. It fits the existing per-PR sweep row and keeps the remedy beside the cause.

| Option | Description |
| --- | --- |
| A | One line: stage, reason, next actor and action. |
| B | Action and actor first, then stage and reason on a second line. |
| Short | Another layout in five words or fewer. |

Depends on: none. Covers: [FR-003 and FR-004](spec.md#functional-requirements), [SC-002](spec.md#measurable-outcomes).
Reporting a failure must not change the claimed index or its timestamp.
A keeps the next action together; B gives the explanation its own line.

## Blocked

None.

## Settled

### Answers P5250f46e

Live session reply by `marvinbuss` on 2026-12-21 at 09:53 CET, verbatim:
`P5250f46e Q1: A, Q2: A`. It matches the frozen presentation below
(revision `f38b8dc`, ready Q1 and Q2). Reconciliation settled both with no
reply issues.

- Q1: A. The next eligible routine or targeted sweep. Covers FR-005, FR-006, SC-003.
- Q2: A. One line: stage, reason, next actor and action. Covers FR-003, FR-004, SC-002.

[Issue #253](https://github.com/PerfectThymeTech/agentic-engineering/issues/253)
describes the bug, not a human answer.

### Frozen presentation

```json
{
  "presentation": {"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "Q1": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}},
  "Q2": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}}
}
```
