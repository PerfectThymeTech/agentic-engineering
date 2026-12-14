# Tasks: Validator-aware tasks

**Input**: [Plan](plan.md), [spec](spec.md) and [task contract](contracts/task-checks.md).
Paths are repository-relative. Tests come first within each task.

## Phase 1: Setup

No setup changes. Use the existing preset and standard-library harness.

## Phase 2: Foundational

No new configuration, scripts or storage. Both stories use the
[offline scenarios](quickstart.md).

## Phase 3: User Story 1 - Plan a verifiable push (P1, MVP)

**Independent test**: Each paired example yields one checkable task. A
placeholder job yields a concrete inspection, not a sample command.

- [X] T001 [US1] Add generation contract and compatibility tests in `tooling/tests/test_validator_tasks.py`, then move `tooling/speckit/presets/agentic-sdd/commands/speckit.tasks.append.md` to `speckit.tasks.wrap.md` in that directory and update `tooling/speckit/presets/agentic-sdd/preset.yml` (1.4.0). Apply FR-001 through FR-003, FR-005 and FR-006 before core generation; retain the ledger reset after the core. Document in `tooling/speckit/presets/agentic-sdd/README.md`, `docs/process.md` and `CHANGELOG.md`.
  Check: `python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_reapproval` passes, including mixed old/new task progress and changed check vs tick. Verify Spec Kit sync renders the guidance before generation and the ledger reset afterward in `.github/skills/speckit-tasks/SKILL.md`.

## Phase 4: User Story 2 - Detect invalid intermediate states (P2)

**Independent test**: Compare each valid task and mutation in the matrix.
Only evidenced gaps reach the human question loop.

- [X] T002 [US2] Extend `tooling/tests/test_validator_tasks.py` first for valid and invalid plans. Add read-only per-push checks to `tooling/speckit/presets/agentic-sdd/commands/speckit.analyze.wrap.md` and align `tooling/speckit/presets/agentic-sdd/preset.yml`, `tooling/speckit/presets/agentic-sdd/README.md`, `docs/process.md` and `CHANGELOG.md` with FR-001 and FR-004 through FR-006.
  Check: `python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_reapproval` passes. Verify Spec Kit sync renders the check inside each pass before approval in `.github/skills/speckit-analyze/SKILL.md` and walk the [matrix](quickstart.md) for omissions, unsupported checks, red exceptions and passing rejection tests.

## Phase 5: Polish & Cross-Cutting Concerns

Documentation and compatibility checks ship with each task. Converge
checks the combined result; no separate cleanup commit is needed.

## Dependencies & Execution Order

T001 then T002. Both update the same preset, tests and documentation;
neither qualifies for `[P]`. The two skills remain independently usable.

## Implementation Strategy

Push each task with its tick, then follow the sync commit on this branch.
Stop at the phase boundary and respect the existing time budget.
