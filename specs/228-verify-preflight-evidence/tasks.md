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

- [ ] T001 In `tooling/tests/test_ordinary.py` reproduce the missing installed ordinary status after remote acceptance and lost acknowledgement without capacity telemetry (FR-001, FR-006).
  Use the disposable extension layout from `tooling/tests/test_gates.py`,
  a clean synced Git fixture, fresh subprocesses and a local bare remote.
  When the real installed companion is present, test that copy directly
  and fail on source drift; exercise both paths with identical assertions.
  Compare with the historical refusal in [ledger history](gates.md#history).
  Check: `python3 -m unittest tooling.tests.test_ordinary` must fail only
  because the installed ordinary entry point cannot report the remotely
  completed task separately from local progress. T002 restores green.
- [ ] T002 Add read-only status to `ordinary.py` and text/JSON cases in `tooling/tests/test_ordinary.py` (FR-006, SC-003).
  Read the intended remote and verified task history, not the local tick.
  Return unknown on ambiguous evidence; never authorize an action.
  Check: `python3 -m unittest tooling.tests.test_ordinary` now passes T001
  and reports a readable ledger even without remote observations.

## Phase 2: Foundational observations

Goal: verify the evidence boundary independently of work selection.

- [ ] T003 Test malformed, hostile and incomplete observations in `tooling/tests/test_ordinary.py` and implement strict [contract](contracts/ordinary.md) parsing in `ordinary.py`.
  Validate [data-model.md](data-model.md) Action.event, Action.task,
  Action.head and Action.base; restrict paths and compare exact refs,
  local tip and immutable objects. Never execute supplied text or log
  raw input. Check: `python3 -m unittest tooling.tests.test_ordinary`
  rejects duplicate keys, path escapes and substituted tips without writes.
- [ ] T004 In `tooling/tests/test_ordinary.py` and `ordinary.py` verify [data-model.md](data-model.md) Approval.round, Approval.transition, Session.run, Session.attempt and Session.job (FR-002).
  Reconcile human provenance and drift with `tooling/ci/sdd_gates.py`;
  compare launch and current history, runner, sole active writer, holds,
  triage and takeover separately. Check: `python3 -m unittest tooling.tests.test_ordinary`
  stops on wrong caller, stale attempt, edited decision or competing writer;
  a matching projection alone grants no authority.

## Phase 3: User Story 1 — Bounded ordinary checks (P1)

Independent test: change one mandatory fact between installed resume and
before calls. Optional readings alone never change ordinary scope.

- [ ] T005 In `tooling/tests/test_ordinary.py` and `ordinary.py` test and derive [data-model.md](data-model.md) Action.prerequisites and Action.validation for the approved task (FR-003).
  Cover dependency order, renamed paths, base integration, changed inputs,
  exact tested parents, origin and latest attempt/job/check identity.
  Check: `python3 -m unittest tooling.tests.test_ordinary` rejects stale
  green, failed, partial and rerunning required checks and permits a
  correctly revalidated change only at its applicable gate.
- [ ] T006 In `tooling/tests/test_ordinary.py` and `ordinary.py` implement `resume` and `before` with the [data-model.md](data-model.md) Session.start and Session.scope rules (FR-001, FR-004, FR-007–008, SC-001–002, SC-004).
  Reuse ordinary gates and `tooling/ci/auto_continue.py` rules. Test
  missing timer, 12-minute boundary, phase end, tasks ten/eleven, actual
  progress, duplicate relays, eighth/ninth automatic requests and fifth
  nonconverging pass. Check: `python3 -m unittest tooling.tests.test_ordinary`
  returns consistent only within ordinary limits; optional readings never
  override exhaustion, refusal or failed validation. No advanced result.

## Phase 4: User Story 2 — Recovery after interruption (P1)

Independent test: interrupt either side of one publication and resume with
and without the checkout. Never repeat a confirmed task.

- [ ] T007 In `tooling/tests/test_ordinary.py` and `ordinary.py` implement `save` and pending/unfinished status for [data-model.md](data-model.md) Checkpoint.tip and Checkpoint.transitions (FR-005–006).
  Recheck authority and pre-save validation for one clean fast-forward
  task delta, even at shutdown. Check: `python3 -m unittest tooling.tests.test_ordinary`
  separates preservation from work; dirty, untested, competing or multiple
  pending changes cannot produce a save recommendation.
- [ ] T008 In `tooling/tests/test_ordinary.py` and `ordinary.py` implement `confirm` and reconcile resume from verified remote history (FR-005–006, SC-002–003).
  Simulate rejection, lost response, checkout loss, concurrent advancement,
  duplicate wake, takeover and explicit reopening. Re-read observations
  at each boundary. Check: `python3 -m unittest tooling.tests.test_ordinary`
  preserves confirmed facts, credits no local-only work, loses at most one
  task, never duplicates a completion and names the next actor on stop.

## Phase 5: User Story 3 — Measure recovery (P2)

Independent test: compare identical ordinary workloads and identify
missing observations without reporting false savings.

- [ ] T009 Extend `tooling/tests/test_ordinary.py` with the ordinary workload from `tooling/tests/test_checkpoint_replay.py` and the [comparison](data-model.md#comparison) report (FR-009, SC-005).
  Check: `python3 -m unittest tooling.tests.test_ordinary` confirms 18
  unique completions with four versus five restarts; separates requests
  and starts, deduplicates jobs, distinguishes 10 elapsed from 20 runner
  seconds and missing totals from complete measured zeros.

## Phase 6: Verification and handoff

- [ ] T010 Validate [quickstart.md](quickstart.md) on a fresh actual Spec Kit install and record revision, parity, evidence class, comparison and unresolved native gaps in `specs/228-verify-preflight-evidence/research.md` (FR-001–009).
  Check: run both quickstart `unittest` commands after its installation
  step, exercising the installed copy directly, plus
  `python3 -m unittest discover -s tooling/tests -v` (Harness checks).
  Expect green tests, unchanged ordinary selector rejection and offline
  refusal, no writes outside fixtures and no claimed advanced proof.
  Hand off on #251 for separate #244 review, never retry #221.

## Dependencies and delivery

T001 → T002 → T003 → T004 → US1 → US2 → US3 → T010. Execute in ID order.
US1 is the first testable eligibility increment; US2 completes ordinary
recovery. No parallel pushes: US1 and US2 share the verifier and tests,
and US3 measures the recovered trace. Within each story independent cases
(timer vs. scope, lost response vs. takeover, timing vs. counts) may run
in isolated fixtures. None changes the single-writer rule.
