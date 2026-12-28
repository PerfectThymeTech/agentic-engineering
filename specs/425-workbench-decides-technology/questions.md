---
feature: 425-workbench-decides-technology
gate: analyze
round: 4
status: open
---

# Open question: approval

Design revision: `44bebd44ea58de362340edd54c85478da0f8435f`.

## Q15: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation? Approving also confirms these decisions from analyze: Q6: the shared list is part of the question bank file in the single-skill package (file limit); Q7: a replaced question keeps its status and points to the new one (backlog and rounds stay correct); Q8: an accepted comparison stays frozen, only the recommendation changes (keeps accepted records valid); Q9: the Workbench decides only technology decisions (no way around CP3); Q10: facts rule out first, then the weighted total decides, on a tie the simpler one (no contradiction); Q11: an objection in a first conversation is stored as the person's statement (no decision point yet); Q12: own task for the way from provisional to accepted; Q13: two existing hosting tests are converted; Q14: two test files learn the new example names.

Why it matters: implementation starts automatically once you approve.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them, or name a decision to overturn) |

# Clarify round 1 (answered, P425a)

Answered on 2026-12-29: `P425a Q1: A, Q2: A, Q3: B, Q4: A, Q5: B`. The
[ledger](gates.md) records who decided, and the [spec](spec.md#clarifications)
contains the answers. The presented options stay below unchanged.

Artifact revision: base `1b5be2eabfd177435fa602651f2e866d3fbcdaf0` with the uncommitted first version of
[spec.md](spec.md). No earlier presentations.

## Q1: Which decisions the Workbench makes

**Question:** Which decisions does the Workbench make itself? (FR-005, FR-011)

Why it matters: today a person selects one of three options for every decision point (CP3).

**Recommended:** Option A: the request is about technology, and rules or risks belong to people.

| Option | Description |
| --- | --- |
| A | Every technology decision. Other decisions, such as a rule or a risk, stay with a person (CP3) |
| B | Every decision point. CP3 disappears |
| C | Only when exactly one candidate fits. Otherwise a person selects |

Depends on: none. Covers: FR-005, FR-009, FR-011.
Scope, premises and consequences: with C, people would still be asked for a technology when two fit.

## Q2: A technology that a person names

**Question:** What happens when a person names a technology on their own? (FR-008)

Why it matters: it decides who has the last word when the facts point elsewhere.

**Recommended:** Option A: people stay in control, and the record shows honestly why the technology was chosen.

| Option | Description |
| --- | --- |
| A | It's their requirement and binds the decision. The Workbench says what follows from it, for example more upkeep |
| B | It's one fact among others. The Workbench can decide against it with a reason |

Depends on: none. Covers: FR-007, FR-008.
Scope, premises and consequences: an objection without a named technology is weighed in both cases, and the decision changes or stays with a reason.

## Q3: A first conversation with few facts

**Question:** Should the Workbench name a technology already in a first conversation, when most topics are still open? (FR-006)

Why it matters: the Workbench creates no options and no design while a project has few facts. Most live tests stay in this state, so without an exception people would see no decision there.

**Recommended:** Option B: it matches acceptance criterion 5 of the issue and stays honest, because the text says what is missing.

| Option | Description |
| --- | --- |
| A | No. It only says which facts are missing and what depends on them |
| B | Yes, as a provisional direction: a short text in the conversation and in the brief, with the missing facts. Still no options, no decision record and no target architecture |
| C | Yes, with three options and a decision point, as in a later cycle |

Depends on: none. Covers: FR-006.
Scope, premises and consequences: C would lift the rule against designs on thin evidence.

## Q4: How a decision looks

**Question:** How does the Workbench show a technology decision, and what should a reader see first? (FR-005, FR-006)

Why it matters: this text replaces the choice that people see today.

**Recommended:** Option A: it's readable in a narrow window and can be passed on as it is.

| Option | Description |
| --- | --- |
| A | One short block: the decision first, then why, the deciding facts and what would change it. A provisional one starts with "Provisional" and names the missing fact. The same text stands in the brief and on the decision page |
| B | A table of all candidates with the chosen one marked, and the reason below |
| C | One sentence in the conversation and a link to the decision page |

Depends on: none. Covers: FR-005, FR-006.
Scope, premises and consequences: the comparison of the three options stays on the decision page in every case.

## Q5: Diagram

**Question:** Does this change need a diagram? (documentation)

Why it matters: the process requires one unless a person says that it isn't needed.

**Recommended:** Option B: the change replaces one step in an existing flow, and a table explains it.

| Option | Description |
| --- | --- |
| A | Yes, a diagram of the way from facts to a decision |
| B | No |

Depends on: none. Covers: documentation evidence.
Scope, premises and consequences: none for the behavior.
