# Feature Specification: Promote eligible cloud drafts for independent review

**Feature Branch**: `copilot/feature-automatically-mark-cloud-drafts-ready`

**Issue**: #182

**Created**: 2026-12-17

**Status**: Draft

**Input**: Remove the routine **Ready for review** click for verified cloud
SDD feature drafts while preserving human control over readiness and merge.

## Clarifications

### Session 2026-12-17

[Round 1 answers on PR #225](https://github.com/PerfectThymeTech/agentic-engineering/pull/225#issuecomment-7809947355) at `f48140f7`:

- Q: Which authors qualify? → A: Copilot or humans with write access or higher, with verified Copilot involvement, completed session, policy and permission.
- Q: How are holds released? → A: Maintainers can remove the hold label. Only a person selecting **Ready for review** releases a human return to draft.
- Q: What should readers see first? → A: State, revision, next actor and action; show three separate starts below and give the reason and next step in manual notices.
- Q: Which checks count? → A: Successful draft SDD gates and all mandatory pre-ready checks on the exact head, not advisory or post-ready checks.
- Q: When is recovery due? → A: Immediately for known suppression; otherwise at the first recheck at or after five minutes. Reconcile before retrying.

[Analysis pass 1 answers on PR #225](https://github.com/PerfectThymeTech/agentic-engineering/pull/225#issuecomment-7810652713) at `70563b1`:

- Q: What if eligibility changes during promotion? → A: Block changes detected beforehand. For a race, report actual state and alert the maintainer without retry, reversal, dispatch or verification of the disputed revision.
- Q: What if an attempt record disappears? → A: Track initialization separately from human holds. Missing or conflicting records require manual recovery, never a fresh attempt.
- Q: Which full validation counts? → A: Only the run identified by the exact handoff's dispatch receipt, with independently confirmed identity and actual work. Never redispatch an uncertain request.
- Q: How are state constraints traced? → A: Name each constrained field and cite it in the enforcing task without renumbering. Distinguish initial creation from the latest return to draft.

[Review-driven design decisions on PR #225](https://github.com/PerfectThymeTech/agentic-engineering/pull/225#issuecomment-7817004583):

- Q: When can an uncertain ready attempt be confirmed? → A: Only when the original writer matches the ready actor, the exact head and draft round still match, and complete verified history since reservation rules out intervening pushes, holds (including removed holds) and conversions. Otherwise require manual reconciliation with no automatic retry, reversal, downstream dispatch or verified-start claim.
- Q: When should the automation-off manual reminder be suppressed? → A: A temporary hold suppresses it only while the label is currently present; removing that label restores the reminder unless the separate verified tracking history already prevents a duplicate. Preserve human return-to-draft protections; a reminder never authorizes promotion.
- Q: Which post-ready SDD-gates runs can prove a start? → A: Accept verified review-triggered runs, uniquely bound recovery dispatches for the same PR, head and current ready event, and reruns whose current attempt actually started after readiness. Verify workflow, revision, round, attempt and jobs; ambiguous associations remain missing. Full CI still requires its separate dispatch receipt.
- Q: How should configured maintainers be recognized by status refresh? → A: Make the existing configured maintainer identities available consistently to status refresh and notification paths and add a variable-only maintainer regression. Do not change configured identities or permissions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start review without a click (Priority: P1)

As a maintainer, I want a completed cloud draft to leave draft automatically
when the current revision qualifies, even if the author finishes last.

**Why this priority**: Waiting for a manual handoff delays both reviews.

**Independent Test**: Finish an eligible draft with no reviews yet, then
repeat the completion event without pushing.

**Acceptance Scenarios**:

1. **Given** an approved, complete and converged revision by either eligible
   author type, **When** the cloud session completes and all mandatory
   draft checks pass on that revision in either order,
   **Then** the draft becomes ready without opt-in, a push or a manual prompt.
2. **Given** concurrent or repeated events, **When** another actor already
   marked the PR ready, **Then** no second transition or duplicate notice
   occurs and the current review starts are still checked.
3. **Given** a required check passed only on a previous head, **When** the
   new head is evaluated, **Then** it waits for its own result. An advisory
   failure or an absent post-ready check alone does not block promotion.

---

### User Story 2 - Keep control of a draft (Priority: P1)

As a maintainer, I can hold a draft or return a ready PR to draft without
automation reversing my choice.

**Why this priority**: Passing checks do not override human intent.

**Independent Test**: Place a hold just before promotion, then separately
return a ready PR to draft and deliver old and new completion events.

**Acceptance Scenarios**:

1. **Given** a hold or human return to draft, **When** checks finish again,
   even after a push, **Then** status shows who can release the hold, with
   no promotion or reminder to bypass it.
2. **Given** an earlier eligible decision, **When** the final check detects
   a new revision, renewed author activity, lost approval or an open question,
   **Then** the stale decision is discarded and the PR stays draft.
3. **Given** a maintainer removes the hold label, **When** eligibility is
   rechecked, **Then** automatic promotion may resume only if there is no
   outstanding human return to draft.
4. **Given** a push or hold during the ready operation, **When** the PR
   is read back, **Then** alert the maintainer with its actual state and
   revision, preserve human holds and stop even if GitHub now shows ready.

---

### User Story 3 - Recover when promotion is unavailable (Priority: P1)

As a contributor, I want to know why a PR stayed draft and what I or a
maintainer must do next.

**Why this priority**: A denied or uncertain change must not strand the PR
or cause repeated attempts.

**Independent Test**: Compare an unsupported fork, a denied change and a
lost response after a successful change.

**Acceptance Scenarios**:

1. **Given** a fork, unsupported branch or author, manual-only policy or
   denied write, **When** evaluated, **Then** the PR stays draft and the
   existing notice identifies the reason and authorized manual action.
2. **Given** missing or outdated evidence, **When** evaluated, **Then** the
   status identifies what to restore before selecting **Ready for review**.
3. **Given** an uncertain ready write, **When** GitHub shows the PR ready,
   **Then** confirm the transition only if its actor matches the original
   writer, the exact head and draft round match, and complete verified
   history since reservation rules out intervening pushes, holds or
   conversions; otherwise require manual reconciliation.
4. **Given** an earlier reservation, **When** its record is missing or
   ownership conflicts, **Then** show manual recovery without creating a
   replacement notice or resetting the attempt count.

---

### User Story 4 - Verify the handoff (Priority: P1)

As a maintainer, I can see which reviews and checks actually started and
recover missing work without mistaking readiness for approval.

**Why this priority**: A ready PR can be missing a required review or check.

**Independent Test**: Mark a PR ready without a push, suppress each expected
start in turn and compare the status with a complete handoff.

**Acceptance Scenarios**:

1. **Given** a newly ready revision, **When** independent code review,
   spec review and full validation start, **Then** each shows its own
   evidence, not a claim of success based on readiness.
2. **Given** only a request or earlier draft result, **When** rechecked
   4:59 after readiness, **Then** the start remains pending. The first
   recheck at 5:00 or later shows the missing work, next actor and recovery
   action. Known suppression shows recovery immediately. Later evidence
   updates only the affected item without repeating the transition.
3. **Given** competing validation runs on one revision, **When** the
   handoff's receipt is lost, **Then** no other run substitutes for it,
   no repeat request is sent and the missing evidence is reported.
4. **Given** a review-triggered gates run, recovery dispatch or rerun,
   **When** its current attempt starts after readiness, **Then** count it
   only when its workflow, PR, head, round, attempt and jobs are verified
   against the current ready event; an ambiguous association remains
   missing.

### Edge Cases

- A lost response followed by a human return to draft is a hold, not
  evidence that the original change failed.
- A push or hold during the transition invalidates the decision even if
  the next event reports the PR ready. A duplicate event cannot clear a dispute.
- A closed PR gets no transition or manual prompt. An inaccessible history
  cannot establish that a person has not intervened.
- An uncertain ready attempt whose writer, actor, head, round or complete
  intervening history cannot be verified requires manual reconciliation;
  it cannot authorize retry, reversal, downstream dispatch or start proof.
- With automation disabled, a historical temporary hold does not suppress
  the manual reminder after the label is removed. The current hold still
  suppresses it, and verified tracking history may still prevent a duplicate
  reminder. Neither reminder nor tracking history releases a human
  return-to-draft hold.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Automatically mark an eligible open, same-repository cloud
  SDD feature draft ready by default. Keep local, assessment and unrelated
  PR behavior unchanged. Require a supported branch, verified Copilot
  involvement and a completed cloud session. The author must be Copilot
  or a human with repository write access or higher.
- **FR-002**: Document how maintainers verify supported authorship, the
  acting account's existing authority, repository policy and available
  review and validation routes before automatic use. Respect manual-only
  policy. Never expand permissions or require an opt-in.
- **FR-003**: Immediately before each attempt, verify the live PR, head,
  author, acting account, policy, holds and author inactivity. Require
  current human approval of the design, passed clarification and analysis,
  completed plan, implementation and tasks, convergence, no open questions,
  successful draft SDD gates and all mandatory pre-ready checks passing on
  the exact current revision. Re-evaluate when outstanding evidence arrives.
  Exclude advisory and post-ready checks without relaxing final requirements.
  Abort the attempt on any detected change before the ready call. If a
  push or hold races the call, report the actual state and revision and
  alert the maintainer. Never retry, reverse the change automatically,
  dispatch downstream work or claim verification for the disputed revision.
  Confirm a later ready observation only when the original writer matches
  the ready actor, the exact head and draft round match, and complete
  verified history since reservation rules out intervening pushes, holds
  (including removed holds) and conversions. Otherwise require manual
  reconciliation without retry, reversal, dispatch or verification from
  the unverified evidence.
- **FR-004**: Maintain two independent holds across pushes, reruns and
  delayed events. Maintainers can add or remove a hold label. Only a
  person selecting **Ready for review** releases a human return to draft;
  removing the label never releases it.
- **FR-005**: Do not attempt promotion for ineligible or unverified drafts.
  Use the existing status and manual notice to distinguish **held**, **waiting
  for evidence**, **manual action required** and **ready**. Lead the compact
  summary with state, revision, next actor and action. Show code review,
  spec review and full validation starts separately below. Include the
  reason and next action in manual notices, with prerequisites before an authorized
  person selects **Ready for review**. Where posting is denied, surface the
  same guidance in the available check result. When automation is disabled,
  suppress the manual reminder only while the temporary hold label is
  currently present; its removal restores the reminder unless verified
  tracking history independently prevents a duplicate. Preserve human
  return-to-draft protections, and never treat a reminder as authorization
  to promote.
- **FR-006**: Duplicate or concurrent events MUST produce at most one
  transition and one notice for the same handoff. Reserve before posting
  the notice, separately from the hold label. Verify tracking history and
  ownership; absent or conflicting records after reservation require manual
  recovery. Do not repeat a denied write. After an uncertain ready result,
  confirm the transition only when the persisted original writer matches
  the ready-event actor, the exact head and draft round match, and complete
  verified history since reservation rules out intervening pushes, holds
  (including removed holds) and conversions. Otherwise require manual
  reconciliation; never automatically retry or reverse an uncertain or
  disputed transition, dispatch downstream work, or claim verified starts
  from unverified evidence.
- **FR-007**: For automatic and manual readiness, verify actual starts of
  Copilot code review, independent spec-conformance review and full
  validation separately against this PR, revision and readiness event,
  including without a new push. Accept verified review-triggered SDD-gates
  runs, uniquely bound recovery dispatches for the same PR, head and current
  ready event, and reruns whose current attempt actually started after
  readiness. Verify workflow, revision, round, attempt and actual jobs;
  ambiguous associations remain missing. Requests, draft-only results and
  stale or skipped attempts do not prove a start. Distinguish starts from
  outcomes.
  For full validation require the dispatch receipt for that reservation
  and independently verify the run ID, PR, revision, ready event, current
  attempt and actual jobs. Never redispatch an uncertain request.
- **FR-008**: Show recovery immediately for known suppression. Otherwise
  show unconfirmed starts as pending until the first recheck at or after
  five minutes from readiness, then give a recovery step for each missing
  start. Reconcile current evidence before any retry to avoid duplicate
  requests. Update status when evidence arrives.
- **FR-009**: Preserve independent review, finding enforcement, required
  checks, queue validation and human merge authority. Readiness MUST NOT
  approve, dismiss findings, enqueue, merge, enable auto-merge or deploy.
  Use existing GitHub capabilities without a new dispatch service.

### Key Entities *(include if feature involves data)*

- **Draft decision**: The PR and revision, author and acting account,
  applicable policy, human intent, completion evidence and resulting action.
- **Review handoff**: One departure from draft, its revision and the evidence
  and outstanding actions for each independent review and full validation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every eligible successful scenario reaches review with zero
  maintainer clicks, exactly one transition and at most one notice, even
  with overlapping events or a lost response. An uncertain attempt counts
  only after matching writer and ready actor, exact head and round, and
  complete verified history.
- **SC-002**: Every change, hold, return, stale result or other disqualifier
  detected before the call yields zero ready calls. Every in-flight push
  or hold yields a maintainer alert with actual state and zero retries,
  automatic reversals, downstream dispatches or verification claims for
the disputed revision. An uncertain attempt that cannot be fully verified
requires manual reconciliation without an automatic retry. Every fallback
identifies revision, reason and next step.
- **SC-003**: In every no-push scenario, all three downstream starts are
  individually accounted for. Suppressing any one yields a recovery action
  for that item and zero false reports of successful review or validation.
  Verified review-triggered gates runs, uniquely bound recovery dispatches
  and qualifying post-ready rerun attempts count only with matching workflow,
  PR, revision, round, attempt and jobs.
- **SC-004**: Local and assessment cases retain their existing behavior;
  no scenario grants authority or takes a merge decision for a person.

## Assumptions

- The existing current-revision status (#155) is the contributor-facing
  summary, not independent proof of eligibility.
- Repository policy determines applicable checks. This feature distinguishes
  draft evidence from full validation (#179) and leaves finding disposition
  to the review process (#175); neither related change is assumed deployed.
