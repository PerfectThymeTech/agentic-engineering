# Tasks: Focus intermediate convergence on changes

Use the [plan](plan.md), [contract](contracts/convergence.md) and
[quickstart](quickstart.md). Paths are repository-relative. For each functional
task write failing tests first in `tooling/tests/test_convergence.py`, then
implement and verify in the same push. Keep evidence in ledger history or the PR.

## Phase 1: Setup

- [X] T001 Add temporary feature fixtures and baseline assertions in `tooling/tests/test_convergence.py` for the quickstart's twelve obligations, original and follow-up tasks and two repair snapshots.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) verifies distinct keys, the independent full-scan count of 36 and ordinary ledger progress without touching live artifacts.

## Phase 2: Foundational input checks

- [X] T002 Implement the read-only JSON boundary and full inventory validation in `tooling/speckit/extensions/agentic/scripts/python/convergence.py` with tests for malformed, duplicate and hostile data (FR-001, FR-004).
  Apply [data-model.md](data-model.md) Snapshot identity, Obligation keys and Pass coverage constraints. Include tests, plan decisions, constitution, success and acceptance criteria and all tasks. Default valid initial requests to full coverage.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) confirms full selection and safe rejection of invalid requests, with no writes, command execution or private input echoed.

## Phase 3: US1 — Recheck a narrow fix (P1, MVP)

Prove bounded selection and stable work identity independently of final sign-off.

- [X] T003 [US1] Add focused selection in `tooling/speckit/extensions/agentic/scripts/python/convergence.py` for open findings, changed inputs, transitive consumers, affected tests and regression risks (FR-002–003).
  Apply [data-model.md](data-model.md) Obligation relationships across revisions. Test shared uses, cycles, deleted inputs and reversions; force full coverage for missing history, broad or ambiguous reach.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) selects exactly three keys for the local case, all bounded consumers once and the entire inventory on uncertainty.
- [X] T004 [US1] Route repairs by [data-model.md](data-model.md) Gap identity in `tooling/speckit/extensions/agentic/scripts/python/convergence.py` (FR-005, SC-003).
  Test recurrent, already open, ambiguous and genuinely new in-scope gaps; use existing task progress and approval comparison on temporary task lists.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) confirms only the matching original or follow-up checkbox reopens, its phase resumes, repair restores the tick, ambiguity stops and new work alone receives fresh IDs above the maximum.

## Phase 4: US2 — Require clean final verification (P1)

Demonstrate that a green focused comparison cannot conceal a broken feature.

- [ ] T005 [US2] Implement assessment and final eligibility in `tooling/speckit/extensions/agentic/scripts/python/convergence.py` against [data-model.md](data-model.md) Pass coverage, Snapshot identity and Check scope, attempt and outcome (FR-001, FR-008, SC-004).
  Test independent final inventory, open tasks, omitted obligations, a hidden regression, failed linters, stale or superseded results and each incomplete outcome. Exercise the JSON interface.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) rejects every partial, mismatched or non-green result; only the repaired whole-feature case qualifies.
- [ ] T006 [US2] Replay both multi-repair sequences through the helper in `tooling/tests/test_convergence.py`, counting actual visits including the extra full final comparison (SC-001).
  Check: `python3 -m unittest tooling.tests.test_convergence -v` (quickstart) demonstrates 30 versus 36 checks, identical initial and final coverage, and no missing known dependents. Record measured counts in ledger history.

## Phase 5: US3 — Resume and explain the pass (P2)

Verify the user-facing loop on restart, including a pause before final verification.

- [ ] T007 [US3] Integrate the pass contract in `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md` and align `tooling/speckit/presets/agentic-sdd/commands/speckit.implement.wrap.md` for reopened phases (FR-001–008, SC-002–004).
  Test wrapper precedence over core defaults, approval provenance and drift resets, bookkeeping versus mixed edits, evidence destinations, summary before findings, full final checks and [data-model.md transitions](data-model.md#transitions). Exercise pauses, both counters, the fifth repeat gap without appending, explicit human restart and bounded implementation sessions with temporary ledgers.
  Check: `python3 -m unittest tooling.tests.test_convergence -v` and `python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest -v` (quickstart) pass. A restart retains prior context without counting it as fresh proof or bypassing a stop.

## Phase 6: Documentation and validation

- [ ] T008 Update stage 7 in `docs/process.md` for pass selection, evidence, reopened checkboxes and final validation. Verify Spec Kit sync output against `tooling/speckit/` sources; do not hand-edit generated files.
  Check: follow [quickstart](quickstart.md) scenarios 1–5, including generated helper parity, composed command precedence and manifest hashes. Run `python3 -m unittest discover -s tooling/tests -v` with Harness CI prerequisites (plan) and `git diff --check`; expect green checks, accurate report ordering and no whitespace errors. Record results and any outstanding checks in the PR.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004 → T005 → T006 → T007 → T008. No parallel
pushes: US1 and US2 extend the same helper and tests; US3 integrates both.
Within a phase, independent read-only fixture runs can compare local and
shared cases (US1), clean and hidden failures (US2), or pause and drift
cases (US3). The US1 milestone is a testable selector, not a release:
activate it only together with final verification and the resume rules.
