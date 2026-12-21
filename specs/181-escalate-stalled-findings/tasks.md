# Tasks: Escalate stalled findings

**Inputs:** [spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [contract](contracts/triage.md) and [quickstart](quickstart.md).

Each task is one push. For behavior changes write the named tests first,
observe the specific failure, then make them pass in that same task. Use
the quickstart's offline fixtures. Record observations in ledger history
(`gates.py log`), not here. Keep existing permission, timeout, output,
review and routing constraints. Do not add a policy switch.

## Phase 1: Setup

- [ ] T001 Verify the merged #185 interface against `specs/181-escalate-stalled-findings/research.md` before editing shared files.
  Manually compare the default branch's body and inline identities, gate
  counts and isolated helper lists with `tooling/ci/triage_sweep.py` and
  `.github/workflows/sdd-review-triage.md`. Confirm #215 coverage and #180
  ownership. Expect one verified mirror relationship and independent
  outstanding obligations. Wait for integration if absent; reopen affected
  gates if the merged contract changes the design.

## Phase 2: Foundation — one interpretation of history

- [ ] T002 Test report matching in `tooling/tests/test_triage_decisions.py`, then implement the pure projection in `tooling/ci/triage_decisions.py` (FR-002).
  Use [data-model.md](data-model.md) Report.root, Report.revision and
  Finding.reference. Include #185 mirrors, two defects on one line, proof
  across a move and ambiguous candidates. Check: `python3 -m unittest
  tooling.tests.test_triage_decisions` (quickstart) shares only proven
  histories and never shares consent.
- [ ] T003 Test incomplete and legacy records in `tooling/tests/test_gates.py`, then extend the trusted reader in `tooling/ci/triage_sweep.py` (FR-002, FR-006).
  Preserve resolved escalations, original decisions, old attempts and
  lock boundaries. Check: `python3 -m unittest tooling.tests.test_gates.TriageSweepTest`
  (quickstart) rejects missing pages, conflicting order, copied markers,
  incorrect final footers and stale heads without inferring empty history.

## Phase 3: User Story 1 — Judge each report on its merits (P1)

**Goal and independent test:** Compare otherwise identical routine and
security cases in rounds 1, 4 and 20. Verify dispositions and tiers, not
just whether a workflow starts (SC-001).

- [ ] T004 [US1] Test mixed findings in `tooling/tests/test_triage_decisions.py`, then derive independent permitted actions in `tooling/ci/triage_decisions.py` (FR-001, FR-004).
  Use [data-model.md](data-model.md) Decision.disposition and Decision.next_actor.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` (quickstart)
  keeps verified fix and rejection independent of immediate intent, scope,
  protected-path, unsafe-change and missing-proof stops at every round.
- [ ] T005 [US1] Replace round-tier assertions in `tooling/tests/test_gates.py`, then remove the round-only tier reasons in `.github/workflows/sdd-review-triage.md` and update `docs/setup.md` and `docs/process.md` (FR-001).
  Preserve all other tier inputs, threat detection and round reporting.
  Regenerate `.github/workflows/sdd-review-triage.lock.yml`. Check:
  `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest` (quickstart)
  shows identical tiers across rounds, including strong security handling;
  `gh aw compile --validate --no-check-update` (CI) leaves no further drift.

## Phase 4: User Story 2 — Stop unsuccessful repairs (P1)

**Goal and independent test:** Replay a failed local change, two failed pushed
changes, a rename and reopening. Separately exhaust the PR allowance, then
process authorized instructions. No fourth attempt or evaluation 31 (SC-002).

- [ ] T006 [US2] Test distinct work in `tooling/tests/test_triage_decisions.py`, then apply both budgets in `tooling/ci/triage_decisions.py` (FR-003–006).
  Use [data-model.md](data-model.md) Evaluation.cause, Evaluation.state,
  Correction.change and Correction.outcome. Include no-fix retries, repeated
  checks, delayed reports, reversals, and pending versus proven-unused slots.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` (quickstart)
  stops at the first blocker and counts each verified failure once. A
  mismatched change, run, attempt or assertion stops repair without adding
  a failure. Keep authorized work separate from automatic allowances.
- [ ] T007 [US2] Test admission and recovery in `tooling/tests/test_gates.py`, then implement checkpoint validation and effect reconciliation in `tooling/ci/triage_sweep.py` and `tooling/ci/triage_decisions.py` (FR-002–007).
  Bind [data-model.md](data-model.md) Evaluation.source_run, Evaluation.attempt,
  Decision.instruction and Effect.target to original records. Compare sweep,
  `--count-review-threads` and `--verify-decisions` for legacy and new
  histories. Verify independent CI jobs against the contract, including
  actual checkout and failed assertion. Project stops even without replies.
  Check: `python3 -m unittest tooling.tests.test_gates.TriageSweepTest
  tooling.tests.test_triage_decisions` (quickstart) keeps gaps, partial
  effects and unfulfilled commands blocking; validated dismissals still
  clear. Duplicate, edited or interrupted reservations never grant capacity.
- [ ] T008 [US2] Test the locked reader against the shared fixtures in `tooling/tests/test_gates.py`, then compute admissions in `.github/workflows/sdd-review-triage.md` (FR-002–006).
  Keep the pre-check conservative. Prepare the compact reservation under
  lock without spending slots yet. Derive permitted work with reasons,
  evidence, pending overflow and authorized actions. Cover cancellations,
  reruns, concurrent input and PRs at 29 and 30. At zero capacity admit
  only independently authorized actions, never stopped reports. Regenerate
  `.github/workflows/sdd-review-triage.lock.yml`. Check: `python3 -m unittest
  tooling.tests.test_gates.TriageWorkflowTest` (quickstart) agrees with
  T007 on admitted IDs and remaining capacity; `gh aw compile --validate --no-check-update`
  (CI) produces a stable lock.
- [ ] T009 [US2] Test publication in `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py`, then replace blanket escalation in `.github/workflows/sdd-review-triage.md` and `.github/agents/review-triager.agent.md` (FR-001–007).
  Remove the cutoff flag. Write and verify T008's checkpoint under lock
  before exposing only admitted work. Require the contract's per-thread outcomes,
  attempted fixes and one next action. Keep local failures unverified
  until T007 confirms the exact job evidence. In `tooling/ci/triage_sweep.py`
  persist thread-keyed stop audits and refresh the existing index even
  without an agent. Test a fully stopped batch and one with an instruction.
  Bind every automatic or instructed write to live evidence and the same
  attempt in `tooling/ci/triage_sweep.py` and both isolated bundles. Validate
  after detection before writes; reconcile actual effects on finish and
  recovery. Update `docs/process.md`, regenerate `.github/workflows/sdd-review-triage.lock.yml`.
  Check: `python3 -m unittest discover -s tooling/tests -v` and
  `gh aw compile --validate --no-check-update` (CI) pass without drift;
  stale authority, narrative-only evidence and extra outputs fail closed,
  while a new late defect proceeds. Every stopped thread stays linked,
  audited once and blocking; authorized work proceeds in the mixed case.

## Phase 5: User Story 3 — Show only what needs attention (P2)

**Goal and independent test:** Interrupt a mixed batch after each effect,
answer one item, then replay in reverse. Compare outstanding IDs, next
actors, gate results and delivered mentions with uninterrupted runs (SC-003).

- [ ] T010 [US3] Test reminder eligibility and index changes in `tooling/tests/test_triage_decisions.py`, then update `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py` (FR-006–008).
  Use [data-model.md](data-model.md) Effect.decision_version and Effect.action.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` (quickstart)
  shows changes first, all thread links and actors, grouped eligibility or
  inline fallback, even on overflow. Exact inline reminders leave selections,
  instructions, evidence and blockers unchanged; genuine replies still count.
- [ ] T011 [US3] Test live notification and recovery in `tooling/tests/test_gates.py`, then update `tooling/ci/notify.py` and `tooling/ci/triage_sweep.py` using the existing `.github/workflows/sdd-gates.yml` waiting step (FR-007–008).
  Verify a non-mentioning send intent before each review notice, match
  receipts by intent and item across label cycles, reread before posting,
  defer on active triage and use the existing gate refresh for missing
  notices. Check: `python3 -m unittest tooling.tests.test_gates.NotifyTest
  tooling.tests.test_gates.TriageSweepTest` (quickstart) sends changed
  requests only, at most one eligible reminder and none for stale, edited,
  unauthorized, grouped or quoted requests. No reminder starts a model,
  clears a gate or suppresses other waiting reasons. An unmatched intent
  holds only its keys for reconciliation, never a blind retry.
- [ ] T012 [US3] Exercise interrupted publication in `tooling/tests/test_sweep_replay.py` and document recovery and reminder syntax in `docs/process.md` and `docs/setup.md` (FR-002, FR-006–008).
  Check: `python3 -m unittest tooling.tests.test_sweep_replay` (quickstart)
  preserves every decision through push, reply, resolution, index and
  notice interruptions, reordered events and changed heads. Cancel after
  intent read-back both before and after sending; delay receipt visibility.
  Expect no duplicate mention, one reminder at most, unrelated notices
  delivered and late receipts reconciled without resending.

## Phase 6: Cross-cutting validation

- [ ] T013 Compare both policies on identical fixtures in `tooling/tests/test_sweep_replay.py` (SC-001–004).
  Use a test-only cutoff baseline. Check: `python3 -m unittest
  tooling.tests.test_sweep_replay` (quickstart) reports cutoff-only,
  ambiguity, safety, budget, unknown and reminder counts separately.
  Expect 1 → 0 cutoff-only and 1 → 1 ambiguity in the two-item example.
  Record observed counts and limitations in ledger history.
- [ ] T014 Verify the full [quickstart](quickstart.md) against `.github/workflows/ci.yml`.
  Run `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py`, CI's non-lock actionlint
  and script lint checks, and `gh aw compile --validate --no-check-update`.
  Expect green checks, no generated drift and unchanged permissions and
  routing. Record results or missing prerequisites in ledger history.

## Dependencies and delivery

T001 → T002–T003 → US1 → US2 → US3 → T013–T014, in ID order.
US1 verifies the independent policy and tier selection first; do not
remove the operational cutoff without US2's replacement safeguards.
US1 + US2 are the minimum safe automatic behavior; US3 is required for
delivery. No parallel pushes: the readers, workflow and fixtures overlap.
Within each story independent checks can run together: routine and
security cases (US1), local and remote failure replays (US2), and notice
and index assertions (US3).
