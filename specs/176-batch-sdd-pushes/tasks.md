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

## Phase 7: US3 — Preserve ordinary restarts and isolate checkpoint decisions

**Independent test:** Pair ordinary and bounded approvals in implementation
and convergence. Only ordinary work may wait or relay under existing controls.
Previously completed tasks describe history; the following tasks supersede
their shared defaults where required by [Q1 B](spec.md#session-2026-12-18).

- [ ] T014 [US3] In `tooling/ci/auto_continue.py` and `tooling/ci/execution_policy.py` resolve [data-model.md](data-model.md) `Approval.route` and `Approval.revision` from the [approved plan](contracts/execution.md#scope-selection) before checkpoint collection. Only for bounded work bind the observation to `Session.actor`, run/attempt and `Handoff.key`, pin PR tips and independently match caller to owner. Keep partial facts separate from authority (FR-005, FR-008, FR-011).
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_reapproval tooling.tests.test_execution_policy` with new cases in `tooling/tests/test_auto_continue.py` and `tooling/tests/test_execution_policy.py` distinguishes a valid ordinary plan from a failed read, malformed selection, removal or drift. Reject mixed revisions, stale attempts, untrusted or truncated history, duplicate wake-up and takeover without losing confirmed facts.
- [ ] T015 [US3] For bounded work only, replace assumed validation and dependency flags in `tooling/ci/auto_continue.py` and `tooling/ci/execution_policy.py` with the [plan](plan.md#execution-evidence-revision-fr-011012) path comparison and [contract](contracts/execution.md#observation-and-authority) check matching. Distinguish pre-save tests for the exact batch from post-publication CI required before further work (FR-004, FR-007, FR-011).
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_execution_policy tooling.tests.test_continuation_wait` with cases in `tooling/tests/test_auto_continue.py` and `tooling/tests/test_execution_policy.py` distinguishes unrelated changes from affected paths, renames and ambiguous history. Only applicable, current successes qualify; reject stale green, wrong merge parents, superseded attempts, pending, failed or missing checks.
- [ ] T016 [US3] Apply [data-model.md](data-model.md) `Approval.route` in `tooling/ci/auto_continue.py`, `tooling/ci/continuation_wait.py`, `tooling/ci/status_block.py` and `tooling/ci/notify.py` at eligibility, wait, callback and final recheck. Preserve ordinary implementation and convergence restarts, status, notices and eight-request accounting at `0978b4f` without checkpoint telemetry. Block bounded or unresolved dispatch with no fallback or blind retry hint. Preserve `Session.capacity` unknowns in `tooling/ci/execution_policy.py` (FR-005–006, FR-009, FR-012, SC-004).
  Update coupled cases in `tooling/tests/test_auto_continue.py`, `tooling/tests/test_continuation_wait.py`, `tooling/tests/test_sweep_replay.py`, `tooling/tests/test_execution_policy.py` and `tooling/tests/test_pr_state.py` together.
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_continuation_wait tooling.tests.test_sweep_replay tooling.tests.test_execution_policy tooling.tests.test_pr_state` covers the [paired scope matrix](quickstart.md#scope-regression-sc-004-sc-006). Match ordinary first/eighth relays, ninth refusal, progress, holds, deduplication and timeout. Assert zero waits, reservations, relays or ordinary retries for bounded work, even after stale callbacks or changed scope. Retain isolated policy and sweep comparisons.

## Phase 8: US1 and US2 — Exercise the installed commands and recovery

**Independent test:** Run the [installed command matrix](quickstart.md#installed-command-regression-sc-006)
against a temporary remote, including the missing-telemetry save and manual resume.

- [ ] T017 [US1] In `tooling/tests/test_gates.py` and `tooling/tests/test_checkpoint_replay.py` reproduce the missing installed checkpoint decision. Route work by [data-model.md](data-model.md) `Approval.route` in `tooling/speckit/extensions/agentic/scripts/python/gates.py`. Retain ordinary progress and budget behavior; pair the scope assertions in `tooling/tests/test_validator_tasks.py` with both routes. Connect bounded events to the verified observation and enforce the [save predicate](contracts/execution.md#observation-and-authority) in `tooling/ci/execution_policy.py`. Preserve the offline hook and separate `publish` from `next`; sync via Spec Kit (FR-001–005, FR-008, FR-011–012, SC-002–003, SC-005–006).
  Check: `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_checkpoint_replay tooling.tests.test_execution_policy tooling.tests.test_validator_tasks` runs source and installed resume, before, handoff and confirmation subprocesses. Verify ordinary task scope without checkpoint readings; missing telemetry blocks bounded work even on manual retry but permits one verified save. No unsafe or duplicate push on stale evidence, failed checks, dirty tree, takeover or lost acknowledgement. No network from the hook.
- [ ] T018 [US2] In `tooling/speckit/extensions/agentic/scripts/python/gates.py` and `tooling/ci/status_block.py` show confirmed facts, unknowns, one reason and next actor without requiring work admission. Keep inspection and reconciliation read-only, including after manual takeover. Sync via Spec Kit (FR-008–009, FR-012, SC-003–004, SC-006).
  Check: `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_checkpoint_replay tooling.tests.test_pr_state.StatusBlockTest` with cases in `tooling/tests/test_gates.py`, `tooling/tests/test_checkpoint_replay.py` and `tooling/tests/test_pr_state.py` compares installed status JSON and Markdown with PR status. Check exit 0 and no writes on both paths. Preserve ordinary guidance, show bounded stops without retry hints, retain confirmed checkpoints and deny admission from reconciliation.

## Phase 9: Guidance and validation

- [ ] T019 Align `tooling/speckit/extensions/agentic/commands/speckit.agentic.budget.md`, `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.implement.wrap.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`, `tooling/speckit/presets/agentic-sdd/preset.yml`, `.github/copilot-instructions.md`, `docs/setup.md`, `docs/process.md`, `tooling/tests/test_validator_tasks.py` and `tooling/tests/test_agent_rules.py` with the revised contract. Preserve ordinary publication, session limits and restarts. Only bounded work uses the checkpoint preflight and #228 stop. Separate saves from work admission and prohibit fallback (FR-004–005, FR-010–012, SC-001–006).
  Check: follow [quickstart.md](quickstart.md) to verify generated commands and manifest digests after normal sync. Run `python3 -m unittest discover -s tooling/tests -v` with CI prerequisites. Require the installed matrix, paired replay, agent rules and full harness green; record results and any unavailable runtime inputs in `specs/176-batch-sdd-pushes/research.md`.

## Dependencies and implementation strategy

Execute in ID order: setup → foundations → US1 → US2 → US3 → integration.
US1 is the first independently testable policy increment, not a separate
rollout. Keep publishing under the current rules until this policy ships.
No `[P]` commits: tasks share policy, fixtures or prior contracts. Independent
checks may run together after each story: US1 clock and CLI cases, US2 lost
acknowledgement and unrelated drift, US3 relay and status cases. Run the
full paired comparison only after all adapters and guidance agree.

T001–T013 are historical completed work, not a claim that production
continuation is eligible. T014 → T015 → T016 → T017 → T018 → T019 replace
the six unstarted tasks under renewed approval. T014–T015 verify save facts;
T016 isolates restart decisions rather than adding a provider; T017–T018 consume those
facts once; T019 verifies the checkpoint increment. #228 alone owns proof of
the native capacity source and positive installed admission. It is not a
prerequisite for these checkpoint checks. Follow the [human implementation
boundary](plan.md#summary); no checkpoint agent may skip preflight. Independent
authority, publication and status fixtures may run together after their
prerequisites; no parallel writes.
