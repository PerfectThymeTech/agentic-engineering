# Tasks: Project stages in the vision

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: Text (User Story 1)

- [ ] T001 [US1] Add `## Four project stages` to `docs/vision.md`: the stage table (goal, customer lifecycle focus, development cycle focus, outputs, exit criteria), how stages relate to the loops, the joint transition decision, no skipping and returning by joint decision, and one GitHub milestone per stage (FR-001, FR-002, FR-003, FR-005, FR-006, FR-011)
- [ ] T002 [US1] Update the `docs/vision.md` intro and the "A path to production" bullet. Rename the loop tables' `Stage` column to `Step` and "different stages" to "different steps" (FR-007)

## Phase 2: Diagrams (User Story 2)

- [ ] T003 [US2] Extend the Mermaid diagram in `docs/vision.md` with a `Project stages` subgraph (4 nodes), a dashed return arrow, and a link to the loops (15 nodes in total). Rename its heading (FR-004, FR-006, SC-002)
- [ ] T004 [US2] Extend `docs/diagrams/assets/lifecycle-detailed.svg` with a stage band of four chevrons, a milestone caption, a dashed return arrow, and a caption that the loops run in every stage. Shift the loop content down, and update `<title>`, `<desc>`, and the footer (FR-004, FR-006, FR-008, FR-009)
- [ ] T005 [US2] Update the detailed-diagram alt text and description in `docs/vision.md` for the stage band (FR-008)

## Phase 3: Consistency and verification

- [ ] T006 Update the README documentation row to name the four stages (FR-007)
- [ ] T007 Render both diagrams to PNG locally (not committed) and on GitHub. Confirm the stages read left to right above both loops, with at most 15 nodes each. Parse the SVG as XML. Render the page at phone width (about 400 px) and confirm the stage names are readable, with band text at least 14 px. Walk through the 20 stage items (SC-001, SC-002, SC-003)
- [ ] T008 Search `README.md` and `docs/` for the stage names to find contradictions. Verify that the diff touches only documentation and this feature's directory, and that `python3 -m unittest discover -s tooling/tests` passes (SC-004, SC-005, FR-010)