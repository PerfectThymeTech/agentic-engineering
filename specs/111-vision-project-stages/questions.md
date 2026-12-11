---
feature: 111-vision-project-stages
gate: clarify
round: 1
status: answered
---

# Questions: clarify round 1

Asked live on 2026-12-11 and answered by the user (relayed by the coordinating session). The answers are in the spec's `## Clarifications` section.

## Q1: Diagrams

**Question:** How should the diagrams show the four stages together with the two loops? (FR-004)

**Recommended:** Option A: a new stages diagram (Mermaid and SVG), with the #61 loop diagrams kept.

| Option | Description |
| --- | --- |
| A | New stages diagram (Mermaid and SVG); loop diagrams kept, footer text only |
| B | Extend the existing loop diagrams with a stage band; no new diagram |
| C | New stages diagram as SVG only; Mermaid loop diagram unchanged |

**Answer:** B

## Q2: Stage transitions

**Question:** Who decides that a project moves to the next stage? (FR-005)

**Recommended:** Option A: the technical user and the customer decide together against exit criteria.

| Option | Description |
| --- | --- |
| A | Technical user and customer decide together against exit criteria |
| B | The customer decides alone |
| C | The technical user decides; the customer is informed |

**Answer:** A

## Q3: Skipping or returning

**Question:** How should the vision treat a project that skips a stage or goes back to an earlier one? (FR-006)

**Recommended:** Option A: in order by default; a joint decision may skip or return; one dashed return arrow.

| Option | Description |
| --- | --- |
| A | In order by default; joint decision may skip or return; one dashed return arrow |
| B | Strictly in order; no skipping, no going back (text only) |
| C | Skip and return allowed, described in text only; no return arrow |

**Answer:** A, but skipping should not be possible.