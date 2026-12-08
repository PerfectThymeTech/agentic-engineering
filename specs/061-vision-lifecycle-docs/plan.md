# Implementation Plan: Vision and lifecycle documentation

**Spec**: [spec.md](spec.md) · **Issue**: #61

## Summary

Add `docs/vision.md` with the vision, the lifecycle processes, and the repository's role, plus a Mermaid lifecycle diagram and a hand-authored SVG detailed diagram with product icons. Link it from the README and `docs/process.md`. Documentation only (FR-008).

The 2026-12-08 revision (FR-012 to FR-015, SC-005, SC-006) replaces the one-way flow of the first implementation with **two connected, continuously running loops**: the customer lifecycle and the development cycle. Both diagrams and the document text are redone around those loops.

## Technical context

- Docs are Markdown under `docs/`; Mermaid diagrams already render on GitHub (`docs/diagrams/overview.md`).
- Baseline process: `docs/process.md` and `docs/diagrams/`.
- GitHub shows an SVG in Markdown as an image, so the SVG can't load external files or run scripts: icons are inlined as nested `<svg>` elements.
- Tests: none for prose. Existing `python3 -m unittest discover -s tooling/tests` must still pass; no code changes.

## Constitution check

No conflicts: specification first (I), humans gate (II), simplicity (VII). No code, workflows, or secrets are touched.

## Design

### Loop model (shared by both diagrams and the text)

Both diagrams use the same 11 nodes (SC-006 allows at most 15), so a reader can map one onto the other.

| Loop | Node | Meaning | Product icon (detailed diagram) |
| --- | --- | --- | --- |
| Customer lifecycle | Technical user (engineer) | Talks to the customer and asks questions | Person |
| Customer lifecycle | Customer or partner | Answers, gives feedback | Person |
| Customer lifecycle | Document the conversation | Transcript and notes | Meeting (Microsoft Teams) |
| Customer lifecycle | Microsoft Copilot or Cowork | Turns the record into actionable tasks, plans, and docs; picks up learnings from the development cycle | Copilot or Cowork spark |
| Customer lifecycle | Gaps and unclear details | Combined from both loops; open the next conversation | Question mark (new, original shape) |
| Development cycle | GitHub issues | One issue per actionable task; also carries feedback as issue and pull request comments | GitHub |
| Development cycle | Triage and assign | Issues triaged, ordered, and assigned to agents | GitHub |
| Development cycle | Spec to tasks | Specify, clarify, plan, tasks, with the human gates | GitHub Copilot |
| Development cycle | Implement and integrate | Implement, converge, checks, review, merge | GitHub Actions |
| Development cycle | Monitor and feedback | Progress followed and steered from any device; technical user and customer feedback drives adjustments | GitHub Mobile, VS Code or Copilot CLI |
| Development cycle | New gaps and unclear details | Found during implementation and integration, documented | Question mark |

Edges:

- **Customer lifecycle (loop)**: technical user → customer → document → Microsoft Copilot or Cowork → gaps and unclear details → technical user.
- **Development cycle (loop)**: GitHub issues → triage and assign → spec to tasks → implement and integrate → monitor and feedback → new gaps → GitHub issues (new or updated issues), with "many issues, in parallel or in sequence" shown inside the loop.
- **Customer to development (FR-014)**: Microsoft Copilot or Cowork → GitHub issues, labeled "actionable tasks; feedback as issue and PR comments" (clarify round 2, Q2).
- **Development to customer (FR-014)**: new gaps → Microsoft Copilot or Cowork ("learnings"), and monitor and feedback ↔ technical user ("progress, questions, feedback").

FR-006 coverage: "documented requirements guide development" and "the repository's support from architecture to production" are captions on the development cycle, not nodes; "integration of tools and services" is the product icons on each node (SC-001 counts nodes, labeled arrows, captions, and product icons).

### Artifacts

1. **`docs/vision.md`** keeps its sections, rewritten for the two loops (FR-015): the vision bullets in loop order, the Mermaid diagram, the detailed diagram with a text description and a stages table grouped by loop, the technical process, the repository's role, and icon credits. Naming is "Microsoft Copilot or Cowork" everywhere (clarify round 2, Q1).
2. **Mermaid diagram** embedded in `vision.md` (FR-004): `flowchart LR` with two subgraphs, "Customer lifecycle" and "Development cycle", side by side, using the 11 nodes and edges above. Only long-supported syntax (subgraphs, `-->`, `-.->`, `<-->`, edge labels), so GitHub's renderer draws it. Rejected: one long flow ending in delivery (FR-014 forbids it); the newer multi-process node shape for "many issues" (not certain to be supported by GitHub's Mermaid version, so a node label says it instead); a separate diagram file (the document should read on its own).
3. **Detailed diagram** `docs/diagrams/assets/lifecycle-detailed.svg`, rewritten by hand (FR-005, FR-006, FR-009, FR-011): two rings side by side, each drawn as a circle of arrowed arcs that run clockwise, with the loop name in the ring's center. The 11 nodes sit on the rings with their icons. Two bridges between the rings: an upper arrow from Microsoft Copilot or Cowork to GitHub issues and a lower arrow from new gaps to Microsoft Copilot or Cowork; a bottom arc links the technical user and monitor and feedback. Stacked issue cards in the development ring show many issues at once. Solid arrows are forward flow, dashed arrows are feedback, and a small legend says so. Rejected: an overview plus per-loop detail figures (clarify round 3); an infinity-shaped single path (it implies one sequence, not two loops that run on their own); PNG (not diff-reviewable); hot-linked icons (blocked in GitHub's image rendering).
4. **Icons** in `docs/diagrams/assets/icons/` (FR-010): reuse the existing files and their recorded sources and licenses. Add one original question-mark shape for the gap nodes, credited as drawn for this repository. No new third-party logos.
5. **Entry points** (FR-007): already linked from the README and `docs/process.md`; check that the link text still fits.
6. **Verification** (not committed): render the Mermaid block and the SVG to PNG locally and check by eye that each shows two connected cycles; parse the SVG as XML; count nodes (at most 15 per diagram); walk through the FR-006 and FR-012 to FR-014 checklist (SC-001).

## Risks

- Icon licensing: keep only icons whose source and license are already recorded, plus original shapes.
- The SVG must render on GitHub: use only inline shapes and text, no scripts, no external references.
- Mermaid layout with edges between subgraphs can cross; check the local render and adjust the edge order if the loops don't read as cycles.