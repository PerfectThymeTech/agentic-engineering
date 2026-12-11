# Feature Specification: Project stages in the vision

**Feature Branch**: `111-vision-project-stages`

**Created**: 2026-12-11

**Issue**: #111

**Status**: Draft

**Input**: User description: "Issue #111: Project stages in the vision: scoping, architecture design, MVP, production-grade"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Know which stage a project is in (Priority: P1)

As a technical user starting or running a customer engagement, I read the vision to see the four project stages (Explore, Design, Prove, Scale), which stage the project is in, what the two loops focus on in that stage, and what has to be true to move on.

**Why this priority**: This is the concept the user asked for; without it the vision only describes the loops, not the project's direction.

**Independent Test**: From `docs/vision.md` alone, a reader can name the four stages in order and, for any stage, its goal, the focus of each loop, the main outputs, and the exit criteria.

**Acceptance Scenarios**:

1. **Given** the vision, **When** a technical user reads the stages section, **Then** it names the four stages in order: Explore, Design, Prove, Scale.
2. **Given** any stage, **When** a reader looks it up, **Then** the vision states its goal, what the customer lifecycle and the development cycle focus on, its main outputs, and what moves the project to the next stage.

---

### User Story 2 - See how stages and loops fit together (Priority: P2)

As a customer, partner, or new team member, I use one page and its diagrams to understand how a project grows from exploring the problem to a system that runs at scale while the two connected loops keep running.

**Why this priority**: The stages extend the two-loop concept from #61; readers need to see that the loops are the engine in every stage, not a phase that ends.

**Independent Test**: From the diagrams alone, a reader can name the four stages in order and see that both loops run in each stage.

**Acceptance Scenarios**:

1. **Given** the vision, **When** a reader looks at the diagrams, **Then** the four stages read left to right as a progression, and the two connected loops are visible as what drives each stage.
2. **Given** the vision, **When** a reader reads how stages and loops relate, **Then** it says the loops run in every stage and the stages give them direction.
3. **Given** the vision and the README, **When** a reader finds other mentions of the stages, **Then** they match the new section.

---

### Edge Cases

- A reader's viewer can't render images: the stages are described in text, and every diagram has accurate alt text.
- A project needs to go back (for example, production feedback that needs a redesign): the vision says it returns to an earlier stage by joint decision; stages are never skipped.
- A reader on a phone: the diagrams stay readable on GitHub Mobile.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `docs/vision.md` MUST name and describe four project stages in this order: Explore, Design, Prove, Scale. The new names lead everywhere. The stages table and the stage labels in the diagrams also give each stage's familiar term once, as a small subtitle: Explore · scoping, Design · architecture, Prove · MVP, Scale · production-grade system. Milestones use the new names only.
- **FR-002**: For each stage, the vision MUST state its goal, what the customer lifecycle focuses on, what the development cycle focuses on, its main outputs, and what moves the project to the next stage, as defined here:

  | Stage | Goal | Customer lifecycle focus | Development cycle focus | Main outputs | Moves on when |
  | --- | --- | --- | --- | --- | --- |
  | Explore | Agree on the problem, the users, and what success means | Discovery conversations: goals, constraints, priorities | First issues: research spikes and questions, no product code | Scope statement, success criteria, prioritized backlog | Scope and success criteria are agreed and written down |
  | Design | Choose a solution shape that meets the constraints | Validate options and trade-offs with the customer | Architecture and proof-of-concept issues; decisions recorded | Architecture and decision records, proofs of concept | The architecture is accepted and the MVP scope is set |
  | Prove | Prove value with real users, end to end | Demos and feedback on working software | Feature issues through the full SDD cycle; many in parallel | A working MVP and validated learnings | The MVP meets its success criteria, and the production requirements are known |
  | Scale | Run reliably at scale | Operations feedback, new needs, and the roadmap | Hardening, security, operations, and new features | A production system and operational runbooks | Continuous: new needs start new issues, or a return to an earlier stage |
- **FR-003**: The vision MUST explain that the two connected loops from #61 run in every stage and that the stages give them direction; the two-loop concept stays intact.
- **FR-004**: The existing loop diagrams (the Mermaid diagram in `docs/vision.md` and `docs/diagrams/assets/lifecycle-detailed.svg`) MUST be extended with a stage band that shows the four stages as a left-to-right progression together with the two connected loops. No new diagram is added.
- **FR-005**: The vision MUST say that the technical user and the customer decide together, in the customer lifecycle, when a project moves to the next stage. They decide against the stage's exit criteria, using evidence from the development cycle (merged work, open gaps). Agents never advance a stage.
- **FR-011**: The vision MUST recommend one GitHub milestone per stage (Explore, Design, Prove, Scale), with issues filed into the current stage's milestone, so the current stage is visible on GitHub web and GitHub Mobile. This is a documented practice only; no tooling or workflow changes.
- **FR-006**: The vision MUST say that stages run in order and none is skipped, and that the technical user and the customer may jointly decide to return to an earlier stage when gaps show its exit criteria are no longer met. The diagrams MUST show this with one dashed "return" arrow that spans the whole stage band, from Scale back to Explore. In the SVG the arrow carries the label; in the Mermaid diagram the arrow is unlabeled and the stage band title explains it ("Dashed arrow: back to an earlier stage (joint decision)"), because GitHub's renderer turns an edge label into a layout box that breaks the flat row.
- **FR-007**: The existing "A path to production" bullet, the footer of the detailed diagram, the README documentation row, and any other mention of the stages MUST be consistent with the new section.
- **FR-008**: Every new or changed diagram MUST keep or gain accurate alt text and a text description, and every existing description MUST stay accurate.
- **FR-009**: Diagrams MUST be hand-authored SVG and Mermaid, use short labels, match the style of the current detailed diagram (product icons, green connector arrows), and add no new dependencies.
- **FR-010**: This feature MUST change documentation only: `docs/vision.md`, diagrams under `docs/diagrams/`, and links from other docs that mention the stages. The SDD harness, workflows, `docs/process.md`'s development cycle, and tooling are out of scope.

