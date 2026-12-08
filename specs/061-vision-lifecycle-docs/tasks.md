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
