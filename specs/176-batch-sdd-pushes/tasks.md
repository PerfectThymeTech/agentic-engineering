# Tasks: Bounded SDD checkpoints and continuation

**Input:** [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/execution.md) and [validation guide](quickstart.md).
Paths are repository-relative. In each change task write the regression
first, observe the specified mismatch, then implement and rerun to green
in the same commit. Keep the ID and checkbox in that commit. Verification
commands below are focused selections of the plan's CI `unittest` discovery.
Put observed evidence only in ledger history, feature research or the PR.

## Phase 1: Setup

- [X] T001 Capture the old 4/11/2/1 workload as a test-only fixture in `tooling/tests/test_checkpoint_replay.py`, with a fixed clock, temporary Git histories, separate event counters and an invariant for each task's checks, Conventional Commit, issue reference and checkbox (FR-001, FR-010).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` reproduces 18 task pushes in five sessions, detects a missing task tick and counts non-task publications separately.

## Phase 2: Foundations

- [X] T002 Introduce pure action and handoff decisions in `tooling/ci/execution_policy.py` and `tooling/tests/test_execution_policy.py` per `contracts/execution.md`. Enforce [data-model.md](data-model.md) Approval.scope, Session.actor and Handoff.reason: human holds, changed approval, open questions, triage, blocked dependencies, failed validation and the five-pass limit outrank more work (FR-004, FR-008).
  Check: `python3 -m unittest tooling.tests.test_execution_policy` gives one blocker and next actor for simultaneous stops, and never treats publication as authorization.
- [X] T003 Implement [data-model.md](data-model.md) `Session.capacity` and `Handoff.consumed` in `tooling/ci/execution_policy.py` and `tooling/tests/test_execution_policy.py`, including fresh readings, preapproved bounds, reservation accounting and invalid or stale inputs (FR-005).
  Check: `python3 -m unittest tooling.tests.test_execution_policy` permits exact coverage, rejects missing or insufficient allowance and exhausted live readings, and never double charges a matched request/run or replenishes on manual takeover.

## Phase 3: US1 — Continue approved work (P1, first increment)

**Independent test:** Use a controlled clock and ready tasks to cross phase
and ten-task boundaries without a forced restart.

- [X] T004 [US1] Implement [data-model.md](data-model.md) `Batch.start`, `Batch.commits` and `Batch.outcome` in `tooling/ci/execution_policy.py` and `tooling/tests/test_execution_policy.py` (FR-002–003, SC-002). Cover every early event in the contract, pre-action estimates, coalescing, reversible local changes and shared-state changes.
  Check: `python3 -m unittest tooling.tests.test_execution_policy` flushes on task three, at 600 seconds or before a possible overrun; later commits do not reset time, empty events do not push and unreliable timing selects immediate publication.
- [X] T005 [US1] Extend `tooling/speckit/extensions/agentic/scripts/python/gates.py` progress, execution preflight, ignored session timer and post-tool budget output with `tooling/tests/test_gates.py` and `tooling/tests/test_validator_tasks.py` (FR-001–004). Load the policy from both supported layouts, preserve standalone ledger use and isolate missing or corrupt runtime state.
  Check: `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_validator_tasks` lists ordered candidates across phases including follow-ups, retains phase counts, agrees in text/JSON/hook decisions and preserves reserve notices and non-execution behavior.

## Phase 4: US2 — Recover from a confirmed checkpoint (P1)

**Independent test:** Interrupt a batch against a temporary remote and
compare confirmed task IDs before resuming, without a live PR.

- [X] T006 [US2] Add Git-backed recovery to `tooling/speckit/extensions/agentic/scripts/python/gates.py` and decisions to `tooling/ci/execution_policy.py` with `tooling/tests/test_checkpoint_replay.py`. Implement [data-model.md](data-model.md) `Checkpoint.sha`, `Checkpoint.completed`, `Checkpoint.open`, `Batch.outcome` and `Session.start_revision`. Guard clean publication, ownership, expected head and remote inclusion (FR-001, FR-008, SC-002–003).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` replays two lost commits after rejection, zero after lost acknowledgement of success and at most three on interruption. Dirty, ambiguous, duplicate, takeover and competing-writer cases never overwrite or credit unconfirmed work.
- [X] T007 [US2] Add resume and handoff base comparison to `tooling/speckit/extensions/agentic/scripts/python/gates.py` and `tooling/ci/execution_policy.py`, with Git cases in `tooling/tests/test_checkpoint_replay.py` (FR-003, FR-007, SC-005).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` skips unrelated drift, distinguishes conflicts, affected dependencies, freshness and final policy, blocks unknown impact and requires affected rechecks after integration or dependency changes.

