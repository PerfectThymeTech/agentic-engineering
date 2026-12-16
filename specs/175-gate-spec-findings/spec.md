# Feature Specification: Account for body-only spec review findings

**Feature Branch**: `copilot/fix-sdd-gates-green-status`

**Issue**: #175

**Created**: 2026-12-16

**Status**: Draft

**Input**: Restore Constitution V: a required finding must be fixed or
explicitly dismissed by a person with a reason, even without a review thread.
In the [reported example](https://github.com/PerfectThymeTech/agentic-engineering/issues/175),
the green check preceded the review. It does not establish a later pass,
a merge, or identical framework versions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See every required change once (Priority: P1)

As a maintainer, I need to know what still blocks merge even when the
reviewer cannot attach a comment to a changed line.

**Why this priority**: Zero threads can mean a missing anchor, not a clean review.

**Independent Test**: Start implementation with a failing offline replay of
the reported case. Observe the effective required check and its instructions.

**Acceptance Scenarios**:

1. **Given** a ready SDD PR with a complete ledger, no open threads, no
   triage lock and a prior green result, **when** the trusted same-head
   `COMMENTED` review says **Changes requested** with two MAJOR changes
   only in its body, **then** merge is blocked with two actionable items,
   even if the bot publication starts no other workflow.
2. **Given** those findings, **when** events repeat out of order and one
   finding also appears inline, **then** there are still two items with
   their sources linked. Disposing of one leaves exactly one blocker.
3. **Given** a complete, consistent, advisory-only review, **when** all
   other checks pass, **then** the notes remain visible without blocking.

---

### User Story 2 - Trust the result for the revision being merged (Priority: P1)

As a maintainer, I need the required result to reflect the current review,
not the order in which checks finish.

**Why this priority**: A warning beside a green required check cannot stop a merge.

**Independent Test**: Compare readiness before, during and after a review,
then repeat after a push and in the merge queue.

**Acceptance Scenarios**:

1. **Given** a required review, **when** the PR leaves draft or changes
   head, **then** it cannot pass while the current review is pending,
   unavailable or incomplete. A late success for an old head cannot clear it.
2. **Given** a prior pass, **when** a required re-review starts or review
   evidence changes, **then** the previous result cannot authorize merge.
   A delayed older evaluation cannot overwrite a newer blocker.
3. **Given** a queued PR, **when** the queue evaluates a combined revision,
   **then** it checks the participating PR's reviewed head and current
   findings. Uncertain correspondence blocks with recovery steps.

---

### User Story 3 - Resolve or recover without an inline anchor (Priority: P1)

As a contributor, I need a way to act on each outstanding item and show
who decided what and why.

**Why this priority**: A blocker without a usable decision path can strand a PR.

**Independent Test**: Follow the check's instructions for an unanchored
finding and for an older review with no reliable record.

**Acceptance Scenarios**:

1. **Given** an item without a thread, **when** triage verifies a landed
   fix or accepts a permitted, reasoned human dismissal, **then** the
   check reflects the disposition and links its evidence to the original item.
2. **Given** an open change, **when** someone only asks for a fix, resolves
   a thread, or supplies an invalid dismissal, **then** it stays open and
   the responsible person can see what is missing.
3. **Given** an irreconcilable legacy review, **when** a maintainer follows
   the upgrade instructions, **then** a fresh trusted review can replace
   missing evidence even on the same head, without erasing known findings.

---

### Edge Cases

- A changes-requested verdict with no required items, conflicting copies
  of one ID, or a truncated publication is not an advisory-only review.
- A copied review, lookalike author, unrelated workflow or different PR
  sharing a commit cannot establish or dismiss a finding.
- A later clean review cannot silently drop an earlier unresolved change.
  Two similar findings with distinct identities are not duplicates.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require current independent spec review for ready SDD feature
  and bug PRs. Preserve draft progress checks and manual fork handling.
  [NEEDS CLARIFICATION: Which other PRs and automation modes require this evidence?]
- **FR-002**: Publish a supported, structured record of the verdict and
  complete finding set, including an explicit empty set for a clean review.
  Verify its origin against the trusted workflow, repository, PR, reviewed
  revision and published review ID. Neither a label, review state, author
  name nor copied text suffices.
- **FR-003**: Give each finding a stable ID, severity, requirement or
  location, rationale, requested change or advisory intent, and disposition.
  Match body and inline copies once by identity. Link unanchorable items
  from the existing triage index with the next actor and an available action.
- **FR-004**: Block on every required change, including BLOCKING and MAJOR
  changes. Keep genuinely advisory notes visible and non-blocking.
  [NEEDS CLARIFICATION: Which severities may be advisory?]
- **FR-005**: If required evidence is missing, malformed, incomplete,
  contradictory or unverifiable, withhold success and explain why and how
  to recover. Ignore unrelated or forged records as proof of any outcome.
- **FR-006**: Invalidate or refresh the actual required `SDD gates` result
  on review start, publication, failure, changes to evidence and dispositions,
  even without a follow-up event. Never allow a pass while required review
  is outstanding. Preserve all other gate, thread, triage and CI obligations.
- **FR-007**: Reconcile the authoritative review history on reruns, pushes
  and merge groups. Reject stale or superseded evidence for the current
  head, retaining prior findings and their disposition history. Repeated
  and out-of-order deliveries must give the same final result.
- **FR-008**: Reuse #154's triage decisions and evidence rules, not another
  decision channel. Closing as fixed requires a landed fix and relevant
  passing verification for the exact head or matching patch. A push, request
  to apply, or unrelated green check is insufficient.
- **FR-009**: Only an unblocked human with current write access may explicitly
  dismiss an eligible item with a reason. Link the person's decision and
  reason to each named finding in its current context. Reject blanket,
  ambiguous, stale, edited, replayed or unauthorized decisions.
  [NEEDS CLARIFICATION: Which required findings may a human dismiss?]
- **FR-010**: Document severity and dismissal rules, upgrade order, how to
  diagnose a blocked result and how to obtain a fresh review when legacy
  evidence cannot be reconciled. Never infer approval during upgrade.

### Key Entities

- **Review**: A trusted publication for one PR revision with a verdict and findings.
- **Finding**: One concern with a stable identity across its published copies.
- **Disposition**: The item's current status and traceable evidence for any closure.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Story 1 yields exactly 2, 2, 1 and 0 open items after
  publication, replay with an inline copy, first valid disposition and
  final valid disposition. Only the last permits success, all else green.
- **SC-002**: No tested ordering, head change or queue evaluation permits
  merge on missing or invalid required evidence. Complete advisory-only
  and clean reviews add zero blockers.
- **SC-003**: Every closed required finding links to verification or an
  eligible person's reason. No invalid decision changes that count.
- **SC-004**: A maintainer can identify the next actor and action for each
  blocked case and recover a legacy review without bypassing any check.

## Assumptions

- The framework keeps independent spec and Copilot code review, required
  CI, human approval and human merge. No extra permissions, consumer
  ruleset changes or consumer rollout are in scope.
- [#154](https://github.com/PerfectThymeTech/agentic-engineering/issues/154)
  supplies the existing attribution, evidence and decision rules. This fix
  extends their coverage without changing unrelated review triage.
