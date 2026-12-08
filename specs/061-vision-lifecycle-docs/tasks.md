# Tasks: Vision and lifecycle documentation

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: Icons and diagrams (User Story 2)

- [x] T001 [US2] Collect icons under `docs/diagrams/assets/icons/` for every actor and tool in FR-006 and FR-011, official where licensing allows and unofficial otherwise, and record source and license for each (FR-010)
- [x] T002 [US2] Author `docs/diagrams/assets/lifecycle-detailed.svg` with the embedded icons, showing every FR-006 element, and confirm it renders (FR-005, FR-006, FR-009, FR-011)

## Phase 2: Document (User Story 1)

- [x] T003 [US1] Write `docs/vision.md`: vision, lifecycle stages table, technical process baseline (any device, 24/7 cloud), feedback loop, and the repository's role from architecture to production (FR-001, FR-002, FR-003)
- [x] T004 [US1] [US2] Add the Mermaid lifecycle diagram, embed the detailed SVG with a text description, and add icon credits to `docs/vision.md` (FR-004, FR-005, FR-009, FR-010)

## Phase 3: Entry points and verification

- [x] T005 Link `docs/vision.md` from the README documentation table and the `docs/process.md` header list (FR-007)
- [x] T006 Verify the diff touches only documentation and this feature's directory, the Mermaid block parses, and `python3 -m unittest discover -s tooling/tests` still passes (FR-008, SC-001 to SC-004)

## Phase 4: Two connected loops (revision 2026-12-08, FR-012 to FR-015, SC-005, SC-006)

- [x] T007 [US2] Add an original question-mark icon `docs/diagrams/assets/icons/question.svg` for the gap nodes; reuse the other existing icons unchanged (FR-010)
- [x] T008 [US2] Replace the Mermaid diagram in `docs/vision.md` with the two-subgraph loop model from plan.md (11 nodes, both loops, connections through GitHub issues and through Microsoft Copilot or Cowork and the technical user) (FR-004, FR-013, FR-014, SC-005, SC-006)
- [x] T009 [US2] Rewrite `docs/diagrams/assets/lifecycle-detailed.svg` by hand as two clockwise rings with inline icons, the two bridges, the technical-user link, stacked issue cards, captions for the repository's role, and a legend (FR-005, FR-006, FR-009, FR-011, FR-012 to FR-014, SC-006)
- [x] T010 [US1] [US2] Rewrite the vision bullets, the detailed-diagram text description and stages table (grouped by loop), "The technical process" and "What this repository provides" sections (no references to the old numbered steps), and the icon credits in `docs/vision.md` to match the two loops, with "Microsoft Copilot or Cowork" naming (FR-001, FR-002, FR-003, FR-005, FR-010, FR-015)
- [x] T011 Render both diagrams to PNG locally (not committed), confirm each shows two connected cycles with at most 15 nodes, parse the SVG as XML, and walk through the FR-006 and FR-012 to FR-014 checklist (SC-001, SC-002, SC-005, SC-006)
- [x] T012 Verify the diff touches only documentation and this feature's directory, the README and `docs/process.md` links still fit, and `python3 -m unittest discover -s tooling/tests` still passes (FR-007, FR-008, SC-003, SC-004)
