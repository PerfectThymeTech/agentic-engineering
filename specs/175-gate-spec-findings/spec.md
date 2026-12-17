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

## Clarifications

### Session 2026-12-16

[Maintainer answers on PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7776876135)

- Q: Which ready same-repository PRs require structured review? → A: Non-exempt SDD features and bugs, plus idea assessments.
- Q: Is the record required when automated reviews are switched off? → A: No. Keep the existing manual review obligations.
- Q: Which severities may be advisory? → A: Only severities below MAJOR. A request for change always blocks.
- Q: Which findings can an authorized human dismiss with a reason? → A: Any severity, including BLOCKING, without waiving any other gate.
- Q: What should the check show first? → A: Count and revision, then a short actionable list linked to the triage index, with advice separate.

[Round 2 answers on PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7777255218)

- Q: Who starts review after an otherwise unreviewed push? → A: Automatically start one review for the latest eligible revision. If it cannot start, block merge and show how to request it manually.
- Q: May triage act first without an inline thread? → A: Yes for clear, in-scope fixes within the round limit. Escalate everything else; never dismiss autonomously.

### Session 2026-12-17

- Q: Does installing the change activate structured enforcement? → A: [No, opt in separately after merge](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7789738983). Preserve existing protections until both automation and structured enforcement are enabled. Once active, missing prerequisites block rather than restoring the old behavior.
- Q: How should evidence for the latest trusted coordinator edit be authenticated? → A: [B](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7809947968). Defer a new edit-attestation mechanism. The reservation comment is lookup aid only; accept it only when existing authenticated publication receipts, source reviews, mirror mappings and disposition evidence independently bind the complete current record to this repository, PR, revision, request, run and attempt. Bot authorship, editor fields, timestamps or recomputable digests do not authenticate an edit. Missing binding or completeness requires authenticated restoration or remains blocked.
- Q: Where is the legacy-review recovery boundary? → A: [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7809947968). Permit fresh-review recovery only for demonstrably legacy reviews with authenticated evidence of the original pre-structured workflow revision and publication, plus proof that no later structured history or open finding is discarded. Carry forward every known finding. Missing records, age or an empty listing do not prove legacy status; uncertainty keeps the case blocked.
- Q: What happens when legacy publication and complete history cannot be authenticated? → A: [B](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7815565199), superseding the pass-8 legacy recovery path. Remain blocked until the original authenticated evidence is restored; a fresh review, bot identity, timestamps or a complete-looking listing cannot replace missing history. Preserve known findings and verified recovery when sufficient original evidence survives.

## User Scenarios & Testing *(mandatory)*

Unless testing installation or exclusions, the scenarios assume the
repository has explicitly activated structured enforcement with automation on.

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
   only in its body, **then** merge is blocked even if the bot publication
   starts no other workflow. The check shows the count and revision first,
   then two entries identifying who must do what next.
2. **Given** those findings, **when** events repeat out of order and one
   finding also appears inline, **then** there are still two items with
   their sources linked. Disposing of one leaves exactly one blocker.
3. **Given** a complete, consistent, advisory-only review, **when** all
   other checks pass, **then** the notes remain visible without blocking.
4. **Given** a MAJOR or BLOCKING item marked advisory, **when** the gate
   evaluates the review, **then** it requires a corrected review. A lower
   severity item requesting change instead needs a disposition.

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
4. **Given** a ready idea assessment with an accepted verdict, **when**
   its required assessment review reports a body-only change, **then** it
   blocks like a feature finding. Acceptance of the verdict is not review
   evidence, and the assessment needs no feature spec or tasks.
5. **Given** a PR otherwise eligible for structured review, **when**
   automation is off, **then** missing structured evidence adds no blocker.
   Opting in alone must not start automation.
6. **Given** an eligible ready PR, **when** pushes arrive close together
   and notifications repeat, **then** automatically start one review for
   the latest revision unless already scheduled, running or reviewed.
   If it cannot start, keep merge blocked and tell the maintainer to
   request a fresh review with `sdd:re-review`.
7. **Given** automation is on but enforcement is unset or off, **when**
   the installation PR is ready or enters the queue before the new review
   components exist on the default branch, **then** the same checks pass
   or block as before installation. Both independent reviews, ordinary
   triage and notices still run as before; an open thread still blocks.
8. **Given** both are on, **when** a trusted component is missing, stale
   or incompatible, **then** neither the ready PR nor its merge group can
   pass. The check identifies the repair; the PR cannot validate itself.
