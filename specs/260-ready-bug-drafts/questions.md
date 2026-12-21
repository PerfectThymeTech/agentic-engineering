---
feature: 260-ready-bug-drafts
gate: clarify
round: 1
status: answered
presentation_id: P260-c1
---

# Open questions: clarify round 1

**Presentation ID: `P260-c1`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P260-c1 Q1: A, Q2: yes, Q3: B`. Include the
  presentation ID `P260-c1`.
- **In a live agent session**, answer in chat when the agent asks.

Name any or all of Q1–Q3 in one reply. Omitted items stay open. `Q2: yes` or
`Q2: recommended` accepts that recommendation. A short answer can have up to
five words. Write `defer Qn: <reason>` to defer a low-impact question.

These questions cover the three open markers in the
[specification](spec.md#functional-requirements) at revision `8c66db5`.

Frozen presentation record (the agent reloads it to apply replies):

```json
{"gate": "clarify", "revision": "8c66db57a4f0a027a44fa4b86d0684207cc79d6b", "presentation_id": "P260-c1", "ready_ids": ["Q1", "Q2", "Q3"], "prior_ids": []}
```

## Ready

## Q1: Eligible issue labels

**Question:** Which labels on the closing issue make a converged draft eligible for automatic readiness? (FR-001)

Why it matters: This decides which bug fixes leave draft without a click, and which issues the sweep must refuse.

**Recommended:** Option A: The feature and bug issue forms set these two
request-type labels. Bug issues keep `sdd:triage` when intake doesn't run, so
phase labels prove little. The approved, converged ledger is still required,
and both labels need triage access to change, so trust doesn't widen.

| Option | Description |
| --- | --- |
| A | `sdd:feature` or `bug`, never together with `assess:idea` |
| B | `sdd:feature`, or `bug` together with any `sdd:*` label, never with `assess:idea` |
| C | Any closing issue without `assess:idea`; rely on the approved ledger alone |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-001, FR-002 and FR-007](spec.md#functional-requirements).
Scope, premises and consequences: Applies to the candidate check and the sweep
alike. Request-type labels follow the [Labels table](../../docs/process.md#labels).
Ledger approval, convergence, holds and checks stay required. Decides the
labels of the regression fixtures.

**Answer:** A, by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408) on 2026-12-21 (presentation `P260-c1`, revision `2f0720b`).

## Q2: Which skipped drafts show a reason

**Question:** Which converged drafts that the sweep doesn't promote must show a reason in the sweep summary and the pull request status? (FR-004)

Why it matters: A draft without a reason looks like it's waiting on automation, which is how #247 and #251 stalled.

**Recommended:** Option A: It covers the root cause and also an SDD ledger
that closes an idea issue, which breaks the process and would otherwise stall
silently. Real assessment pull requests change only assessment files, have no
ledger and never reach this check, so they stay unchanged. Ledgers with
invalid issue linkage need more reads and can be a follow-up issue.

| Option | Description |
| --- | --- |
| A | Drafts skipped for an ineligible closing-issue type, including a ledger that closes an idea issue |
| B | Drafts skipped for an ineligible closing-issue type; a ledger that closes an idea issue stays silent, as today |
| C | Option A, plus converged ledgers rejected for invalid issue linkage (missing or wrong closing reference, issue number mismatch) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004, FR-006, SC-002 and SC-003](spec.md#functional-requirements).
Scope, premises and consequences: Closed, local, exempt, non-SDD and
unconverged pull requests stay silent under every option. Option A changes the
existing regression that expects silence for an idea-labelled closing issue.

**Answer:** A, by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408) on 2026-12-21 (presentation `P260-c1`, revision `2f0720b`).

## Q3: What the notice asks for

**Question:** What should the notice for a converged draft with an ineligible closing issue ask the maintainer to do? (FR-005)

Why it matters: The notice decides whether a maintainer fixes the cause once or promotes each such draft by hand.

**Recommended:** Option A: Correcting the issue type lets the next sweep
promote with every check, and the manual fallback stays available. The Copilot
author can't change issue labels, so the maintainer is the next actor.

| Option | Description |
| --- | --- |
| A | **Manual action required**: label the closing issue `bug` or `sdd:feature` so the next sweep rechecks, or verify prerequisites and select **Ready for review** |
| B | **Manual action required** with the standard text: verify prerequisites and holds, then select **Ready for review**; the reason names the issue type |
| C | **Waiting for evidence**, naming the author: fix the issue link or labels |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements).
Scope, premises and consequences: The same notice appears in the sweep summary
and at the front of the pull request status. An idea issue is never promoted,
whatever the answer.

**Answer:** A, by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408) on 2026-12-21 (presentation `P260-c1`, revision `2f0720b`).

## Blocked

None.

## Settled

- Q1, Q2 and Q3: Option A each, answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408) on
  2026-12-21 for presentation `P260-c1` at revision `2f0720b`. Integrated
  in [spec.md](spec.md#clarifications) (FR-001, FR-004, FR-005, FR-006,
  FR-008, SC-003 and edge cases).
