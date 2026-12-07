# Tasks: Supply-chain checks

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: Tests first (User Stories 1-3)

- [x] T001 [US1] [US2] Add failing test `tooling/tests/test_supply_chain.py` asserting `tooling/repo/rulesets/main.json` requires `Dependency review`, and `.github/workflows/ci.yml` has a job named `Dependency review` that has no job-level `if` excluding `merge_group` (FR-003, FR-004)
- [x] T002 [US3] Extend `tooling/tests/test_supply_chain.py` to assert `ci.yml` runs PSScriptAnalyzer over `tooling` and not `.specify` (FR-005, FR-010)

## Phase 2: User Story 1 and 2 - Dependency review

- [x] T003 [US1] [US2] Add the `Dependency review` job to `.github/workflows/ci.yml` with the action pinned to a commit SHA with `# vX.Y.Z` and `fail-on-severity: high`. Review `pull_request` events and `workflow_dispatch` events with validated PR refs; fail dispatches without a valid comparison and report success on `merge_group` without running the review (FR-001, FR-002, FR-003, FR-007, FR-009, FR-011)
- [x] T004 [US1] Add `Dependency review` to `tooling/repo/rulesets/main.json` and update the check list messages in `tooling/repo/setup-repo.sh` (FR-004)

## Phase 3: User Story 3 - PowerShell lint

- [x] T005 [US3] Add the PSScriptAnalyzer step to the `harness` job in `.github/workflows/ci.yml` (errors fail, warnings reported, rule name and location printed) (FR-005, FR-010)
- [x] T006 [US3] Verify that the pinned analyzer passes on the current `tooling/` scripts and fix any error findings (FR-005)
  - Evidence: [Harness checks on `96c0175`](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/47892094509/job/146884782238) passed the analyzer step on the current scripts. That run also exercised the separate error, warning, and clean fixtures in `tooling/tests/test_supply_chain.py`. This is hosted CI evidence, not a local analyzer result.

## Phase 4: Docs and verification

- [x] T007 Update `docs/setup.md` and `docs/process.md` to describe both checks and how to handle a finding (FR-008)
- [x] T008 Run `python3 -m unittest discover -s tooling/tests`, `python3 tooling/ci/check_action_pins.py`, and shellcheck; confirm all pass
