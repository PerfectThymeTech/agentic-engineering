---
feature: 252-authorize-bounded-repairs
gate: clarify
round: 1
status: open
presentation_id: P7ea67936
revision: 641af4af934de4276d8068f94a84a2f430640171
---

# Repair decisions for #252 · P7ea67936

Reply in the live session with `P7ea67936 Q1: <letter>, Q2: <letter>, Q3: <letter>`.
Name any or all choices; omitted ones stay open. A named `yes` accepts that
recommendation. In a future PR comment, prefix the reply with `@copilot`.
These choices define the feature; they authorize no repair or implementation.

## Ready

## Q1: How to authorize a repair

**Question:** Must the maintainer reply to the current repair question, or can a direct instruction on the pull request also count? (FR-003)

Why it matters: An existing instruction might be precise but predate the question.

**Recommended:** Option A - A named reply makes the limits visible before anyone grants permission.

| Option | Description |
| --- | --- |
| A | Require a reply naming the current question and selected defects. |
| B | Also accept a direct instruction that independently identifies the same PR, exact revision, defects, limits and required checks. |
| Short | Give another rule in five words or fewer. |

Scope: Repair authorization. Premise: Both options require verified human authority and current evidence.
Consequence: Determines whether an earlier instruction needs confirmation.
Depends on: none. Covers: [FR-002 and FR-003](spec.md#functional-requirements).

## Q2: What the reader sees first

**Question:** How should the pull request status show the next repair action and the blockers that still prevent completion or merge? (FR-008)

Why it matters: Readers must not mistake permission to fix a defect for permission to ship.

**Recommended:** Option A - Separate rows show both facts without expanding details on a phone.

| Option | Description |
| --- | --- |
| A | Show the actor, repair action and revision in Next, with a separate Blockers row and evidence links in details. |
| B | Keep one Next row with the actor, repair action, revision and a short blocker summary; expand details for each blocker and link. |
| Short | Give another layout in five words or fewer. |

Scope: Existing PR status. Premise: The action and remaining blockers must both be visible at a glance.
Consequence: Defines the summary layout and which details readers expand.
Depends on: none. Covers: [FR-008](spec.md#functional-requirements) and [SC-001](spec.md#measurable-outcomes).

## Q3: Resuming after interruption

**Question:** If a session stops before any repair is published, may the same verified writer resume without another human reply? (FR-006)

Why it matters: Restarting can save a decision, but only if no other work intervened.

**Recommended:** Option A - Recheck the original grant and all inputs rather than asking twice for identical work.

| Option | Description |
| --- | --- |
| A | Resume only after proving the same sole writer, unused grant, unchanged inputs and scope, and no uncertain or partial publication. |
| B | Require a new human decision after every interrupted session, even if all checks still hold. |
| Short | Give another rule in five words or fewer. |

Scope: Unused authorization after a stop. Premise: No option permits replay on a changed head or bypasses limits.
Consequence: Determines when a new decision is mandatory after restart.
Depends on: none. Covers: [FR-004 and FR-006](spec.md#functional-requirements) and [SC-003](spec.md#measurable-outcomes).

## Blocked

None.

## Settled

None. [Issue #252](https://github.com/PerfectThymeTech/agentic-engineering/issues/252)
requires explicit human direction, exclusive ownership and visible blockers.
It does not settle the reply format, layout or interruption policy.

<details>
<summary>Frozen presentation for this round</summary>

```json
{"gate":"clarify","revision":"641af4af934de4276d8068f94a84a2f430640171","presentation_id":"P7ea67936","ready_ids":["Q1","Q2","Q3"],"prior_ids":[]}
```

The three ready sections above are the original choices, including all
options and recommendations. Each uses its heading as the decision label,
the common feature, revision, gate and presentation ID above, status `ready`,
and empty prerequisites, findings and prior evidence. No earlier rounds.

</details>
