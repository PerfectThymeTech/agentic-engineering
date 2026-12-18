---
feature: 173-lightweight-sdd
gate: clarify
round: 1
status: open
presentation_id: P173a
---

# Clarification round 1 · P173a

Reply on [PR #237](https://github.com/PerfectThymeTech/agentic-engineering/pull/237)
with `@copilot P173a Q1: B, Q2: A, Q3: A` to choose the recommendations,
or change any answer. Each named choice accepts a letter, `recommended`,
or a short answer of up to five words. Omitted choices stay open.

## Ready

## Q1: Repair source

**Question:** Which existing documents can prove what a lightweight repair must restore? (FR-001)

Why it matters: A bug report alone may describe a new expectation rather than a regression.

**Recommended:** Option B - A binding document can prove intent even when the behavior predates feature specs.

| Option | Description |
| --- | --- |
| A | Only a specific requirement in a previously approved feature spec. |
| B | An approved spec or a binding, versioned project contract or manual stating the exact behavior. |
| Short | Another rule in five words or fewer. |

Depends on: none. Covers: [FR-001, FR-002](spec.md#functional-requirements), [SC-001, SC-004](spec.md#measurable-outcomes).

**Internal repairs**: One unchanged behavior must be verifiable. Repairs without a qualifying source stay on the full path.

## Q2: High-risk triggers

**Question:** Which changes need rollout and recovery evidence beyond the standard design? (FR-004)

Why it matters: Even a small change can disrupt callers or cause permanent data loss.

**Recommended:** Option A - Focus extra evidence on potential harm without treating every compatible addition as a difficult rollout.

| Option | Description |
| --- | --- |
| A | Access, security or privacy boundary changes, breaking contracts, destructive data changes, or changes that cannot be safely reversed. |
| B | Everything in A plus every new or changed shared interface and every persistent data change, even if compatible and reversible. |
| Short | Another rule in five words or fewer. |

Depends on: none. Covers: [FR-003–FR-005](spec.md#functional-requirements), [SC-002, SC-003](spec.md#measurable-outcomes).

**Full-path risk classification**: All applicable design evidence remains required. These changes must demonstrate safe rollout and recovery before completion.

## Q3: Status layout

**Question:** Where should readers see the track, its reason and missing evidence in the current status view? (FR-006)

Why it matters: A reviewer needs to distinguish an allowed omission from a blocker at a glance.

**Recommended:** Option A - Reviewers can see why the track applies and what is missing without expanding details.

| Option | Description |
| --- | --- |
| A | Show the track, short reason and missing items (or none due) together in the summary; put supporting links in gate details. |
| B | Show the track and missing count in the summary; put the reason, item names and links in gate details. |
| Short | Another layout in five words or fewer. |

Depends on: none. Covers: [FR-006](spec.md#functional-requirements), [SC-002](spec.md#measurable-outcomes).

**Status reading order**: Keep the existing status view and next action. Determines what readers see before opening gate details.

## Blocked

None.

## Settled

None. [Issue #173](https://github.com/PerfectThymeTech/agentic-engineering/issues/173)
sets the scope; no prior answers or findings apply to this first round.

### Frozen presentation

The following presentation applies to each choice above, originally `ready`.
The headings are the decision labels. Findings and prior evidence are empty for each.

```json
{"gate":"clarify","revision":"3ce914351386d491f5b284d86bd62587d9660a64","presentation_id":"P173a","ready_ids":["Q1","Q2","Q3"],"prior_ids":[]}
```