9. **Given** open PRs during activation or rollback, **when** maintainers
   follow the rollout instructions, **then** they refresh each branch and
   its required checks and can account for every outstanding finding.
   Neither a mode change nor an earlier green result settles a finding.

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
   the upgrade instructions or requests a fresh review, **then** the check
   remains blocked with restoration instructions until the original
   authenticated evidence is restored; known findings remain accounted for.
4. **Given** a BLOCKING item, **when** an authorized person dismisses it
   with a reason, **then** only that item clears. Without a reason it stays
   open. Neither case waives a missing review or a failing CI check.
5. **Given** a body-only change request, **when** the fix is clear, within
   scope and inside the autonomous round limit, **then** triage acts first
   without waiting for instructions. Otherwise it asks a person through
   the existing index, including for changes to an assessment's verdict or
   supporting evidence. Neither escalation nor a proposed fix clears it.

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

- **FR-001**: Only with automated reviews enabled and a separate, explicit
  repository opt-in (off by default), require current,
  structured independent review for ready, non-exempt, same-repository SDD
  features, bugs and idea assessments. Review assessments against their
  own evidence and verdict. Preserve draft progress checks, exempt PR
  checks and manual review for forks and repositories with automation off.
  In this scope a failed, delayed or missing review or unavailable, stale
  or incompatible trusted component must block, never disable the requirement.
  Never accept the PR's own validator as trusted.
- **FR-002**: Publish a supported, structured record of the verdict and
  complete finding set, including an explicit empty set for a clean review.
  Verify its origin against the trusted workflow, repository, PR, reviewed
  revision and published review ID. Neither a label, review state, author
  name nor copied text suffices.
- **FR-003**: Give each finding a stable ID, severity, requirement or
  location, rationale, requested change or advisory intent, and disposition.
  Match body and inline copies once by identity. Include unanchorable items
  in the existing triage index. Start the required check with blocker count
  and revision, then show each blocker's ID, next actor, action and link to
  that index for evidence and decisions. Separate advisory notes. If the
  index is unavailable, give recovery steps directly in the check.
- **FR-004**: Block every request for change regardless of severity. Reserve
  BLOCKING and MAJOR for required changes; marking either as advisory is
  inconsistent and requires correction. Only explicit advice below MAJOR
  is non-blocking and must remain visible.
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
  and out-of-order deliveries must give the same final result. On a push
  to an eligible ready PR, automatically start one review for the latest
  revision if none is scheduled, running or complete for it. Deduplicate
  against existing review triggers. On failure, block with manual recovery
  instructions rather than repeatedly starting paid reviews.
- **FR-008**: Reuse #154's triage decisions and evidence rules, not another
  decision channel. Triage acts first on clear, in-scope body-only fixes
  within the existing autonomous round limit. Escalate all others to a
  person, including changes to scope, assessment verdict or its evidence.
  Triage cannot dismiss a required finding on its own.
  Closing as fixed requires a landed fix and relevant
  passing verification for the exact head or matching patch. A push, request
  to apply, or unrelated green check is insufficient.
- **FR-009**: Only an unblocked human with current write access may explicitly
  dismiss a finding of any severity, including BLOCKING. Require a reason
  and link it and the person's decision to each named finding in its current
  context. Reject blanket, ambiguous, stale, edited, replayed or unauthorized
  decisions. Dismissal never waives the review itself, CI or another gate.
- **FR-010**: Document severity and dismissal rules, upgrade order, how to
  diagnose a blocked result and restore original authenticated evidence when
  legacy history cannot be reconciled. A fresh review cannot replace missing
  history. Separate installation from post-merge
  activation. Explain how to refresh open branches and checks, preserve
  unresolved findings and roll back without inferring approval.
- **FR-011**: Without activation, preserve the pre-installation PR and
  merge-group checks, independent spec and code review triggers, thread
  triage, notices, escalation and lock handling. Require neither new
  trusted components nor matching new workflow definitions. Do not start
  structured review, paid push reviews or body-only triage in this mode.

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
- **SC-004**: From the required check alone, a maintainer can identify
  the count, revision, ID, next actor and action for every blocker, even
  without the index, and identify the evidence-restoration steps for an
  irreconcilable legacy review without bypassing checks.
- **SC-005**: For both ready PRs and merge groups, all unset and off cases
  match the pre-installation results, including independent blockers, with
  zero structured requests. With both switches on, no missing or incompatible
  prerequisite passes; compatible installations satisfy SC-001–004.

## Assumptions

- The framework keeps independent spec and Copilot code review, required
  CI, human approval and human merge. No extra permissions, consumer
  ruleset changes or consumer rollout are in scope.
- [#154](https://github.com/PerfectThymeTech/agentic-engineering/issues/154)
  supplies the existing attribution, evidence and decision rules. This fix
  extends their coverage without changing unrelated review triage.
