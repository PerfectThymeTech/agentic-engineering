# Feature Specification: Stabilize Cowork handoff and review continuity

**Feature Branch**: `feature/cowork-architecture-workbench`

**Issue**: #169

**Created**: 2026-12-15

**Status**: Draft

**Input**: Restore the handoff, question, review and record guarantees of the
[Workbench design](../../cowork/architecture-workbench/docs/implementation-design.md)
in 1.3.1. This corrects existing behavior, not the scope of the framework.

## Clarifications

### Session 2026-12-15

- Q: What should a new participant see first in a pending handoff and how should it connect to diagrams? → A: Decision-first summary (A), then linked detail views; leave committed entry pages unchanged.

## User Scenarios & Testing

### User Story 1 - Trust a pending handoff (Priority: P1)

As the operator, I need to know whether the exact output can transfer to the
PC before spending the last review or presenting a misleading summary.

**Why this priority**: A rejected draft strands a cycle; a false success can
misrepresent an approval.

**Independent Test**: Transfer an unchanged, reviewed draft and compare with
copies missing a receipt, rewriting history or changing reviewed content.

**Acceptance Scenarios**:

1. **Given** a correction verified in round two, **when** a later date or
   diagram edit is reviewed in round three, **then** the earlier correction
   remains traceable and import succeeds if the correction still holds.
2. **Given** incomplete evidence or changed base, **when** transfer is
   checked, **then** the operator sees the failed checks and recovery path
   without a false verification, fourth review or change to the base.
3. **Given** two simultaneous local starts, **when** both target one idle
   record, **then** exactly one may own the cycle and safely resume it.

### User Story 2 - Keep decisions with people (Priority: P1)

As a decision maker, I need the record to distinguish open conditions, prior
choices, revised advice, scripted exercises and actual decisions.

**Why this priority**: A favorable score or a test answer cannot authorize a
decision.

**Independent Test**: Exercise a selection blocker, a later acceptance-only
blocker and a proposed replacement, then try mismatched dispositions.

**Acceptance Scenarios**:

1. **Given** an unanswered prerequisite, **when** its dependent checkpoint
   is attempted, **then** it remains blocked and names the missing answer.
2. **Given** an accepted option, **when** the ranking changes, **then**
   the original choice stays effective until a valid successor is accepted.
3. **Given** a scripted route or another person's answer, **when** review
   findings are reconciled, **then** neither counts as real authorization.

### User Story 3 - Resume an accurate conversation (Priority: P1)

As a participant, I need one clear choice at a time and an accurate account
of what I answered, skipped or asked to have explained.

**Why this priority**: Lost answers and extra choices change the meaning of
the interaction.

**Independent Test**: Explain twice, enter uncertainty, skip a conflict,
stop early, resume, and reopen an unanswered gate.

**Acceptance Scenarios**:

1. **Given** a pending question, **when** I request an explanation,
   **then** I see the same options again without spending another slot.
2. **Given** conflicting statements, **when** I skip, **then** both remain
   attributed and open, and the follow-up has a verification owner.

### User Story 4 - Continue from the final record (Priority: P2)

As a new participant, I need to find the effective decisions, blockers,
evidence, diagrams and next meeting actions without reconciling stale pages.

**Why this priority**: Contradictory summaries hide risk even after import.

**Independent Test**: Change an answer, a recommendation and a flow before
final review; follow all affected links and compare every dependent view.

**Acceptance Scenarios**:

1. **Given** a revised design, **when** the pack is prepared, **then** the
   brief, options, decision links, counts and view labels agree with the
   latest state while manual notes survive.
2. **Given** no image renderer, **when** source views exist, **then** the
   operator sees source-only status, not a claim of visual inspection.

### Edge Cases

- A brief or glossary correction has no corresponding register edit.
- A historical selection lacks modern proof. An earlier correction is
  reversed, or a material edit arrives after the final review.
- A review receipt proves file consistency but not reviewer independence.
- A writer fails before or after publication. A stale writer tries to resume,
  another client syncs, or private staging is unavailable.
- A clarification is partial, deferred, capped, or skipped at a gate.
  Conditional routes overlap, scores tie, or a sourced fact is extrapolated.

## Requirements

### Functional Requirements

- **FR-001**: The operator MUST get the same transfer checks on the final
  draft against its actual base as at PC import. Before the last review,
  surface existing defects separately from the outstanding review itself.
  Distinguish rejected, unverified private stage and verified pending import;
  none is a commit or evidence of independent review.
- **FR-002**: Check record, base, cycle, version and build identity, complete
  handoffs, evidence authorization before use, actual event order, creation
  cycles and final reviewed inputs. Missing proof MUST NOT be reconstructed
  from claims. Preserve existing idle records; never silently convert work
  in progress.
