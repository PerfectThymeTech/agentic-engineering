# Feature Specification: Vision and lifecycle documentation

**Feature Branch**: `copilot/feature-vision-lifecycle-documentation`

**Created**: 2026-12-08

**Issue**: #61

**Status**: Draft (reopened 2026-12-08 for the two-loop revision)

**Input**: User description: "Issue #61: Vision and lifecycle documentation for agent-driven engineering projects"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Understand the end-to-end flow (Priority: P1)

As a technical user who works with customers or partners (internal or external), I read one document to understand how requirements gathered in meetings flow into agent-driven engineering and back into the next customer iteration.

**Why this priority**: This is the core vision; without it the other parts have no context.

**Independent Test**: A reader who has never seen the repository can, from the document alone, name each lifecycle stage, who acts in it, and what it produces.

**Acceptance Scenarios**:

1. **Given** the document, **When** a technical user reads it, **Then** they can follow the path from customer meeting to documented requirements, tasks, agent execution, feedback, and the next customer iteration.
2. **Given** the document, **When** a reader looks for this repository's part, **Then** it states the repository's role in supporting the lifecycle from architecture design and technical MVP to production-grade systems.

---

### User Story 2 - See who interacts with whom (Priority: P2)

As a stakeholder (customer, partner, maintainer, or new adopter of this template), I use the diagrams to see who interacts with whom and which tools are involved at each stage.

**Why this priority**: Diagrams make the vision accessible to non-technical stakeholders.

**Independent Test**: A reader can identify, from the diagrams only, the actors, the tools at each stage, and the feedback loop.

**Acceptance Scenarios**:

1. **Given** the document, **When** a reader opens it on GitHub, **Then** a Mermaid lifecycle diagram renders and shows two connected, continuously running loops: the customer lifecycle and the development cycle.
2. **Given** the document, **When** a reader views the detailed diagram, **Then** it shows product icons for the technical user, agents, Microsoft Copilot or Cowork, GitHub Copilot in this repository, and other integrated tools and services, arranged as the same two connected loops.
3. **Given** either diagram, **When** a reader follows the arrows, **Then** they can trace the hand-off from the customer lifecycle to the development cycle through GitHub issues, and the return path from the development cycle to the customer lifecycle through Microsoft Copilot or Cowork and the technical user.
4. **Given** either diagram, **When** a reader looks at the development cycle, **Then** it shows many issues running through the loop at the same time or in sequence.

---

### Edge Cases

