---
feature: 238-recheck-draft-readiness
gate: clarify
round: 1
status: open
presentation_id: P7M4K
---

# Open questions: clarify round 1

**P7M4K** · Reply on [PR #246](https://github.com/PerfectThymeTech/agentic-engineering/pull/246)
with `@copilot P7M4K Q1: A, Q2: A` to accept both recommendations.
Change either letter, use `yes` for a recommendation or give a short answer
of at most five words per question. Omitted questions stay open.

## Ready

## Q1: Changed gate source guidance

**Question:** What should maintainers see first in the existing notice and PR status when gate scripts differ? (FR-004)

Why it matters: The manual recheck groups mandatory checks and workflow sources together.

**Recommended:** Option A — Keep the current compact guidance. It matches the manual recheck and keeps the fix focused on timing.

| Option | Description |
| --- | --- |
| A | Keep the compact state, revision and maintainer action with the existing combined reason. |
| B | Keep the same summary but add a separate line naming changed gate scripts when verified. |
| Short | Another layout in five words or fewer. |

Depends on: none. Covers [FR-004](spec.md#functional-requirements) and
[SC-001](spec.md#measurable-outcomes). This determines whether both summaries
must distinguish a verified gate script difference. Neither choice permits
automatic promotion of that draft.

## Q2: Maximum targeted coverage

**Question:** How long should the targeted check watch for the author to finish before leaving the draft to normal recovery? (FR-002)

Why it matters: The reported gap was ten seconds and scheduled recovery can be delayed.

**Recommended:** Option A — Five minutes covers the observed race and matches the existing continuation wait without relying on it.

| Option | Description |
| --- | --- |
| A | Up to five minutes. |
| B | Up to one minute. |
| C | Up to ten minutes. |
| Short | Another finite duration in five words or fewer. |

Depends on: none. Covers [FR-002](spec.md#functional-requirements) and
[SC-004](spec.md#measurable-outcomes). The limit applies once per tracked
draft revision, draft round and author session, starting when targeted
monitoring begins. Longer coverage catches more late finishes but consumes
more runner time. Stop waiting as soon as inactivity is confirmed.

## Blocked

None.

## Settled

None. No prior answers, findings or accepted decisions.

## Presentation record

[Original specification](https://github.com/PerfectThymeTech/agentic-engineering/blob/053b60f9e59685687b32cdeb52a40a81c3573cf1/specs/238-recheck-draft-readiness/spec.md)
· [Reported timeline](https://github.com/PerfectThymeTech/agentic-engineering/issues/238)
· [Existing continuation limit](https://github.com/PerfectThymeTech/agentic-engineering/blob/332def3d0abc6ca9b5dc65502214f13660e79b31/tooling/ci/continuation_wait.py#L15-L18)

```json
{
  "feature": "238-recheck-draft-readiness",
  "presentation": {
    "gate": "clarify",
    "revision": "053b60f9e59685687b32cdeb52a40a81c3573cf1",
    "presentation_id": "P7M4K",
    "ready_ids": ["Q1", "Q2"],
    "prior_ids": []
  },
  "presented": {
    "Q1": {"gate":"clarify","revision":"053b60f9e59685687b32cdeb52a40a81c3573cf1","presentation_id":"P7M4K","status":"ready"},
    "Q2": {"gate":"clarify","revision":"053b60f9e59685687b32cdeb52a40a81c3573cf1","presentation_id":"P7M4K","status":"ready"}
  }
}
```
