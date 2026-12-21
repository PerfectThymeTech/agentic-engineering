---
feature: 260-ready-bug-drafts
gate: analyze
round: 1
status: answered
presentation_id: P260-a1
---

# Open questions: analyze round 1

**Presentation ID: `P260-a1`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P260-a1 Q4: A, Q5: yes`. Include the presentation ID
  `P260-a1`.
- **In a live agent session**, answer in chat when the agent asks.

Name either or both of Q4 and Q5 in one reply. Omitted items stay open.
`Q5: yes` or `Q5: recommended` accepts that recommendation. A short answer
can have up to ten words. Write `accept Q5: <reason>` to accept the MEDIUM
finding as a known risk. Implementation approval is asked separately after
a clean pass.

Analysis pass 1 read the [spec](spec.md), [plan](plan.md),
[tasks](tasks.md), [data model](data-model.md) and
[contract](contracts/readiness-eligibility.md) at revision `714804b`.
Review size is within limits (4 tasks, 2 story phases, largest phase 1 task).
No constitution conflicts were found. Clarify round 1 (`P260-c1`) is recorded in the
[spec's clarifications](spec.md#clarifications).

### Analysis scan

```json
{"revision": "714804b5cd443e79ab4967ba3276d1c1c04b1582", "pass": 1, "finding_ids": ["C1", "C2"]}
```

Frozen presentation record (the agent reloads it to apply replies):

```json
{"gate": "analyze", "revision": "714804b5cd443e79ab4967ba3276d1c1c04b1582", "presentation_id": "P260-a1", "ready_ids": ["Q4", "Q5"], "prior_ids": ["P260-c1"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| C1 | Coverage | HIGH | tasks.md T002; data-model.md `Closing issue request type.labels` | No task cites the field's read rule, and no test covers the spec edge case that an unreadable or incomplete label read promotes nothing. |
| C2 | Coverage | MEDIUM | tasks.md T002; spec.md US1 scenarios 2–3 | T002 tests hold, return to draft and failing checks, but not an unanswered question, revoked approval, author activity or a ready bug PR's start tracking. |

## Ready

## Q4: Label-read coverage

**Question:** How should we resolve the uncited label read rule and the untested unreadable-labels edge case? (C1, HIGH)

Why it matters: The new eligibility rule must fail closed. Without a test, a
regression that treats a failed label read as "eligible" or "ineligible" would
go unnoticed.

**Recommended:** Option A: The test belongs with the change that introduces
the rule, in the same pushed commit, and needs no new task.

| Option | Description |
| --- | --- |
| A | In tasks.md T002, cite data-model.md `Closing issue request type.labels` and add a test that a failed or incomplete label read in `candidate()` and `sweep()` promotes nothing and publishes no `issue` notice |
| B | Add a new task T005 after T003 with the same citation and test |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C1 (HIGH), [spec edge cases](spec.md#edge-cases),
[data model](data-model.md#closing-issue-request-type-derived).
Scope, premises and consequences: Changes only tasks.md. No spec or plan
change, so no earlier gate reopens.

**Answer:** A, by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690) on 2026-12-21 (presentation `P260-a1`, revision `714804b`). Applied to tasks.md T002.

## Q5: Bug-draft parity coverage

**Question:** How should we resolve the incomplete coverage of User Story 1 scenarios 2 and 3 for bug drafts? (C2, MEDIUM)

Why it matters: FR-003 promises the same outcome for bug and feature drafts
in every state. Some states are only argued, not tested.

**Recommended:** Option A: The existing sweep fixtures already build these
states for features, so mirroring them for a bug issue is cheap and proves
parity directly.

| Option | Description |
| --- | --- |
| A | Extend tasks.md T002 so its sweep cases also cover an unanswered question, a revoked approval, author activity and an already-ready bug PR's review and validation start observation |
| B | Extend T002 with the ready bug PR's start observation only, and record in research.md that the ledger and activity checks run before the label rule |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C2 (MEDIUM),
[User Story 1](spec.md#user-story-1---ready-a-converged-bug-fix-priority-p1), FR-003.
Scope, premises and consequences: Changes only tasks.md (and research.md for
B). No earlier gate reopens.

**Answer:** A, by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690) on 2026-12-21 (presentation `P260-a1`, revision `714804b`). Applied to tasks.md T002.

## Blocked

None.

## Settled

- Q4 (C1, HIGH): A — T002 cites data-model.md `Closing issue request type.labels`
  and adds a failed or incomplete label-read test. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690), revision `714804b`.
- Q5 (C2, MEDIUM): A — T002 covers every User Story 1 scenario 2 state and the
  ready bug PR's start observation. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690), revision `714804b`.
- Clarify decisions Q1–Q3 (`P260-c1`) are settled in the [spec](spec.md#clarifications).

<details>
<summary>Decision record (data for the agent)</summary>

```json
[{"feature": "260-ready-bug-drafts", "id": "Q4", "question": "How should we cover the closing-issue label read rule and the unreadable-labels edge case?", "decision": "label-read-coverage", "scope": "T002", "premises": ["data-model.md Closing issue request type.labels has a read rule no task cites", "spec edge case: incomplete label read promotes nothing"], "consequences": "Untested fail-closed path for the new eligibility rule", "prerequisites": [], "options": {"A": "Cite the field in T002 and add a failed or incomplete label-read test", "B": "Add a separate task T005 for the label-read test and citation"}, "recommendation": "A", "rationale": "The test belongs with the rule that reads labels", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/714804b5cd443e79ab4967ba3276d1c1c04b1582/specs/260-ready-bug-drafts/spec.md#edge-cases", "https://github.com/PerfectThymeTech/agentic-engineering/blob/714804b5cd443e79ab4967ba3276d1c1c04b1582/specs/260-ready-bug-drafts/data-model.md#closing-issue-request-type-derived"], "findings": [{"revision": "714804b5cd443e79ab4967ba3276d1c1c04b1582", "pass": 1, "id": "C1", "severity": "HIGH", "location": "tasks.md:T002; data-model.md:11", "summary": "Closing issue request type.labels is uncited and the unreadable-labels edge case has no test", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/714804b5cd443e79ab4967ba3276d1c1c04b1582/specs/260-ready-bug-drafts/tasks.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q5", "question": "How should we cover all US1 acceptance states for bug drafts?", "decision": "us1-state-coverage", "scope": "T002", "premises": ["US1 AC2 lists question, approval and author activity states", "US1 AC3 covers ready bug PR start tracking", "T002 names only hold, return and failing checks"], "consequences": "Parity for some states is asserted only by reasoning", "prerequisites": [], "options": {"A": "Extend T002 to every AC2 state and AC3 start observation", "B": "Extend T002 to AC3 only; log label-independence of AC2 in research.md", "C": "Accept as a known risk"}, "recommendation": "A", "rationale": "Direct parity tests are cheap with the existing fixtures", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/714804b5cd443e79ab4967ba3276d1c1c04b1582/specs/260-ready-bug-drafts/spec.md#user-story-1---ready-a-converged-bug-fix-priority-p1"], "findings": [{"revision": "714804b5cd443e79ab4967ba3276d1c1c04b1582", "pass": 1, "id": "C2", "severity": "MEDIUM", "location": "tasks.md:T002; spec.md US1 AC2-AC3", "summary": "T002 omits some AC2 states and the AC3 ready start tracking", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/714804b5cd443e79ab4967ba3276d1c1c04b1582/specs/260-ready-bug-drafts/tasks.md"}], "evidence": []}]
```

</details>