### Key Entities

- **Project stage**: one of Explore, Design, Prove, Scale, with a goal, loop focus, outputs, and exit criteria.
- **Loop**: the customer lifecycle or the development cycle from #61, running in every stage.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A walk-through of `docs/vision.md` finds all four stages in order, each with goal, loop focus (both loops), outputs, and exit criteria (20 of 20 items). For Scale, the exit item counts when it states that the stage continues and how it can return to an earlier stage.
- **SC-002**: Each changed diagram shows the four stages left to right and both loops, and has at most 15 nodes. Nodes are the labeled loop stage boxes and the four stage labels; the return arrow, legend, captions, loop titles, and decorative issue cards don't count.
- **SC-003**: Every Mermaid block renders on GitHub without errors, and every SVG parses as XML and renders on GitHub web. The stage band text in the SVG is at least 14 px at the SVG's native size, and the stage names are readable when the page is rendered at phone width (about 400 px).
- **SC-004**: A search of `README.md` and `docs/` for the stage names finds no statement that contradicts the new section.
- **SC-005**: The diff touches only documentation files and this feature's directory.

## Assumptions

- The two-loop layout accepted in #61 stays; the diagrams are extended with a stage band, not redrawn.
- Stage names are Explore, Design, Prove, and Scale (user-directed rename on 2026-12-11; the issue used Scoping, Architecture design, MVP, and Production-grade system). The stage boundaries, goals, and exit criteria are unchanged.
- Icons reuse the existing files under `docs/diagrams/assets/icons/`; new icons are original simple shapes.
## Clarifications

### Session 2026-12-11

- Q: How should the diagrams show the four stages together with the two loops? → A: Extend the existing loop diagrams (Mermaid and SVG) with a stage band; no new diagram (FR-004)
- Q: Who decides that a project moves to the next stage? → A: The technical user and the customer decide together against the stage's exit criteria, using evidence from the development cycle; agents never advance a stage (FR-005)
- Q: How should the vision treat a project that skips a stage or goes back to an earlier one? → A: Stages run in order and can't be skipped; the technical user and the customer may jointly return to an earlier stage, shown by one dashed return arrow along the stage band (FR-006)
- Q: Where can people see which stage a project is in right now? → A: The vision recommends one GitHub milestone per stage, with issues filed into the current stage's milestone; documentation only (FR-011)
- Q: Do the four stage labels in the stage band count toward the 15-node limit? → A: Yes; loop nodes plus stage labels count (11 + 4 = 15 max); the return arrow, legend, captions, and loop titles don't (SC-002)
- Q: Where should the content of each stage (goal, loop focus, outputs, exit criteria) be defined? → A: In spec.md as part of FR-002, as drafted in plan.md (analyze pass 1, U1)
- Q: How should SC-001 count the exit item for Production-grade system, which has no next stage? → A: It counts when it states that the stage continues and how it can return to an earlier stage (SC-001; analyze pass 1, A1)
- Q: Where should the dashed return arrow point? → A: One arrow spanning the whole band, from Production-grade system back to Scoping, labeled "back to an earlier stage (joint decision)"; the text says the return can go to any earlier stage (FR-006; analyze pass 1, I1)
- Q: How should the assumption about the #61 diagrams read? → A: The two-loop layout stays; the diagrams are extended with a stage band, not redrawn (Assumptions; analyze pass 2, I2)
- Q: How should readability on GitHub Mobile be checked? → A: Stage band text at least 14 px at native SVG size, plus a phone-width (about 400 px) render check (SC-003, T007; analyze pass 2, C1)
- Q: What should the four stages be called? → A: Explore, Design, Prove, Scale, replacing Scoping, Architecture design, MVP, and Production-grade system. Only the names change; boundaries, goals, and exit criteria stay as approved (user-directed, 2026-12-11; FR-001, FR-002, FR-006, FR-011)
- Q: Should the vision and diagrams also show the familiar terms next to the new names? → A: The new names lead; the stages table and the stage labels give the familiar term once as a subtitle (scoping, architecture, MVP, production-grade system); milestones use the new names only (FR-001)
- Q: How should the stages table show the familiar term? → A: As a subtitle in the stage cell (new name in bold, familiar term on a second line); no separate column (FR-001; analyze pass 4, A2)
- Q: Which Mermaid stage band should the vision use, given that a labeled return arrow renders as a staircase on GitHub? → A: An unlabeled dashed arrow, with its meaning in the band title; the SVG keeps its labeled arrow (FR-006)
