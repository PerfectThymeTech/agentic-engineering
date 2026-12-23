---
description: "Task list for direct review decisions"
---

# Tasks: Decide review findings from direct GitHub replies

**Input**: Design documents from `specs/283-direct-review-decisions/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md,
contracts/decision-rule.md, quickstart.md

**Tests**: Required by the spec (SC-001 to SC-004). Each task adds or
updates its tests in the same commit as the change, so every push stays
green. No separate red step is planned.

**Organization**: Tasks are grouped by user story. One task is one pushed
commit.

**Checks** (from `.github/workflows/ci.yml`, *Harness checks*):

- `python3 -m unittest discover -s tooling/tests -v` (unit tests)
- `gh aw compile --validate --no-check-update` (lock files up to date)
- actionlint (*Lint workflows*) and ShellCheck run on every push.
  *Project checks* has no project code and isn't affected.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Nothing to initialize. The harness, its test runner and the
trusted-harness fetch already exist (plan.md, Technical Context).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The link-line grammar and the one shared rule that every
reader uses. Neither is wired into a reader yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T001 Add the link-line grammar to `tooling/ci/triage_decisions.py`:
  `none_line(root)` for `Decision E<root>: none`, and
  `linked_decisions(body, pr_url)`, which returns the decisions named by
  the recheck, audit, handoff and explained lines of
  [contracts/decision-rule.md](contracts/decision-rule.md#link-lines),
  `∅` for `none`, or a conflict when lines disagree or name another PR
  (`data-model.md` Outcome receipt.links, Finding occurrence.pr). Add parser cases to
  `tooling/tests/test_triage_decisions.py`: each line format, `none`,
  conflicting lines, a wrong-PR URL, and a body with no link line (legacy).
  Check: `python3 -m unittest tooling.tests.test_triage_decisions -v`
  (quickstart §1) passes, including the new parser cases.
- [X] T002 Add `FindingState` and `finding_state(thread, decides, grouped)`
  to `tooling/ci/triage_sweep.py`, following the nine steps of
  [contracts/decision-rule.md](contracts/decision-rule.md) and the
  transitions in `data-model.md` (Finding state.state, Finding
  state.reason, Finding state.decision, Finding state.receipt;
  Decision.kind, Decision.url, Decision.action, Decision.login,
  Decision.created, Decision.edited; Finding occurrence.thread, Finding
  occurrence.root, Finding occurrence.escalation, Finding
  occurrence.root_edited, Finding occurrence.escalation_edited; Outcome
  receipt.trusted, Outcome receipt.outcome). It reads no labels and takes
  no lock times. Thread resolution is never evidence (FR-004, P283b Q7),
  and `instructions` needs a fix or a reasoned `Not applied` (P283b Q9). Add the synthetic matrix to `tooling/tests/test_triage_decisions.py`
  and compare exact `(E<root>, state, reason, decision URL)` sets, not
  totals: two decisions on different threads, a response during triage, a
  stale decision (root or escalation edited later), an edited decision
  (Q3), an unauthorized actor, a wrong PR, a superseded and a reopened
  finding (newer escalation), automatic thread resolution without a
  decision, a `triage: reject` in a resolved thread without a linked
  reply (`follow`), `instructions` with only an acknowledgment
  (`unproven`), grouped partial completion, repeat delivery of the same
  receipt, an inline or grouped apply linked by a reply without a
  verified fix (`follow` with the same decision URL, US1 scenario 4,
  never `handled` or `unproven`), then a later reply linking it with a
  verified fix (`handled`), the unproven apply reply followed by an edit
  to its decision (`edited`, FR-007), a new-format reply that links
  another decision (Q4), and an incomplete read or unverifiable author
  (`HistoryIncomplete`). Through `validate_live_decisions`, the unproven
  apply reply is not repeat delivery: the guard stays publishable while
  the state is `follow` with the same decision. Align the state table
  and the repeated-delivery sentence in `docs/process.md` (How a decision
  reaches its finding).
  Check: `python3 -m unittest tooling.tests.test_triage_decisions -v`
  (quickstart §1) passes with every matrix case.

**Checkpoint**: The rule exists and is proven on synthetic threads.

---

## Phase 3: User Story 1 - Answer a finding once (Priority: P1) 🎯 MVP

**Goal**: An inline or grouped reply is answered once, and gates, sweep,
pre-check, snapshot and publication agree on each finding's state.

**Independent Test**: For every matrix case, each reader entry point
returns the same `(E<root>, state, decision URL)` set, and publication
accepts only a reply whose link line matches the guarded decision.

- [X] T003 [US1] Re-express the sweep and gates readers in
  `tooling/ci/triage_sweep.py` on `finding_state`: `pending_decision`,
  `decision_view`, `review_thread_counts`, `undecided_resolutions` and
  `gates_stale_since`. Drop their `locks` parameters, the round logic of
  `awaited_decision` and `pending_escalation`, including the
  resolved-thread `reject` exception in `awaited_decision` (FR-011,
  P283b Q7). Both readers
  take `data-model.md` Read result.head and Read result.threads, and stop on
  `HistoryIncomplete`. Update the call in
  `tooling/ci/ci_recovery_github.py` (the `review_thread_counts` call loses
  `lock_times(timeline)`). Keep the `--count-review-threads` output that
  `.github/workflows/sdd-gates.yml` reads unchanged. Update the existing
  reader tests that call these functions in
  `tooling/tests/test_triage_decisions.py`, `tooling/tests/test_gates.py`
  and `tooling/tests/test_sweep_replay.py`, and add one agreement test that
  runs every Python reader over the T002 matrix and compares the sets.
  Add SC-003 cases for both readers: a missing thread page, an
  unverifiable decision author and an unverifiable reply trust each stop
  visibly with a recovery step and record zero counts, dispatches and
  writes, and never report "no work".
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness
  checks) passes; the agreement test fails if any reader differs, and
  each SC-003 case records zero writes.
- [X] T004 [US1] Require the link line at publication in
  `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py`:
  `check_inline_outputs` and `check_outputs` accept a reply only with
  exactly one link line, matching the guard's decision or `none` (FR-003),
  so a reply whose agent omitted the supplied line fails closed (P283b
  Q10). An `instructions` reply needs a fix or a reasoned `Not applied`;
  an acknowledgment alone is refused (`data-model.md` Outcome
  receipt.outcome, P283b Q9).
  The guard records the decision's `lastEditedAt` and is re-read against
  the live decision and head before writing, replacing the
  `edited >= max(locks)` test in `validate_live_decisions` (FR-006). A
  duplicate delivery whose receipt already exists publishes nothing, and a
  newer decision is never dropped. Add the cases to
  `tooling/tests/test_triage_decisions.py`: missing, extra or mismatched
  link lines, a decision edited during the round, a newer decision during
  the round, repeat delivery, an `instructions` acknowledgment, and an
  incomplete re-read (SC-003: stops with zero writes and the lock
  released).
  Check: `python3 -m unittest tooling.tests.test_triage_decisions -v`
  (quickstart §1) passes, and each rejected case records zero writes.
- [X] T005 [US1] Replace the JavaScript pre-check in
  `.github/workflows/sdd-review-triage.md` with a Python step that fetches
  the trusted harness at the default-branch revision (or `GITHUB_SHA` for
  a dispatch), as publication already does, and runs
  `python3 -I <harness>/triage_sweep.py --precheck` (Q5). Add the
  `--precheck` mode to `tooling/ci/triage_sweep.py`; it sets
  `needs_triage` from `finding_state` and stops on `HistoryIncomplete`.
  Add `contents: read` where the step needs it. Regenerate
  `.github/workflows/sdd-review-triage.lock.yml` with `gh aw compile`.
  Update the pre-check extraction tests in `tooling/tests/test_gates.py`
  to run the new step against a stubbed trusted fetch. Run the T002
  matrix through `--precheck` and compare its `needs_triage` with the
  matrix's expected states (SC-001), and add SC-003 cases: an incomplete
  read or a failed trusted fetch stops the step visibly, sets no
  `needs_triage=false` and dispatches nothing.
  Check: `python3 -m unittest tooling.tests.test_gates -v` (quickstart §3)
  passes, including the matrix and SC-003 cases, and
  `gh aw compile --validate --no-check-update` (Harness checks) reports
  current lock files.
- [X] T006 [US1] Make the locked snapshot in
  `.github/workflows/sdd-review-triage.md` import the trusted harness and
  call `verified_review_history` and `finding_state` per thread, writing
  the exact `decision_line` for each thread. Remove the inline rule copy,
  `locks_q`, `round_start` and the corroboration block. Tell the agent
  prompt in the same file to copy the supplied `decision_line` verbatim
  into each reply, and, for a `triage: reject` in a resolved thread, to
  reply `Not applied: <reason>` without resolving again (P283b Q7, Q10).
  `.github/agents/review-triager.agent.md` isn't changed. Regenerate
  `.github/workflows/sdd-review-triage.lock.yml`. Update the snapshot
  extraction tests in `tooling/tests/test_gates.py`: run the T002 matrix
  through the snapshot and compare each thread's state and
  `decision_line` (SC-001), and add SC-003 cases where an incomplete read
  writes no `threads.json`, starts no agent and releases the lock.
  Check: `python3 -m unittest tooling.tests.test_gates -v` (quickstart §3)
  passes, the snapshot writes `decision_line` for every thread, each
  SC-003 case records zero writes with the lock released, and
  `gh aw compile --validate --no-check-update` reports current lock files.

**Checkpoint**: All five readers use one rule. US1 is testable on its own.

---

## Phase 4: User Story 2 - Unrelated activity cannot invalidate a decision (Priority: P1)

**Goal**: No reader infers round starts or reads lock history for
attribution, so missing, reordered or extra lock events change nothing.

**Independent Test**: With 0 and 1,000 unrelated lock events, every
reader returns identical states, and the lock-history request counter for
attribution stays at zero.

- [X] T007 [US2] Remove round inference from `tooling/ci/triage_sweep.py`:
  delete `lock_times`, `decisive_boundaries`, `LABELS_QUERY` and its read
  in `_read_review_history`, and the attribution use of `_label_locks`.
  `verified_review_history` reads `data-model.md` Read result.timeline as
  issue comments only and reports `"labels": "removed"` in its coverage
  line (`data-model.md` Read result.report). Grouped selection in
  `grouped_decision` checks only the live `sdd:review-triage` label
  (FR-010, Q1); `claim_lock_check` stays for preparation, publication and
  recovery only. Refresh the comment that names round starts in
  `.github/workflows/sdd-triage-sweep.yml`. In
  `tooling/tests/test_triage_decisions.py`, remove the
  `decisive_boundaries` and `lock_times` tests, and add the SC-002 test
  with 0 and 1,000 unrelated, missing and reordered lock events and a
  request counter. Run it through every entry point: gates, sweep,
  pre-check (`--precheck`), the snapshot's rule call, grouped selection
  and publication, comparing exact `(E<root>, state, decision URL)`
  sets (SC-001, SC-002). In `tooling/tests/test_gates.py`, assert that no
  `labelsQuery`, `locks_q`, `round_start` or `LABELS_QUERY` remains in the
  harness or the workflow.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions -k lock_events -v`
  (quickstart §2) shows identical states and zero lock-history requests
  for every entry point, and
  `python3 -m unittest discover -s tooling/tests -v` passes.

