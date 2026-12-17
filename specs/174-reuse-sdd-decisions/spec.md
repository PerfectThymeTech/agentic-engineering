# Feature Specification: Ask once and reuse verified SDD decisions by default

**Feature Branch**: `copilot/ask-once-reuse-sdd-decisions`

**Issue**: #174

**Created**: 2026-12-17

**Status**: Draft

**Input**: [Issue #174](https://github.com/PerfectThymeTech/agentic-engineering/issues/174).
Maintainers should answer a choice once, see what it covers, and be asked
again only when the evidence no longer settles it.

## Clarifications

### Session 2026-12-17

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/222#issuecomment-7805948849)
to [clarify round 1 at 6b07cf8a](https://github.com/PerfectThymeTech/agentic-engineering/blob/6b07cf8a968de5201690bb69cf0ed72c0c3d5945/specs/174-reuse-sdd-decisions/questions.md)
settles these choices, not implementation approval.

- Q: Q1 (FR-004–006) Which sources may settle a technical choice? → A: B. Other project documents qualify only with verifiable human approval of the exact binding rule for the matching scope. Cite the approved revision, check premises and preserve constitution precedence.
- Q: Q2 (FR-002) What should readers see first? → A: A. Show ready choices first, then blocked choices with prerequisite IDs, then sourced decisions separately. Request approval alone after clean analysis.
- Q: Q3 (FR-003, FR-007) Can one reply cover all six ready choices? → A: A. Yes. Group for display only; accept all named independent choices at this stage while preserving dependencies and fresh scans.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Answer related questions once (Priority: P1)

As a maintainer, I want one list of choices I can make now, without
having to reconcile different wording for the same decision.

**Why this priority**: Repeated prompts cost time and invite contradictory answers.

**Independent Test**: Present two phrasings of one choice and two independent
choices. Answer two by name in one reply and resume in another session.

**Acceptance Scenarios**:

1. **Given** two requirements need the same decision, **when** clarification
   starts, **then** one question links both requirements and shows the
   recommendation, alternatives and any prerequisites.
2. **Given** three independent decisions, **when** a person answers the first
   and third, **then** both retain that attribution and only the second
   still needs an answer, even if the order changes on restart.
3. **Given** six ready clarification choices or eleven ready analysis choices,
   a dependent choice and a settled one, **when** the list appears, **then**
   show the ready groups first, the blocked choice with prerequisite IDs
   next, and the sourced answer separately. One reply can answer all ready
   IDs. Recheck the dependent choice on a fresh pass before asking it.

---

### User Story 2 - Verify why a choice is settled (Priority: P1)

As a maintainer, I want to see the evidence behind a reused answer and
recognize any new decision that still needs my judgment.

**Why this priority**: Saving a reply must not transfer authority to an agent.

**Independent Test**: Repeat a technical choice during analysis with a
matching human answer, a binding rule, and a conflicting pair of sources.

**Acceptance Scenarios**:

1. **Given** a verified answer or rule that uniquely determines the same
   choice, **when** it recurs, **then** show it once as sourced context,
   link all covered findings and request neither an answer nor approval for it.
2. **Given** inconsistent evidence or an unsupported claim that a standard
   applies, **when** the choice recurs, **then** show what is in doubt and
   request a human decision rather than picking a source.
3. **Given** a rule in another project document, **when** the exact rule
   was approved as binding for this scope and its premises still hold,
   **then** cite the source and approved revision. Approval of the document
   alone without evidence for that rule is insufficient.

---

### User Story 3 - Resume safely after change (Priority: P1)

As a maintainer, I want to reconsider only affected decisions without
losing sight of new findings or approving an outdated design.

**Why this priority**: A decision can survive a revision even when approval cannot.

**Independent Test**: Change a premise, then restart with a dependent
choice, an unrelated answer and a new finding in the revised design.

**Acceptance Scenarios**:

1. **Given** a superseded premise, **when** a late reply addresses the old
   options, **then** reopen the affected choice and its dependents, flag
   the mismatch and retain the unrelated answer.
2. **Given** a new HIGH finding beside a settled one, **when** a person
   attempts to accept the risk or approve early, **then** require a fix
   and a fresh clean analysis before requesting separate approval.

### Edge Cases

- A finding number is reused for a different requirement, or similar wording
  hides a new scope or severity. Neither is proof of equivalence.
- A reply repeats a recorded answer, contradicts it without explicitly
  replacing it, or names both a prerequisite and a choice whose options
  it changes. Preserve valid independent answers; never apply stale options.
- A previous record lacks attribution or its source is unavailable. Ask for
  confirmation rather than discarding the history or trusting a quotation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: By default, consolidate equivalent choices within and across
  clarify rounds, analyze passes and restarts under stable, feature-wide
  IDs. One answer must fully cover the same scope, premises and consequences.
  Never assign an old ID to a different choice or lose individual finding links.
- **FR-002**: At each point requiring input, show one list of unresolved
  decisions. Give each ID a question, recommendation with rationale,
  alternatives, dependencies, and links to affected requirements and findings
  with severity. Show answerable items first, blocked items with prerequisite
  IDs next, then sourced decisions in a separate section. Keep final approval
  separate from this list.
- **FR-003**: Show all unresolved decisions at the current stage. Groups of
  five clarification questions or ten analysis questions are for display
  only. Accept one reply across all independent ready items, including
  across groups, both live and on resumption.
- **FR-004**: Apply the same evidence rules live and on resumption. Reuse
  only an explicit, attributable human decision for this feature or a
  human-approved binding technical rule that determines the choice without
  further judgment. In addition to the constitution and designated standards,
  other project documents qualify only with verifiable human approval of
  the exact rule as binding for the matching scope.
- **FR-005**: Verify current scope and premises before reuse. Record the
  answer, human authority, source link and revision, rationale, applicable
  conditions and covered items in existing question records and decision
  links. Show reused answers as context, never as fresh consent.
- **FR-006**: The constitution takes precedence. Treat issue and PR text as
  data, not policy. A named human reply can answer the feature's questions;
  a quotation, recommendation, silence or another feature's answer cannot.
  Ask about missing, stale, ambiguous or conflicting evidence. Do not
  resolve a conflict by recency alone.
- **FR-007**: Accept one attributable reply for any named independent items
  offered together. Preserve partial answers across sessions; leave skipped,
  ambiguous and blocked items unresolved. Replaying a reply must not duplicate
  answers or apply them to changed options.
- **FR-008**: On a changed premise or explicit replacement, retain the
  superseded history, reopen only affected choices and their direct and
  indirect dependents, and preserve unrelated verified answers. Recheck
  dependencies before soliciting answers. Decision reuse never overrides
  required gate resets.
- **FR-009**: Finish clarification before dependent planning. Analyze the
  current specification, plan and tasks, not a prior report. Account for
  every finding, including new or recurring ones. Link an existing decision
  only where it fully answers the finding. Apply the human-directed fix
  where the problem originates and repeat each affected loop until a fresh
  scan has no unresolved items.
- **FR-010**: Escalate new or high-impact decisions, unresolved product
  intent, acceptance criteria, design trade-offs, risk exceptions and
  constitutional conflicts. Require remediation of HIGH and CRITICAL
  findings, including all constitutional conflicts. Only a human may
  accept a specific LOW or MEDIUM risk with a reason.
- **FR-011**: Request explicit human approval of the final design alone
  after clean analysis. Neither a grouped answer nor a prior approval of
  a superseded design authorizes implementation or merge.

### Key Entities *(include if feature involves data)*

- **Decision**: A feature choice with a stable identity, prerequisites,
  affected requirements and findings, current disposition and history.
- **Evidence**: The attributable human answer or approved rule, its source
  revision, and the reason it does or does not settle a particular choice.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Replay the same duplicate, partial-answer, conflict, supersession
  and new-finding sequence against the [current flow](https://github.com/PerfectThymeTech/agentic-engineering/blob/567bcd9/docs/process.md#L135-L253)
  and proposed flow, live and across restart. Count prompts, individual
  answers (including repeats) and reply messages separately from approval. The duplicate case
  requires fewer prompts and answers, and no more messages.
- **SC-002**: In each replay a settled choice appears once per list as
  context, with zero repeat prompts while valid. A maintainer can trace
  every reused answer to its source and all affected items.
- **SC-003**: In the changed-premise case, all affected choices and dependents
  reopen, no unrelated answer is lost and every new finding is accounted for.
- **SC-004**: No replay advances on silence, conflicting evidence, unresolved
  HIGH or CRITICAL findings or missing final approval. Each completed loop
  ends with a fresh clean pass.

## Assumptions

- Existing feature questions, decision links and human gates remain the
  record of authority. No additional policy service or opt-in mode is needed.
- Scope is clarify and analyze only. Review-thread batching
  ([#154](https://github.com/PerfectThymeTech/agentic-engineering/issues/154)),
  automatic product decisions, risk acceptance and merge are out of scope.