- A reader's viewer cannot render images: the diagram has a text description, and the Mermaid diagram is text-based.
- Product names or icons change: the document names each product in text so the meaning survives an icon change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The documentation MUST describe the vision of an agent-driven engineering project.
- **FR-002**: The documentation MUST describe the processes and workflows involved, using this repository's existing lifecycle (`docs/process.md`) as the baseline for the technical process, with GitHub Copilot usable from any device and cloud-based environments keeping the process running 24/7.
- **FR-003**: The documentation MUST describe the role of this repository in supporting the end-to-end lifecycle, from architecture design and technical MVP to production-grade systems, including enabling collaboration, task management, progress tracking, and tool integration.
- **FR-004**: The documentation MUST include a Mermaid diagram of the lifecycle that shows a cyclic process of two connected loops that run continuously (see FR-012 and FR-013).
- **FR-005**: The documentation MUST include a detailed diagram that uses product icons to show the interactions between the technical user, agents, Microsoft Copilot or Cowork, GitHub Copilot in this repository, and other integrated tools and services.
- **FR-006**: The detailed diagram MUST be arranged as the two connected loops of FR-012 to FR-014 and MUST show: the technical user gathering requirements from the customer; transcription and documentation of discussions; documented requirements guiding development; Microsoft Copilot or Cowork creating tasks, plans, and documentation; one GitHub issue per actionable task; triage, structuring, and assignment of tasks to agents with progress monitoring; continuous agent interaction with the technical user and customer using spec-driven development; the feedback loop to the technical user and Microsoft Copilot or Cowork for the next customer iteration; the repository's support from architecture to production; and the integration of tools and services.
- **FR-007**: The documentation MUST live in `docs/vision.md` and be linked from the README documentation table and `docs/process.md`.
- **FR-008**: This feature MUST change documentation only; no code, workflows, or configuration are added.
- **FR-009**: The detailed diagram MUST be a hand-authored SVG file with embedded product icons, linked from the document, and the document MUST give a text description of it.
- **FR-010**: Product icons MUST be official icons stored in the repository where the license allows; where no official icon is available, an unofficial icon MAY be used. The document MUST name the source and license of each icon.
- **FR-011**: The detailed diagram MUST show only tools this repository already uses or documents (Microsoft Teams for meeting transcripts, GitHub Issues and Pull Requests, GitHub Actions, GitHub Mobile, VS Code or Copilot CLI) alongside Microsoft Copilot or Cowork and GitHub Copilot.
- **FR-012**: The customer lifecycle (loop 1) MUST be shown as: the engineer (technical user) talks to the customer and asks questions; the conversation is documented and turned into actionable tasks tracked as GitHub issues; Microsoft Copilot or Cowork picks up learnings from the implementation cycle and communicates feedback and insights back to the technical user and to the agents, through GitHub issue and pull request comments (including new or updated issues); gaps and unclear details found there are combined with those from implementation and integration and inform the next customer conversation.
- **FR-013**: The development cycle (loop 2) MUST be shown as: issues are triaged and assigned to agents; each issue goes from spec to tasks to implementation and integration (this repository's SDD lifecycle); progress is monitored continuously, and feedback from the technical user and the customer drives adjustments; new gaps and unclear details found during implementation and integration are documented and fed back into the customer lifecycle; many issues run through this loop at the same time or in sequence.
- **FR-014**: Both diagrams MUST show that the loops connect through GitHub issues (customer lifecycle to development cycle) and through Microsoft Copilot or Cowork and the technical user (development cycle to customer lifecycle), closing a loop for continuous improvement, and MUST show both loops as continuous rather than as a one-way sequence ending in delivery.
- **FR-015**: The document text (vision, lifecycle table, and diagram description) MUST describe the same two loops and connections as the diagrams.

### Key Entities

- **Lifecycle stage**: a step in the customer lifecycle or the development cycle, with its actor, tool, and output.
- **Loop**: one of the two continuously running cycles (customer lifecycle, development cycle) and the connection points between them.
- **Actor**: technical user, customer or partner, agent, or stakeholder.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every FR-006 and FR-012 to FR-014 element appears in the detailed diagram as a node, a labeled arrow, a caption, or a product icon, verified by a checklist walk-through.
- **SC-005**: A reader can name both loops and the two connection points (GitHub issues, and Microsoft Copilot or Cowork with the technical user) from the Mermaid diagram alone.
- **SC-006**: Each diagram (Mermaid and detailed SVG) is a single figure with at most 15 nodes that shows both loops side by side and connected; finer detail lives in the document text. A node is a labeled stage box; the legend, loop titles, captions, and decorative issue cards don't count.
- **SC-002**: The Mermaid diagram renders on GitHub without errors.
- **SC-003**: The document is linked from at least one existing entry point.
- **SC-004**: The diff touches only documentation files plus this feature's directory.

## Assumptions

- The document lives under `docs/` and follows the style of the existing docs.
- Product icons are image assets stored under `docs/diagrams/assets/`.
- Existing lifecycle documentation is the baseline and isn't rewritten.

## Clarifications

### Session 2026-12-08

- Q: Where should the product icons come from? → A: Official icons stored in the repository; unofficial icons where no official icon is available (FR-010)
- Q: In which format should the detailed diagram be authored? → A: Hand-authored SVG with embedded icons plus a text description (FR-009)
- Q: Where should the document live? → A: `docs/vision.md`, linked from the README and `docs/process.md` (FR-007)
- Q: Which other tools should the diagram show? → A: Only tools this repository already uses or documents (FR-011)
- Q: Should the diagrams and document name the product "Cowork" alone, or keep "Microsoft Copilot or Cowork"? → A: "Microsoft Copilot or Cowork" everywhere (FR-005, FR-012, FR-014)
- Q: How does Microsoft Copilot or Cowork communicate feedback and insights back to the agents? → A: Through GitHub issue and pull request comments, including new or updated issues (FR-012, FR-014)
- Q: How large may each diagram be: one figure that shows both loops together, or an overview plus a separate detail figure per loop? → A: One figure per diagram, at most about 15 nodes, both loops side by side and connected (SC-006)
- Q: How should SC-001 count FR-006 elements that the diagram shows as captions or icons? → A: An element counts when it appears as a node, a labeled arrow, a caption, or a product icon (SC-001; analyze pass 2, I1)
- Q: What counts as a "node" for SC-006's limit of at most 15 nodes per diagram? → A: Only labeled stage boxes; the legend, loop titles, captions, and decorative issue cards don't count (SC-006; analyze pass 2, A1)
