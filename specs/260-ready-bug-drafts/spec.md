# Feature Specification: Ready converged SDD bug drafts automatically

**Feature Branch**: `copilot/fix-sdd-bug-draft-prs`

**Issue**: #260

**Created**: 2026-12-21

**Status**: Draft

**Input**: Converged SDD bug pull requests stayed in draft because automatic
readiness skipped every closing issue without the feature label, and the
sweep gave no reason.

Restores [FR-001 and FR-005 of #182](../182-promote-cloud-drafts/spec.md#functional-requirements):
an eligible cloud SDD draft is marked ready automatically, and an ineligible
draft shows its state, reason and next actor instead of waiting silently.

## Clarifications

### Session 2026-12-21

[Round 1 answers on PR #262](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408)
(presentation `P260-c1`) at `2f0720b`:

- Q1: Which closing-issue labels make a converged draft eligible? → A: `sdd:feature` or `bug`, never together with `assess:idea`.
- Q2: Which skipped converged drafts must show a reason? → A: Drafts skipped for an ineligible closing-issue type, including an SDD ledger that closes an idea issue.
- Q3: What should the ineligible-issue notice ask for? → A: **Manual action required**: the maintainer corrects the closing issue's request-type label so the next sweep rechecks, or verifies prerequisites and selects **Ready for review**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ready a converged bug fix (Priority: P1)

As a maintainer, I want a converged cloud SDD bug fix to leave draft
automatically, exactly like a converged feature, so reviews start without
my click.

**Why this priority**: Two converged bug pull requests (#247 and #251)
waited about two hours for a maintainer to notice them and select
**Ready for review**. Every cloud bug fix hits the same stall.

**Independent Test**: Replay one converged same-repository `copilot/*`
draft twice offline: once linked to a bug issue and once linked to a
feature issue, with identical ledgers, holds, approvals and checks. Both
must reach the same readiness outcome.

**Acceptance Scenarios**:

1. **Given** an open same-repository `copilot/*` draft that closes one bug
   issue from the bug form, with an approved, converged ledger, no holds and
   all mandatory checks green on the current revision, **when** the sweep
   runs, **then** it marks the pull request ready once and reports **ready**,
   as it would for a feature.
2. **Given** the same bug draft with a hold, a human return to draft,
   missing or failing evidence, an unanswered question, a revoked approval
   or author activity, **when** the sweep runs, **then** it leaves the draft
   unchanged and reports the same held, waiting or manual outcome that a
   feature draft gets in that state.
3. **Given** a bug pull request that a person or the sweep already marked
   ready, **when** the sweep runs, **then** it observes the review and
   validation starts exactly as it does for a ready feature.

---

### User Story 2 - Explain a skipped converged draft (Priority: P1)

As a maintainer, I want the sweep and the pull request status to say why a
converged draft wasn't promoted and who acts next, so I never wait on
automation that won't act.

**Why this priority**: The stalled pull requests showed **Next: Reviewers:
review this revision** and **Waiting on agent** while the sweep wrote
nothing, which hid the stall.

**Independent Test**: Replay a converged draft whose closing issue isn't an
eligible SDD request type and confirm that the sweep summary and the pull
request status both show the reason and the next actor, and that nothing is
promoted.

**Acceptance Scenarios**:

1. **Given** an open same-repository `copilot/*` draft with an approved,
   converged ledger whose closing issue isn't an eligible SDD request
   type, **when** the sweep runs, **then** the sweep summary and the pull
   request status both show **Manual action required**, the revision, the
   reason and the next actor, and the draft stays in draft.
2. **Given** that skipped draft, **when** the issue is corrected so it
   becomes eligible and the sweep runs again, **then** the draft follows
   User Story 1 with no leftover manual notice.
3. **Given** a closed pull request, a local branch, an `sdd:exempt` pull
   request, a pull request without an SDD ledger, or a feature or bug that
   hasn't converged, **when** the sweep runs, **then** it behaves as it does
   today and adds no notice.

### Edge Cases

- A closing issue with both the feature and bug labels is eligible once,
  not twice.
- A closing issue labelled as an idea assessment is never promoted, whatever
  its other labels. An approved, converged SDD ledger that closes such an
  issue gets the ineligible-issue notice instead of silence.
- Real assessment pull requests change only assessment files and have no
  SDD ledger, so they never reach the issue-type check and stay unchanged.
- Bug issues keep `sdd:triage` when intake hasn't run, so phase labels
  can't be the only proof of an SDD bug.
- The closing issue's labels change between two sweeps: each sweep decides
  from the labels it reads, and promotion still re-checks every other
  prerequisite immediately before the ready call.
- The issue labels can't be read completely: the sweep treats the evidence
  as unavailable and promotes nothing.
- A fork pull request keeps its existing **Manual action required** summary.
- Paused (unconverged) work keeps its current silent behavior; the ledger
  status already names the agent as the next actor.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Treat a closing issue as an eligible SDD request when it has
  the `sdd:feature` or `bug` request-type label set by the repository's
  issue forms and doesn't have the `assess:idea` label. Phase labels
  (`sdd:*`) play no part in eligibility.
- **FR-002**: Apply the same eligibility to the candidate check before
  reservation and to the sweep before publication, so the two can't
  disagree about the same issue.
- **FR-003**: Give eligible bug drafts exactly the evidence, hold,
  approval, author, activity, policy and check requirements that feature
  drafts get, and the same post-ready review and validation start
  tracking. Add no bug-only shortcut and no bug-only restriction.
- **FR-004**: When an open same-repository `copilot/*` draft has a single,
  approved and converged ledger but isn't promoted because its closing
  issue type is ineligible, write the reason and the next actor to the
  sweep summary and publish the same notice in the pull request status
  through the existing handoff. This includes a closing issue labelled
  `assess:idea`. Other skips, such as invalid issue linkage, are out of
  scope and keep their current behavior.
- **FR-005**: The ineligible-issue notice uses the existing **Manual action
  required** state with the current revision and names the maintainer as
  the next actor. It asks the maintainer to give the closing issue the
  `sdd:feature` or `bug` label without `assess:idea`, so the next sweep
  rechecks every prerequisite, or to verify all prerequisites and holds and
  select **Ready for review**. It states that the closing issue isn't an
  eligible SDD request type.
- **FR-006**: Keep every existing silent exclusion unchanged: closed pull
  requests, local branches, `sdd:exempt`, pull requests without an SDD
  ledger, assessment pull requests (which have no SDD ledger) and
  unconverged work.
- **FR-007**: Don't widen runtime trust, change workflow permissions or
  tokens, or change the human merge decision. Never promote an idea
  assessment.
- **FR-008**: Add regression coverage for a bug-labelled feature directory
  that is promoted when eligible and gets a visible reason when skipped.
  Update the existing coverage that expects a bug issue to be rejected, and
  the coverage that expects silence for a converged ledger closing an
  `assess:idea` issue, which now expects the notice.
- **FR-009**: Update the maintainer documentation that describes automatic
  readiness so it names both eligible issue types and the new notice.

### Key Entities

- **Closing issue**: The one same-repository issue the pull request closes.
  Its request-type labels decide whether it is an SDD feature, an SDD bug
  or an idea assessment.
- **Readiness notice**: The handoff at the front of the pull request status
  and in the sweep summary: state, revision, next actor, action and reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In replay, 100% of eligible converged bug drafts reach the
  same readiness outcome as an otherwise identical feature draft, with zero
  extra maintainer clicks.
- **SC-002**: Zero converged drafts that the sweep skips for an ineligible
  issue type end the sweep without a reason and a next actor in both the
  sweep summary and the pull request status.
- **SC-003**: Zero assessment, local, exempt, closed or unconverged pull
  requests change behavior; their existing regression cases pass
  unchanged, apart from the converged ledger closing an `assess:idea` issue,
  which now gets the notice and is still never promoted.
- **SC-004**: Zero changes to workflow permissions, tokens, trusted events
  or merge controls.

## Assumptions

- The issue forms set request-type labels for any opener, and only people
  with triage access or higher can change labels afterwards, so accepting
  the bug label adds no new trust path.
- An SDD ledger with human approval, convergence and the matching issue
  number is the main proof of SDD work; the issue label only distinguishes
  request types and excludes idea assessments.
- Reducing reliance on the scheduled sweep is out of scope; #205 and #207
  cover it.
- Pull requests #247 and #251 are already ready; this fix applies to later
  sweeps only.