**Checkpoint**: US1 and US2 both work; lock history is used only for
mutual exclusion and cleanup.

---

## Phase 5: User Story 3 - Legacy findings ask for one concrete action (Priority: P2)

**Goal**: An old finding resolves from its existing link line, or stays
blocking with a direct link and one action.

**Independent Test**: For each legacy finding without a grouped audit
line, inline recheck line or handoff receipt, every reader reports
`human(legacy)` with the finding's URL and exactly one action.

- [X] T008 [US3] Resolve legacy findings in `tooling/ci/triage_sweep.py`
  only from the three existing link lines (Q2): the grouped audit line,
  the inline recheck line and the handoff receipt. Any other unlinked
  decision followed by a legacy reply is `human(legacy)` (`data-model.md`
  Finding state.reason). Where a reader reports blocking findings (the
  gates summary from `--count-review-threads` and the sweep's comment),
  list each one with its thread URL and the one action from the contract:
  a fresh `triage:` reply in the thread, or `E<root>` in the grouped
  index. Add legacy cases to `tooling/tests/test_triage_decisions.py`:
  each of the three link lines resolves, an unlinked decision blocks with
  exactly one action per finding, no blanket grandfathering, and (SC-004)
  a fresh decision on one of two blocked legacy findings clears only that
  finding while the other stays `human(legacy)`.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions -v`
  (quickstart §1) reports exactly one action per unlinked legacy finding,
  and the answer-once case changes only the answered finding.

**Checkpoint**: All three stories work independently.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T009 Rewrite the decision sections of "Automated review triage" and
  "Comparing review history" in `docs/process.md`, and the review-history
  troubleshooting in `docs/setup.md`, with the inline, grouped and legacy
  examples and the removal list from
  [contracts/decision-rule.md](contracts/decision-rule.md). Name the
  removed code (`lock_times`, `decisive_boundaries`, `LABELS_QUERY`, the
  JavaScript pre-check rule, the snapshot's `locks_q` and `round_start`)
  and the removed lock-history API read.
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness
  checks) passes, and a manual read shows all three examples and the
  removal list in `docs/process.md`.
- [X] T010 Run the full quickstart validation (§1 to §4) on the final
  head and record the observed results with
  `gates.py log --feature-dir specs/283-direct-review-decisions`.
  Check: `python3 -m unittest discover -s tooling/tests -v` and
  `gh aw compile --validate --no-check-update` both pass.

---

## Dependencies & Execution Order

- **Foundational (T001 → T002)** blocks every story. T002 uses T001's
  grammar.
- **US1 (T003 → T004 → T005 → T006)**: T004 shares files with T003; T005
  and T006 share `.github/workflows/sdd-review-triage.md` and its lock file.
- **US2 (T007)** depends on T003 to T006, because it removes code those
  tasks stop using and asserts the workflow no longer reads lock history.
- **US3 (T008)** depends on T002 and T003. It can run before T007 but
  shares `tooling/ci/triage_sweep.py`, so it isn't `[P]`.
- **Polish (T009, T010)** follows every story.

## Parallel Opportunities

Every task edits `tooling/ci/triage_sweep.py`,
`tooling/tests/test_triage_decisions.py` or the triage workflow, so no
task is marked `[P]`. Run them in order.

## Implementation Strategy

1. **MVP**: Phase 2 and US1 (T001 to T006). All readers share one rule.
2. **US2** (T007) removes the inference the issue rejects.
3. **US3** (T008) gives legacy findings one concrete action.
4. **Polish** (T009, T010) documents and validates the result.

## Phase 7: Convergence

- [X] T011 Build the locked snapshot's rows, wording and publication guards from the shared reader's one validated observation, guard every acting thread (standalone review, reject and explain included), and bind each guard to its root revision and decision edit time, rechecked at publication per FR-003, FR-006, FR-007 and FR-011 (partial)
- [X] T012 Run the T007 matrix through the pre-check, snapshot, publication, gates, sweep and grouped selection with exact state and URL sets and no lock-history attribution reads for 0, 1,000, missing and reordered lock events per SC-002 (partial)
- [X] T013 Keep an undecided escalation with a person until a later trusted reply links an explicit non-conflicting `none`, never handle an undecided open finding from an edited or minimized reply alone, align the publication review guard with the snapshot, list a still-open thread with a posted outcome for manual closure, bind every finding to the requested PR and require a verified fix or `Not applied: <reason>` for instructions in the triage prompt per FR-001, FR-003, FR-004 and FR-008 (partial)
- [X] T014 Keep a pending grouped decision outside its validated claim non-actionable in the locked snapshot, the triage pre-check and sweep dispatch (no replay, no guard, no grouped work without the verified `grouped` payload), and link it in the SDD gates summary for a fresh grouped or inline decision, with offline negative and positive controls per FR-004, FR-010 and US1 scenarios 3 and 4 (P283c Q13: B)
