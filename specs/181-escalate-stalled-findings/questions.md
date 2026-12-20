---
feature: 181-escalate-stalled-findings
gate: clarify
round: 2
status: open
presentation_id: P8V2N
---

# Open questions: clarify round 2

**Presentation `P8V2N`** — Reply on [PR #249](https://github.com/PerfectThymeTech/agentic-engineering/pull/249)
using the displayed ID and the question numbers. To select both
recommendations, comment `@copilot P8V2N Q6: A, Q7: A`. Use a letter,
`recommended` or up to five words per answer. Omitted items stay open.

## Ready

## Q6: Round-based model selection

**Question:** Should the PR round number still force the stronger model from round three onward? (FR-001)

Why it matters: Today even a short, routine correction gets a different model in round four than in round one.

**Recommended:** Option A — use the round for reporting only, without changing when workflows run or removing other safeguards.

| Option | Description |
| --- | --- |
| A | No. Remove only the round-based tier rule; keep all other model and workflow rules. |
| B | Yes. Keep the stronger model from round three as an exception to reporting only. |

Depends on: none. Covers: [FR-001](spec.md#functional-requirements) and
[scope](spec.md#assumptions). [Issue #181](https://github.com/PerfectThymeTech/agentic-engineering/issues/181)
asks for reporting only and no routing redesign. The [existing model rule](https://github.com/PerfectThymeTech/agentic-engineering/blob/7f46fc722dd4aeb4199533fc6b0cf2b5adefdf8f/docs/setup.md#L782-L783)
uses the same threshold as the cutoff. Neither choice allows a round
number to trigger escalation.

## Q7: Reminder targets

**Question:** Should a maintainer request a reminder in one thread or also for several named decisions at once? (FR-008)

Why it matters: A request must identify exactly which people need a notice without being mistaken for a decision or displacing a pending instruction.

**Recommended:** Option A — the thread identifies one target even when grouped decisions are unavailable.

| Option | Description |
| --- | --- |
| A | Only in the affected thread, using a distinct reminder request. |
| B | Also allow one PR comment naming eligible decisions from the current index. |

Depends on: Q4 (settled). Covers: [FR-008](spec.md#functional-requirements).
The [current inline and grouped actions](https://github.com/PerfectThymeTech/agentic-engineering/blob/7f46fc722dd4aeb4199533fc6b0cf2b5adefdf8f/docs/process.md#L552-L601)
have different targeting rules. Both choices require an authorized
maintainer, permit at most one reminder per unchanged pending decision
and leave the decision, its evidence and its gate status untouched.

## Blocked

None.

## Settled

[@marvinbuss selected A for Q1–Q5](https://github.com/PerfectThymeTech/agentic-engineering/pull/249#issuecomment-7896777913)
in [P7K4M on spec `46d7c4b`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b76ce18e7755783a011efd6e103ab72e083915a3/specs/181-escalate-stalled-findings/questions.md).
The [integrated answers](https://github.com/PerfectThymeTech/agentic-engineering/blob/b76ce18e7755783a011efd6e103ab72e083915a3/specs/181-escalate-stalled-findings/spec.md#clarifications)
still govern the same budget, failed attempts, layout, reminder limit and
cross-thread identity. Neither new question changes those choices.

## Frozen presentation

The ready choices have no analysis findings or prior answers. The headings
name the decisions; options and recommendations above are frozen.

```json
{
  "presentation": {"gate":"clarify","revision":"b76ce18e7755783a011efd6e103ab72e083915a3","presentation_id":"P8V2N","ready_ids":["Q6","Q7"],"prior_ids":["P7K4M"]},
  "presented": {
    "Q6": {"gate":"clarify","revision":"b76ce18e7755783a011efd6e103ab72e083915a3","presentation_id":"P8V2N","status":"ready"},
    "Q7": {"gate":"clarify","revision":"b76ce18e7755783a011efd6e103ab72e083915a3","presentation_id":"P8V2N","status":"ready"}
  }
}
```
