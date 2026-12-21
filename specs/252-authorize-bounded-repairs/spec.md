# Feature Specification: Authorize bounded CI repairs

**Feature Branch**: `marvinbuss-repair-authorization-gates`

**Issue**: #252

**Created**: 2026-12-21

**Status**: Draft (revision 2: reconciles review on #265; clarify round 2 answered)

**Input**: [Separate permission to repair from completion and merge](https://github.com/PerfectThymeTech/agentic-engineering/issues/252).
On [#237](https://github.com/PerfectThymeTech/agentic-engineering/pull/237),
[pass 4](https://github.com/PerfectThymeTech/agentic-engineering/blob/9e58383e2753f7a6fa630483892aa7775adf1209/specs/173-lightweight-sdd/gates.md)
stopped for review decisions. The last question was already answered.
A [later check](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50694560971)
exposed two separate defects. The maintainer needs a way to permit just
those corrections without declaring the review settled.

## Clarifications

### Session 2026-12-21

Direct live reply from @marvinbuss at 2026-12-21 01:37:10 +01:00:
`P7ea67936 Q1: A, Q2: A, Q3: A`. This record covers only the [first
presentation](questions.md#frozen-clarification-round-1) at commit
`1e3c3fdd076b9c2241b096d6a258c606e7e582b2` for specification revision
`641af4af934de4276d8068f94a84a2f430640171`, not implementation approval.

- Q1 (FR-002, FR-003): What counts as authorization? A: Require a reply
  naming the current question and selected defects.
- Q2 (FR-008, SC-001): What must appear together? A: Use separate Next
  and Blockers rows, with evidence links in details.
- Q3 (FR-004, FR-006, SC-003): Can an interrupted writer resume? A: Only
  the same verified sole writer may resume an unused grant on unchanged
  inputs and scope, with no uncertain or partial publication.

### Session 2026-12-22

Direct live reply from @marvinbuss in this session on 2026-12-22:
`Pea6a5d4d Q11: A, Q12: A, Q13: A, Q14: A, Q15: A, Q16: A`, to the
[second presentation](questions.md) on specification revision
`040fbc14ae5fbb70a3adc7e7e949c7b7bec152fc` (posted at `54dbfed`). The
coordinator relayed the same choice first; this record rests on the
direct reply. It grants no implementation approval.

- Q11 (FR-009): Where does the repair verifier run? A: From a snapshot of
  the default branch's tooling; stop if it lacks the helper.
- Q12 (FR-004): What proves the original approval? A: An unedited PR
  comment by a person with write access; live approvals are confirmed on
  the PR first.
- Q13 (FR-006): How is a send recorded durably? A: A PR comment by the
  writer just before the send; stop if it can't be posted.
- Q14 (FR-005): How are edits and evidence bound to defects? A: Per-defect
  paths and hosted check; shared paths need every user selected; hosted CI
  proves the fix.
- Q15 (FR-003): What counts as an explicit reply? A: Only a comment whose
  whole trimmed body is one instruction line.
- Q16 (FR-004): Which open decisions block a repair? A: Every open
  `questions.md` decision and escalated threads touching the repair;
  uncertainty blocks; others stay in Blockers.

Analysis pass 4 answers, direct live reply from @marvinbuss in this session
on 2026-12-22 to presentation `P7833cd77` (design revision `c11e912`):
Q17: A, Q18: A, Q19: A. No implementation approval.

- Q: Which PR comment proves the original implementation approval? → A:
  `@copilot approve` or `@copilot <presentation-id> Qn: A`, after the
  approved revision's prompt reached the PR and before the approval commit.
- Q: How is the change digest defined? → A: SHA-256 over the sorted path and
  blob ID (or deletion) list, recomputed from the remote diff.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Decide what may be repaired (Priority: P1)

As a maintainer, I want an answerable question on the pull request (PR)
that names the defects, explains what remains blocked and lets me say no.

**Why this priority**: Waiting for a check that needs the correction first
leaves a maintainer with no usable next step.

**Independent Test**: Replay a blocked fourth pass offline with all tasks
checked, approval intact, an answered analysis question and no open
convergence question. Introduce two reproducible failures.

**Acceptance Scenarios**:

1. **Given** that replay, **When** the failures are confirmed, **Then**
   `repair-required` offers a current decision for the named pair, not a
   link to the answered question. Neither defect may be edited yet.
2. **Given** an explicit decision for only the first defect, **When** its
   prerequisites hold, **Then** only that correction may proceed. The
   second and the review blocker remain visible and unresolved.
3. **Given** a refusal, silence, a generic continuation or conflicting
   replies, **When** the PR is revisited, **Then** no work starts and the
   status distinguishes refusal, waiting and disputed authority.

---

### User Story 2 - Repair only the named failures (Priority: P1)

As the sole implementing agent, I need to verify what I may change before
editing and again before publishing.

**Why this priority**: A second writer or a change in scope can invalidate
even an explicit instruction.

**Independent Test**: Authorize a test correction and a generated-file
correction together. Repeat with a competing writer, changed scope and an
interruption before or after publication.

**Acceptance Scenarios**:

1. **Given** both corrections are authorized, **When** the writer shows
   each failure and then verifies its fix, **Then** only those fixes,
   their regressions, required regenerated outputs and normal SDD records
   can be published. A test that accepts reversed ordering must still fail.
2. **Given** ownership becomes uncertain or the head changes unexpectedly,
   **When** the writer rechecks, **Then** it stops before further changes
   or publication and names what must be verified again.
3. **Given** a repeated decision or interrupted publication, **When**
   work resumes, **Then** the writer reconciles what actually landed;
   partial or uncertain publication prevents reuse of the grant. An
   interruption before publication permits only the revalidated resume
   defined in FR-006.

---

### User Story 3 - Distinguish repair evidence from completion (Priority: P1)

As a reviewer, I want to see the authorization, the actual change and
outstanding evidence without treating a successful repair as approval to ship.

**Why this priority**: A passing regression says nothing about a disputed
review decision or the rest of the final change.

**Independent Test**: Supply a passing repair test, stale green checks and
disagreeing review histories, then restore each missing prerequisite.

**Acceptance Scenarios**:

1. **Given** unrelated review history disagrees, **When** an independently
   authorized repair passes, **Then** history remains disputed. If that
   same history is needed to establish authority or ownership, even repair
   is blocked.
2. **Given** prior completion evidence, **When** a repair is required or
   the tested inputs change, **Then** neither the previous conclusion nor
   a resolved thread permits completion, readiness or merge.
3. **Given** fresh full reassessment and all required checks, **When**
   independent reviews, decisions and applicable queue checks are also
   satisfied, **Then** only a human may decide to merge.

### Edge Cases

- A superseding attempt passes, the tested base moves without a head change,
  or a failure is attributable only to infrastructure. Recheck the premise;
  do not authorize an unnecessary change.
- An unrelated open decision must survive publication of the repair question.
  A decision affecting the same outcome cannot be bypassed as unrelated.
- The authorized pair needs a third change, or regeneration changes unrelated
  outputs. Stop, explain the difference and request the applicable decision.
- A fifth unsuccessful pass, exhausted recovery allowance or time limit still
  stops work. A repair reply is not a request for another set of passes.
- A later attempt of the cited check passes on the same head and base. That
  defect is disproved: retire it and its stale question with the superseding
  evidence and no grant, keep every other confirmed defect outstanding, and
  enter `verification-due` only when none remain.
- A maintainer authorizes one of two defects that share a file. Without a
  decision covering both, the shared file can't change.
- A comment hides an instruction in a quote, code, HTML (including attributes
  and comments), a link reference definition or any other content that isn't
  a visible reply. It is not a decision.
- A changed path is a symbolic link, leaves the checkout, or names a
  generated file the supported generator didn't produce. Stop before reading
  or publishing it.
- A session ends after a repair lands but before verification. The next
  session resumes at verification, not at authorization, and requests no
  second grant.
- Publication is rejected or uncertain while the checkout holds the repair
  edits. Nothing from that checkout is pushed; the outcome is reconciled
  from the remote branch first.
- A rerun of the writer's session keeps the run ID but changes the attempt,
  or a fresh workspace lacks local records of an earlier send. Neither can
  use or reuse the grant.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: For an approved SDD feature stopped during convergence, the
  process MUST distinguish a confirmed, in-scope CI defect from missing
  evidence, an unresolved review and a transient failure. Read the failed
  check from GitHub itself, never from the caller's description: the
  effective run, its latest attempt, the failed job and step, and the tested
  head, base and merge revision. Repeat that read when asking, before the
  first edit and before publication. A later successful attempt on the same
  inputs disproves the defect. An independent local reproduction supports
  the defect but never replaces the hosted result. Missing facts call for
  investigation, not permission to change code.
- **FR-002**: Record `repair-required` durably as an outstanding obligation,
  never a grant. Where human direction is needed, present a convergence
  question with a unique reference, PR, exact head and tested revision,
  approved scope, defect IDs, each defect's own permitted paths, regression
  and failing check, remaining blockers and instructions to authorize named
  repairs or decline. Reuse an unchanged question; replace stale questions
  without losing previous answers or overwriting other open decisions.
  A question counts only for the repair episode it was posted in: it must
  postdate that episode's recorded `repair-required` transition on the PR.
  Retire a disproved defect and its stale question with the superseding
  evidence, without a grant, and keep other defects outstanding. Enter
  `verification-due` only on recorded evidence for every outstanding defect:
  a consumption record of a verified publication, or a recorded disproval.
- **FR-003**: Accept only explicit, attributable direction from a currently
  authorized human maintainer on that PR for those defects and revision.
  Verify the original decision, actor, authority, timing and any supersession
  from a fresh read before every use. Reject ambiguous, stale, missing,
  edited without reconfirmation, withdrawn, quoted, hidden or automated
  instructions. A previous approval, label, assignment, thread resolution or
  `continue` alone grants nothing. Require a reply naming the current
  question and selected defects. Even a precise instruction predating the
  question requires confirmation. Only a comment whose entire trimmed body
  is exactly one instruction line counts; any other comment, however
  phrased, is not a decision (Q15).
- **FR-004**: Before the first write (including bookkeeping), on resume and
  before publication, verify the original implementation approval, unchanged
  approved intent and intervening edits, current defect evidence (FR-001),
  the decision and exclusive ownership by one implementing writer, from
  complete reads; an incomplete read stops. Resolve the feature from the
  PR's own changed files with the existing one-feature ownership check; a
  requested feature that doesn't match stops. Prove the original approval
  from an unedited PR comment, by a person with current write access, that
  answers the feature's implementation-approval question for the reviewed
  design revision, not from the ledger alone. Only `@copilot approve` or
  `@copilot <presentation-id> Qn: A` for that approval question counts,
  posted after the prompt for the approved revision reached the PR and
  before the ledger's approval commit (Q17). An approval given only in a
  live session must be confirmed that way on the PR before any repair (Q12). Competing or
  pending work, uncertain attribution, an unexpected revision or an
  applicable human hold MUST block further work. Every open `questions.md`
  decision applies, as does every escalated review thread anchored on a
  permitted path or naming a selected defect; uncertain applicability counts
  as applicable. Other escalated threads don't block the repair but stay in
  **Blockers** (Q16). Never clear or overwrite a hold to
  route a repair; reopen the existing affected gates for design drift; never
  infer approval from lack of activity. Preserve and show every unrelated
  blocker, even during a valid repair.
- **FR-005**: Limit the actual change to the selected defects: their own
  permitted paths, necessary regressions, outputs of the supported generation
  process for those inputs, and required records. Bind paths to defects as
  follows (Q14). Each defect lists its own permitted paths, regression and
  failing hosted check; a path shared by several defects may change only
  when every defect using it is selected, otherwise the writer stops and
  asks one combined question. Local before-and-after runs are recorded as
  unverified; only the defect's hosted check passing on the published head
  proves the fix, during verification (FR-007). Derive each defect's permitted paths
  and checks from the committed approved task list at the approval commit
  and the hosted failure (FR-001); the agent's request may only narrow them,
  and a path outside that evidence stops. Validate the real staged and
  unstaged change, not a description of it. In the ledger a repair commit
  may only append history and make the single allowed `repair` transition;
  every other gate and any human hold stays as it was. Preserve task
  identity, wording, check strength and all limits. Do not publish
  unverified changes or incidental fixes. Record safe links to evidence, not
  private logs.
- **FR-006**: Keep prior decisions, pass counts, spending limits, ownership,
  evidence and results traceable across sessions and workspaces. Bind each
  grant to one writer run **and attempt**; another attempt or session can't
  use it. Consume each authorization once, only for its named work. Before
  the single send, leave a durable publication record that survives a lost
  workspace and doesn't move the authorized head: the writer posts a PR
  comment naming the question, defects, run, attempt, starting head and
  change digest just before the send, and stops if it can't post it (Q13).
  The change digest is SHA-256 over the sorted list of each sent path with
  its Git blob ID or deletion; reconciliation recomputes it from the remote
  commit's diff against the starting head (Q18). Treat any earlier send of the same decision
  as used, reconcile its outcome against the remote branch's actual commit
  and delta, and never retry. Resume after interruption without a new reply
  only on proof of the same writer attempt, unused authorization, unchanged
  inputs and scope, and no earlier send; validate any existing local edits
  against the grant before continuing. Otherwise stop and reconcile before
  seeking fresh direction for remaining work.
- **FR-007**: Invalidate prior completion proof as soon as a confirmed repair
  is outstanding, before edits. A ledger in `verification-due` resumes at the
  ordinary full final pass once no applicable hold remains, without another
  repair decision. Following repair, require fresh checks of changed and
  dependent outcomes and a full final reassessment on the actual final
  inputs. Completion proof is one canonical, validated full-pass record with
  the pass ordinal and type, the approval, the assessed head, base and tree,
  and the hosted check runs and attempts; free-form ledger text never counts.
  It counts only when it follows the latest transition into
  `verification-due` and precedes the return to `none`, with no other repair
  record in between, and only while the merged change differs from the
  assessed tree in the feature's ledger alone. The merge check (PR and
  queue), SDD gates and readiness or recovery share this one parser and
  rule. All tasks,
  applicable mandatory checks and convergence remain required. Apply normal
  readiness rules, independent Copilot and spec reviews, resolution of
  outstanding findings, required checks on their proper targets, applicable
  queue validation and human merge authority separately. No repair action may
  mark ready, enqueue or merge.
- **FR-008**: The existing PR status and process guidance MUST distinguish
  decision needed, authorized scope, paused, stopped or refused work,
  disproved defects, verified repairs and verification still due. Show the
  actor, permitted action and revision in **Next** and remaining obstacles
  to completion or merge in a separate **Blockers** row. A recorded stop or
  unreconciled publication outranks a still-current grant, and superseded
  CI evidence shows as unverified. Put decision and evidence links and
  reasons for stopping in details. Never report missing or inconsistent
  history as agreement, including when counts match or a caller omits the
  counts. Keep unaffected PRs on their existing process.
- **FR-009**: Run the repair verifier and its policy code from a snapshot of
  the default branch's tooling, never from the writable PR checkout it
  checks. If that snapshot lacks the repair helper (for example, before this
  feature is merged), stop before any write (Q11).
- **FR-010**: After a rejected, uncertain or invalid publication, push
  nothing from the checkout that holds the repair edits. Reconcile the remote
  branch first; record the stop only on a checkout reset to the observed
  remote head, through the ordinary ledger path.
- **FR-011**: Read only regular files inside the checkout. Reject symbolic
  links, paths leaving the checkout, `.`/`..` segments and case or
  separator variants of protected paths before reading content.
- **FR-012**: Keep each command source, its installed copy, its rendered
  skill and their manifest digests consistent through the supported Spec Kit
  generation; a source change without matching generated output fails.

### Key Entities

- **Repair obligation**: A defect tied to an approved outcome, tested inputs,
  reproduction and the checks that would demonstrate correction.
- **Repair decision**: A human's bounded grant or refusal, linked to the
  question, selected obligations, source, revision and verified writer.
- **Repair evidence**: What failed, what changed and what passed for each
  selected obligation, separate from the full feature's completion evidence.
- **Publication record**: A durable record of the single send for one
  decision, written before the send and checked by every later session.
- **Completion proof**: A full final pass bound to its ordinal, approval,
  assessed revisions and hosted check attempts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the offline fourth-pass replay, one current question replaces
  the unexplained wait. A maintainer can identify the revision, allowed
  action and remaining blockers from the PR status alone.
- **SC-002**: Authorizing zero, one or both example repairs yields exactly
  that set of verified corrections and zero unrelated changes, including
  when the two defects share a file. Each published correction has matching
  before-and-after evidence bound to its own paths and hosted check.
- **SC-003**: Across duplicate, interrupted, superseded, changed-input,
  changed-upstream-result, missing-authority, competing-writer, new-attempt,
  fresh-workspace and drift cases, there are zero unauthorized writes,
  duplicate corrections, pushes after an uncertain send or implicit limit
  resets.
- **SC-004**: No stale-proof, text-only-proof or disputed-history case
  reports completion, merge eligibility or readiness, on the PR, queue and
  readiness paths alike. A clean control follows the ordinary gates without
  a new repair decision or automatic merge.
- **SC-005**: Hidden instructions (quotes, code, HTML, attributes,
  comments, reference definitions) and unsafe paths (links, escapes) are
  each rejected in an offline regression, and a committed `verification-due`
  ledger reaches the full final pass without a second decision.

## Assumptions

- Use existing GitHub and Copilot capabilities and access. This adds no
  service, permission, opt-in change, automatic dispatch or deployment.
  Existing [automatic recovery](../165-automatic-ci-recovery/spec.md) and
  [convergence](../183-focused-convergence/spec.md) safeguards still apply.
- This feature neither repairs #237 nor changes how #185 or #247 establish
  review evidence. Its examples confer no live authority.
- The four withheld security review threads on #265 (E5005987299,
  E5005987335, E5006420606, E5006420646) and the CodeQL disposition belong
  to the maintainer. This revision neither investigates nor resolves them;
  they remain merge blockers until a maintainer decides.
- Where a required proof has no trusted source, the repair path stops. This
  revision invents no new trust source.
- Changed human steps (Q12, Q15): a maintainer who approved implementation
  in a live session confirms that approval on the PR before any repair, and
  a repair or decline reply is a comment containing only the instruction.
  Until this feature is merged, the repair path is unavailable (Q11).