## Phase 5: US3 — Explain and bound continuation (P1)

**Independent test:** Feed identical verified snapshots to local decisions,
the existing relay and status. Compare eligibility and the displayed reason.

- [X] T008 [US3] Verify [data-model.md](data-model.md) `Approval.revision`, `Gap.expected`, `Gap.observed`, `Gap.follow_up` and `Handoff.baseline` in `tooling/ci/execution_policy.py` with `tooling/tests/test_execution_policy.py` (FR-005–006). Compare published task and check changes, distinct failures and closures across the approval, not names, pass counts or inferred causes.
  Check: `python3 -m unittest tooling.tests.test_execution_policy` credits two distinct reproducible outcomes with new in-scope tasks once each, and verified reduction; rejects renames, repeat failures, reopen cycles, checkbox-only or ledger-only edits, malformed evidence and incomplete history.
- [X] T009 [US3] Supply verified inputs to the policy from local Git in `tooling/speckit/extensions/agentic/scripts/python/gates.py` and bounded revision-pinned reads in `tooling/ci/auto_continue.py`. Cover session starts, approval drift, human-approved capacity, confirmed task/check evidence and trusted prior requests in `tooling/tests/test_gates.py` and `tooling/tests/test_auto_continue.py` (FR-004–006, SC-004).
  Check: `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_auto_continue tooling.tests.test_reapproval` yields matching snapshots on both paths, rejects hostile or missing data, and never grants credit for pre-takeover work or resets on a repeated approval log.
- [X] T010 [US3] Apply those inputs to `tooling/ci/auto_continue.py` decisions, existing waiter eligibility, trusted relay markers, pre-post recheck and stop notes, including `tooling/ci/status_block.py`'s decision call. Cover [data-model.md](data-model.md) `Handoff.key` and `Handoff.consumed` with `tooling/tests/test_auto_continue.py`, `tooling/tests/test_continuation_wait.py` and `tooling/tests/test_pr_state.py` (FR-004–006, FR-008, SC-003–004). Preserve existing dispatch and no-start protection.
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_continuation_wait tooling.tests.test_pr_state` requires progress even for restart one, allows nine and sixteen, rejects seventeen, and suppresses duplicate, stale, held, triage-busy and manually superseded requests.
- [X] T011 [US3] Render the verified decision in `tooling/ci/status_block.py` and `tooling/speckit/extensions/agentic/scripts/python/gates.py` with `tooling/tests/test_pr_state.py` and `tooling/tests/test_gates.py` (FR-009, SC-004).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_gates.GatesLedgerTest` shows one reason and next actor in Next, confirmed work, replay exposure, unfinished work and budget in expanded notes, preserves icons, counts and author text, and safely distinguishes unknown from none.

## Phase 6: Cross-cutting guidance and evaluation

- [X] T012 Align `.github/copilot-instructions.md` (only the SDD developer rules), `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`, `tooling/speckit/extensions/agentic/commands/speckit.agentic.budget.md` and `tooling/speckit/presets/agentic-sdd/commands/` wrappers `speckit.implement.wrap.md`, `speckit.converge.wrap.md`, `speckit.tasks.wrap.md` and `speckit.analyze.wrap.md` with the full execution contract. Include evidence capture, clean cloud/local publication, conditional integration and rechecks. Update `tooling/tests/test_agent_rules.py`, `tooling/tests/test_validator_tasks.py`, `docs/process.md` and `docs/setup.md` together (FR-001–009).
  Include the implementation description in `tooling/speckit/presets/agentic-sdd/preset.yml`.
  Check: `python3 -m unittest tooling.tests.test_agent_rules tooling.tests.test_validator_tasks` preserves independent task verification and human stops without per-task push or fixed session rules. Inspect disposable sync output per `quickstart.md`: composed instructions agree and skill hashes match the manifest; never hand-edit generated files.
