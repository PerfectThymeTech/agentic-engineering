---
feature: 241-hosted-lock-history
gate: clarify
round: 2
status: answered
presentation_id: P241b
---

# Answered questions: clarify round 2

## Settled

**P241b** — [@marvinbuss answered Q3: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7850230380)
on 2026-12-18. [Recorded in the specification](spec.md#session-2026-12-18).
This decision concerns the incident reference only, not the separate hold on #185.

### Q3: Incident reference — A

**Question:** If the original replay record is unavailable, what may establish the expected 19 starts and seven boundaries for #185? (FR-007)

Why it matters: The hosted logs give counts, not the individual comparisons needed to check all five readers.

**Recommended:** Option A — Preserves exact comparisons without depending on retention of a particular replay file.

| Option | Description |
| --- | --- |
| A | Allow a maintainer-verified reconstruction from original events and replies with traceable evidence for every start and boundary. Block if any detail is uncertain. |
| B | Require the original replay record. Without it, leave recovery unverified. |

Depends on: Q1. Covers: [FR-007](spec.md#functional-requirements),
[SC-001/002](spec.md#measurable-outcomes) and [evidence availability](spec.md#assumptions).
This decides what may serve as the sanitized incident reference, not a
runtime evidence source. Neither choice replaces verification on the
five hosted readers, permits inference or authorizes resumption.

**P241a** — [@marvinbuss answered Q1: A, Q2: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7849885476)
on 2026-12-18. [Recorded in the specification](spec.md#session-2026-12-18).
Neither answer changes
trust, authorizes work or lifts the [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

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

## Frozen presentation: P241b (answered)

The [round 2 specification](https://github.com/PerfectThymeTech/agentic-engineering/blob/c3f77136a934a782fa9934a2f8a6b52e7dc06696/specs/241-hosted-lock-history/spec.md)
incorporates both round 1 answers. Q3 was presented without prior evidence or findings.

```json
{
  "presentation": {"gate":"clarify","revision":"c3f77136a934a782fa9934a2f8a6b52e7dc06696","presentation_id":"P241b","ready_ids":["Q3"],"prior_ids":["P241a"]},
  "choices": [
    {"id":"Q3","decision":"Incident reference provenance","presented":{"gate":"clarify","revision":"c3f77136a934a782fa9934a2f8a6b52e7dc06696","presentation_id":"P241b","status":"ready"}}
  ]
}
```

## Frozen presentation: P241a (answered)

The [round 1 options](https://github.com/PerfectThymeTech/agentic-engineering/blob/5072ee2a5bf8d964e8ce1d5d7e031351a73523b8/specs/241-hosted-lock-history/questions.md)
were presented against specification `947a46c` with no prior evidence, findings or prerequisites.

```json
{
  "presentation": {"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "choices": [
    {"id":"Q1","decision":"Incident recovery evidence","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}},
    {"id":"Q2","decision":"Restoration infeasibility threshold","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}}
  ]
}
```
