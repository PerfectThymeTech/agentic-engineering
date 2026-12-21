---
feature: 253-recover-grouped-claims
gate: clarify
round: 2
status: answered
presentation_id: P5b00fdcb
---

# Open questions: clarify round 2

**Presentation P5b00fdcb**. In the live session, name your choices in one
reply, for example `P5b00fdcb Q3: A, Q4: A`. Omitted items stay open.
`yes` accepts the named recommendation. These are not implementation approval.

## Ready

## Q3: Recovery after unrelated changes

**Question:** If the PR, the original response or its author's access changes after a round failed without publishing, may the sweep still offer a fresh decision? (FR-005, User Story 3)

Why it matters: Blocking on every change is cautious, but a routine push while waiting would leave the index stuck until a maintainer resets it.

**Recommended:** Option A. Changes by others are not effects of this claim, and the spent response can never be reused; blocking on them recreates the stuck index.

| Option | Description |
| --- | --- |
| A | Yes; the fresh index shows the current findings. |
| B | Only if the head and selected threads are unchanged. |
| C | No; any change waits for a maintainer reset. |
| Short | Another rule in five words or fewer. |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements), [User Story 3, scenario 2](spec.md#user-story-3---request-a-fresh-decision-safely-priority-p1).
Premises: this claim provably published nothing and no writer is active.
Every other FR-005 condition still applies. A refreshes against the current
state; B and C leave more claims for a maintainer reset. No option permits
replay, retry or unlocking.

## Q4: Manual reset path

**Question:** When the sweep cannot prove a failed claim is safe to retire, what reset should the status tell a maintainer to use? (FR-004, FR-006, FR-007)

Why it matters: While hosted histories disagree (#241), claims like #224's stay blocked, so maintainers need a safe way out that never replays the old response.

**Recommended:** Option A. In an offline check, a deleted index made preparation and publication refuse the old claim, and the next sweep posted a new code. It needs no new command or authority.

| Option | Description |
| --- | --- |
| A | Delete the decision index; the next sweep posts a fresh one. |
| B | Add a maintainer command that retires the claim. |
| C | No reset; wait until the evidence is restored. |
| Short | Another reset in five words or fewer. |

Depends on: none. Covers: [FR-004, FR-006 and FR-007](spec.md#functional-requirements), [Assumptions](spec.md#assumptions).
Premise: a maintainer with write access first confirms that the round
ended without publishing. Replies already posted to threads remain the
record of completed work. A reuses existing behavior; B adds a command and
an authority path; C may block indefinitely.

## Blocked

None.

## Settled

### Answers P5b00fdcb

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Clarify round 2 · presentation P5b00fdcb (spec revision edc7b60)":
`q3=A, q4=A`. It matches the frozen presentation below (ready Q3 and Q4).
Reconciliation settled both with no reply issues.

- Q3: A. Yes; the fresh index shows the current findings. Covers FR-005, User Story 3.
- Q4: A. Delete the decision index; the next sweep posts a fresh one. Covers FR-004, FR-006, FR-007.

Q1 and Q2 were answered in round 1 and verified unchanged at revision
`edc7b60`. Both are integrated into the spec.
### Answers P5250f46e

Live session reply by `marvinbuss` on 2026-12-21 at 09:53 CET, verbatim:
`P5250f46e Q1: A, Q2: A`. It matches the frozen presentation below
(revision `f38b8dc`, ready Q1 and Q2). Reconciliation settled both with no
reply issues.

- Q1: A. The next eligible routine or targeted sweep. Covers FR-005, FR-006, SC-003.
- Q2: A. One line: stage, reason, next actor and action. Covers FR-003, FR-004, SC-002.

[Issue #253](https://github.com/PerfectThymeTech/agentic-engineering/issues/253)
describes the bug, not a human answer.

### Frozen presentation P5250f46e

```json
{
  "presentation": {"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "Q1": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}},
  "Q2": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}}
}
```

### Frozen presentation P5b00fdcb

```json
{
  "presentation": {"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","ready_ids":["Q3","Q4"],"prior_ids":["P5250f46e"]},
  "Q1": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"settled"}},
  "Q2": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"settled"}},
  "Q3": {"presented":{"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","status":"ready"}},
  "Q4": {"presented":{"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","status":"ready"}}
}
```
