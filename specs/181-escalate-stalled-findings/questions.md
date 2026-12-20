---
feature: 181-escalate-stalled-findings
gate: analyze
round: 1
status: open
presentation_id: P3J9R
---

# Open questions: analysis pass 1

**Presentation `P3J9R`** · [Design and tasks reviewed](https://github.com/PerfectThymeTech/agentic-engineering/tree/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/specs/181-escalate-stalled-findings)

Reply on [PR #249](https://github.com/PerfectThymeTech/agentic-engineering/pull/249)
with the presentation ID and any named choices. To select all three
recommendations: `@copilot P3J9R Q8: A, Q9: A, Q10: A`. Omitted items
stay open. All three findings require fixes, not risk acceptance.

### Analysis scan

```json
{"revision":"6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd","pass":1,"finding_ids":["U1","U2","U3"]}
```

## Ready

## Q8: Pre-push proof source

**Question:** Which record proves that an unpushed correction failed? (U1, HIGH)

Why it matters: [Starting checks](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/.github/workflows/sdd-review-triage.md#L1960-L1966)
cover the original head. The agent's account alone cannot verify a later
local change. Counting the original check can exhaust retries incorrectly.

**Recommended:** Option A — reuse trusted history without executing additional code. Test both exact and mismatched records.

| Option | Description |
| --- | --- |
| A | Specify an existing independent check record tied to the exact change, run and failed assertion. Without that match, stop for missing proof. |
| B | Add a read-only, isolated check step for supported changes and verify its run-bound result before counting. Stop when unsupported. |
| Short | Another resolution in ten words or fewer. |

Depends on: none. Covers: [FR-003](spec.md#functional-requirements),
[U1 · HIGH · contract lines 23–28](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/specs/181-escalate-stalled-findings/contracts/triage.md#L23-L28).
The contract and T006/T009 need a producer or lookup for a verified
failure. Q2 already determines what counts; missing proof stops repair.

## Q9: Publication without admission

**Question:** Who records a stop when no finding can go to the agent? (U2, HIGH)

Why it matters: The lock may admit no work. [The normal agent path skips](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/.github/workflows/sdd-review-triage.md#L1494-L1506)
when there is nothing to run. An exhausted batch can leave the gate
blocked without telling a maintainer what to do.

**Recommended:** Option A — no extra thread notifications or model work. Test an entirely stopped batch and a mixed batch with an authorized instruction.

| Option | Description |
| --- | --- |
| A | Derive a per-thread stop from verified history in the sweep, index and gates. Preserve the audit with a durable thread-keyed stop record and link to the original thread. |
| B | Have the existing locked workflow post a fixed, non-model reply on each stopped thread, with a distinct validated receipt and bounded recovery. |
| Short | Another resolution in ten words or fewer. |

Depends on: none. Covers: [FR-004, FR-005, FR-007](spec.md#functional-requirements),
[U2 · HIGH · model lines 51–58](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/specs/181-escalate-stalled-findings/data-model.md#L51-L58).
The model and T007–T009 require a visible per-thread outcome but name
no publisher for a batch with no admitted work.

## Q10: Interrupted notice delivery

**Question:** How should a replacement run recognize a notice still in flight? (U3, HIGH)

Why it matters: [Gate runs cancel older runs](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/.github/workflows/sdd-gates.yml#L55-L59).
A receipt in the posted notice may not yet be visible when the next run
reads history. A second writer can repeat the same mention or spend the
one reminder twice.

**Recommended:** Option A — track uncertainty per decision so unrelated notices can still go out. Test cancellation before and after the request with delayed visibility.

| Option | Description |
| --- | --- |
| A | Record and verify a non-mentioning send intent before posting. Match it to the notice receipt; surface unmatched intents for reconciliation instead of resending. |
| B | Use the prior gate attempt and notification-step outcome to distinguish a proven non-start from uncertain delivery. Require manual reconciliation for any unconfirmed send. |
| Short | Another resolution in ten words or fewer. |

Depends on: none. Covers: [FR-007, FR-008](spec.md#functional-requirements),
[U3 · HIGH · contract lines 65–74](https://github.com/PerfectThymeTech/agentic-engineering/blob/6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd/specs/181-escalate-stalled-findings/contracts/triage.md#L65-L74).
Read-back alone cannot distinguish a canceled in-flight post from a
notice never sent. Specify the recovery rule in the contract and T011–T012.

## Blocked

None.

## Settled

[@marvinbuss selected A for Q6–Q7](https://github.com/PerfectThymeTech/agentic-engineering/pull/249#issuecomment-7896948314)
in [P8V2N on spec `b76ce18`](https://github.com/PerfectThymeTech/agentic-engineering/blob/4b5034e660e2f2dc10efa8f64a62940fb0cebe19/specs/181-escalate-stalled-findings/questions.md).
Only the round-based model rule goes away; reminders are requested
individually in the affected thread. The [integrated answers](spec.md#clarifications)
still apply because these findings concern proof and publication, not
model selection or reminder eligibility.

[@marvinbuss selected A for Q1–Q5](https://github.com/PerfectThymeTech/agentic-engineering/pull/249#issuecomment-7896777913)
in [P7K4M on spec `46d7c4b`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b76ce18e7755783a011efd6e103ab72e083915a3/specs/181-escalate-stalled-findings/questions.md).
The [integrated answers](https://github.com/PerfectThymeTech/agentic-engineering/blob/b76ce18e7755783a011efd6e103ab72e083915a3/specs/181-escalate-stalled-findings/spec.md#clarifications)
still govern the same budget, failed attempts, layout, reminder limit and
cross-thread identity. None of the three findings changes those choices.

## Frozen presentation

The headings name the decisions. No prior answer covers U1–U3.
The options and recommendations above are frozen for this presentation.

```json
{
  "presentation": {"gate":"analyze","revision":"6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd","presentation_id":"P3J9R","ready_ids":["Q8","Q9","Q10"],"prior_ids":["P7K4M","P8V2N"]},
  "presented": {
    "Q8": {"gate":"analyze","revision":"6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd","presentation_id":"P3J9R","status":"ready"},
    "Q9": {"gate":"analyze","revision":"6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd","presentation_id":"P3J9R","status":"ready"},
    "Q10": {"gate":"analyze","revision":"6ad5341c628d8d1f1aa57e4cfa213a6b3f8c7dcd","presentation_id":"P3J9R","status":"ready"}
  }
}
```
