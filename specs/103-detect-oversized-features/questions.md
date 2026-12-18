---
feature: 103-detect-oversized-features
gate: clarify
round: 1
status: open
presentation_id: P103a
---

# Open questions: clarify round 1

**P103a** · Reply on [PR #248](https://github.com/PerfectThymeTech/agentic-engineering/pull/248)
or in live chat with this ID and any named choices. For example, to select
all recommendations: `@copilot P103a Q1: A, Q2: A, Q3: A`. You can use `yes`
or `recommended` for an individual choice. Omitted questions stay open.

## Ready

## Q1: Split handoff

**Question:** After a maintainer chooses to split, what should happen to the original draft pull request? (FR-007)

Why it matters: Merging one slice could close an issue that still describes the whole feature.

**Recommended:** Option A - The original issue keeps its full scope and no partial delivery closes it.

| Option | Description |
| --- | --- |
| A | Stop with a versioned proposal. A maintainer opens all slices separately and closes the draft without merging. |
| B | Ask the maintainer to narrow the original issue and draft to one slice, repeat its design gates and open the others separately. |
| Short | Another answer in five words or fewer. |

Depends on: none. Covers: [FR-007–008](https://github.com/PerfectThymeTech/agentic-engineering/blob/427ed305ca6a302879af397c70c88d030620ca16/specs/103-detect-oversized-features/spec.md#L141-L148).
Scope: Original draft after a split. Premise: People create and assign issues; no roadmap PR.
Consequence: Determines whether this branch stops or is replanned.

## Q2: Proposal layout

**Question:** How should the proposal show which issues can proceed together and who covers each acceptance criterion? (FR-004)

Why it matters: A reviewer needs to see where the pieces fit before choosing to split.

**Recommended:** Option A - Side-by-side rows make missing owners and blocked work easier to spot.

| Option | Description |
| --- | --- |
| A | Lead with counts and choices, then one table of slices, dependencies, criteria and checks grouped by parallel work. |
| B | Lead with counts and choices, then copy-ready issue descriptions in dependency order with parallel peers and coverage named in each. |
| Short | Another answer in five words or fewer. |

Depends on: none. Covers: [FR-003–005](https://github.com/PerfectThymeTech/agentic-engineering/blob/427ed305ca6a302879af397c70c88d030620ca16/specs/103-detect-oversized-features/spec.md#L123-L134).
Scope: Reading the size finding. Premise: One shared parent reference and complete coverage.
Consequence: Sets what reviewers can compare at a glance.

## Q3: Count-only revisions

**Question:** If a revised plan is still oversized but only the counts change, when should the maintainer be asked again? (FR-006)

Why it matters: Moving from 41 to 42 tasks is different from also growing a phase from 15 to 16 tasks.

**Recommended:** Option A - This distinguishes a new kind of review risk from ordinary edits.

| Option | Description |
| --- | --- |
| A | Ask again only when an additional limit is exceeded. |
| B | Never for counts alone; update the figures and retain the answer. |
| Short | Another answer in five words or fewer. |

Depends on: none. Covers: [FR-006](https://github.com/PerfectThymeTech/agentic-engineering/blob/427ed305ca6a302879af397c70c88d030620ca16/specs/103-detect-oversized-features/spec.md#L135-L140).
Scope: A verified decision on a still-oversized plan. Premise: Scope, dependencies, coverage and proposed split are unchanged.
Consequence: Determines whether a new threshold crossing reopens the choice.

## Blocked

None.

## Settled

None. No prior decisions or replies for this feature.

## Frozen presentation

Each heading gives the decision label. Each choice belongs to
`103-detect-oversized-features` and starts with empty prerequisites, findings
and evidence. The options above are frozen for this presentation.

```json
{
  "presentation": {
    "gate": "clarify",
    "revision": "427ed305ca6a302879af397c70c88d030620ca16",
    "presentation_id": "P103a",
    "ready_ids": ["Q1", "Q2", "Q3"],
    "prior_ids": []
  },
  "presented": {
    "Q1": {"gate": "clarify", "revision": "427ed305ca6a302879af397c70c88d030620ca16", "presentation_id": "P103a", "status": "ready"},
    "Q2": {"gate": "clarify", "revision": "427ed305ca6a302879af397c70c88d030620ca16", "presentation_id": "P103a", "status": "ready"},
    "Q3": {"gate": "clarify", "revision": "427ed305ca6a302879af397c70c88d030620ca16", "presentation_id": "P103a", "status": "ready"}
  }
}
```
