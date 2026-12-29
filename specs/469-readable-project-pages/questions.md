---
feature: 469-readable-project-pages
gate: clarify
round: 1
status: open
presentation_id: P469a
---

# Open questions: clarify round 1

Answer both in one reply, for example `P469a Q1: A, Q2: A`.
The spec, plan and tasks are written on the recommended answers.

## Q1: The card before the upload

**Question:** When does Cowork show the card with the summary and the target folder? (FR-001)

Why it matters: today the target folder is named above every later card of a cycle, and a separate card appears only if the cycle had none. After Stop, the design, the review and the decisions still follow. So the summary on the Stop card is old when the upload starts.

**Recommended:** Option A: the person always decides with the current state in view, and the rule for all earlier cards goes away.

| Option | Description |
| --- | --- |
| A | Always, directly before the upload. After Stop, this is one more click |
| B | Only if there was no Stop or Continue card. One click less, but a person who chose Stop doesn't see the decisions before the upload |

Depends on: none. Covers: FR-001, FR-002.
Scope, premises and consequences: with B the rule about the target folder above earlier cards stays.

## Q2: A requirement without a part of the solution

**Question:** When is a mandatory requirement without a part of the solution a finding? (FR-012)

Why it matters: in a first conversation there is no solution yet. The check then reports nearly every mandatory requirement, and nobody can settle that. All four findings that were still open in the live test came from this check.

**Recommended:** Option A: before that, the finding says only that the design hasn't begun.

| Option | Description |
| --- | --- |
| A | Only once a solution exists: a decision point, a decision record or a component inside the solution |
| B | Always, as today, only with better words |

Depends on: none. Covers: FR-010, FR-012.
Scope, premises and consequences: with A the expected findings of the example `rich-context` change.
