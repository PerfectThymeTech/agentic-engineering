---
feature: 179-validation-tiers
gate: clarify
round: 2
status: answered
presentation_id: P179b
---

# Clarification round 2 · P179b

[@marvinbuss answered Q4: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826397456)
for `7b08f8e`. The [specification](spec.md#clarifications) retains receipt
and actual job verification for tracked cloud readiness.

## Original choice

## Q4: Cloud validation start proof

**Question:** Which run may confirm that full validation started when a tracked cloud PR becomes ready? (FR-003, FR-004, FR-006)

Why it matters: A run triggered directly by the ready event can prevent the cloud handoff from requesting its own run, yet leave the status saying validation hasn't been confirmed.

**Recommended:** Option A — Keep the existing handoff guarantee and avoid duplicate runs.

| Option | Description |
| --- | --- |
| A | Keep the reserved dispatch and verify its receipt and actual jobs. Avoid a competing ready-event run for tracked PRs. |
| B | Also accept a verified ready-event run before any reservation. This changes the receipt-only rule for tracked PRs. |

For a tracked cloud PR, the handoff reserves one CI request. Its receipt
identifies the exact run GitHub started processing. Today, [the handoff
contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/7b08f8eadad4dd903af57c8efa01c24ffda35a71/specs/182-promote-cloud-drafts/spec.md#L228-L240)
requires that receipt. [The existing test](https://github.com/PerfectThymeTech/agentic-engineering/blob/7b08f8eadad4dd903af57c8efa01c24ffda35a71/tooling/tests/test_readiness.py#L1186-L1200)
shows that a post-ready PR run prevents another request but cannot confirm a start.

This choice concerns **start evidence only**, for both manual and automatic
readiness. Either way, verify the exact PR, readiness event, revision, tested
tree and base, current attempt and actual jobs. Never replace a lost receipt
or repeat an uncertain request. All PRs still need fresh full validation,
even without a push. A start is not a passing result.

Depends on: none. Covers: [FR-003, FR-004, FR-006](spec.md#functional-requirements)
and [SC-003](spec.md#measurable-outcomes).

## Blocked

None.

## Settled

[@marvinbuss answered P179a](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826263944)
for `b0da223`. The [original choices and answers](https://github.com/PerfectThymeTech/agentic-engineering/blob/7b08f8eadad4dd903af57c8efa01c24ffda35a71/specs/179-validation-tiers/questions.md)
remain applicable: the draft scope, shipped template and status layout are
unchanged by the question about confirming a start.

- Q1: A — Narrow Project checks only (FR-001/004/009, SC-001).
- Q2: A — Test shipped template behavior (FR-005, SC-001/003).
- Q3: A — Summary first, expandable check details (FR-007/008, SC-004).

<!-- Frozen presentation. The headings, prompts, option tables, recommendations,
scope, premises, consequences and linked requirements above are part of this record.
{
  "presentation": {
    "gate": "clarify",
    "revision": "7b08f8eadad4dd903af57c8efa01c24ffda35a71",
    "presentation_id": "P179b",
    "ready_ids": ["Q4"],
    "prior_ids": ["P179a"]
  },
  "presented": {
    "Q1": {"gate":"clarify","revision":"7b08f8eadad4dd903af57c8efa01c24ffda35a71","presentation_id":"P179b","status":"settled"},
    "Q2": {"gate":"clarify","revision":"7b08f8eadad4dd903af57c8efa01c24ffda35a71","presentation_id":"P179b","status":"settled"},
    "Q3": {"gate":"clarify","revision":"7b08f8eadad4dd903af57c8efa01c24ffda35a71","presentation_id":"P179b","status":"settled"},
    "Q4": {"gate":"clarify","revision":"7b08f8eadad4dd903af57c8efa01c24ffda35a71","presentation_id":"P179b","status":"ready"}
  }
}
-->
