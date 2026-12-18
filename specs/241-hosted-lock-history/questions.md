---
feature: 241-hosted-lock-history
gate: clarify
round: 1
status: answered
presentation_id: P241a
---

# Answered questions: clarify round 1

**P241a** — [@marvinbuss answered Q1: A, Q2: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7849885476)
on 2026-12-18. [Recorded in the specification](spec.md#session-2026-12-18).
Neither answer changes
trust, authorizes work or lifts the [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

## Settled

### Q1: Incident recovery evidence — A

**Question:** What must all five hosted readers show before a maintainer considers resuming #185? (FR-007)

Why it matters: Some starts could still be missing even if every affected decision is correct.

**Recommended:** Option A — Detects residual omissions without changing routine checks.

| Option | Description |
| --- | --- |
| A | Match all seven boundaries and all 19 incident starts by event, actor and UTC time. |
| B | Match all seven boundaries under the current contract and disclose any other omissions. |

Depends on: none. Covers: [FR-002, FR-003, FR-007](spec.md#functional-requirements)
and [SC-001, SC-002](spec.md#measurable-outcomes).
Scope: Incident verification only, not routine checks. The replay involves
seven sensitive boundaries and 19 reported starts. Local agreement does not
prove hosted recovery. This choice determines whether a missing start that
affects no decision still prevents declaring recovery.

### Q2: Restoration feasibility — A

**Question:** What evidence should a maintainer require before considering a separate assessment of another source? (FR-004)

Why it matters: A hosted omission could remain reproducible without an explanation from the provider.

**Recommended:** Option A — Allows review of a demonstrated limitation without speculating about its cause or changing trust.

| Option | Description |
| --- | --- |
| A | Document a reproducible hosted omission and why no permitted correction restores the feed, even if the underlying cause is unknown. |
| B | Also require confirmation of the underlying cause. |

Depends on: none. Covers: [FR-001, FR-004–006](spec.md#functional-requirements).
Scope: Entry to a separate assessment only. Compare versions, visibility
and pagination first. The cause is unknown. This choice determines whether
the assessment must wait for a confirmed cause; all corroboration requirements
and separate approval still apply.

## Frozen presentation

The options and recommendations above belong to [this specification revision](https://github.com/PerfectThymeTech/agentic-engineering/blob/947a46cbec9d63a7df6bf7f4d4612095ab768503/specs/241-hosted-lock-history/spec.md).
Both choices have no prior evidence, findings or prerequisites.

```json
{
  "presentation": {"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "choices": [
    {"id":"Q1","decision":"Incident recovery evidence","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}},
    {"id":"Q2","decision":"Restoration infeasibility threshold","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}}
  ]
}
```
