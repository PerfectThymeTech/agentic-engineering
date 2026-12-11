# Implementation Plan: Project stages in the vision

**Spec**: [spec.md](spec.md) · **Issue**: #111

## Summary

Extend `docs/vision.md` (feature #61) with four project stages, **Scoping → Architecture design → MVP → Production-grade system**. The two connected loops keep running in every stage, and the stages give them direction. Both existing loop diagrams gain a stage band (clarify round 1, Q1). Documentation only (FR-010).

## Technical context

- `docs/vision.md` has the Mermaid loop diagram (11 nodes, two subgraphs) and links `docs/diagrams/assets/lifecycle-detailed.svg` (1500×900, hand-written, inline icons, no external references).
- GitHub renders an SVG in Markdown as an image: no scripts and no external files.
- Tests: none for prose. `python3 -m unittest discover -s tooling/tests` must still pass.

## Constitution check

No conflicts. Specification first (I). Humans own decisions (II): stage transitions are a human decision (FR-005). Simplicity (VII): no new diagram, no tooling. No code, workflows, or secrets are touched.

## Design

### Stage model (shared by the text and both diagrams)

| Stage | Goal | Customer lifecycle focus | Development cycle focus | Main outputs | Moves on when |
| --- | --- | --- | --- | --- | --- |
| Scoping | Agree on the problem, the users, and what success means | Discovery conversations: goals, constraints, priorities | First issues: research spikes and questions, no product code | Scope statement, success criteria, prioritized backlog | Scope and success criteria are agreed and written down |
| Architecture design | Choose a solution shape that meets the constraints | Validate options and trade-offs with the customer | Architecture and proof-of-concept issues; decisions recorded | Architecture and decision records, proofs of concept | The architecture is accepted and the MVP scope is set |
| MVP | Prove value with real users, end to end | Demos and feedback on working software | Feature issues through the full SDD cycle; many in parallel | A working MVP and validated learnings | The MVP meets its success criteria, and the production requirements are known |
| Production-grade system | Run reliably at scale | Operations feedback, new needs, and the roadmap | Hardening, security, operations, and new features | A production system and operational runbooks | Continuous: new needs start new issues, or a return to an earlier stage |

Rules (FR-005, FR-006, FR-011):

- The technical user and the customer decide together, in the customer lifecycle, when a project moves on. They check the exit criteria with evidence from the development cycle (merged work, open gaps). Agents never advance a stage.
- Stages run in order and are never skipped. The same joint decision may return a project to an earlier stage when gaps show that its exit criteria no longer hold.
- One GitHub milestone per stage. Issues are filed into the current stage's milestone, so the current stage shows on GitHub web and Mobile. This is a recommended practice only; no tooling.

### Artifacts

1. **`docs/vision.md`**:
   - Intro: name the four stages.
   - New section `## Four project stages` after "The vision": the stage table above, how the stages relate to the loops, the transition, return, and milestone rules, and a stage-by-stage note on what each loop does (FR-001 to FR-003, FR-005, FR-006, FR-011).
   - Rename the loop-diagram heading to "Two connected loops across four stages".
   - Update the Mermaid diagram, the detailed-diagram alt text and description, and the "A path to production" bullet (FR-007, FR-008).
   - Rename the loop tables' `Stage` column to `Step`, and "different stages" in the detailed-diagram text to "different steps", so "stage" means only a project stage (FR-007).
2. **Mermaid diagram** (FR-004, FR-006, SC-002):
   - Add a `Project stages` subgraph above the loops: `S1 --> S2 --> S3 --> S4` and one dashed return arrow `S4 -.->|"return by joint decision"| S2` (an example of going back).
   - Link the loops to the band with one labeled edge ("both loops run in every stage"). That gives 11 + 4 = 15 nodes.
   - Use only long-supported syntax. If the local render shows that edges to subgraphs or the layout break, fall back to an invisible link plus the subgraph title. Rejected: a separate stages diagram (clarify round 1, Q1).
3. **Detailed SVG** `docs/diagrams/assets/lifecycle-detailed.svg` (FR-004, FR-008, FR-009):
   - Hand-edited, not regenerated.
   - Insert a stage band of four chevrons under the title, each with a number and the stage name. A small caption notes one GitHub milestone per stage. A green dashed return arrow runs under the band, labeled "return to an earlier stage (joint decision)". A caption reads "Both loops run in every stage; the stages give them direction."
   - Shift the existing loop content down with one `<g transform="translate(0,N)">`, so the accepted #61 layout stays as it is. Grow the canvas height to match.
   - Update `<title>` and `<desc>`. Replace the footer sentence with one that matches the stages.
   - Rejected: a full redraw (the user accepted the #61 layout); hot-linked or new third-party icons (the stages need no product icon).
4. **README** documentation row: name the four stages (FR-007).
5. **Verification** (not committed):
   - Render both diagrams to PNG locally and on GitHub. Check by eye that the stages read left to right above both loops.
   - Count nodes (at most 15 each). Parse the SVG as XML.
   - Search `README.md` and `docs/` for the stage names (SC-004).
   - Walk through the 20 stage items (SC-001).

## Risks

- The Mermaid layout with a third subgraph may place the band beside the loops instead of above them. Check the render, and adjust the edge order or invisible links.
- The SVG gets taller; it must still read on GitHub Mobile. Keep the band's text at least 14 px.