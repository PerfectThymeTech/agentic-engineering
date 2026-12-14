# Feature Specification: Keep SDD pull request metadata current

**Feature Branch**: `marvinbuss-pr-summaries-and-squash-titles`

**Created**: 2026-12-14

**Issue**: #155

**Status**: Draft

**Input**: Issue #155: Keep SDD pull request summaries and evidence current
through review. The generated metadata must also follow the squash format
specified in #142.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what the revision contains and who acts next (Priority: P1)

As a maintainer reading a PR on my phone, I can distinguish a proposed
feature from a partially built one and one awaiting review, without reading
the commit history or trusting yesterday's summary.

**Why this priority**: A stale "specification only" summary misdirects review
even if the ledger underneath it is accurate.

**Independent Test**: Follow one PR from clarification through a paused
implementation to review. Compare the first lines of its generated summary
with the changed files, ledger and task list at each revision.

**Acceptance Scenarios**:

1. **Given** only feature artifacts have changed and clarification round 2
   has an open question, **When** the description refreshes, **Then** it
   identifies artifact-only work, round 2 and the question with answer guidance.
2. **Given** implementation and test files now differ from the base and 3 of
   8 tasks are checked, **When** a session stops before updating the PR,
   **Then** the automatic refresh shows that scope, 3/8 and whether a person
   must resume or continuation is automatic.
3. **Given** a converged feature with outstanding escalations, **When** the
   status refreshes, **Then** it points to the existing review decisions
   rather than asking for implementation approval or claiming merge readiness.

---

### User Story 2 - Inspect evidence for this revision (Priority: P1)

As a reviewer, I can follow evidence for the exact revision described and
tell when a previous result no longer applies.

**Why this priority**: Success on an earlier revision says nothing about a
new push.

**Independent Test**: Start with passing checks, push a revision with pending
or failing checks and compare evidence links before and after refresh.

**Acceptance Scenarios**:

1. **Given** a new head with no matching results, **When** the summary
   refreshes, **Then** no earlier success or run is presented as current.
2. **Given** matching results, **When** I follow the evidence, **Then** the
   revision and available checks are identifiable, including failures, without
   interpreting a link or completed task as proof that a check passed.
3. **Given** evidence cannot be read, **When** refresh runs, **Then** the
   summary distinguishes unavailable evidence from success and the PR gains
   no new merge requirement.

---

### User Story 3 - Keep the author's text and a usable squash message (Priority: P1)

As an author, I can write a lasting explanation of the feature and retain my
edits while the generated sections and issue references stay up to date.

**Why this priority**: Rebuilding a description from scratch loses edits and
can undo the issue association or the squash format from #142.

**Independent Test**: Create a feature and a bug PR, edit the prose and a
checklist, append the Copilot suffix, then repeat refresh and inspect the
proposed squash title and body.

**Acceptance Scenarios**:

1. **Given** a new managed feature or bug, **When** the metadata is generated,
   **Then** the title has a scoped Conventional subject, `Closes #N` is first
   and `Refs #N` is last, even after refreshing around a Copilot suffix.
2. **Given** a custom title, author notes, a checked item and an unchanged
   issue association, **When** the feature advances, **Then** only managed
   content changes. An identical second refresh writes nothing.
3. **Given** a new head or intervening author edit, **When** an older refresh
   detects the change, **Then** it does not publish the stale proposal.
4. **Given** an assessment, **When** its status refreshes, **Then** it keeps
   its assessment title and references the idea without closing it.

### Edge Cases

- A missing task list is not zero completed out of zero required. A changed
  test file is not a test result. A change outside the feature directory is
  not necessarily application code.
- Unavailable or partial change data must not imply "artifacts only".
  Unknown check results must not imply success.
- A legacy unmarked summary may be author text. Duplicate, incomplete or
  nested ownership markers and conflicting issue links must not cause a
  speculative rewrite.
- Text from questions, filenames or checks must not manufacture new managed
  sections, links, issue commands or mentions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: New feature PRs MUST separate a short, stage-neutral explanation
  of intent from a generated current summary. Both agent and automatic
  refreshes MUST use the same rules, including when the agent stops early.
- **FR-002**: The first four nonblank visible lines of the generated summary
  MUST convey current scope, ledger stage and applicable round or pass,
  completed/total tasks when known, and the next actor or action. The summary
  MUST not require horizontal table scrolling.
- **FR-003**: The summary MUST use the actual change set against the PR base,
  distinguish feature artifacts from other changes and identify test changes
  where recognizable. It MUST not infer implementation completion from paths.
- **FR-004**: Refresh MUST retain existing open-question guidance, artifact
  links, automatic and manual continuation guidance and the ledger details.
  It MUST use available gate counts and existing review links for escalations,
  not decide threads, approve work or assert merge readiness.
- **FR-005**: Evidence MUST identify the head revision and link to that
  revision and available matching checks. Only results verified for that
  revision may be attributed to it. Missing, inaccessible, incomplete or
  unrelated results MUST NOT be described as passing.
- **FR-006**: Creation and refresh MUST support the #142 squash input:
  `type(scope): description` (feature `feat`, bug `fix`), `Closes #N` as
  the first line and one managed `Refs #N` as the last nonblank line after
  status, checklist and any Copilot suffix. Feature lookup MUST use issue
  association or branch, not require a title prefix.
- **FR-007**: Refresh MUST preserve custom titles and unowned text, including
  author edits, checklist state, suffix and issue links. It MUST safely skip
  ambiguous ownership or association, make any legacy format warnings
  advisory, and never change closed PRs or history.
- **FR-008**: Refresh MUST recheck the live revision and metadata before
  publishing, skip detected conflicts, and make no write for identical
  content. Automatic updates MUST NOT start a bot feedback loop.
- **FR-009**: Older adopters and assessment PRs MUST retain their existing
  status and association conventions without required migration, new settings,
  new approvals or new blocking checks. Evidence or refresh failures MUST be
  visible without changing gate outcomes.
- **FR-010**: Guidance for agents and maintainers MUST agree on creation and
  refresh, what authors own, and what to expect from squash merge, including
  GitHub-added text and why the final commit cannot be guaranteed. A person
  still decides whether and when to merge.

### Key Entities

- **Feature revision**: The issue-linked PR head and its changes against the
  base, feature artifacts, tasks and gate state.
- **Managed metadata**: The generated summary, status and managed title and
  references, distinct from author content.
- **Evidence**: Revision-specific links and observed check information, not
  an independent approval or merge decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In clarification, analysis, partial implementation, paused,
  convergence and review examples, a reader can identify progress and next
  action in the first four visible summary lines without expanding details.
- **SC-002**: Across successive revisions with successful, pending, failed,
  missing and inaccessible results, zero earlier-revision successes are
  presented as current and every displayed result is traceable to its revision.
- **SC-003**: Both feature and bug examples produce the scoped title and
  boundary lines in FR-006 at creation and after a suffix and repeated refresh.
  Every custom-title, author-edit and assessment example retains its unowned
  content and original issue association.
- **SC-004**: Identical refreshes, detected races, closed PRs and ambiguous
  ownership each cause zero writes. No example creates a new merge gate.

## Assumptions

- This is a dedicated framework change. Existing ledger, review and
  continuation decisions remain authoritative. No triage redesign, repository
  setting change, historical cleanup, release or downstream rollout is included.
- A PR title and body are inputs to GitHub's squash operation, not control
  over GitHub's final commit or any text a maintainer adds.
