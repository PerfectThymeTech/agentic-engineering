# Feature Specification: Missing hosted triage lock events

**Feature Branch**: `copilot/bug-reconcile-hosted-triage-lock-events`

**Issue**: #241

**Created**: 2026-12-18

**Status**: Draft — tracking only

**Input**: [Bug #241](https://github.com/PerfectThymeTech/agentic-engineering/issues/241).
Restore reliable agreement under [#215 FR-001–FR-005](../215-fix-review-history/spec.md#functional-requirements)
and its [review-history contract](../215-fix-review-history/contracts/review-history.md),
separately from #175 and against the trusted default branch. A missing lock
start can make a human instruction appear to belong to the wrong round.

The [Q3 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
stands: keep #185 blocked, its local patch unpublished and review rechecks
on hold. No implementation, trust change, activation, dispatch, publication
or merge is authorized. The scenarios below are future acceptance tests.

### Evidence at PR #185 head `e4da6d6a27fd785ac900f8a6c038a26613ab2869`

| Observation (UTC, 2026-12-18) | Effective reader | REST timeline: pages / events / starts | GraphQL labels: pages / events / starts |
| --- | --- | --- | --- |
| [Sweep, 09:51:08–09:51:15](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50268672513/job/155049917732) | `beb46bd6b4ec8da3bca8a0ad9b4337e6518973bf` | 7 / 649 / 12 | 1 / 67 / 19 |
| [Gate rerun, 12:30:30–12:30:38](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50267688441/job/155136427415) | `2d6a09986e4f7c34d326f3c83c6e3df7419d42f2` | 7 / 650 / 12 | 1 / 67 / 19 |

Both stopped with “round starts disagree”. The gate's event base was the
sweep revision, not the effective gate reader. #241 reports five differing
boundaries out of seven in replay and a later local match on all 19 event
identities, actors and UTC times. Neither the totals nor that local read
establish the cause, hosted visibility or recovery.

At the trusted baseline `332def3`, [gates](https://github.com/PerfectThymeTech/agentic-engineering/blob/332def3d0abc6ca9b5dc65502214f13660e79b31/.github/workflows/sdd-gates.yml#L45-L53)
and [sweep](https://github.com/PerfectThymeTech/agentic-engineering/blob/332def3d0abc6ca9b5dc65502214f13660e79b31/.github/workflows/sdd-triage-sweep.yml#L322-L327)
use workflow tokens with pull-request write access but different issue
permissions (write and read respectively). This describes configuration,
not which events either job could see. The page counts do not establish
that every continuation was followed.

## Clarifications

### Session 2026-12-18

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7849885476)
to [P241a](https://github.com/PerfectThymeTech/agentic-engineering/blob/5072ee2a5bf8d964e8ce1d5d7e031351a73523b8/specs/241-hosted-lock-history/questions.md)
on specification `947a46c`:

- Q1 (A, FR-002/003/007, SC-001/002): What proves incident recovery? →
  Each hosted reader must match all seven boundaries and all 19 incident
  starts by event identity, actor identity and UTC time.
- Q2 (A, FR-001/004–006): When may a separate assessment be considered? →
  Document a reproducible hosted omission and why no permitted correction
  restores the feed. A confirmed underlying cause is not required.

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7850230380)
to [P241b](https://github.com/PerfectThymeTech/agentic-engineering/blob/23e80cbaf9d2ec77a64d87950e7d653e55d04777/specs/241-hosted-lock-history/questions.md)
on specification `c3f7713`:

- Q3 (A, FR-007, SC-001/002; review method superseded below): What if the original replay record is unavailable? →
  A maintainer may verify a reconstruction from original events and replies.
  Every start and boundary must be traceable; uncertainty blocks recovery.

### Session 2026-12-20

- Q3 (FR-007, SC-001/002): How is a reconstruction verified? →
  [@marvinbuss revised P241b Q3](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7896903367)
  on `a0a241b`: automated comparison and independent agent review replace
  manual inspection of every event by the maintainer. The maintainer must
  still approve the exact sanitized report. This changes only the review
  procedure, not the [Q7 stop](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7887751481).

### Session 2026-12-21

- FR-007, SC-002: How is hosted recovery verified? →
  [@marvinbuss’s decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7907034597)
  after `789f047`, [applied on request](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909473781):
  two levels. Read-only diagnostics establish what gates, sweep and
  pre-check can show, each separately; [#254](https://github.com/PerfectThymeTech/agentic-engineering/issues/254)
  owns that workflow. A separate, independently reviewed controlled
  integration procedure covers the locked snapshot and publication.
  This replaces the assumption that one no-write procedure proves all five
  contexts, and the in-reader mechanism of [P241c Q4](questions.md#q4-hosted-identity-proof--a) for them.
  Q1's threshold, the Q7 evidence and the [Q9 stop](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7906706153)
  stand. Nothing here authorizes live execution.

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909888648)
to [P241d](https://github.com/PerfectThymeTech/agentic-engineering/blob/dd93201d89ac4ac8c34abaff52a66e0f3e2e2731/specs/241-hosted-lock-history/questions.md)
on specification `6409b86`:

- Q10 (A, FR-007, SC-002): Where is the controlled integration procedure
  written and reviewed? → Outside this feature. This feature delivers the
  offline work and acceptance criteria only; [#258](https://github.com/PerfectThymeTech/agentic-engineering/issues/258)
  writes and independently reviews the procedure, and #254 / [#257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257)
  own the diagnostics. T008 records all five stages as unverified and names
  those owners.
- Q11 (A, FR-007, SC-002): Must the locked stages prove the #185 starts
  under a real lock on #185? → Yes. Only a real lock on #185, taken by
  trusted triage under separate future written authorization naming that
  run, may qualify. Until then both stages remain unverified.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Locate the first affected decision (Priority: P1)

A maintainer needs to distinguish a missing event from a changed decision.

**Why this priority**: A clean last page does not prove coverage.

**Independent Test**: Start with a failing regression using sanitized
fixtures for the omitted events and a complete control. Retain the order
and relative times of acquisitions, instructions and trusted replies.

**Acceptance Scenarios**:

1. **Given** the first omission [39735483882](https://api.github.com/repos/PerfectThymeTech/agentic-engineering/issues/events/39735483882)
   and missing decisive start [39825376520](https://api.github.com/repos/PerfectThymeTech/agentic-engineering/issues/events/39825376520),
   **when** comparing each sensitive reply, **then** the latter is the
   applicable start for the [first affected reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#discussion_r4975170524)
   on the complete side. Report disagreement and block.
2. **Given** restored agreement, **when** page breaks change, **then**
   each thread and instruction retains its verified boundary and
   disposition without a third source.
3. **Given** a reconstructed reference with matching totals, **when** even
   one boundary cannot be traced to its original start and reply, **then**
   reject the reference and leave recovery unverified.
4. **Given** an approved report, **when** the input digest, incident revision,
   observations or underlying evidence change, **then** block replay until
   comparison, independent review and report approval are repeated.

---

### User Story 2 - Keep uncertain decisions on hold (Priority: P1)

A reviewer needs every stage to stop rather than act on incomplete evidence.

**Why this priority**: An earlier success cannot validate a later read.

**Independent Test**: Vary the evidence at one stage at a time, including
after lock acquisition and just before publication.

**Acceptance Scenarios**:

1. **Given** equal totals but different applicable starts, **when** any
   stage checks history, **then** it blocks without declaring no work
   and releases any lock it owns.
2. **Given** no decision depends on a resolved thread's boundary, **when**
   reviews are evaluated, **then** no extra confirmation is required and
   open threads still block independently.
3. **Given** all seven boundaries agree but one reader cannot verify a
   start that affected no decision, **when** assessing recovery for #185,
   **then** the hold remains in force.
4. **Given** passing diagnostics for gates, sweep and pre-check and an
   unlocked replica of the locked stages, **when** assessing recovery for
   #185, **then** the locked snapshot and publication remain unverified
   and the hold remains in force.

---

### User Story 3 - Evaluate an alternative separately (Priority: P2)

A maintainer needs to know whether independent evidence could establish
the missing starts within existing hosted limits.

**Why this priority**: Restoring the original views comes first.

**Independent Test**: Compare a pure omission with reordered, substituted,
wrong-PR and incomplete histories in a separate policy assessment.

**Acceptance Scenarios**:

1. **Given** a proven omission, **when** every independent event matches
   within bounds, **then** the result is evidence for human review only.
2. **Given** a single contradiction or an exhausted budget, **when** the
   assessment ends, **then** it cannot support changing trust.

### Edge Cases

- An escalation may have a different boundary from the last reply.
  A later unrelated start cannot move either boundary.
- A repeated page, missing cursor, ambiguous same-time events or a changed
  head cannot be repaired by a matching count or a later local read.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Compare effective reader revisions, actual token visibility
  and pagination first on the same stable PR and head. Verify REST next
  links and GraphQL cursors to explicit exhaustion. Distinguish configured
  permissions from observed access and unknown values from zero. Keep
  diagnostics within #215's safe fields; never expose tokens or raw history.
- **FR-002**: Preserve the two-source decision rule. For each sensitive
  resolved thread compare the latest lock start at or before each relevant
  trusted reply, including the latest escalation's own start. Compare
  pending decisions by thread and instruction, not aggregate blocker counts.
- **FR-003**: Gates, sweep, triage pre-check, locked snapshot and publication
  must agree for equivalent observations and revalidate fresh evidence.
  Missing or conflicting decisive evidence must stop the affected PR before
  actionable counts, no-work claims, dispatch or publication. Preserve
  independent review, decision authority, other blockers and lock cleanup.
  Never retry triage to repair a read.
- **FR-004**: Before considering a separate human-reviewed trust-policy
  assessment, document a reproducible hosted omission and why no correction
  permitted under FR-001 and FR-006 restores the original feed. The underlying
  cause may remain unknown. This evidence does not authorize a fallback.
  Corroboration requires both original reads to finish successfully
  and the PR timeline's lock starts
  to be an exact, strictly shorter ordered subsequence of GraphQL's.
  Never union histories, vote, infer from current labels or run times,
  or switch sources automatically.
- **FR-005**: Such a proposal must independently match the **entire**
  relevant GraphQL sequence to original repository issue events, not just
  the gaps. Require repository, PR, event and trusted actor identities,
  action, label, UTC time and order to match one for one. Reject partial,
  ambiguous, contradictory, out-of-scope or changing evidence.
- **FR-006**: Require finite page, request and elapsed-time limits within
  existing hosted permissions and capacity. Stop on timeout or exhaustion;
  no permission increases, new infrastructure or unbounded scans. The
  reported 82-page diagnostic is a feasibility concern, not a budget.
- **FR-007**: Require separate explicit human approval for any trust change.
  Before a maintainer can authorize #185 to resume, each of the five
  hosted stages in FR-003 must be verified to match all seven decision
  boundaries and all 19 incident starts by event identity, actor identity
  and UTC time, at one of two separately reviewed levels:
  - **Read-only diagnostics** for gates, sweep and pre-check, each reported
    separately with pinned trusted reader logic. Before any run, independent
    review must establish job equivalence with that stage, identity binding,
    isolation from PR state, finite budgets and safe per-stage reporting.
    #254 / #257 own this workflow; this feature implements none of it.
  - **Controlled integration verification** for the locked snapshot and
    publication, under a separate, independently reviewed procedure owned
    by #258. Only a real lock on #185, taken by trusted triage under
    separate future written authorization naming that run, may qualify.
    That run's own lock start and release are accounted for separately
    from the 19 pinned starts and seven boundaries, whose original
    observations stay unchanged, as #258's acceptance criteria require.

  An unlocked replica, simulated lock, different PR, skipped source or
  another stage's result is not proof. Three diagnostic matches are not
  five verified readers. Neither this specification, #254 nor #258
  authorizes live execution, a lock or a triage run; each level needs its
  own explicit authorization. This feature delivers the offline work and
  these acceptance criteria only. It records every stage as verified,
  failed or unverified with its owner and the missing proof traceable;
  completing it does not establish recovery.
  #237's evidence and the #224 post-claim interval in #253 are separate;
  the #185 reference and its results prove neither.
  For a reconstructed reference, privately automate comparison against
  authenticated original GitHub events and replies **and** the archived
  replay. Trace all 19 ordered starts and seven boundaries by identity,
  UTC time, order and eligibility. Preserve each observation separately.
  Missing, contradictory or ambiguous evidence stops verification.
  An agent independent of the reconstruction author must review the
  reconstruction and source evidence and issue a sanitized report tied to
  the exact reference version, digest, incident revision and observations.
  Keep private trace links, identities and raw records out of GitHub and logs.
  Accept the reference for offline work only after explicit maintainer
  approval of that exact passing report and receipt of the matching sanitized
  input. Repeat verification and approval on any change. Neither the report
  nor offline results prove runtime behavior.
  This incident check does not expand routine reads. Verification alone
  never lifts the #185 hold.

### Key Entities

- **Acquisition**: An original addition of `sdd:review-triage` starting a round.
- **Decision boundary**: The applicable acquisition for a trusted reply
  under the [existing decision model](../215-fix-review-history/data-model.md).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Replay identifies both cited acquisitions and the first
  affected reply, with five differing and two matching boundaries before
  restoration and seven matching boundaries in the complete control.
  Require independent review of automated checks tracing 19/19 starts and
  7/7 boundaries, separately accounting for each observation's omissions.
  Self-review, stale or absent sign-off, or missing or mismatched sanitized
  input must each block offline use.
- **SC-002**: All five stages agree on every applicable boundary and
  pending instruction for equivalent complete evidence. For #185, require
  7/7 boundaries and 19/19 matching starts at each stage: gates, sweep and
  pre-check by reviewed read-only diagnostics, the locked snapshot and
  publication by controlled integration verification under a real lock on
  #185. Equal counts with a different event, actor or UTC time fail; any
  stage without its own proof stays unverified and names its owner (#254 /
  #257 or #258). Routine cases gain no new read and lose no blocker.
- **SC-003**: Every incomplete case stops visibly with zero downstream
  actions based on that read and no stranded lock.
- **SC-004**: Without both the hosted reproduction and the documented
  limits of permitted corrections, a separate assessment remains blocked.
  With both, an unknown cause alone does not block consideration. No
  assessment outcome alone changes trust or resumes #185.

## Assumptions

The hosted logs summarize reads, not the seven individual comparisons.
Neither availability of the original replay nor a verified reconstruction
is assumed. Use sanitized evidence; never infer missing details from totals
or assume different credentials see the same history. No hosted run of
either verification level, lock or triage run on #185 is authorized;
until one is, all five stages remain unverified and #185 stays frozen.
