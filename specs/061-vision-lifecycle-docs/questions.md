---
feature: 061-vision-lifecycle-docs
gate: clarify
round: 3
status: answered
---

# Questions: clarify round 3

Asked and answered in a live session with @marvinbuss on 2026-12-08. Round 2
(Q1 product naming: B, Q2 feedback channel: A) is in this file's git history
and in the spec's `## Clarifications` section.

## Q1: Diagram size

**Question:** How large may each diagram be: one figure that shows both loops together, or an overview plus a separate detail figure per loop? (FR-004, FR-009, FR-014)

Why it matters: Showing all FR-006 and FR-012 to FR-014 elements in one figure risks clutter, and the spec had no readability limit to test against.

**Recommended:** Option A: One figure per diagram, at most about 15 nodes, both loops side by side. The whole cycle is visible at once; details go into the text.

| Option | Description |
| --- | --- |
| A | One figure per diagram (Mermaid and SVG), at most about 15 nodes, both loops side by side and connected |
| B | An overview figure with both loops, plus one detail figure per loop |
| C | No node limit; one figure with every element |

**Answer (@marvinbuss, live session 2026-12-08):** A