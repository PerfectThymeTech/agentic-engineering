# Feature Specification: Verify agent-mediated OneDrive saves

**Feature Branch**: `marvinbuss-cowork-live-architecture-simulation`

**Created**: 2026-12-16

**Issue**: #197

**Status**: Draft

**Input**: Let Cowork use an approved connector to persist a private test
record and let Workbench verify the actual saved results without a manual
handoff, a new service or an unsupported claim of success.

## Clarifications

### Session 2026-12-16

- Q: What should the operator see first when Cowork checks or saves a cycle? → A: One status line, then concise evidence and the next action; show one native decision card only when needed.
- Q: Which starting records should the first connector-mediated release support? → A: Both a new empty test record and later updates. A separate synthetic sample file may be used to check connectivity, never as a record commit.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Know whether a save is possible (Priority: P1)

An architect explicitly chooses a connector-mediated save. Before changing
the record, they learn whether Cowork can safely finish and verify the cycle.

**Why this priority**: Seeing a folder is not evidence of a safe write path.

**Independent Test**: Present a listing-only connection and a complete
controlled example. Check the first missing operation and the next action.

**Acceptance Scenarios**:

1. **Given** only a folder listing and a promise that uploads work, **When**
   the architect requests the new mode, **Then** no write is requested and
   the response identifies the missing guarantees without switching modes.
2. **Given** a connection that can return file contents but not their origin
   and revision independently of the conversation, **When** checked, **Then**
   the result is unsupported, not ready to save.
3. **Given** an existing direct or draft request, **When** the new mode is
   not selected, **Then** it follows its previous rules without connector work.
4. **Given** an explicitly new, empty private test destination, **When**
   onboarding is requested and all required capabilities are established,
   **Then** the initial record is created once and verified before the first
   cycle. Existing records are validated and resumed, never reinitialized.

---

### User Story 2 - Publish exactly the reviewed cycle (Priority: P1)

The operator sees what would change, obtains independent review and decides
whether to publish. Cowork performs the approved operations; Workbench checks
the actual saved files before the operator sees a verified result.

**Why this priority**: The operator must be able to trust the record rather
than a local preview, an upload acknowledgment or the author's assertion.

**Independent Test**: Use synthetic text and image artifacts and a simulated
connector. Vary the review, confirmation, destination, versions and saved
content independently. Even a successful simulation is labelled local.

**Acceptance Scenarios**:

1. **Given** a complete, independently reviewed cycle, **When** a named
   human confirms the exact current summary, **Then** only the agreed
   changes are eligible for publication and the completion marker follows
   verification of every earlier change.
2. **Given** a missing or same-author review, unresolved blocking decision,
   absent confirmation or changed approved content, **When** publication is
   requested, **Then** it is refused and the unmet gate is named.
3. **Given** a reported upload success, **When** any saved file is missing,
   duplicated, from a different location, stale, altered or unverifiable,
   **Then** the cycle is not reported as verified.
4. **Given** all artifacts and the final cycle marker read back from the
   approved location with matching identities, versions and contents,
   **When** verification finishes, **Then** the result identifies the
   record and cycle and distinguishes real evidence from a rehearsal.

---

### User Story 3 - Resume without repeating a publication (Priority: P1)

After an interruption the operator can tell what is safely recoverable
without overwriting someone else's work or approving a different revision.

**Why this priority**: Uncertain writes and stale sessions must not advance
the record twice.

**Independent Test**: Interrupt a controlled save before and after each
publication boundary, then resume with unchanged and conflicting evidence.

**Acceptance Scenarios**:

1. **Given** a competing operator or changed base, **When** a save starts
   or resumes, **Then** it stops without overwriting the other revision.
2. **Given** a partially published cycle, **When** the same operator resumes,
   **Then** Workbench checks the destination first and permits only missing
   work for the unchanged confirmed cycle, or stops for recovery.
