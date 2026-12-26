# Feature Specification: Grouped decisions in review escalation notices

**Feature Branch**: `copilot/feature-surface-grouped-review-decisions`

**Issue**: #191

**Created**: 2026-12-16

**Status**: Draft

**Input**: Help maintainers find grouped decisions from the escalation
notice without losing the option to reply in each thread.

## Clarifications

### Session 2026-12-16

- Q: How should the notice distinguish response paths? → A: Put usable grouped guidance first, then one compact list with a response label beside each thread.
- Q: Whose name should appear beside each pending thread link? → A: Show the original reviewer as plain text without a mention. Leave the escalation author in the linked conversation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Decide selected items together (Priority: P1)

As a maintainer on mobile, I want to open **Review decisions** from the
notice and choose which findings share a decision.

**Why this priority**: The current notice tells me to answer each thread
even when one comment would suffice.

**Independent Test**: Start from a notice for three eligible findings.
Follow its link and identify how to request a fix for just two of them.

**Acceptance Scenarios**:

1. **Given** a current index with eligible items, **when** the notice arrives,
   **then** it links directly to that comment and explains how to name only
   the chosen IDs with the current code in one new top-level PR comment.
2. **Given** two findings with different reasons for rejection, **when** I
   read the notice, **then** I can tell that a grouped rejection shares one
   reason and that I can reply separately in the linked threads instead.

---

### User Story 2 - Distinguish mixed next steps (Priority: P1)

As a maintainer, I want to tell which threads I can group and which need
an individual response before opening any of them.

**Why this priority**: Including an ineligible ID invalidates the selection.

**Independent Test**: Compare an undecided finding with a blocked fix
requiring a recheck in the original thread.

**Acceptance Scenarios**:

1. **Given** both items and a usable index, **when** I read the notice,
   **then** the index link and instructions precede a single list labelled
   “Grouped or inline” for the undecided item and “Inline only” for the
   blocked fix. Each link shows the original reviewer and status without
   pinging the reviewer. The blocked fix directs me to reply `triage: apply`
   in its thread after the fix lands.
2. **Given** additional index entries already waiting on triage, **when**
   the notice lists escalations, **then** it does not solicit another
   decision merely because those entries appear in the index.

---

### User Story 3 - Act without a usable index (Priority: P1)

As a maintainer, I want to answer an escalation immediately even if the
index hasn't been published or its choices can no longer be used.

**Why this priority**: A missing or outdated index must not delay a decision.

**Independent Test**: Read the same escalation with no index and with a
previously used code. Find how to ask a question in the original thread.

**Acceptance Scenarios**:

1. **Given** no verifiable grouped choice, **when** a notice is due,
   **then** it arrives on the normal schedule with inline instructions
   and no invitation to use an old selection.
2. **Given** a clarification round also needs answers, **when** the index
   is unreadable, **then** both requests remain in the same notice and
   distinguish the PR-level answers from the inline decisions.

### Edge Cases

- A change to the PR revision or to even an unselected finding can
  invalidate the entire code. Matching some IDs is not sufficient.
- A copied, hidden, duplicate, incomplete or oversized index cannot
  establish a usable choice. Untrusted text must not introduce links,
  mentions or instructions.
- A conversation marked resolved without a decision can still need input.
  A recorded decision awaiting resolution must not be offered for replay.
- If only a count is available, retain it and direct maintainers to the
  escalated PR conversations. Never invent links or attribution.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The existing notice MUST link directly to the unique trusted
  **Review decisions** comment on this PR when, and only when, its current
  choices include at least one notified escalation eligible under #161.
- **FR-002**: Grouped guidance MUST direct a maintainer to post one new
  top-level PR comment using one action, 1–30 distinct eligible IDs
  explicitly chosen and the current single-use code from the index.
  Explain `apply` (request a fix), `resolve` (verify a landed fix) and
  `reject` (append ` -- reason` shared by the selection). Never suggest
  blanket selection, preselect items or copy the live code,
  recommendations or evidence into the notice.
- **FR-003**: The notice MUST retain the escalation count, put the index
  link and grouped instructions first when usable, then show one compact
  list. Beside each pending thread's direct link, show the original
  reviewer as plain text without a mention, the status and the label
  “Grouped or inline” or “Inline only”.
- **FR-004**: The notice MUST retain actionable inline alternatives:
  `triage: apply`, `triage: reject <reason>`, `triage: <instructions>` and
  `triage: explain <question>` for more detail without deciding. Respect
  the specific next step for a blocked fix.
- **FR-005**: If the index or selection is missing, stale, ambiguous,
  claimed, consumed or otherwise unverifiable, the notice MUST give
  inline guidance without offering that selection. Keep all independently
  known thread details. Do not wait for publication or suppress the notice.
- **FR-006**: Guidance MUST NOT change recipients, timing, repeat suppression,
  other waiting reasons or which threads block progress. Only authorized,
  unblocked people with current write access decide. Preserve explicit
  selection, reason requirements and the audit reply in each selected
  thread. Neither the index nor the notice constitutes consent.
- **FR-007**: Maintainer documentation MUST explain the same current, mixed
  and fallback paths as the notice, including when to reply inline.

### Key Entities

- **Escalation notice**: The existing request for input, covering the
  threads that need a person, not every entry in the index.
- **Decision index**: The refreshed PR comment showing outstanding
  threads, stable IDs, next actors and, when available, a single-use code.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the current example, a maintainer reaches the index in
  one tap and can request fixes for two of three findings in one comment
  without deciding the third.
- **SC-002**: In mixed examples, every notified thread is identifiable
  and zero inline-only items are presented as eligible.
- **SC-003**: Across all fallback examples, every due notice gives a
  usable next step, with zero stale selections or extra reminders.
- **SC-004**: Focused, repeatable examples of all three paths agree with
  the maintainer guide and show no change in who can decide, the required
  evidence of each decision or which threads remain blocking.

## Assumptions

- The existing grouped and inline rules apply at decision time. A notice
  describes what was available when sent; the linked index may change.
- Scope is guidance only. No new commands, autonomous decisions, credentials
  or permissions. Publication, reconciliation, recovery and ledger policy
  stay with #180; escalation policy, retries and reminders stay with #181.
  Neither body-only findings (#185) nor PR gate details (#190) are in scope.
