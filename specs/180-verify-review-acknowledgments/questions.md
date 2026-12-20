---
feature: 180-verify-review-acknowledgments
gate: clarify
round: 1
status: answered
presentation_id: P57057207
---

# Answered questions: clarify round 1

**P57057207** · [@marvinbuss answered Q1–Q5](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004)
on 2026-12-20: Q1 A, Q2 A, Q3 A, Q4 A, Q5 A.
See the [integrated requirements](spec.md#clarifications).

## Original choices

## Q1: Proof of a fix

**Question:** What proof should let triage confirm a fix without asking a model? (FR-003)

Why it matters: A passing check on the branch may not test the reported problem.

**Recommended:** Option A — A prior finding-specific verdict avoids guessing what a green check proves.

| Option | Description |
| --- | --- |
| A | Require a prior authenticated review record linking the thread, landed fix and passing checks at this head. |
| B | Also accept a trusted passing check that explicitly identifies the thread and landed fix at this head without a prior review record. |

Depends on: none. Covers: [FR-003](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).

`proof-source` · Existing fixes. The fix and relevant passing checks must
cover this finding at the current head. Determines which fixes need judgment.

## Q2: Review decisions on mobile

**Question:** How should the index show what landed and who acts next? (FR-008)

Why it matters: A maintainer must be able to tell a pending publication from a request for fresh confirmation at a glance.

**Recommended:** Option A — Keep human actions first and show the decision, proof and reply together.

| Option | Description |
| --- | --- |
| A | Show counts and revision first, then group by next actor with a state and links on each thread. |
| B | Show counts and revision first, then group by state with next actor and links on each thread. |

Depends on: none. Covers: [FR-008](spec.md#functional-requirements), [SC-003](spec.md#measurable-outcomes).

`index-layout` · Review decisions index. One refreshed index must distinguish
four states: verified, awaiting proof, publication pending and reconfirmation
required. This sets mobile reading order and link placement.

## Q3: Reasoned dismissals

**Question:** Should an authorized dismissal with an explicit reason also skip the model? (FR-001)

Why it matters: Dismissals do not require a code edit, but the reason must remain attributable to the person who gave it.

**Recommended:** Option A — The human already made the decision; preserve the reason and count it separately.

| Option | Description |
| --- | --- |
| A | Publish unambiguous reasoned dismissals without a model. |
| B | Keep all dismissals in normal triage. |

Depends on: none. Covers: [FR-001, FR-003, FR-005 and FR-010](spec.md#functional-requirements).

`dismissal-route` · Inline and grouped reject. A dismissal is not a verified
fix. This changes which dispositions use model requests.

## Q4: Mixed proof in one valid group

**Question:** If five fixes are proven but a sixth needs judgment, when should the five be acknowledged? (FR-001)

Why it matters: The sixth finding may need investigation even though the maintainer's selection is valid.

**Recommended:** Option A — Avoid repeating proven work while keeping the sixth blocking.

| Option | Description |
| --- | --- |
| A | Acknowledge the five first and send only the sixth for normal verification. |
| B | Send the whole valid group through normal verification before publishing any replies. |

Depends on: none. Covers: [FR-001, FR-002 and FR-007](spec.md#functional-requirements), [edge cases](spec.md#edge-cases).

`mixed-proof` · Valid grouped resolve. The entire selection is valid and
current; only proof varies. This defines publication order and work passed
to normal triage. Neither choice permits splitting an invalid selection.

## Q5: Resuming interrupted publication

**Question:** When should triage retry a confirmed missing reply or resolution? (FR-006)

Why it matters: A failed resolution can leave a verified fix blocking merge even after the reply has landed.

**Recommended:** Option A — Existing checks can finish missing work without another command or a new retry loop.

| Option | Description |
| --- | --- |
| A | Resume at the next eligible automated triage check or manual retry. |
| B | Wait for a maintainer to request another triage run. |

Depends on: none. Covers: [FR-004 and FR-006](spec.md#functional-requirements), [SC-002](spec.md#measurable-outcomes).

`retry-trigger` · Same-head publication interruption. The original
instruction is still valid and the missing effect is known. This determines
whether a maintainer must initiate recovery.

## Blocked

None.

## Settled

Q1–Q5 are settled by the linked reply for spec `9791c2b`.
[Issue #180](https://github.com/PerfectThymeTech/agentic-engineering/issues/180)
limits recovery to the same revision. The [existing decision rules](https://github.com/PerfectThymeTech/agentic-engineering/blob/7f46fc722dd4aeb4199533fc6b0cf2b5adefdf8f/docs/process.md#L579-L617)
provide context, not answers to this round.

### Frozen presentation

The questions, options and recommendations above are frozen at the
[spec revision](https://github.com/PerfectThymeTech/agentic-engineering/blob/9791c2be678fed518769856d354a9cc744eef673/specs/180-verify-review-acknowledgments/spec.md).
The `presented` record and empty arrays apply to each named choice.

```json
{
  "presentation": {
    "gate": "clarify", "revision": "9791c2be678fed518769856d354a9cc744eef673",
    "presentation_id": "P57057207", "ready_ids": ["Q1", "Q2", "Q3", "Q4", "Q5"], "prior_ids": []
  },
  "presented": {
    "gate": "clarify", "revision": "9791c2be678fed518769856d354a9cc744eef673",
    "presentation_id": "P57057207", "status": "ready"
  },
  "prerequisites": [], "findings": [], "evidence": []
}
```
