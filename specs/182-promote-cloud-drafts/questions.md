---
feature: 182-promote-cloud-drafts
gate: analyze
round: 1
status: open
---

# Open questions: analysis pass 1

The [clarification answers](spec.md#clarifications) are recorded. These
are **new** questions about the design at `5236267`. Reply once on
[PR #225](https://github.com/PerfectThymeTech/agentic-engineering/pull/225),
for example `@copilot Q1: A, Q2: A, Q3: A, Q4: A` for all recommendations.
You may instead give a short resolution (up to ten words per question).
All four findings need fixes. Answers authorize revisions and another
analysis pass, not implementation, activation or merge.

## Q1: A push or hold during the ready operation

**Question:** How should we handle a push or hold that arrives after the final check but before GitHub finishes marking the PR ready? (I1, HIGH)

Why it matters: SC-002 promises no stale promotion, but GitHub cannot make the write conditional on an unchanged head or hold history.

**Recommended:** Option A - Distinguish changes visible before the call from changes discovered afterwards. Stop on a mismatch without claiming the new revision was verified or reversing a person's decision.

See [research](research.md#authority-and-write-uncertainty), FR-003/004,
SC-002 and [contract steps 2–3](contracts/readiness.md#current-revision-proof-and-write).

| Option | Description |
| --- | --- |
| A | Clarify SC-002, contract and T004/T005: block all detected pre-write changes. On an in-flight conflict show actual state and alert the maintainer; no retry, automatic reversal or downstream dispatch for the disputed revision. Keep all human-return holds binding. |
| B | Retain an absolute no-race requirement. Limit automatic eligibility to providers with a conditional ready write; document that this GitHub interface remains manual until supported. |

## Q2: Lost attempt record

**Question:** How should we distinguish a first attempt from a deleted or missing bot record after an earlier attempt? (U1, HIGH)

Why it matters: T006 stores the attempt and notice in one editable comment. If it disappears, another sweep could repeat a refusal or send another notice.

**Recommended:** Option A - Keep an independent trace of initialization in GitHub's label history so a missing receipt stops automation instead of resetting its budget.

See [state model](data-model.md#transitions), FR-006 and `ci_recovery_github.py:586–614` for the existing missing-record guard.

| Option | Description |
| --- | --- |
| A | Update the model, contract and T001/T006 to reserve with a separate bot tracking label before comment creation. Verify history and record ownership; missing or conflicting records require manual recovery. Do not reuse the human hold label. |
| B | Use prior trusted sweep-run records instead of a label, and stop for manual verification whenever complete prior attempt history cannot be established. Update the contract and replay tests in T006. |

## Q3: Full validation for the right handoff

**Question:** How should the sweep prove a full CI run belongs to this particular departure from draft? (U2, HIGH)

Why it matters: The existing CI dispatch checks one open PR at the SHA, not the ready event. A concurrent manual dispatch or another draft round can share that SHA.

**Recommended:** Option A - Bind the dispatch to a verified run ID and confirm the actual revision, round, attempt and jobs. If the association cannot be proven, show recovery instead of guessing.

See FR-007/008, `ci.yml:124–141`, [handoff contract](contracts/readiness.md#handoff-and-output) and T008/T009.

| Option | Description |
| --- | --- |
| A | Require a GitHub dispatch receipt identifying the run for this reservation, with independent readback. Test lost receipts and competing same-SHA runs in T009; never redispatch an uncertain request. |
| B | Extend the existing CI dispatch contract with optional, validated PR, head and ready-event identifiers. Pair workflow and caller tests in T009; preserve unrelated callers and verify actual jobs. |

## Q4: Traceability of state constraints

**Question:** How should the tasks identify the exact fields whose values must be checked? (C1, HIGH)

Why it matters: The model groups fields in prose, and shorthand like “Draft round.event ID” does not distinguish PR creation from the latest conversion. A test can check the wrong round.

**Recommended:** Option A - Give constrained fields stable names in the model and cite each one in the task that enforces it.

See [model rows 5–11](data-model.md#readiness-state) and [tasks](tasks.md)
T002 (candidate and authority), T003 (provider, head and attempt), T005
(round identity and holds), T006 (reservation key and result), T008/T009
(ready event and start evidence). The task-generation rule requires exact
`data-model.md` and `Entity.field` references, not inferred aliases.

| Option | Description |
| --- | --- |
| A | Add explicit field names and invariants to the model, then cite them inline in the implementing tasks without changing task IDs. |
| B | Define named compound keys and constrained values in the model, then link each task to its exact key and value fields. Keep the same checks. |
