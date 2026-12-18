# Feature Specification: Detect oversized SDD features and propose independent issues

**Feature Branch**: `copilot/detect-oversized-sdd-features`

**Issue**: #103

**Created**: 2026-12-18

**Status**: Draft

**Input**: [#103](https://github.com/PerfectThymeTech/agentic-engineering/issues/103).
Checkpoints help an agent finish work across sessions but do not reduce
the size of the final review. Let maintainers see that risk and choose a
smaller delivery scope before approving implementation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See review risk before approval (Priority: P1)

As a maintainer, I want one actionable finding when a plan looks too large
and no extra question for an ordinary plan.

**Why this priority**: Scope can still change before implementation starts.

**Independent Test**: Analyze each generated plan below with no prior decision.
The last column counts only size findings.

**Acceptance Scenarios**:

| Plan | Total tasks | Story phases | Largest phase (tasks) | SIZE |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 12 | 2 | 5 | 0 |
| All limits exactly | 40 | 4 | 15 | 0 |
| Total alone | 41 | 4 | 15 | 1 |
| Story phases alone | 40 | 5 | 15 | 1 |
| Setup phase over | 40 | 4 | 16 | 1 |
| All exceeded | 41 | 5 | 16 | 1 |

1. **Given** a plan within the limits, **when** analysis runs, **then** the
   maintainer proceeds without a size prompt or split paperwork.
2. **Given** the last plan, **when** analysis runs, **then** one `SIZE`
   finding shows 41 tasks, five story phases, the 16-task phase, the limits
   crossed, a concrete proposal and all three choices.

---

### User Story 2 - Evaluate a complete split (Priority: P1)

As a maintainer, I want to see the independent outcomes, the work that must
wait and how the combined result will satisfy the original request.

**Why this priority**: A task count alone cannot show whether splitting is safe.

**Independent Test**: Review this illustrative 41-task proposal. Its single
parent reference is **Report exports, revision R1**. Shared decision D1
defines which rows the current selection includes. All three drafts refer
to R1/D1 rather than copying that rule.

**Acceptance Scenarios**:

| Draft issue and scope | Parent requirement and owned criterion | Depends on | Integration check |
| --- | --- | --- | --- |
| A: Export selected rows as CSV | FR-001 / AC1: a reader can open the CSV with the selected rows | None | Compare CSV row IDs with D1's selection |
| B: Export selected rows as a spreadsheet | FR-002 / AC2: a reader can open the workbook with the selected rows | None | Compare worksheet row IDs with D1's selection |
| C: Download both formats together | FR-003 / AC3: one download contains both exports | A and B | FR-003 / AC4: open both files and verify identical row ID sets for the same selection |

1. **Given** R1, **when** reviewing the proposal, **then** A and B can
   proceed in parallel and merge in either order, C waits for both, and
   the reviewer can trace AC1–AC4 to an owner or a check.
2. **Given** C omits the check for AC4, **when** reviewing coverage, **then**
   the proposal identifies AC4 as missing and is not presented as complete.
3. **Given** a human selects split, **when** the choice is recorded, **then**
   no issue is created or assigned and no implementation is authorized.
   Each accepted slice goes through ordinary SDD on its own issue and PR.

---

### User Story 3 - Keep a valid decision across revisions (Priority: P2)

As a maintainer, I want to decide again only if the reasons for my choice change.

**Why this priority**: Analysis can repeat several times before approval.

**Independent Test**: Replay a verified keep-one-PR decision for report
exports against two revised plans.

**Acceptance Scenarios**:

1. **Given** a keep decision, **when** a revision only reorders independent
   tasks or corrects wording, **then** show current measurements and the
   original decision source without asking again.
2. **Given** that decision, **when** a new criterion requires B to consume
   A's output, **then** show the changed dependency and proposal in one
   reopened size question; leave unrelated decisions alone.
3. **Given** a trim decision, **when** the maintainer removes the combined
   download and its associated criteria and the revised plan fits all
   limits, **then** analyze the reduced scope without a size question and
   require separate approval for the revised design.

### Edge Cases

- An empty phase or example checkbox is not work. A shared setup phase can
  exceed 15 tasks even when no individual story does.
- Missing or ambiguous tasks must not be reported as a verified small plan.
  Surface the ambiguity in ordinary analysis.
- Circular dependencies, conflicting ownership or no safe independent cut:
  explain the obstacle and propose a specific scope or dependency change;
  never label blocked work parallel or silently drop a criterion.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After task generation or regeneration, analysis MUST measure
  all planned tasks (completed or open), the number of nonempty user-story
  phases and the largest task count in any phase. Count a story phase once
  even if it serves several stories. Include shared work in total and phase
  size, not in the story-phase count.
- **FR-002**: Analysis MUST raise one `SIZE` finding if and only if total
  tasks exceed 40, story phases exceed four or any phase exceeds 15 tasks.
  These limits are fixed, not repository settings. Report all three counts,
  identify the largest phase and exceeded limits, and preserve other findings.
- **FR-003**: The finding MUST present the proposal alongside **split**,
  **keep one PR with #176 checkpoints** and **trim scope**. Size is advisory,
  not a new gate. A choice cannot waive a constitution conflict, resolve
  another finding or stand in for implementation approval, review or merge.
- **FR-004**: Each proposed GitHub issue MUST name a small independently
  testable outcome, scope, acceptance criteria, stable parent requirement
  references, prerequisites and integration checks. Show parallel work and
  the order required for dependent work. A task range alone is not a slice.
- **FR-005**: The proposal MUST reference one versioned parent source for
  shared decisions, scope and dependencies, suitable for #177 to extend.
  Map every parent acceptance criterion to a responsible slice or a specific
  integration check. Flag gaps and conflicts before recommending a split.
- **FR-006**: Analysis MUST reconcile a prior human answer with the current
  scope, measurements, dependencies, coverage and proposed options. Preserve
  the source and reuse a verified, applicable choice. Reopen only a materially
  affected decision, explaining the change. If evidence cannot be verified,
  request confirmation instead of assuming consent.
  [NEEDS CLARIFICATION: When does a change in counts alone warrant asking again?]
- **FR-007**: Split MUST leave issue creation and assignment to humans.
  [NEEDS CLARIFICATION: What happens to the original draft PR after split?]
  Keep MUST continue ordinary analysis, with checkpointed delivery only
  after approval. Trim MUST identify what the human removes, revisit affected
  design gates and remeasure the revised plan before approval.
- **FR-008**: The suggestion MUST use existing analysis and decision records,
  without a new state store, dashboard, epic PR, stacked PRs, orchestration
  workflow or roadmap-only merge gate.

### Key Entities

- **Size finding**: Measurements, crossed limits, proposal and human decision
  for a specific plan, distinct from the approval of that plan.
- **Split proposal**: Draft issues linked to one parent revision, with a
  dependency order and acceptance coverage across slices.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All six examples produce the specified counts and finding
  totals, with zero additional prompts for plans within the limits.
- **SC-002**: A reviewer can trace 100% of parent criteria and identify both
  valid delivery orders (A–B–C and B–A–C) from the example alone. Removing
  AC4's check exposes the uncovered criterion.
- **SC-003**: Replaying the unchanged decision yields zero repeat questions;
  changing the dependency yields one revised size question.
- **SC-004**: None of the three choices automatically creates or assigns an
  issue, grants approval, waives independent review or merges a PR.

## Assumptions

- Thresholds signal review risk, not proof that a feature must be split.
  Constitution IV still requires independent delivery of genuinely large features.
- #176 owns checkpoint policy. This feature does not interrupt approved
  work solely because convergence appends an in-scope follow-up.
- #177 concerns subsequent reuse of approved parent decisions by children,
  not a second proposal format or inherited implementation approval.
