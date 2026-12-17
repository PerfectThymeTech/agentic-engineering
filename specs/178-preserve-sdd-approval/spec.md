# Feature Specification: Preserve SDD approval for proven editorial changes

**Feature Branch**: `copilot/feature-preserve-sdd-approval`

**Issue**: #178

**Created**: 2026-12-17

**Status**: Draft

**Input**: Reviewers should be able to rewrap prose without asking a person
to approve the same design twice. Maintainers must still see and decide
every change to what was approved.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retain the original decision (Priority: P1)

As a reviewer, I can tidy approved prose without interrupting implementation
or taking ownership of the decision.

**Why this priority**: Repeating an unchanged decision costs the owner time.

**Independent Test**: Wrap an approved paragraph at a different word boundary
and inspect the decision before and after a second reflow.

**Acceptance Scenarios**:

1. **Given** “Keep records for 30 days.” in ordinary prose, **when** a reviewer
   replaces the space after “records” with a soft line break, **then** the
   comparison names the original revision and the prose wrapping rule, retains
   approval and requests no new decision.
2. **Given** another edit limited to permitted typography, **when** checked
   again, **then** the original approver and revision still apply, and current
   validation and independent review are still required.
3. **Given** a pending or withdrawn approval, **when** the same edits occur,
   **then** the design remains unapproved.

---

### User Story 2 - Catch a material change inside a reflow (Priority: P1)

As a maintainer, I can tell where the design changed and which decision
must be revisited before work continues.

**Why this priority**: A missed change would authorize work nobody approved.

**Independent Test**: Repeat the reflow with a changed limit, then with a
removed negation. Check each result against the original decision.

**Acceptance Scenarios**:

1. **Given** the approved retention period, **when** the reflow also changes
   “30” to “90”, **then** the owner sees the changed limit and the affected
   gates reopen, even if all other edits are harmless.
2. **Given** an approved plan stating “Do not export records”, **when** one
   revision drops “not” and the next only rewraps the sentence, **then** the
   later revision still fails against the approved plan.
3. **Given** a merge group, **when** the originating approval cannot be
   verified, **then** the check requests review rather than treating the
   combined revision as approved.

---

### User Story 3 - Finish approved work without expanding it (Priority: P2)

As an implementer, I can tick off work and close proven gaps in the approved
design without slipping a new obligation into the task list.

**Why this priority**: Convergence must still be able to complete existing work.

**Independent Test**: Compare ticking a task, adding a missing check for its
approved outcome and adding an unrelated outcome under the same reference.

**Acceptance Scenarios**:

1. **Given** approved tasks, **when** only completion boxes change or a
   proven in-scope convergence task is appended, **then** approval stands
   but unfinished tasks still block completion.
2. **Given** approval for retention only, **when** a new task also introduces
   export, **then** even a valid retention requirement reference cannot
   authorize it. The owner must approve the expanded design.
3. **Given** two existing tasks, **when** their order reverses, a task is
   deleted or an indented condition changes, **then** approval no longer
   covers the task list, even if the remaining task IDs match.

### Edge Cases

- A paragraph split, an intentional hard break or changed indentation
  inside an example is not a soft wrap.
- A missing artifact, conflicting approval records, duplicate task IDs or an
  uncertain prose boundary must never produce a retained decision.
- A harmless spec edit cannot mask a changed plan constraint. Multiple
  material changes require all affected gates to reopen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Compare the entire candidate design with the authenticated
  revision covered by the current explicit human approval for this feature.
  Never substitute the latest text, a previous comparison or a merge-group
  snapshot. Only a new human approval may establish a new baseline.
  [NEEDS CLARIFICATION: What evidence binds a human approval to a revision?]
- **FR-002**: Retain that approval automatically only if every difference is
  covered by a documented rule. In an ordinary prose paragraph allow a single
  interword space and a soft line break to replace one another without changing
  words, order or structure. Enumerate permitted typography substitutions.
  [NEEDS CLARIFICATION: Which typography substitutions qualify initially?]
- **FR-003**: Never apply prose rules to code, identifiers, commands, tables,
  semantic examples or meaningful whitespace. Treat changes to intent,
  negations, limits, requirements, constraints, contracts, risks and acceptance
  criteria as material, including within otherwise editorial changes.
- **FR-004**: Allow task completion ticks and only proven in-scope convergence
  additions. An added task, phase heading or cited requirement alone is not
  proof. Protect task identity, meaning, order and attached instructions.
  [NEEDS CLARIFICATION: What proves an appended task stays within scope?]
- **FR-005**: For material changes reopen clarification and later gates for
  a changed specification or expanded scope, task generation and later gates
  for a changed plan, and analysis and approval for changed tasks. Clear active
  approval attribution and reopen implementation and convergence if started.
  Preserve the decision history. Block work and merge on stale approval.
- **FR-006**: Require human review if provenance is missing, a comparison is
  ambiguous or a difference is not covered. Never create, restore or extend
  an approval by inference. Independent checks must block even if the agent
  failed to reset the ledger.
- **FR-007**: Show the approved revision (or why unavailable), affected
  artifact and location, relevant change, exact rule or reason, decision and
  next human action, including when none is needed. Distinguish retaining a
  decision from fresh validation.
- **FR-008**: Generated commands, agent reset decisions, pull request checks
  and merge-group checks must apply the same deterministic rules to the same
  positive and negative cases, evaluating the actual candidate in each context.
- **FR-009**: Retention must not waive constitutional duties, current checks,
  independent reviews or human merge. Keep observed evidence in ledger history,
  feature research or the pull request, never as notes in approved tasks.

### Key Entities

- **Approval baseline**: The feature, human decision, approver and exact
  specification, plan and ordered tasks that decision covered.
- **Comparison result**: The candidate's differences from that baseline,
  their classification and the resulting gate actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All permitted reflows, typography changes, ticks and proven
  follow-ups require zero repeat approvals and preserve the original attribution.
- **SC-002**: No material, mixed, ambiguous or unverifiable case permits work
  under the old approval. Include a changed number and a dropped negation as
  separate failures, plus a changed value in each protected context.
- **SC-003**: Every shared case yields the same approval decision and affected
  gates in the agent, pull request and merge group. No case bypasses a failing
  check, unresolved independent review or human merge decision.
- **SC-004**: For every shared case a maintainer can identify the baseline
  or missing evidence, affected text, reason and next step from the report
  without reconstructing the revision history.

## Assumptions

- Scope is implementation approval validity only. No reuse of check results,
  document rewriting, model-based equivalence, adoption flag or migration.
- This is independent of #174. Coordinate shared gate changes with #185
  without changing how review findings are enforced. Keep #160's evidence
  destinations.