- [X] T013 Extend `tooling/tests/test_checkpoint_replay.py` to drive the real decisions with T001's identical inputs and interruption variants. Record the comparison in `specs/176-batch-sdd-pushes/research.md` with #201 data if available, explicitly separating missing metrics and concurrent #205/#206 effects (FR-010, SC-001–005).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` demonstrates the quickstart's eight task pushes in one session, fewer total pushes and avoidable pauses, intact 18-task traces and bounded replay. Run `python3 -m unittest discover -s tooling/tests -v` with CI prerequisites; expect the harness green.

## Phase 7: US3 — Restore ordinary delivery and isolate the experiment

**Before T014:** Fresh approval and [ordinary startup](contracts/execution.md#scope-selection)
are prerequisites, not part of the first change. Never start from a failed
checkpoint session. Use the same ordinary process for all later phases.

**Independent test:** Compare #176 and an unrelated feature with the
[ordinary baseline](quickstart.md#ordinary-delivery-regression-sc-004-sc-006).
Run the candidate only in isolated tests. Paths below are repository-relative.

- [X] T014 [US3] Restore ordinary production behavior and move checkpoint-only behavior and tests out of live entry points in one independently green commit (FR-005, SC-004, SC-006). Preserve unrelated main changes and historical test coverage.
  Move `tooling/ci/execution_policy.py` to `tooling/tests/execution_policy.py`. Extract candidate-only logic into `tooling/tests/checkpoint_candidate.py` from `tooling/ci/auto_continue.py`, `tooling/ci/status_block.py` and `tooling/speckit/extensions/agentic/scripts/python/gates.py`. Restore ordinary gates, status, waiter eligibility, relay and notices without any selector or test input in production.
  Restore `.github/copilot-instructions.md`, `docs/process.md`, `docs/setup.md`, `tooling/speckit/extensions/agentic/commands/speckit.agentic.{start,budget}.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.{implement,converge,analyze,tasks}.wrap.md`, `tooling/speckit/presets/agentic-sdd/preset.yml`, `tooling/speckit/presets/agentic-sdd/README.md` and `.github/workflows/speckit-sync.yml` expectations for ordinary work. Keep manifest verification and regenerate installed copies by sync only.
  Pair `tooling/tests/test_{agent_rules,validator_tasks,gates,auto_continue,continuation_wait,sweep_replay,pr_state}.py` with the restored behavior. Retain candidate cases in `tooling/tests/test_execution_policy.py` and `tooling/tests/test_checkpoint_replay.py`.
  Check: `python3 -m unittest discover -s tooling/tests -v` and disposable sync per the quickstart. Preserve `da21287` decision reuse, complete finding coverage, presentation-bound replies and separate approval in `tooling/tests/test_sdd_decisions.py` and `tooling/tests/test_pr_state.py`. Require ordinary phase, budget and push controls, eligible first/eighth restart, ninth refusal, hold, task/pass progress, takeover and timeout parity. Installed commands, hooks and sweep never call the candidate. Missing or mismatched ordinary tools stop before task selection.
- [X] T015 [US3] In `tooling/tests/checkpoint_candidate.py` verify the fixture observation, [data-model.md](data-model.md) `Approval.revision`, `Session.actor`, run/attempt and `Handoff.key`. Apply the [plan](plan.md#execution-evidence-revision-fr-011012) dependency comparison and [check matching](contracts/execution.md#observation-and-authority) from recorded responses and disposable Git history, not assumed readiness (FR-004, FR-007–008, FR-011).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` with cases in `tooling/tests/test_checkpoint_replay.py` rejects drift, missing history, stale attempts, conflicting writers, ambiguous renames, wrong merge parents and failed or missing pre-save checks. Preserve confirmed facts and distinguish post-publication CI.
- [X] T016 [US3] In `tooling/tests/execution_policy.py` and `tooling/tests/checkpoint_candidate.py` preserve [data-model.md](data-model.md#capacity) `Session.capacity` unknowns and model `Handoff.consumed` without assumed usage, new waits, reservations, dispatch or retry through ordinary execution (FR-005–006, FR-012, SC-004).
  Check: `python3 -m unittest tooling.tests.test_execution_policy tooling.tests.test_checkpoint_replay` with cases in `tooling/tests/test_execution_policy.py` and `tooling/tests/test_checkpoint_replay.py` distinguishes missing, stale, unverified, exhausted and exact coverage. Retain offline 16/17 and progress boundaries; even a positive model result has zero live effects.

## Phase 8: US1 and US2 — Exercise offline commands and recovery

**Independent test:** Run the [offline command matrix](quickstart.md#offline-command-regression-sc-006)
against a disposable remote. No production installation or real session.

- [X] T017 [US1] Add the fixture-only subprocess entry `tooling/tests/checkpoint_cli.py` using `tooling/tests/checkpoint_candidate.py` for progress, budget and simulated hook events. Enforce fixture isolation, separate `publish` from `next` and apply the [save predicate](contracts/execution.md#observation-and-authority) to the exact tested batch (FR-001–005, FR-008, FR-011–012, SC-002–003, SC-005–006).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay` with subprocess cases in `tooling/tests/test_checkpoint_replay.py` rejects non-fixture targets and external remotes. Resume and before stop on missing evidence while one verified fixture save remains possible. No duplicate publication after lost acknowledgement, network or live action.
- [X] T018 [US2] In `tooling/tests/checkpoint_cli.py` and `tooling/tests/checkpoint_candidate.py` render read-only status and a simulated PR block from the same observation. Retain confirmed facts, unknowns, one reason and next actor without admission (FR-008–009, FR-012, SC-003–004, SC-006).
  Check: `python3 -m unittest tooling.tests.test_checkpoint_replay tooling.tests.test_pr_state.StatusBlockTest` compares fixture JSON and Markdown in `tooling/tests/test_checkpoint_replay.py`. Expect status exit 0, no writes, no new work after reconciliation or takeover, and unchanged ordinary PR behavior.

## Phase 9: Guidance and validation

- [X] T019 Verify ordinary delivery and the offline comparison together. Record results, unavailable metrics and the separate #228 evidence and enablement prerequisites in `specs/176-batch-sdd-pushes/research.md` (FR-004–005, FR-010–012, SC-001–006).
  Check: follow [quickstart.md](quickstart.md) to verify ordinary generated commands and manifest digests after sync. Run `python3 -m unittest discover -s tooling/tests -v` with CI prerequisites. Require the ordinary matrix, offline subprocesses, paired replay, agent rules and full harness green with no candidate activation.

## Dependencies and implementation strategy

T001–T013 are completed history. The [pass 4 decision](spec.md#session-2026-12-18)
supersedes their production integration, not their test evidence. After
renewed approval use ordinary SDD in ID order: T014 isolates the experiment,
T015–T016 verify its evidence and decisions, T017–T018 exercise the offline
commands, T019 checks both boundaries. One tested push per task, one phase
per session, no parallel writes. Independent ordinary and offline checks
may run together. Neither #228 nor enablement belongs to this task list.

## Phase 10: Convergence

- [X] T020 Bind the offline approval to the reviewed revision in the approval command, not a SHA mentioned elsewhere in the comment, in `tooling/tests/checkpoint_candidate.py` per FR-011, SC-006 (partial).
  Check: first reproduce an approval of another SHA that mentions the expected parent later in `tooling/tests/test_checkpoint_replay.py`. Run `python3 -m unittest tooling.tests.test_checkpoint_replay`: ambiguous or wrong approvals must block work and saves while status stays readable. Preserve the exact approved fixture and its verified save.
- [X] T021 Separate checkpoint notifications from explicit work preflight in `tooling/tests/checkpoint_cli.py` and `tooling/tests/checkpoint_candidate.py` per FR-004, FR-012 and US3/AC4 (partial).
  Check: first exercise funded `commit`, `handoff`, `reserve` and `completion` events through the subprocess in `tooling/tests/test_checkpoint_replay.py`. Run `python3 -m unittest tooling.tests.test_checkpoint_replay tooling.tests.test_execution_policy`: these notifications alone must not return work permission. Preserve batch timing, safe publication and fresh eligible `resume` and `before` decisions without a forced phase pause.
