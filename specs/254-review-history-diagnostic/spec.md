# Feature Specification: Diagnose hosted review history without changing PR state

**Feature Branch**: `copilot/feature-diagnose-hosted-review-history`

**Issue**: #254

**Created**: 2026-12-21

**Status**: Draft

**Input**: [Feature #254](https://github.com/PerfectThymeTech/agentic-engineering/issues/254).
The offline investigation of #241 in #247 cannot establish whether hosted
readers agree today. The [maintainer decision on #247](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7907034597)
splits hosted verification into two levels and assigns the read-only
diagnostic workflow to this issue. It does not authorize a hosted run.
The review-history rules come from [#215's reader contract](../215-fix-review-history/contracts/review-history.md)
and [decision model](../215-fix-review-history/data-model.md); this feature
observes them and changes neither.

The #185 hold stands. A passing diagnostic does not unblock #185, #237 or
#224. #185's incident reference stays separate from #237's evidence and from
the #224 post-claim interval tracked in #253.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tell an incomplete read from a changed observation (Priority: P1)

A maintainer runs the diagnostic once, with separate written approval, and
learns for each eligible stage whether its trusted reader sees the same
history as the reviewed reference today. If not, the outcome names which
kind of problem it is: an incomplete REST timeline, an inconsistent GraphQL
view, a reader that skipped a source, or an observation that changed.

**Why this priority**: Without this distinction a maintainer can't tell
whether a disagreement is a visibility gap, a reader defect or new activity.
Counts alone (12 versus 19 starts on #185) don't locate the cause.

**Independent Test**: Offline, replay the 19-start, 7-boundary control and
each fault class through every eligible stage's own reader logic. Each case
yields one fixed outcome per stage and no other output.

**Acceptance Scenarios**:

1. **Given** both fully paginated views match the reference on all 19
   starts and all 7 boundaries, **when** a stage is diagnosed, **then** it
   reports present agreement for that stage only, with the observation time
   and reader revision, and states that this is not historical reconstruction.
2. **Given** the REST timeline omits a start that GraphQL returns,
   **when** a stage is diagnosed, **then** it reports an incomplete REST
   timeline, not agreement and not a GraphQL fault.
3. **Given** GraphQL returns a start the reference doesn't hold, or holds it
   with a different event ID, actor ID, action, label, UTC time or order,
   **when** a stage is diagnosed, **then** it reports an inconsistent GraphQL view.
4. **Given** a stage's reader skips the independent view because it found
   no decisive boundary, **when** that stage is diagnosed, **then** it
   reports the skipped source and never counts it as agreement.
5. **Given** the head, history or reference changes during or between the
   reads of one stage, **when** that stage finishes, **then** it reports a
   changed observation and no comparison result.
6. **Given** equal totals with one substituted event at the same UTC time,
   **when** compared, **then** the stage reports a mismatch, not agreement.

---

### User Story 2 - Verify isolation before any hosted run (Priority: P1)

An independent reviewer confirms, from the code, the compiled workflow and
offline tests alone, that the diagnostic can't change PR state, locks or
other automation and can't grant any authority.

**Why this priority**: Normal gate, sweep and triage runs can write state or
start downstream work. A diagnostic that could do the same would risk the
incident it's meant to explain.

**Independent Test**: Run the negative transport tests and inspect the
compiled workflow, without a hosted run.

**Acceptance Scenarios**:

1. **Given** any request that would create, change or delete state, **when**
   the diagnostic's transport receives it, **then** it refuses before
   sending and the stage stops with a fixed reason.
2. **Given** the compiled workflow, **when** a reviewer inspects it, **then**
   it shows a manual maintainer trigger on the default branch only, no
   event triggers, no write effects, no artifacts, no caches, no outputs
   another job or workflow consumes, no dispatches and no shared lock or
   cancellation group with normal checks.
3. **Given** the diagnostic finishes with any outcome, **when** normal
   checks run on the same PR afterwards, **then** their inputs, required
   checks and results are unaffected by it.

---

### User Story 3 - Keep unprovable stages visibly unverified (Priority: P1)

A maintainer sees which stages this diagnostic can't establish and why,
instead of a partial result presented as proof.

**Why this priority**: Three diagnostic matches aren't five verified
readers. An unlocked replica isn't equivalent to the locked snapshot.

**Independent Test**: Run the offline control and confirm the locked
snapshot and publication are always reported unverified, and that a stage
whose equivalence can't be demonstrated reports why.

**Acceptance Scenarios**:

1. **Given** any run, **when** outcomes are reported, **then** the locked
   snapshot and publication stages are `unverified` and point to the
   separate controlled integration verification.
2. **Given** a stage whose reader revision, identity, effective access or
   scope can't be demonstrated equal to its hosted job, **when** diagnosed,
   **then** it reports `equivalence not established` with a fixed reason
   and no comparison result.

---

### User Story 4 - Follow a safe operator procedure (Priority: P2)

A maintainer who has separate written approval for one hosted run follows a
documented procedure: preconditions, trigger, caps, how to stop, how to read
outcomes and what a pass does not mean.

**Why this priority**: The procedure only matters once the design is
reviewed and a run is authorized, which this feature does not do.

**Independent Test**: A reviewer walks through the documented procedure
against the compiled workflow and finds every precondition enforced or
explicitly checked by the operator.

**Acceptance Scenarios**:

1. **Given** no recorded written approval, missing inputs or an unreviewed
   reference, **when** a maintainer follows the procedure, **then** it says
   to stop before triggering a run.
2. **Given** a passing diagnostic, **when** the maintainer reads the
   documentation, **then** it states that the result does not unblock #185,
   #237 or #224 and grants no repair, review, readiness, publication,
   activation or merge authority.

### Edge Cases

- A partial or repeated page, a missing or non-advancing cursor, or a
  missing next link stops that view as incomplete; a later page can't
  repair it.
- Duplicate events, or two events at the same UTC second whose order the
  view can't establish, are ambiguous, not agreement.
- New label events after the reference's boundary are drift. They're
  reported as a changed observation for present agreement and never
  re-interpreted as part of the incident.
- A reference bound to a different repository, PR, incident or version is
  rejected before any read. #185's reference is never applied to #237,
  #224 or #253.
- Rate-limit headroom below the reserve, an expired time cap or any
  uncertain visibility (an authorization error, a hidden or unknown
  actor) stops the run with a fixed reason.
- A request to run on a PR branch, a fork, or code other than the trusted
  default branch is refused.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Define two levels. **Level 1**, this diagnostic, covers only
  the gates, sweep and triage pre-check stages. **Level 2**, controlled
  integration verification, covers the locked snapshot and publication. It
  needs a real lock and is a separate, independently reviewed procedure
  that this feature documents but never runs. Report both Level 2 stages as
  `unverified` in every outcome. Never report a simulated lock, another
  stage's reader or a skipped source as proof for any stage.
- **FR-002**: For each Level 1 stage, run that stage's own trusted reader
  logic from one pinned default-branch revision; don't reimplement it.
  Demonstrate, for each stage independently, the reader revision, stage
  equivalence (inputs, source order, pagination, validation and boundary
  rules), the identity the reads authenticate as, the observed effective
  access and the scope (repository, PR and head). Never infer equivalence
  from job names or permission declarations. If any item can't be
  demonstrated, report `equivalence not established` with a fixed reason
  and stop that stage.
  [NEEDS CLARIFICATION: Which token scopes may the diagnostic hold, given that gates and sweep run with pull-request write access while the diagnostic must be read-only?]
- **FR-003**: Read the REST timeline and the GraphQL label timeline in full,
  following next links and cursors to explicit exhaustion, within the caps
  of FR-006. Report separately whether the stage's own reader read or
  skipped each source.
- **FR-004**: Compare each view independently to a separately reviewed,
  versioned, private identity reference bound to one repository, PR and
  incident. Verify stable event IDs, actor IDs, action, label, UTC time,
  order, eligibility and the exact thread, instruction, reply and start of
  every decision boundary. Reject a reference whose binding, version or
  digest doesn't match before any read. Never use the sanitized fixture
  digest as proof of live identities.
  [NEEDS CLARIFICATION: Where does the private identity reference live during a hosted run, given that private evidence must stay off GitHub?]
- **FR-005**: Classify each stage's result into exactly one fixed outcome:
  `agree`, `rest incomplete`, `graphql inconsistent`, `source skipped`,
  `observation changed`, `equivalence not established`, `stopped` (with a
  fixed reason) or, for Level 2 only, `unverified`. Label every Level 1
  result as present agreement at its observation time, never as
  historical reconstruction.
- **FR-006**: Bound every run by finite caps on pages per view, requests
  per stage and per run, and elapsed time per stage and per run. Keep a
  rate-limit reserve for normal automation and a time reserve for clean
  exit. Stop on exhaustion, uncertain visibility or missing inputs.
- **FR-007**: Emit only the fixed per-stage outcomes with validated
  revisions, counts and UTC times. Never emit raw history, reference
  contents, event or actor identities, comment text, raw errors or
  credentials.
- **FR-008**: Run only from trusted default-branch code, only when a
  maintainer starts it manually. Keep it separate from normal checks,
  locks, concurrency and cancellation groups and downstream automation.
  Never accept instructions or code from the target PR.
- **FR-009**: Use a read-only transport that refuses every state-changing
  request before sending it. Produce no PR mutations, label or lock
  changes, comments, reviews, agent starts, workflow dispatches,
  artifacts, caches, check runs, statuses or outputs consumed elsewhere.
  Disclose the unavoidable run metadata (the run, its logs, actor, times
  and rate-limit use) rather than claiming zero effects.
- **FR-010**: Prove FR-008 and FR-009 with negative tests and an
  inspection of the compiled workflow, without a hosted run.
- **FR-011**: Test offline the 19-start, 7-boundary control and each fault
  class: omissions, substitution at equal timestamps, duplicates,
  ambiguous ordering, drift, skipped reads and partial pages, per stage.
- **FR-012**: Document the independent review of the isolation design, the
  separate written approval required for each hosted run and a safe
  operator procedure. State that a passing diagnostic doesn't unblock
  #185, #237 or #224 and grants no repair, review, readiness, publication,
  activation or merge authority.
- **FR-013**: Preserve every existing mandatory check, trigger, permission
  and runtime trust rule unchanged. No automatic fallback, permission
  expansion, new infrastructure, real locked round, integration
  experiment or activation.
- **FR-014**: Reconcile this specification with #247's revised two-level
  contract before implementation.
  [NEEDS CLARIFICATION: #247's revision isn't recorded yet; how should this feature proceed until it is?]
- **FR-015**: Don't run the hosted diagnostic while developing, testing or
  reviewing this feature.

### Key Entities

- **Stage**: One of the five readers. Level 1: gates, sweep, pre-check.
  Level 2: locked snapshot, publication.
- **Stage binding**: For one stage, the reader revision, identity,
  effective access and scope, each demonstrated or `unknown`.
- **View**: The REST timeline or the GraphQL label timeline, as one stage
  read it, with its pagination and coverage.
- **Identity reference**: The private, versioned, independently reviewed
  record of the expected events, actors, times, order and boundaries for
  one repository, PR and incident.
- **Diagnostic outcome**: One fixed result per stage, with validated
  revision, counts and observation time. Present agreement only.
- **Run authorization**: The separate written approval of one hosted run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Offline, the complete control yields `agree` with 19/19
  starts and 7/7 boundaries for each Level 1 stage. Each of the seven fault
  classes yields its intended non-agreeing outcome in every stage; no fault
  case yields `agree`.
- **SC-002**: Every state-changing request type in the negative tests is
  refused before sending. Inspection of the compiled workflow finds zero
  write effects, event triggers, artifacts, caches, dispatches or consumed
  outputs.
- **SC-003**: Across all test outputs, a scan for event IDs, actor IDs,
  logins, comment text, reference contents and credentials finds zero.
- **SC-004**: The locked snapshot and publication are `unverified` in 100%
  of outcomes.
- **SC-005**: Every cap exhaustion stops within its cap, leaves the
  rate-limit and time reserves intact and reports a fixed reason.
- **SC-006**: An independent reviewer can verify isolation and stage
  equivalence from the documentation, compiled workflow and offline tests
  alone, with zero hosted runs during development.
- **SC-007**: All existing tests and required checks pass unchanged.

## Assumptions

- The only reference planned is #185's incident. Its approved offline
  reference from #247 Q7 is sanitized; it isn't the private identity
  reference and doesn't prove live identities.
- GitHub run metadata (the run, logs, actor and times) is unavoidable and
  disclosed, not hidden.
- Level 2 needs a real lock and other prerequisites that a read-only
  diagnostic can't provide; its procedure is documented, not executed.
- A missing prerequisite stays a blocker, not a reason to relax checks.
