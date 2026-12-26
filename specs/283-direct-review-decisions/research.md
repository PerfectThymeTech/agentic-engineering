# Research: Decide review findings from direct GitHub replies

All clarifications were settled in round P283a by @marvinbuss
([PR #284 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788)):
Q1 C, Q2 A, Q3 C, Q4 A, Q5 A. This file records the design decisions
that follow from the spec and those answers. Nothing here is marked
NEEDS CLARIFICATION. Choices the spec doesn't settle explicitly are
confirmed in analyze ([P283b](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)): R5 (Q7), R6 (Q9) and R8 (Q10).

## Evidence read

- `tooling/ci/triage_sweep.py`:
  - `awaited_decision` and `pending_escalation` attribute decisions with
    `since = max(lock <= reply)`, where the lock times come from `lock_times`.
  - `decisive_boundaries` and `_read_review_history` confirm those starts
    against a second history (`LABELS_QUERY`), and raise "round starts
    disagree" / "missing round start". These are the failures on #185
    (12 vs 19), #251 (26 vs 27), #224, #237, #250 and #257.
- `.github/workflows/sdd-review-triage.md`:
  - The pre-check (`actions/github-script`, `starts()`, `labelsQuery`,
    lines ~37–310) is a JavaScript copy of the same rule.
  - The lock job's snapshot (inline Python, `locks_q`, `round_start`,
    lines ~1097–1375) is a Python copy.
  - Both run the same dual-history corroboration.
- `tooling/ci/ci_recovery_github.py:267`: a sixth caller, which passes
  `lock_times(timeline)`.
- `tooling/ci/triage_decisions.py` already defines the link lines that
  carry direct evidence:
  - `recheck_line` → `Decision E<root>: [decision](<url>)`
  - `audit_line` → `Decision E<root>: <action> by `<login>` ([source](<url>))`
  - `Handoff.line` → `Handoff E<root>: [decision](<url>) on `<branch>` at `<sha>``
  - the explain answer prefix `💬 **Explained** ([question](<url>)):`
- `with_group_history` already ties grouped outcomes to grouped decisions
  by link, not by round. Only inline attribution infers.

## R1 — Direct link grammar

- **Decision**: A trusted reply links a decision only through these lines,
  each naming the thread's own root `E<root>`:
  1. The inline link `Decision E<root>: [decision](<pr-url>#discussion_r<id>)`
     (today's recheck line, now written on every inline outcome).
  2. The grouped audit line (unchanged).
  3. The handoff receipt (unchanged).
  4. The explain answer prefix (unchanged).
  5. The new `Decision E<root>: none`, for a reply that acted on no human
     decision.

  Every link line in one reply must name the same decision. A reply with
  conflicting lines links nothing and blocks the finding (*needs a
  human*). Today a handoff carries both a handoff and an audit line for
  the same source, and that stays valid. A link counts only when:
  - its URL equals the URL of a decision on this PR, in this thread
    (inline), or a verified grouped command naming `E<root>`;
  - the reply is trusted (`is_triage_reply`), unedited and not minimized.
- **Rationale**: Reusing lines the harness already writes and verifies
  needs no new identifier or store (FR-001), and makes the three legacy
  link lines (Q2) the same grammar as the new format. Only `none` is new.
  It's needed so that a reply can state that it acted on nothing
  (FR-003).
- **Alternatives**: An HTML marker comment was rejected: gh-aw strips
  agents' HTML comments, and FR-002 says a marker is never consent. A
  JSON block in the reply was rejected because it's a new format that
  people don't read. Linking the comment ID without a URL was rejected:
  a full URL also proves the PR (wrong-PR case).

## R2 — Replies that don't link the newest decision

- **Decision**: Let D be the newest valid decision in the thread.
  - Several trusted replies after D, none of which links D, and at least
    one of which is *legacy* (it has no R1 line at all): *needs a
    human*, with a request for a fresh decision (FR-008, Q2).
  - Every later trusted reply is in the new format (it carries an R1
    line naming another decision or `none`): *needs follow-through*
    with D (FR-004, Q4).
  - No trusted reply after D: *needs follow-through* with D.
- **Rationale**: After this change, publication rejects any reply
  without an R1 line (FR-003). So a reply without one is either legacy
  or published before the change. A new-format reply that names
  something other than D proves that its round didn't act on D. That's
  exactly the "decision posted during a round" case, and D must not be
  dropped.
- **Alternatives**: Treating a legacy reply as linking the newest
  earlier decision is inference by timing, which Q2 rejected. Reading
  lock history for legacy replies only would be a hidden fallback,
  which FR-005 forbids.

## R3 — One state per finding, with precedence

- **Decision**: `finding_state(thread, decides, grouped)` returns
  exactly one of:
  - `human`, with a reason code;
  - `follow`, with the decision;
  - `handled`.

  It's evaluated in the order the
  [contract](contracts/decision-rule.md#rule) lists. Readers map it as
  follows:
  - Gates: `unresolved` = open threads + resolved threads not
    `handled`. `escalated_ids` = threads in `human` that have a trusted
    escalation or a blocking legacy or edited decision, plus threads in
    `follow` whose decision is an unanswered `triage: explain` after an
    escalation. This keeps today's escalated semantics for questions
    (FR-011).
  - Pre-check `needs_triage`: any `follow`, or a grouped dispatch.
  - Sweep: dispatches for `follow`. It asks with `sdd:needs-input` for
    `human`.
  - Snapshot: emits `follow` threads with their decision and a guard,
    and `human` threads for context only.
  - Publication: each guard's live state must still be `follow` with the
    same decision URL and edit stamp (R4).
- **Rationale**: One function with one output removes the disagreement
  between readers (SC-001). The reader mappings are thin and tested
  together.

## R4 — Edits and revalidation

- **Decision**:
  - A decision edited after its first linking reply (`lastEditedAt` >
    that reply's `createdAt`) is `human`, with reason `edited`. The
    edited text is never carried out (FR-007, Q3).
  - A root or escalation edited after D makes D stale (`human`, reason
    `stale`) (FR-001).
  - The snapshot records each guard's decision `lastEditedAt`.
    Publication refuses the guard if the live value differs. This
    replaces `edited >= max(locks)` in `validate_live_decisions`, which
    read lock times.
  - A repeated delivery finds the decision already linked with an
    outcome (`handled`, a handoff or an escalation), and so publishes
    nothing (FR-006). A linked `apply` reply without a verified fix
    isn't an outcome: the decision stays `follow` (US1 scenario 4), and
    it doesn't block a later valid publication.
- **Rationale**: Comparing the decision's own edit stamp with the stamp
  captured by the snapshot is direct evidence. A lock time isn't.

## R5 — `triage: reject` in a resolved thread (P283b Q7: A)

- **Decision** ([answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)): Follow FR-004 literally. An unlinked reject
  in a resolved thread is `follow`. Triage replies `Not applied: <reason>`
  with the link and doesn't resolve again. Today's rule (#109) treats the
  resolution as having carried out the reject without a reply.
- **Rationale**: FR-004 makes a linked reply the only proof of handling.
  Thread resolution is never evidence.
- **Alternative**: Keep #109's exception. It's fewer rounds, but it
  treats resolution as evidence. Not chosen; FR-011 names the change.

## R6 — Outcome evidence for `triage: <instructions>` (P283b Q9: A)

- **Decision** ([answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)): Instructions are handled by a linked reply
  that either:
  - meets apply's evidence (`Applied in …` with an `Evidence: passed …`
    line), or
  - is a reasoned `Not applied: <reason>`.

  Today `check_inline_outputs` accepts any acknowledgment for
  instructions.
- **Rationale**: FR-004 requires "the outcome evidence its action
  requires". Instructions can ask for a code change, and an
  acknowledgment isn't proof of a fix.
- **Alternative**: Keep the free acknowledgment. Not chosen.

## R7 — Pre-check runs the trusted Python rule (Q5)

- **Decision**: Replace the `actions/github-script` step with a `run`
  step that:
  - resolves the default-branch revision (`gh api repos/$REPO/commits/$DEFAULT_BRANCH`),
    or uses `GITHUB_SHA` for a default-branch dispatch, as publication
    does;
  - fetches `triage_sweep.py`, `triage_decisions.py`, `auto_continue.py`
    and `continuation_wait.py` at that revision;
  - runs `python3 -I "$trusted/triage_sweep.py" --precheck`, which writes
    `needs_triage=true|false` to `$GITHUB_OUTPUT` and logs one
    "Review history" line.

  The pre-check permissions gain `contents: read`. The draft, fork, open
  and grouped-dispatch short-circuits are ported unchanged.
- **Rationale**: One implementation can't drift. The harness is never
  imported from the PR checkout.
- **Alternatives**: Vendoring the Python into the step, or keeping JS
  with shared fixtures, are both still two copies.

## R8 — Snapshot imports the rule

- **Decision**: The lock job's snapshot fetches the same trusted files.
  It calls `triage_sweep.verified_review_history` for one observation
  and `finding_state` for each thread. It keeps its own tier routing,
  withholding of unreadable text and `threads.json` shape. It adds
  `decision_line` (the exact R1 line the reply must carry) beside
  `handoff_line`. The inline rule, `locks_q`, `round_start`, the
  boundary set and the corroboration block are deleted.
- **Rationale**: This gives the same observation and the same rule as
  publication. The agent copies a supplied line instead of composing
  one.
- **How the agent learns the line** ([P283b Q10: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)): the
  workflow prompt in `.github/workflows/sdd-review-triage.md` tells the
  agent to copy `decision_line` verbatim (T006), and publication rejects
  any reply without the matching line, with zero writes (T004).
  `.github/agents/review-triager.agent.md` isn't changed in this PR: the
  implementing agent can't edit it, and a stale instruction there costs a
  round, never a wrong outcome. Alternative not chosen: a maintainer
  edits the agent file in this PR.

## R9 — Removal inventory (FR-005, FR-012)

The decision contract and the docs list these removals:

- **Python** (`tooling/ci/triage_sweep.py`):
  - `lock_times`
  - `decisive_boundaries`
  - `LABELS_QUERY` and its read in `_read_review_history`
  - the round-start logic in `awaited_decision` and `pending_escalation`
    (both replaced by `finding_state`)
  - `blocked_fix` and `verified_recheck` (folded into the link grammar)
  - every `locks` parameter
  - the `HistoryIncomplete` reasons "missing round start" and "round
    starts disagree"
  - `_label_locks`, if nothing else uses it after the change
  - the `edited >= max(locks)` check in `validate_live_decisions`
- **Python** (`tooling/ci/ci_recovery_github.py`): the `lock_times`
  argument.
- **Workflow** (`.github/workflows/sdd-review-triage.md`):
  - the pre-check's `starts()`, `labelsQuery`, timeline corroboration
    and its whole JavaScript rule (`check`, `groupCompleted`,
    `groupSource`)
  - the snapshot's `locks_q`, `round_start`, `boundaries` and
    corroboration
- **API calls removed for attribution**:
  - GraphQL `timelineItems(itemTypes: [LABELED_EVENT, UNLABELED_EVENT])`
    reads (`LABELS_QUERY`, pre-check `labelsQuery`, snapshot `locks_q`)
  - the REST issue-timeline label events used as round starts

  The REST timeline is still read for issue comments (grouped commands
  and the index).
- **Kept**:
  - `fetch_lock_events`, `_lock_sequence` and `claim_lock_check`, used
    only by preparation, publication and recovery (Q1: C)
  - the live label check in grouped selection
- **Result**: Lock-history requests for attribution drop to zero
  (SC-002).

## R10 — Test strategy

- **Decision**: One table-driven matrix in
  `tooling/tests/test_triage_decisions.py`. Each SC-001 case builds
  threads and timeline comments, then asserts the exact set of
  `(E<root>, state, decision URL)` from:
  - `finding_state`
  - `review_thread_counts` (gates)
  - the `--precheck` entry point
  - the snapshot entry point
  - `validate_live_decisions` (publication, accept or refuse)
  - the sweep's `pending_decision` and `decision_view`

  SC-002 runs the matrix with timelines padded by 0 and 1,000 unrelated
  `labeled`/`unlabeled` lock events. It counts calls to any lock-history
  query (patched `fetch_lock_events` and `_pr_nodes`) and expects zero.
  The workflow-extraction tests in `test_gates.py` move from JS to
  running the new step with a stubbed `gh`.
- **Rationale**: Comparing IDs and actions across every reader is what
  SC-001 requires. It also catches drift.

## Implementation notes — T003 (observed 2026-12-23)

A first cloud attempt was reverted before push because the test migration outgrew its session. A local
session then finished T003. What the code does now:

- **Reader mapping.** `thread_state(thread, decides)` passes the `grouped_decisions` that
  `with_group_history` attached to `finding_state`. A grouped source is attached when a triage reply carries
  its exact audit line and the source is verified. Every finding the source names gets the decision, so one
  that the round didn't reach stays `follow` (US1 scenario 3).
- **Waits on a person.** Every `human` finding does, and so does an unanswered `triage: explain` in an
  escalated thread: the state is `follow`, but a question isn't a decision. `review_thread_counts`
  (escalated), `undecided_resolutions` and `gates_stale_since` share this rule (`waiting_since`).
- **No decision, but an escalation.** `finding_state` keeps `human(escalated)` unless the latest unedited,
  unminimized triage reply comes after the escalation and links no decision. This is stricter than the
  "otherwise `handled`" in contract step 2. It follows US2 scenario 5 and FR-009: an edited reply is never
  a receipt, and a link to a decision that doesn't count clears nothing.
- **Superseded decisions.** Access is looked up only until the newest valid inline decision, so a former
  collaborator's older reply can't stop the read. A missing author still stops it.
- **Legacy threads.** A triage reply without a link line after a decision is `human(legacy)`, even in a
  resolved thread. The gates count it and the sweep lists it. T008 adds the per-finding link and action.
- **CI recovery reader.** It converts GitHub's BigInt `databaseId` strings to integers, as the sweep does,
  and reports `HistoryIncomplete` as unavailable evidence.
- **Left for later tasks.** `decisive_boundaries` keeps the old round logic in two private helpers until
  T007. The pre-check (T005), the snapshot (T006) and the publication guard's lock stamp (T004) are
  unchanged, so on this branch they can still differ from the sweep and gates.

## Implementation notes — T005 and T006 (observed 2026-12-23)

- **T005 (done).** The pre-check step runs `triage_sweep.py --precheck` from the default branch
  (`triage_precheck`): closed, draft and fork PRs skip; a numeric `DECISION_ID` dispatch runs; otherwise
  it counts `follow` findings, and an approval counts only those with a decision. An incomplete read fails
  the step with no `needs_triage` output. Until T007 the shared reader still reads label history when
  `decisive_boundaries` are present, so the #185 replay checks the pre-check only on complete history.
  The step's `grep -q -- '--precheck'` guard fails closed until this branch is merged, because the harness
  comes from the default branch.
- **T006 scope.** The snapshot step ("Write the review threads for the agent") is about 540 lines of inline
  Python, and 41 tests call `self.snapshot(...)`. Parts to replace: `locks_q`, `starts`, `round_start`,
  the per-thread `since`/`check_since` cutoffs, and the corroboration block that compares
  REST and GraphQL starts (`start != corroborated`). Parts to keep: the thread and comment validation,
  `group_source`, the readable/writer checks, `priority`, `route` and the outputs (`run_agent`, `tier`,
  `model`, `route`, `inline_guards`). Each thread's `pending_decision` and the new `decision_line` should
  come from `thread_state` (`FindingState.decision`, rendered with `triage_decisions.audit_line`,
  `recheck_line` or `none_line`). The tests that expect old round attribution in `check_review_readers` and the #185 replay
  (`stages` there) move to the shared rule's `follow` list, as the pre-check's did in T005.

## Convergence notes — pass 3 (observed 2026-12-23)

Maintainer decisions from [comment 8005985722](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8005985722) and the threads it names, carried out test first in T013:

- **E5035434909 (r5037318053).** An escalated finding without a decision stayed handled after any later trusted reply, including a legacy reply with no link line. Now only the latest trusted reply after the escalation counts, and only if it links an explicit, non-conflicting `Decision E<root>: none`. Negative controls: an unlinked fix reply, an unlinked rejection and a reply that mixes `none` with a decision link (conflict). Positive control: an explicit `none`.
- **E5035500451 / E5036920255 (r5037318054, r5037318032).** The open-thread check read every triage reply, so an edited or minimized reply cleared an undecided open finding. It now reads trusted replies only, so the finding stays `follow(None)` in the gates, sweep, pre-check, snapshot and publication readers. The publication review guard refused any triage reply, including edited ones, and so disagreed with the snapshot. It now refuses only a non-`follow` state or a decision.
- **E5036993994 (r5037318035).** A handled finding whose thread is still open now gets one line in the gates summary, `outcome posted ([reply](…)): resolve the thread`. The gate keeps blocking until the thread is resolved, and nothing replies again or closes it. A changed finding or decision is evaluated afresh, because the line comes from the live state.
- **E5037368721 (verified gap).** `_read_review_history` didn't check that each review root belongs to the requested PR, so a mismatched root URL could become the namespace for receipts. Every root must now be `<server>/<repo>/pull/<number>#discussion_r<databaseId>`, or the read stops as incomplete. One `test_gates` budget fixture that reused roots with mismatched IDs was corrected.
- **E5037242642 (verified gap).** The prompt still said a free-form instruction needs only an acknowledgment, but `check_inline_outputs` rejects that (P283b Q9). The prompt now requires a verified fix with `Evidence:` or `Not applied: <reason>`, either with the `decision_line`. The body loads at runtime, so the lock file doesn't change.
- **E5035250832 / E5037242579 (r5037318065), open.** A claimed grouped response is never replayed, a reset rotates the index (so the original response is no longer selectable), and `check_outputs` requires an audit reply for every selected target. Carrying only the unfinished targets with the original author, reason and audit therefore needs a claim-policy choice. That choice is asked as converge Q13.

## Convergence notes — pass 4 (observed 2026-12-23)

Focused repair pass for [P283c Q13: B](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8006715757), carried out test first in T014:

- **Rule.** `claim_only(state)` in `tooling/ci/triage_sweep.py` marks `follow` with a grouped decision. The state is unchanged (US1 scenarios 3 and 4). Only the routing changes: `pending_decision` and `triage_precheck` skip it, so the sweep plan, the dispatch blocker and the pre-check never start a round for it, and `finding_actions` links it with `needs a fresh decision ([grouped response](…) unfinished)`.
- **Snapshot.** A held row has `needs_action: false`, no decision, no guard and the `none` decision line. A validated claim (`--prepare-group`, `validate_group`) still adds the verified `grouped` payload, so grouped work reaches the agent only through its own claim (FR-010).
- **Grouped unproven apply.** A linked grouped apply without a verified fix also stays `follow` with its grouped decision. Its claim is spent, so it's held the same way and needs a fresh decision; an inline one is still carried out by a later round. The contract (step 9, repeat delivery, grouped example), data model and `docs/process.md` say so. The spec and plan are unchanged.
- **Controls.** Negative: with the previous snapshot step, the new gates test fails (`run_agent` is `true` for the unfinished target). Positive: an inline decision on the same fixture is still selected, guarded and dispatched. The grouped boundary test's unverified-receipt subcase now expects no round and no escalation.
- **Checks.** `python3 -m unittest discover -s tooling/tests` ran 1479 tests; only the 2 known environment-only supply-chain tests fail. `sdd-review-triage.lock.yml` recompiled with gh-aw v1.4.8 (`compile --validate`, idempotent on a second run), which also fixes the out-of-date lock reported by Harness checks run 51421970308.
- **Not in this pass.** Review threads r5037124503, r5037124574 and r5037124644 weren't part of the maintainer's repair scope and stay with review triage. A fresh full final pass is still due (`next=final`).
