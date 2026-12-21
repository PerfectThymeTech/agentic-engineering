---
feature: 252-authorize-bounded-repairs
gate: analyze
round: 1
status: answered
presentation_id: Pcf96016d
revision: 9de69a25cf1982c653600fbcf8fa5acb12cd1762
---

# Repair design review for #252 · Pcf96016d

Answered by @marvinbuss in the [live session](research.md#analysis-decisions):
`Pcf96016d Q4: A, Q5: A`. Both fixes are applied in the design; a fresh
analysis pass verifies them. This is not implementation approval.

### Analysis scan

```json
{"revision":"9de69a25cf1982c653600fbcf8fa5acb12cd1762","pass":1,"finding_ids":["U1","I1"]}
```

## Frozen analysis round 1

## Q4: Proving the writer can safely publish

**Question:** How should the agent prove it can publish only to the authorized revision before it edits anything? (U1, HIGH)

Why it matters: A last-minute read cannot prevent another push between the read and publication.

**Recommended:** Option A - Prove the existing route works before editing; never rely on an unverified write guarantee.

| Option | Description |
| --- | --- |
| A | Add an early capability check to the plan, contract and T006-T007. Require evidence of native writer identity and rejection of a changed head, including a race test. Stop before edits if either is missing. |
| B | Require a separate read-only capability study before finalizing the plan. Keep repair writes disabled until a supported path is demonstrated. |
| Short | Give another safe resolution in ten words or fewer. |

Scope: T006, T007 and T010. Premise: Cloud publication uses `report_progress`; its expected-head behavior is not established by the repository.
Consequence: Determines when and how to prove a usable, race-safe publication path.
Depends on: none. Covers: [FR-004, FR-005 and FR-006](spec.md#functional-requirements).

U1 (HIGH, underspecification), [contract lines 53-73](contracts/repair.md#recheck-before-every-write-on-resume-and-immediately-before-publication):
the contract requires an expected-head guard at publication but the plan
does not establish a supported native path before work starts. The
[cloud push rule](../../.github/copilot-instructions.md) specifies the
channel, not this guarantee. A simulated success alone cannot establish it.

## Q5: Replacing conflicting decisions

**Question:** When two replies conflict, where must the maintainer identify the decisions being replaced? (I1, HIGH)

Why it matters: Neither allowed reply format currently has a place to name a prior decision.

**Recommended:** Option A - Keep the normal reply short and bind it to a new question listing every conflicting decision.

| Option | Description |
| --- | --- |
| A | Update the contract and T005 so a fresh question names every conflicting reply and explicitly states that answering replaces them. Require a new named answer to that question. |
| B | Update the contract and T005 to require a fresh question and a reply with an explicit supersedes list naming every conflicting reply ID. |
| Short | Give another safe resolution in ten words or fewer. |

Scope: T004, T005 and T010. Premise: A conflict blocks repair; the newest reply cannot win by timing alone.
Consequence: Determines the exact replacement syntax and its rejection tests.
Depends on: none. Covers: [FR-002, FR-003 and FR-006](spec.md#functional-requirements).

I1 (HIGH, inconsistency), [contract lines 30-43](contracts/repair.md#decide-on-the-current-pr):
the replacement rule needs a prior decision reference but the grammar
accepts only a question and selected defects or a refusal. Both options
require rejecting partial references, stale questions and new conflicts.

## Blocked

None.

## Settled

- Q4: A (U1) and Q5: A (I1), @marvinbuss, [live reply](research.md#analysis-decisions)
  on design revision `9de69a25cf1982c653600fbcf8fa5acb12cd1762`. Applied to
  [the contract](contracts/repair.md), [data model](data-model.md), [plan](plan.md),
  [quickstart](quickstart.md) and the affected tasks.

### Frozen clarification round 1

The [original live reply](spec.md#session-2026-12-21) from @marvinbuss
answered `P7ea67936 Q1: A, Q2: A, Q3: A` for specification
`641af4af934de4276d8068f94a84a2f430640171`. The initial options and
answered record are in `questions.md` at `1e3c3fdd076b9c2241b096d6a258c606e7e582b2`
and `a3fed6babdab40a603769d16777c6771b008d00d`, respectively. Named
replies, separate status rows and revalidation of an unused grant still
apply. They do not determine the publication capability or conflict syntax.

<details>
<summary>Analysis coverage and frozen presentation</summary>

| Requirement | Tasks |
| --- | --- |
| FR-001 | T001, T004, T010 |
| FR-002 | T002, T004, T009, T010 |
| FR-003 | T005, T010 |
| FR-004 | T003, T006, T010 |
| FR-005 | T007, T010 |
| FR-006 | T005, T006, T007, T010 |
| FR-007 | T002, T003, T008, T010 |
| FR-008 | T009, T010, T011 |
| SC-001 | T001, T004, T009, T011 |
| SC-002 | T005, T007, T010, T011 |
| SC-003 | T003, T005-T007, T010, T011 |
| SC-004 | T002, T008, T010, T011 |

All 12 requirements and outcomes mapped. All 11 [logical fields](data-model.md#contract-fields)
are cited by T002 (ledger), T004 (obligation and question), T005 (decision),
T006 (writer) and T007 (result), without conflicting constraints. No
unmapped tasks, duplicate requirements, constitutional conflicts or critical
findings. One underspecified capability and one inconsistent reply rule.
11 tasks, 3 story phases, largest 2 tasks (phases 2-6); no size limit exceeded.

```json
{"gate":"analyze","revision":"9de69a25cf1982c653600fbcf8fa5acb12cd1762","presentation_id":"Pcf96016d","ready_ids":["Q4","Q5"],"prior_ids":["P7ea67936"]}
```

The two ready sections above are the frozen options and recommendations.
Each uses its heading as the decision label, the shared feature, gate,
revision and presentation ID, status `ready`, and no prior evidence or
prerequisites. Each finding uses the stated location and source at the
scan revision. No prior reply resolved either finding.

</details>