- **FR-003**: Preserve past cycles, reviews, traces and accepted decisions.
  Append corrections. Bind each settlement to the reviewed change, including
  prose-only fixes. Recheck affected corrections on later revisions; reject
  stale, reversed or unreviewed changes. Keep the three-review ceiling and
  permit valid final dispositions without another substantive edit.
- **FR-004**: Record blockers against their subjects and enforce them at
  selection (CP3) and acceptance (CP5) as applicable, including follow-ups.
  Separate advice, legacy choices, proposed replacements and accepted
  decisions. Changed decision terms require fresh authorization.
- **FR-005**: A real disposition (CP6) MUST match the named actor, answer,
  finding and reviewed state. Never infer an actor from ownership. Scripted
  events MUST remain distinct and cannot grant real authority.
- **FR-006**: Serialize competing local writers; reject stale ownership and
  protect interrupted publication and exact retries. Before copying, check
  that preparation can stage safely. Explain the limits of local protection
  across independently synchronized devices.
- **FR-007**: Every question variant MUST present one native card with
  unknown, three distinct answers and Explain, plus built-in free text only.
  Persist answers before advancing. Explain repeats the card. Information
  Skip records unknown with a verification role; gate Skip grants nothing.
  Preserve conflicts, uncertainty, one pending card and reopen history.
- **FR-008**: Reconcile live budget, repeats, gates, stops, deferrals and
  meeting backlog separately. Reflect actual final selections, links,
  unresolved conditions, findings and counts across the brief, decision
  pages, meeting materials and pending-cycle entry point. Lead the pending
  summary with status, blockers and owners, then effective versus proposed
  choices and links to the separate applicable diagram views. Preserve manual
  content, prior packs and the committed entry pages until publication.
- **FR-009**: Recompute weighted totals and identify ties, branch precedence,
  unsupported reversals and uncovered alternatives. Keep claims within
  sourced scope, including affiliation, retention, permissions and ownership;
  identify unresolved inferences explicitly.
- **FR-010**: Require views appropriate to maturity, including context,
  container, Microsoft solution, key sequences and draft security/data flow
  at candidate maturity. Check labels, boundaries, ordered endpoints,
  confirmation paths and mappings against the record. Distinguish missing
  source, unavailable rendering and verified current images.
- **FR-011**: Evaluate actual handoff separately from commitment, use current
  check totals and consistent scripts, and identify unobserved UI, rendering,
  reviewer isolation and onboarding as unverified. Align both distribution
  layouts, all roles, operator guidance and change history.

### Key Entities

- **Cycle**: base, working revision, build, evidence, review rounds and handoff.
- **Question and decision**: actor, presented choices, response history,
  prerequisites, effective choice, recommendation and proposed successor.
- **Review**: revision, report, receipt, findings, corrections and dispositions.
- **Publication**: local ownership, exact retry state and durable completion.
- **Derived view**: final facts, uncertainty, source references and manual notes.

## Success Criteria

### Measurable Outcomes

- **SC-001**: All four fresh synthetic scenarios (sparse, conflict, rich and
  blind review) reach verified pending handoff without manual artifact
  correction. Score packaged simulations and observed live runs separately;
  missing live evidence means blocked, not passed.
- **SC-002**: Every negative control for history, receipts, chronology,
  unauthorized choices, displaced writers and substantive drift is refused;
  no fourth review, fabricated approval or second publication succeeds.
- **SC-003**: Three consecutive cycles retain earlier evidence, effective
  choices and meeting history through deferral and valid supersession. In
  each of at least three simultaneous local races exactly one writer wins.
- **SC-004**: All observed cards have five named choices plus one free-text
  path. Two Explain repeats and an early stop preserve correct counts across
  resume; no Skip creates an assumption or gate approval.
- **SC-005**: No unresolved local link, contradictory decision state, stale
  count or missing required source remains in a passing handoff. Every
  applicable quality rubric row scores at least 3/5 when observed.
- **SC-006**: Both layouts from clean repeat builds match byte for byte per
  distribution artifact and identify the same reviewed build and twelve roles.

## Assumptions

- Scope is Workbench stabilization only, using disposable fictional records.
  No customer material, production writes, sharing, deployment, release or
  real approvals are included. No project decision follows from this work.
- Live evaluation requires separately authorized access to the verified
  candidate. Confirm standard Claude Opus 5.5 visibly before every submission
  and on resume; stop if unavailable, ambiguous or reverted. No Auto or Fast.
- Existing operator confirmation for publication (CP8), review limits and
  optional activity gates remain in force. Local tests cannot certify sync,
  actual user interaction, independent execution or production readiness.
