# Tasks: Recover ordinary cloud work from verified checkpoints

Use [ordinary delivery](plan.md#implementation-sequence), not the proposed
checker, for every task. One tested push with its tick per task, except
the mandatory first red reproducer. No live dispatch or activation.
Write each regression before its implementation in the same task after
T001. `ordinary.py` below means
`tooling/speckit/extensions/agentic/scripts/python/ordinary.py`.
The focused command is from [quickstart](quickstart.md); CI discovers
the same tests in [Harness checks](../../.github/workflows/ci.yml#L56-L59).

## Phase 1: Setup and bug reproduction

Goal: demonstrate the missing installed ordinary recovery path without
requiring advanced preflight or a new CI dependency.

- [X] T001 In `tooling/tests/test_ordinary.py` reproduce the [lost-acknowledgement resume failure](quickstart.md#first-regression) without optional telemetry (FR-001, FR-004–005, SC-001, SC-003).
  Use the disposable extension layout from `tooling/tests/test_gates.py`,
  a clean synced Git fixture, fresh subprocesses and a local bare remote.
  Publish the first of two approved tasks with its tick, discard the
  response and checkout, then invoke installed `resume` from a fresh
  synced copy with valid mandatory observations and the ordinary timer.
  When the real installed companion is present, test that copy directly
  and fail on source drift; exercise both paths with identical assertions.
  Compare with the historical refusal in [ledger history](gates.md#history).
  Check: `python3 -m unittest tooling.tests.test_ordinary` must fail only
  because installed `resume` cannot return exit 0 and `consistent` with
  only the first task confirmed and only the second in scope and next.
  Assert no repeat work or publication. Status alone cannot pass. T002
  restores green without changing the assertion or selector rejection.
- [X] T002 Implement read-only `resume` in `ordinary.py` with negative cases first in `tooling/tests/test_ordinary.py` (FR-001–005, SC-001–003).
  Include the [contract](contracts/ordinary.md) parser and mandatory
  consistency checks here, not in a later phase. Verify the exact remote
  and [data-model.md](data-model.md) Checkpoint.tip and Checkpoint.transitions
  from approval, not local ticks. Match the projected [data-model.md](data-model.md)
  Approval.transition, Approval.round, Session.run, Session.attempt,
  Session.job, Action.event, Action.task, Action.head, Action.base,
  Action.prerequisites and Action.validation. Use ordinary gates with
  [data-model.md](data-model.md) Session.start and Session.scope to
  subtract confirmed IDs within the original time and policy limits.
  Stop on missing or conflicting mandatory facts. Never grant
  authority, skip a check for fixtures or require the future host adapter.
  Check: `python3 -m unittest tooling.tests.test_ordinary` now passes T001
  and refuses inconsistent history, unsafe inputs and exhausted limits.

## Phase 2: Foundational observations

Goal: verify the evidence boundary independently of work selection.

- [X] T003 Add text and JSON `status` using the same strict parser in `ordinary.py`, testing malformed, hostile and incomplete observations first in `tooling/tests/test_ordinary.py` (FR-006).
  Validate [data-model.md](data-model.md) Action.event, Action.task,
  Action.head and Action.base; restrict paths and compare exact refs,
  local tip and immutable objects. Never execute supplied text or log
  raw input. Check: `python3 -m unittest tooling.tests.test_ordinary`
  rejects duplicate keys, path escapes and substituted tips without writes;
  both status formats exit 0 for a readable ledger, preserving confirmed
  facts and reporting unavailable observations as unknown.
- [X] T004 Test and implement [independent host verification](contracts/ordinary.md#host-verification) around installed `resume` in `tooling/tests/test_ordinary.py` and `tooling/ci/ordinary_host.py` (FR-002, SC-002).
  Check [data-model.md](data-model.md) Approval.round, Approval.transition,
  Session.run, Session.attempt and Session.job. Obtain the publisher's
  own native assignment independently of the child. Corroborate with
  GitHub reads, then repeat before use; keep recorded sources in tests only.
  Reconcile human provenance and drift with `tooling/ci/sdd_gates.py`;
  compare launch and current history, runner, sole active writer, holds,
  triage and takeover separately. Check: `python3 -m unittest tooling.tests.test_ordinary`
  verifies the matching control and stops on absent binding, wrong caller,
  stale attempt, edited decision or competing writer even with an unchanged
  successful child. Without a verified source keep inspection only.

## Phase 3: User Story 1 — Bounded ordinary checks (P1)

Independent test: change one mandatory fact between installed resume and
before calls. Optional readings alone never change ordinary scope.

- [X] T005 In `tooling/tests/test_ordinary.py` and `tooling/ci/ordinary_host.py` independently derive [data-model.md](data-model.md) Action.prerequisites and Action.validation for comparison with `ordinary.py` (FR-003).
  Cover dependency order, renamed paths, base integration, changed inputs,
  exact tested parents, origin and latest attempt/job/check identity.
  Check: `python3 -m unittest tooling.tests.test_ordinary` rejects stale
  green, failed, partial and rerunning required checks and permits a
  correctly revalidated change only at its applicable gate.
- [X] T006 In `tooling/tests/test_ordinary.py`, `ordinary.py` and `tooling/ci/ordinary_host.py` extend the resume checks to `before` with the [data-model.md](data-model.md) Session.start and Session.scope rules (FR-001, FR-004, FR-007–008, SC-001–002, SC-004).
  Reuse ordinary gates and `tooling/ci/auto_continue.py` rules. Test
  missing timer, 12-minute boundary, phase end, tasks ten/eleven, actual
  progress, duplicate relays, eighth/ninth automatic requests and fifth
  nonconverging pass. Change only the final host read after child success;
  expect refusal, not reuse of resume. Check: `python3 -m unittest tooling.tests.test_ordinary`
  returns consistent only within ordinary limits; optional readings never
  override exhaustion, refusal or failed validation. No advanced result.

## Phase 4: User Story 2 — Recovery after interruption (P1)

Independent test: interrupt either side of one publication and resume with
and without the checkout. Never repeat a confirmed task.

- [X] T007 In `tooling/tests/test_ordinary.py`, `ordinary.py` and `tooling/ci/ordinary_host.py` implement `save` and pending/unfinished status for [data-model.md](data-model.md) Checkpoint.tip and Checkpoint.transitions (FR-005–006).
  Repeat the independent host check around `save`; reject a takeover
  after child success. Recheck pre-save validation for one clean fast-forward
  task delta, even at shutdown. Check: `python3 -m unittest tooling.tests.test_ordinary`
  separates preservation from work; dirty, untested, competing or multiple
  pending changes cannot produce a save recommendation.
- [X] T008 In `tooling/tests/test_ordinary.py` and `ordinary.py` implement `confirm` and reconcile resume from verified remote history (FR-005–006, SC-002–003).
  Simulate rejection, lost response, checkout loss, concurrent advancement,
  duplicate wake, takeover and explicit reopening. Re-read observations
  at each boundary. Check: `python3 -m unittest tooling.tests.test_ordinary`
  preserves confirmed facts, credits no local-only work, loses at most one
  task, never duplicates a completion and names the next actor on stop.

## Phase 5: User Story 3 — Measure recovery (P2)

Independent test: compare identical ordinary workloads and identify
missing observations without reporting false savings.

- [X] T009 Extend `tooling/tests/test_ordinary.py` with the ordinary workload from `tooling/tests/test_checkpoint_replay.py` and the [comparison](data-model.md#comparison) report (FR-009, SC-005).
  Check: `python3 -m unittest tooling.tests.test_ordinary` confirms 18
  unique completions with four versus five restarts; separates requests
  and starts, deduplicates jobs, distinguishes 10 elapsed from 20 runner
  seconds and missing totals from complete measured zeros.

## Phase 6: Verification and handoff

- [X] T010 Validate [quickstart.md](quickstart.md) on a fresh actual Spec Kit install and record revision, parity, evidence class, comparison, inspection-only host results and both [activation prerequisites](research.md#activation-prerequisites) in `specs/228-verify-preflight-evidence/research.md` (FR-001–010, SC-006).
  Check: run both quickstart `unittest` commands after its installation
  step, exercising the installed copy directly, plus
  `python3 -m unittest discover -s tooling/tests -v` (Harness checks).
  Expect green tests, unchanged ordinary selector rejection and offline
  refusal, no writes outside fixtures and no claimed advanced proof.
  Verify the [host matrix](quickstart.md#host-and-installed-checks)
  separately from replay: recorded bindings in tests only, and the
  default host without a provider returns `stop`, a reason, the
  maintainer and no task for `resume`, `before` and `save`. Do not wire a
  provider, run a live probe or claim cloud acceptance (Q6).
  Hand off on #251 for separate #244 review, never retry #221.

## Dependencies and delivery

T001 → T002 → T003 → T004 → US1 → US2 → US3 → T010. Execute in ID order.
US1 is the first testable eligibility increment; US2 completes ordinary
recovery. No parallel pushes: US1 and US2 share the verifier and tests,
and US3 measures the recovered trace. Within each story independent cases
(timer vs. scope, lost response vs. takeover, timing vs. counts) may run
in isolated fixtures. None changes the single-writer rule.

## Phase 7: Convergence

- [X] T011 In `tooling/tests/test_ordinary.py`, `ordinary.py` and `tooling/ci/ordinary_host.py` accept genuinely new in-scope tasks appended after approval in the task-history and applicable-check comparisons per FR-005 (partial).
  Write the failing regression first: append a convergence phase with a
  new open task after confirmed history. Match the `approval_drift` rule
  in `tooling/ci/sdd_gates.py`: keep rejecting changed wording or
  verification lines, removed, reordered or duplicate IDs and reversed
  ticks. Check: `python3 -m unittest tooling.tests.test_ordinary` selects
  the appended task through installed `resume` and host verification and
  still stops on each rejected edit.
- [X] T012 In `tooling/tests/test_ordinary.py` assert that the default host without a provider returns `stop`, `Native host binding unavailable; inspect only`, the maintainer and no task for `resume`, `before` and `save` per SC-006 (partial).
  Check: `python3 -m unittest tooling.tests.test_ordinary` covers all
  three events with exact result, reason, actor and task.
- [X] T013 In `tooling/tests/test_ordinary.py` and `tooling/ci/ordinary_host.py` report the installed check's first actionable blocker and actor when the host stops after a child refusal per plan:host-check (partial).
  Name the agent for a safe refresh or shutdown and the maintainer for
  conflicts or missing authority, as the [results](contracts/ordinary.md#results)
  require. A missing or mismatched native binding still names the
  maintainer. Check: `python3 -m unittest tooling.tests.test_ordinary`
  exercises the recorded-binding path with a timer refusal (agent) and an
  ownership conflict (maintainer); no refusal becomes consistent.

## Phase 8: Base integrations

- [ ] T014 In `tooling/tests/test_ordinary.py` and `ordinary.py` verify each historical base integration against its exact clean merge per FR-005 and [D1](spec.md#session-2026-12-23).
  Write the failing regressions first, with a merge after a confirmed
  task: a clean merge, the same parents with an extra change, and a
  hand-resolved conflict. Expect `consistent` with the task confirmed for
  the clean merge. Expect `stop` with the maintainer and no task for the
  other two, keeping the earlier confirmed task and crediting nothing
  from the merge onward; the conflict names reconciliation. Keep the
  ordinary conflict rule, host and trust root unchanged. Check:
  `python3 -m unittest tooling.tests.test_ordinary` passes, including
  installed-copy parity after the existing sync recipe.
