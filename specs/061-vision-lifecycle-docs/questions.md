---
feature: 061-vision-lifecycle-docs
gate: analyze
round: 2
status: answered
---

# Questions: analyze pass 2

Asked and answered in a live session with @marvinbuss on 2026-12-08. The
decisions are recorded in the spec's `## Clarifications` section, `plan.md`,
and `tasks.md`.

## Q1: SC-001 and captions

**Question:** How should we resolve the mismatch where the plan shows three FR-006 elements as captions and icons, while SC-001 only accepts nodes or labeled arrows? (I1, MEDIUM)

Why it matters: The SC-001 walk-through would fail on those elements even though the diagram shows them.

**Recommended:** Option A: Widen SC-001 to "a node, a labeled arrow, a caption, or a product icon", which keeps the diagram within SC-006's node limit.

| Option | Description |
| --- | --- |
| A | Widen SC-001 to node, labeled arrow, caption, or product icon |
| B | Keep SC-001; the plan turns the three elements into arrow labels or nodes |
| C | Accept as a known risk |

**Answer (@marvinbuss, live session 2026-12-08):** A

## Q2: Stale sections in vision.md

**Question:** How should we cover the "The technical process" and "What this repository provides" sections of `docs/vision.md`, which refer to the old numbered steps but no task updates them? (C1, MEDIUM)

Why it matters: Those sections would point to step numbers that no longer exist and contradict the two loops (FR-015).

**Recommended:** Option A: Extend T010 to rewrite both sections.

| Option | Description |
| --- | --- |
| A | Extend T010 to rewrite both sections |
| B | Add a new task T013 for those two sections |
| C | Accept as a known risk |

**Answer (@marvinbuss, live session 2026-12-08):** A

## Q3: Node definition

**Question:** What counts as a "node" for SC-006's limit of at most 15 nodes per diagram? (A1, LOW)

Why it matters: Without a definition, the 15-node check is open to interpretation.

**Recommended:** Option A: Only labeled stage boxes count; the legend, loop titles, captions, and decorative issue cards don't.

| Option | Description |
| --- | --- |
| A | Only labeled stage boxes count |
| B | Every drawn box counts, including issue cards and the legend |
| C | Accept as a known risk |

**Answer (@marvinbuss, live session 2026-12-08):** A