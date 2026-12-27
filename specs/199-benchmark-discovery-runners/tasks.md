# Tasks: Benchmark read-only SDD discovery runners

**Input:** [Spec](spec.md), [plan](plan.md), [research](research.md),
[records](data-model.md), [interfaces](contracts/benchmark.md) and [quickstart](quickstart.md).

Each task is one verified push after approval. Write the tests first within
each code task. All verification is offline or static; **do not dispatch**.

## Phase 1: Setup

Use the existing Python 3 harness and GitHub Actions validators. No new
package, scaffolding or configuration task is needed.

## Phase 2: Foundations

The resolver and `unittest` are already available. Create the benchmark
module and its tests with the first working story, not as empty files.

## Phase 3: US1 — Verify discovery offline (P1, MVP)

**Independent test:** Repeat the replay without credentials or network;
both runs must produce the same digest and three known answers.

- [X] T001 [US1] Test offline isolation and matching in `tooling/tests/test_discovery_benchmark.py`, then implement `replay` in `tooling/ci/discovery_benchmark.py` using the real `triage_sweep.main()` resolve path with only the page source replaced (FR-002, FR-003, FR-010, SC-001).
  Use [data-model.md](data-model.md#records) `Fixture.pages`, `Fixture.expected`,
  `Fixture.digest`. Include duplicates, closed, fork and wrong-head records;
  reject unexpected calls and wrong outputs. Check: run
  `python3 tooling/ci/discovery_benchmark.py replay` twice and
  `python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v`
  (quickstart). Expect `[]`, `[7]`, `[7, 9]`, no writes or live calls and green tests.

## Phase 4: US2 — Authorize a limited comparison (P1)

**Independent test:** Exercise dispatch conditions, tools, denied access and
paired job records using synthetic inputs, without GitHub calls.

- [X] T002 [US2] Test the workflow contract first in `tooling/tests/test_discovery_benchmark.py`, then add `.github/workflows/discovery-benchmark.yml` and probe output support in `tooling/ci/discovery_benchmark.py` (FR-001–004, FR-010, SC-002).
  Cover the actor, confirmation, attempt and default-branch guards, pinned
  checkout and HEAD verification, exactly two independent jobs, equal limits,
  tools, one separate bounded and timed read per job, replay and failure
  handling. Emit [data-model.md](data-model.md#records) `Job.probe` without
  secrets or live PR data. Check: quickstart's
  `python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v`,
  `python3 tooling/ci/check_action_pins.py` and pinned `go run` actionlint
  command must pass. Verify no downstream trigger, grant or production change.
- [X] T003 [US2] Test mocked run, attempt, job and log reads in `tooling/tests/test_discovery_benchmark.py`, then implement local `collect` in `tooling/ci/discovery_benchmark.py` (FR-004, FR-007, SC-002).
  Enforce [data-model.md](data-model.md#records) `Request.identity`,
  `Request.slots`, `Job.identity`, `Job.times`, `Job.outcome`, `Job.probe`
  and the contract's read bounds. Check:
  `python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v`
  (quickstart) passes with traceable links, missing jobs and expired logs
  identified, unsafe inputs rejected, no attempt mixing or raw log retention.

## Phase 5: US3 — Decide whether to retain the runner (P2)

**Independent test:** Supply synthetic evidence to reproduce both decisions
and the table without running either hosted job.

- [X] T004 [US3] Test pair validation and metric calculations first in `tooling/tests/test_discovery_benchmark.py`, then implement them in `tooling/ci/discovery_benchmark.py` (FR-005–007, SC-003).
  Apply [data-model.md](data-model.md#records) `Window.start`, `Window.end`
  and [timing rules](data-model.md#validation-and-timing). Check:
  `python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v`
  (quickstart) passes with the 30/7/4-second example, even/odd medians,
  nearest-rank p95, zero and missing times, failed-attempt denominators,
  duplicates, input drift, overlap, skew and partial windows.
- [X] T005 [US3] Test the decision boundaries and report layout first in `tooling/tests/test_discovery_benchmark.py`, then implement offline `report` in `tooling/ci/discovery_benchmark.py` (FR-006–008, SC-003, SC-004).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v`
  (quickstart) passes for its threshold examples, one bad window, zero
  baseline, missing evidence, parity and compatibility failure. Assert
  deterministic escaped output, adjacent linked rows, exclusions, limitations
  and the [decision](data-model.md#decision) without pooled statistics.

## Phase 6: Operator guidance and validation

- [X] T006 Document the offline and separately authorized live paths, sampling limits, interpretation, stop and rollback in `docs/setup.md`; add the opt-in capability under Unreleased in `CHANGELOG.md` (FR-009, FR-010).
  Check: follow the [offline quickstart](quickstart.md#offline) and match
  the instructions to the CLI and workflow by inspection. Expect identical
  replay answers, no live dispatch, a documented retain path and green
  `python3 -m unittest discover -s tooling/tests -v` in the prepared
  Harness checks environment (`.github/workflows/ci.yml`).

## Dependencies and delivery

T001 → T002 → T003 → T004 → T005 → T006. Stop after each implementation
phase for its independent check. US1 alone delivers offline verification;
US2 adds sampling and collection; US3 adds interpretation. Keep code pushes
sequential because they share the module and test file. Independent checks
can run alongside one another: replay and unit tests (US1), lint and pin
validation (US2), or statistics and rendering cases (US3).

## Phase 7: Convergence

- [X] T007 Identify missing or incompatible Python separately from a failed PR read per FR-003 and US2/AC3 (partial).
  First reproduce a job with no probe marker in `tooling/tests/test_discovery_benchmark.py`.
  Add a named, token-free Python compatibility check before the permission
  step in `.github/workflows/discovery-benchmark.yml` and recognize its
  failure in `tooling/ci/discovery_benchmark.py`. Check: run the offline
  quickstart tests, pin check and pinned actionlint. Expect the report to
  name Python, preserve the other job's evidence and retain `ubuntu-latest`
  without copying raw log text, installing tools or dispatching any jobs.

## Phase 8: Convergence

- [X] T008 Preserve valid fractional UTC timestamps on Python 3.10 per FR-004, FR-005 and SC-002 (partial).
  First reproduce rejection of the seven-digit log marker in `tooling/tests/test_discovery_benchmark.py`
  under Python 3.10's `fromisoformat` restriction. Update timestamp validation
  in `tooling/ci/discovery_benchmark.py` without rounding the original fraction.
  Check: run the offline quickstart tests. Expect both probes to survive,
  exact timing for one through nine fractional digits and rejection of invalid
  calendar dates and malformed timestamps. Do not dispatch jobs.

## Phase 9: Convergence

- [X] T009 Reject UTC hours outside 00–23 consistently across Python versions per T008, FR-004 and FR-005 (partial).
  Reproduce `test_invalid_utc_timestamps_are_rejected` on Python 3.14 or
  3.15 in `tooling/tests/test_discovery_benchmark.py`. Check the hour in
  `tooling/ci/discovery_benchmark.py` before the parser can normalize 24:00
  to the next day. Run the offline benchmark suite on the default Python and
  Python 3.14 or newer. Expect rejection of `24:00:00Z` and `24:00:00.1Z`,
  exact `23:59:59.999999999Z` timing and both seven-digit probes intact.
