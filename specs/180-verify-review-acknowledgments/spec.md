# Feature Specification: Verify review acknowledgments in batches

**Feature Branch**: `copilot/verify-review-acknowledgments-batches`

**Issue**: #180

**Created**: 2026-12-20

**Status**: Draft — Delivery 1 only

**Input**: A maintainer should be able to acknowledge six already verified
fixes without asking a model to review them again or changing the branch.
Keep what the person asked for distinct from what triage proved and published.

**Scope revision (2026-12-21):** The design analyzed at
[`352f56e`](https://github.com/PerfectThymeTech/agentic-engineering/blob/352f56e04763efdcd5dfceaa9d357cb3d49e2250/specs/180-verify-review-acknowledgments/spec.md)
was never approved and its implementation stays deferred until
[#185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185)
lands. This revision splits #180 into **Delivery 1**, a read-only slice
that can be built against current `main`, and a **deferred integration**
that keeps FR-001–FR-010 and SC-001–SC-004 unchanged for a later spec
revision and a separate approval. Only the offline delivery is in scope
for the next implementation approval.

## Clarifications

Answers Q1–Q5 below remain binding. Q6–Q8 (analysis of the earlier design)
are preserved in [ledger history](gates.md) and govern the deferred
integration. Q9 (implementation approval) was never answered and is
superseded by this revision.

### Session 2026-12-20

[@marvinbuss's reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004)
selected A for Q1–Q5 in [P57057207](https://github.com/PerfectThymeTech/agentic-engineering/blob/e78b3a234e272f63ddc8dd9b84e7a4b973660889/specs/180-verify-review-acknowledgments/questions.md).

- Q: Q1 (FR-003) What proves a fix without a model? → A: A prior authenticated review record linking the thread, landed fix and passing checks at this head.
- Q: Q2 (FR-008) How should the index read? → A: Counts and revision first, then group by next actor, human actions first, with state and links per thread.
- Q: Q3 (FR-001, FR-010) Which dismissals skip the model? → A: Authorized, unambiguous inline or grouped dismissals with an explicit reason. Count them separately from fixes.
- Q: Q4 (FR-001, FR-002, FR-007) What if only five of six fixes have proof? → A: Validate the whole group first, acknowledge the five, then send only the sixth for normal verification.
- Q: Q5 (FR-004, FR-006) When does publication resume? → A: At the next eligible automated triage check or manual retry, for confirmed missing effects only.

### Session 2026-12-21

[@marvinbuss's reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7910301179)
selected A for Q10–Q14 in [P5c5d4a3c](https://github.com/PerfectThymeTech/agentic-engineering/blob/056fe2a348d8f031b73cc72b5a0cf0b705c213ea/specs/180-verify-review-acknowledgments/questions.md).

- Q: Q10 (FR-011–FR-018) What ships first? → A: Read-only Delivery 1 against main; integration requires a later revision and fresh approval.
- Q: Q11 (FR-014–FR-016, SC-008) Where is the result shown? → A: Offline command and fixtures only; no workflow change.
- Q: Q12 (FR-009, FR-010, SC-004) Should a ledger guard ship now? → A: No. Defer both requirements in full, including the standalone commit guard and round accounting.
- Q: Q13 (FR-017) How are body-only findings handled? → A: Report each as awaiting integration without suppressing independently supported thread results.
- Q: Q14 (FR-011, FR-014) What if the grouped claim is unclear? → A: Report reconfirmation required with a reason code. Leave claim retirement to #253.

## User Scenarios & Testing *(mandatory)*

Delivery 1 stories are read-only. They neither publish nor change who may
decide; they make the outcome of the deferred publisher predictable and
testable before any write path exists.

### User Story 1 - See which acknowledgments are already proven (Priority: P1)

As a maintainer, I want to know, for the current revision, which of my
acknowledgments triage could confirm without a model and which still need
work, before anything is published.

**Why this priority**: It is the decision the deferred publisher depends
on. Getting it wrong would publish an unsupported outcome.

**Independent Test**: Replay recorded review histories with six open
threads at one head through the classification alone. Observe its result
and every request it makes.

**Acceptance Scenarios**:

1. **Given** six authorized acknowledgments whose fixes each have proof
   at the current head, **when** classification runs, **then** all six are
   reported as proven fixes, with links to the instruction and proof, and
   no model request or write of any kind occurs.
2. **Given** a valid six-thread group where one fix lacks proof, **when**
   classification runs, **then** five are proven and the sixth is reported
   as outstanding with its missing step.
3. **Given** a group with one unauthorized, edited, stale or changed
   entry, **when** classification runs, **then** no member is proven and
   the whole selection is reported as requiring reconfirmation.
4. **Given** an authorized dismissal with an explicit reason, **when**
   classification runs, **then** it is reported as a dismissal, never as
   a verified fix. Without a reason it remains outstanding.
5. **Given** a proven thread and two body-only findings, **when** the
   history is classified, **then** the thread remains proven and each
   body-only finding is listed separately as awaiting integration.
6. **Given** an unclear grouped claim, **when** classification runs,
   **then** the group requires reconfirmation with a reason code, no
   member is credited and the claim is neither retired nor re-presented.

---

### User Story 2 - Read what earlier triage actually published (Priority: P1)

As a maintainer, I want to know whether each earlier triage reply or
resolution is confirmed, absent or uncertain, so a later recovery step
never repeats or invents an effect.

**Why this priority**: A posted reply is not proof of resolution and a
missing read is not proof of absence.

**Independent Test**: Replay recorded histories interrupted before a
reply, after a reply, with a lost confirmation and at resolution.

**Acceptance Scenarios**:

1. **Given** a confirmed reply and no resolution, **when** effects are
   read, **then** the reply is confirmed and the resolution absent.
2. **Given** incomplete or untrusted history, **when** effects are read,
   **then** the effect is uncertain, never absent or confirmed, and the
   item stays blocking.
3. **Given** an effect from an earlier revision, **when** effects are read
   at a new head, **then** it is kept as history and never counted as
   current success.

### Edge Cases

- Forged footers, copied receipts, edited replies, wrong bots, handoffs,
  a green check alone, merge-ref checks or another patch never establish
  proof or an effect.
- Body-only review findings are not threads (see [deferred integration](#deferred-integration-not-in-delivery-1)).
- A grouped claim whose state or code cannot be established is reported,
  not retired or re-presented; recovery belongs to #253.
- An unreadable page, rate limit or timeout yields an incomplete result,
  not an empty one.

## Requirements *(mandatory)*

### Functional Requirements

Delivery 1 builds only FR-011–FR-018. FR-001–FR-010 are
[deferred](#deferred-integration-not-in-delivery-1).

- **FR-011**: Classify each eligible inline or grouped instruction at the
  exact current head into one of: proven fix, reasoned dismissal,
  outstanding (edit, judgment or missing proof), reconfirmation required
  (unauthorized, changed, stale, ambiguous or tied), or incomplete
  (history unavailable). Apply the existing decision rules of FR-002 and
  validate a whole group before partitioning it (Q4). An indeterminate
  claim or code requires reconfirmation (Q14), even if some members have
  proof. Report any gaps in history separately.
- **FR-012**: Treat a fix as proven only under the proof rule of FR-003
  (Q1). Never reuse proof across revisions. A dismissal needs an explicit
  reason (Q3) and never counts as a fix.
- **FR-013**: For every earlier triage reply and resolution tied to an
  instruction, read its state from authenticated history as confirmed,
  absent or uncertain, per thread and kind. Uncertain is never reported as
  absent; unknown counts are never reported as zero.
- **FR-014**: An offline command reads recorded histories and fixtures only.
  For each item report its state, affected revision, next actor, missing
  step, fixed reason code and available instruction and evidence links.
  Escape all untrusted text and expose no raw history or private identifiers.
- **FR-015**: Classification and effect reading make no model request and
  no write: no reply, resolution, index refresh, label, ledger change,
  branch push, claim consumption or code rotation.
- **FR-016**: Delivery 1 leaves live behavior unchanged: existing triage
  routing, model activation, review authority, merge blockers, decision
  index, permissions and ledger instructions behave exactly as before.
  Do not add a ledger push guard or change operational counters.
- **FR-017**: Report each body-only finding or identity specific to #185
  as awaiting integration, never proven or dismissed. Do not infer mirrors
  or mark unrelated thread results incomplete because of these findings.
- **FR-018**: Before any deferred requirement is built, a new spec revision
  must record the integration checks in
  [Dependencies](#dependencies-and-later-integration-checks) and obtain fresh
  clarify, analyze and approval answers.

### Key Entities

- **Instruction**: The original human response, actor, action, reason when
  required, selected threads and decision context at a revision.
- **Proof**: An authenticated review record for one thread, landed fix and
  relevant passing checks on the current revision.
- **Publication receipt**: Trusted history tying an observed effect to the
  instruction, thread and revision. A reply and a resolution are separate effects.
- **Classification**: One instruction's state at a revision with reason
  code, next actor, missing step and links. Read-only; not a decision.
- **Effect reading**: Confirmed, absent or uncertain state of one reply or
  resolution, keyed by instruction, thread and kind.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-005**: For the six-fix histories, classification reports six proven
  fixes with zero model requests and zero write requests of any kind.
- **SC-006**: Across mixed, stale, unauthorized, forged, tied, incomplete
  and over-limit histories, zero items are reported as proven or
  dismissed without supporting evidence, and every remaining item names
  its next actor and missing step.
- **SC-007**: Across interrupted histories, effect readings match the
  recorded ground truth; zero uncertain effects are reported as confirmed
  or absent.
- **SC-008**: Existing triage, sweep and status behavior is unchanged:
  every existing test passes without modification and no workflow trigger,
  permission or write path differs.

## Deferred integration (not in Delivery 1)

Kept verbatim from the [design analyzed at 352f56e](https://github.com/PerfectThymeTech/agentic-engineering/blob/352f56e04763efdcd5dfceaa9d357cb3d49e2250/specs/180-verify-review-acknowledgments/spec.md),
including its three user stories, for a later spec revision. Do not build
them under Delivery 1's approval.

### Deferred functional requirements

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

### Deferred success criteria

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

## Dependencies and later integration checks

| Dependency | Status on 2026-12-21 | Owns | Check before the deferred integration |
| --- | --- | --- | --- |
| [#185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185) | Open, conflicting, 53/54 tasks | Body-only finding identity, receipts and merge blockers | Merged finding, receipt and blocker contracts versus FR-003, FR-006 and FR-017; no duplicate mirror outcome or lost body-only blocker. |
| [#253](https://github.com/PerfectThymeTech/agentic-engineering/issues/253) | Open issue, no design | Recovering failed grouped claims, retiring stale claims, reason codes | Its claim lifecycle before FR-004 and FR-006 writes; Delivery 1 reason codes stay compatible or are revised. |
| [#249](https://github.com/PerfectThymeTech/agentic-engineering/pull/249) (#181) | Draft, approval pending | Per-finding escalation, retry accounting and notifications | Its retry and round accounting before FR-007, FR-009 and FR-010 change counters or ledger use. |
| #165, #206 | Existing boundaries | Writer exclusion, refresh scheduling | Writer and refresh ordering before any publisher. |

Delivery 1 depends on none of these; each row blocks only the deferred
requirements named in it.

## Assumptions

- The current scope of #180 supersedes the earlier cross-revision recovery
  proposal. Extend #154's decisions without a new triage instruction, lock service,
  credentials, permissions or CI repair system. #191 owns escalation guidance.
- Delivery 1 is useful on its own as tested, read-only contracts; it does
  not reduce model calls or ledger commits until the deferred integration.
- Do not consume another pull request's unmerged code or redesign the
  policies of #185, #249 or #253 here.
