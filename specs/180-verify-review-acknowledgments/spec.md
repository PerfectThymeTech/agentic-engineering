# Feature Specification: Verify review acknowledgments in batches

**Feature Branch**: `copilot/verify-review-acknowledgments-batches`

**Issue**: #180

**Created**: 2026-12-20

**Status**: Draft

**Input**: A maintainer should be able to acknowledge six already verified
fixes without asking a model to review them again or changing the branch.
Keep what the person asked for distinct from what triage proved and published.

## Clarifications

### Session 2026-12-20

[@marvinbuss's reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004)
selected A for Q1–Q5 in [P57057207](https://github.com/PerfectThymeTech/agentic-engineering/blob/e78b3a234e272f63ddc8dd9b84e7a4b973660889/specs/180-verify-review-acknowledgments/questions.md).

- Q: Q1 (FR-003) What proves a fix without a model? → A: A prior authenticated review record linking the thread, landed fix and passing checks at this head.
- Q: Q2 (FR-008) How should the index read? → A: Counts and revision first, then group by next actor, human actions first, with state and links per thread.
- Q: Q3 (FR-001, FR-010) Which dismissals skip the model? → A: Authorized, unambiguous inline or grouped dismissals with an explicit reason. Count them separately from fixes.
- Q: Q4 (FR-001, FR-002, FR-007) What if only five of six fixes have proof? → A: Validate the whole group first, acknowledge the five, then send only the sixth for normal verification.
- Q: Q5 (FR-004, FR-006) When does publication resume? → A: At the next eligible automated triage check or manual retry, for confirmed missing effects only.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Acknowledge fixes together (Priority: P1)

As a maintainer, I want one pass to confirm fixes already proven on this
revision and tell me which findings still need work.

**Why this priority**: Rechecking settled work costs model calls and a new
commit invalidates the very selection I made.

**Independent Test**: Present six open threads with six previously verified
fixes at one head. Exercise one grouped `resolve` and, separately, six
eligible inline `apply` rechecks. Observe actual requests and publications.

**Acceptance Scenarios**:

1. **Given** a current authorized selection, **when** each fix and its
   checks are verifiable, **then** triage replies once per original thread,
   credits the maintainer, links the decision and proof, and resolves each
   thread after its reply. No model is called and the branch does not move.
2. **Given** a request needing an edit or judgment about proof, **when**
   triage checks it, **then** normal triage receives the outstanding work,
   not an assertion that the fix was verified.
3. **Given** a dismissal without a reason or a request for explanation,
   **when** triage reads it, **then** neither closes the finding. A valid
   unambiguous dismissal retains its author's reason without a model call
   and never counts as a fix.
4. **Given** a valid six-thread group with five proven fixes, **when**
   the sixth needs judgment, **then** the five receive their outcomes
   before normal triage sees only the sixth, which continues to block.

---

### User Story 2 - Recover without losing a decision (Priority: P1)

As a maintainer, I want to see what landed after an interruption, what
triage can safely finish and which decisions I need to confirm again.

**Why this priority**: A posted reply is not proof of resolution. A closed
conversation is not proof that my instructions were followed.

**Independent Test**: Interrupt a batch after one complete thread and the
next reply. Replay on the same head, then repeat with a competing response
or a new head between publications.

**Acceptance Scenarios**:

1. **Given** a confirmed reply and a failed resolution, **when** the same
   work resumes at the next eligible automated check or manual retry
   with unchanged authority and proof, **then** only the
   resolution is retried for that thread. Completed threads get no writes;
   untouched threads still get their own replies and resolutions.
2. **Given** a lost reply confirmation, **when** triage cannot establish
   whether the reply landed, **then** it reports publication pending and
   neither repeats the reply blindly nor resolves the thread.
3. **Given** a changed head or competing manual decision, **when** triage
   is about to publish the next reply or resolution, **then** it stops the
   affected stale work, retains links to prior effects on their original
   revision and shows what requires reconfirmation. Pending work still blocks.

---

### User Story 3 - Keep operational updates off the branch (Priority: P1)

As an author, I can update the feature ledger without a competing commit
from triage just to record a round.

**Why this priority**: In [#216](https://github.com/PerfectThymeTech/agentic-engineering/issues/216)
a round-three ledger commit conflicted and canceled later publications.

**Independent Test**: Reproduce the competing ledger edits from
[the failed job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50036283945/job/154254686832)
in a fixture. Compare the old collision with acknowledgment on the same
event sequence, including the author's push.

**Acceptance Scenarios**:

1. **Given** the author advances the ledger during triage, **when** the
   round has no material change, **then** triage attempts no branch write,
   preserves the author's update and reports any stale decision.
2. **Given** a real fix requiring a ledger update, **when** triage commits
   the fix, **then** the required entry travels with it and prior approvals
   and history remain auditable. Repeated refreshes count the round once.

### Edge Cases

- An unselected entry changes, a competing author's access is unknown, or
  two eligible grouped responses tie. Do not act on a convenient subset.
- A copied receipt, edited command, hidden source, incomplete history, or
  passing check for a different patch cannot establish success.
- A reviewer closes a thread before the reply lands. Preserve outstanding
  instructions without trying to close an already closed thread again.
- A full 30-item group and another inline instruction arrive together.
  Reserve the group and report the pending overflow without losing it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Before any model request, check eligible inline and grouped
  instructions together. Complete proven fixes and unambiguous authorized
  dismissals with explicit reasons without a model. After validating a
  whole group, publish proven outcomes first. Leave only outstanding
  edits, free-form judgment and ambiguous proof
  to normal triage without republishing completed effects. A grouped
  `resolve` never authorizes a push.
- **FR-002**: Preserve the existing decision rules: original authorized,
  unblocked human with current write access, newest eligible inline intent
  per thread, and one current single-use code, one action and 1–30 distinct
  eligible IDs per grouped response. Validate the entire selection and
  index context before acting. Never combine commands, accept a grouped tie
  or fall back to an older decision when authority or ordering is uncertain.
- **FR-003**: Model-free verification requires a prior authenticated review
  record linking the original thread to its landed fix and relevant passing
  checks at the exact current head. A check alone, even one naming the
  finding, is insufficient. Neither a person's assertion, a closed thread
  nor a later revision proves that connection. Never reuse success across
  revisions. Require an explicit reason for every dismissal, shared across
  a grouped rejection. Explanations are not decisions.
- **FR-004**: Use existing per-PR writer controls. Immediately before
  **each** reply and resolution recheck the original actor, decision,
  reason, thread identity and state, grouped context, evidence, head and
  competing writers. Stop unsafe writes on uncertainty or external change.
  Explain stale selections and require fresh confirmation and verification;
  do not silently reinterpret the instruction against a new index.
- **FR-005**: Attribute each outcome to its human source in a triage reply
  on the original thread. Link the response and fix evidence or quote the
  dismissal reason. Confirm the reply before resolving an open thread.
  Preserve existing resolved-thread exceptions, including an already
  resolved inline rejection with a reason.
- **FR-006**: At the next eligible automated triage check or manual retry,
  reconcile each effect independently from authenticated history. Only
  proven effects of the same instruction on the same revision
  may explain changes to the original selection during recovery. Finish
  only confirmed missing effects; never consume the command a second time.
  Uncertain publication stays pending. Pending instructions must block
  merge even if the conversation was closed.
- **FR-007**: Respect existing round limits across both paths: at most 30
  thread replies and 30 resolutions, reserving the complete group first.
  Preserve existing ordering, report overflow and do not start a new round
  solely because a limit was reached.
- **FR-008**: Refresh the existing **Review decisions** index in place.
  Lead with counts and revision, then group threads by next actor, human
  actions first. Put each thread's state and links together.
  Distinguish verified, awaiting proof, publication pending and
  reconfirmation required. Show the affected revision, next actor and
  missing step, linking the thread, original response, evidence and
  resulting reply as available. Keep prior outcomes auditable.
- **FR-009**: Derive operational counts and status from authenticated
  GitHub review history and receipts, without counting retries twice or
  assuming missing history means zero. Never push a standalone ledger
  change for counters, acknowledgments or no-change summaries, including
  model-assisted rounds. Include necessary triage ledger updates only
  with material changes. Preserve audit history, design approval gates,
  autonomous round limits and independent reviews.
- **FR-010**: Report actual branch pushes, model requests and distinct
  verified thread outcomes separately. Distinguish attempts from confirmed
  publications and dismissals from verified fixes. Workflow starts are
  not evidence of any of these effects.

### Key Entities

- **Instruction**: The original human response, actor, action, reason when
  required, selected threads and decision context at a revision.
- **Proof**: An authenticated review record for one thread, landed fix and
  relevant passing checks on the current revision.
- **Publication receipt**: Trusted history tying an observed effect to the
  instruction, thread and revision. A reply and a resolution are separate effects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each six-fix case in story 1 yields six linked, attributed
  replies, six resolutions and six verified outcomes in one pass with
  zero model requests and zero branch pushes.
- **SC-002**: Inject interruptions before and after a reply and at resolution.
  After same-head recovery each eligible open thread has exactly one landed
  reply and one resolution. Another replay adds zero thread writes or outcomes.
- **SC-003**: Across stale, unauthorized, conflicting, incomplete and
  over-limit cases, zero unsupported outcomes are published. A maintainer
  can identify every pending item and its next action from the index.
- **SC-004**: The #216 fixture demonstrates the original conflict and zero
  attempted triage pushes or lost author edits under the new policy. No
  operational-only round changes the head; a material round needing a
  ledger entry adds zero extra commits for that entry.

## Assumptions

- The current scope of #180 supersedes the earlier cross-revision recovery
  proposal. Extend #154's decisions without a new command, lock service,
  credentials, permissions or CI repair system. #191 owns escalation guidance.
- Integrate after #185 without bypassing its finding checks. Sequence
  shared triage edits with #181 and coordinate writer and refresh behavior
  with #165 and #206; do not redesign their policies here.