3. **Given** a lost final acknowledgment, **When** a fresh read proves the
   exact publication already completed, **Then** no write or second
   confirmation is requested. A same-numbered but different cycle never qualifies.

### Edge Cases

- Treat a partial listing, transformed preview, truncated result, renamed
  duplicate or inaccessible file as insufficient evidence, not absence.
- Reject unexpected destinations, aliases, out-of-scope paths, stale review
  evidence, replayed confirmations and results belonging to another operation.
- If access expires or recovery evidence disappears, stop and identify the
  last verified step. Never assume no write occurred after a timeout.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require explicit selection of the new mode for one private,
  synthetic test record, both for first-time onboarding in an empty
  destination and subsequent cycles. Never initialize over existing content.
  Preserve existing direct and draft behavior.
  Never fall back automatically, expand permissions or access other records.
- **FR-002**: Before any write, establish destination identity, privacy,
  complete inventory, safe creation and replacement, exclusive ownership,
  durable recovery and an independent exact read-back path. Report each
  missing or unknown prerequisite and a safe next action.
- **FR-003**: Workbench must validate the proposed cycle and identify the
  exact approved target, base revision, changes, expected contents and
  publication order. Cowork alone requests connector operations; no manual
  import, external writer or direct connector access by the helper is required.
- **FR-004**: Preserve all existing human decisions and review limits.
  Require separate reviewer evidence for the current inputs, dispositions
  for blocking findings and explicit named human confirmation of the shown
  summary. Any relevant change invalidates the affected evidence. Neither
  simulated responses nor tool permissions count as human approval.
- **FR-005**: Refuse competing, stale or ambiguous writes. Verify each
  earlier change before advancing the final manifest. Check the published
  manifest, cycle identity and released lock before reporting completion.
- **FR-006**: Compare complete, fresh connector-originated read-back with
  the intended record, operation, item identities, revisions and exact
  contents. Reject conversation-only claims, copied expectations, previews,
  missing or inconsistent evidence, even if a local comparison succeeds.
- **FR-007**: Preserve progress across interruptions. Reconcile actual
  saved state before any retry. Resume only the original confirmed work
  with the original confirmer; otherwise stop without takeover or cleanup.
- **FR-008**: Lead with one status line, then concise evidence and one
  next action. Show one native decision card only when needed. Distinguish
  unsupported, awaiting a decision, interrupted, locally rehearsed and
  verified cloud results. Document the required evidence, limitations
  and recovery actions without exposing private identifiers or content.

### Key Entities

- **Test record**: One approved private destination and its current cycle.
- **Save request**: One ordered set of intended changes bound to a record,
  operator, base, working revision, review and confirmation.
- **Saved evidence**: An independently obtained observation of the destination,
  item identity, version and contents associated with a save step.
- **Recovery state**: The original request, ownership and verified progress
  needed to distinguish an unfinished operation from an already completed one.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every missing-prerequisite example identifies the gap before
  the first write. No existing direct or draft example changes mode.
- **SC-002**: A complete controlled cycle matches every intended text and
  image artifact, publishes its final marker once and remains clearly labelled
  as a rehearsal. No local example reports a verified cloud save.
- **SC-003**: Zero conflicting, incomplete, altered, unreviewed or
  unconfirmed examples produce a verified result or advance an unapproved cycle.
- **SC-004**: At every interrupted step, recovery either finishes the original
  cycle exactly once or names the unresolved state without another unsafe write.
- **SC-005**: A live success requires a fresh independent check of the entire
  committed cycle. If the connection cannot provide that evidence, the operator
  receives the specific limitation instead of a completion claim.

## Assumptions

- The approved connector may not support every operation. A safe refusal
  is an expected outcome, not proof that a live save worked.
- The simulation uses invented material only. It does not authorize
  production records, new permissions, sharing, deployments or replacing
  installed skills. No new application interface is required.
- An expressly authorized sample outside the record and working folders can
  establish individual connector capabilities, never a verified cycle.
