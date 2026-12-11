---
feature: 111-vision-project-stages
gate: analyze
round: 1
status: answered
---

# Questions: analyze pass 1

Asked live on 2026-12-11 and answered by the user (relayed by the coordinating session). The decisions are in the spec's `## Clarifications` section and in `plan.md`.

## Q1: Stage content (U1, MEDIUM)

**Question:** How should we resolve that each stage's content is defined only in plan.md, so the spec can't be used to check it?

| Option | Description |
| --- | --- |
| A | Move the stage table into spec.md (FR-002) |
| B | Keep it in plan.md; approval covers it |
| C | Accept as a known risk |

**Answer:** A

## Q2: Last stage's exit item (A1, LOW)

**Question:** How should SC-001 count the "moves on when" item for Production-grade system, which has no next stage?

| Option | Description |
| --- | --- |
| A | Counts when it states the stage continues and how it can return |
| B | Change SC-001 to 19 items |
| C | Accept as a known risk |

**Answer:** A

## Q3: Return arrow target (I1, LOW)

**Question:** Where should the single dashed return arrow point? (FR-006)

| Option | Description |
| --- | --- |
| A | One arrow spanning the band to Scoping, labeled "back to an earlier stage" |
| B | Keep the arrow to Architecture design; the text says it's an example |
| C | Accept as a known risk |

**Answer:** A