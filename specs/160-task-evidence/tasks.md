# Tasks: Keep implementation evidence out of approved tasks

Use the [spec](spec.md), [plan](plan.md) and [evidence contract](contracts/evidence.md).
Paths are repository-relative. Each task is one push. The focused check
from [quickstart.md](quickstart.md) is:

```sh
python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_agent_rules tooling.tests.test_reapproval
```

## Phase 1: Setup

Use the existing Python and Git harness. No setup changes.

## Phase 2: Foundational

No new infrastructure. Keep the bug reproducer with its restoring task in
the first story so a phase boundary does not separate them.

## Phase 3: User Story 1 - Approve tasks that can be followed (P1, MVP)

**Independent test:** Generate the baseline and allocation task, then walk
the seven contract examples. Only the three unsafe destinations merit a
placement finding (SC-001, SC-002).

- [ ] T001 [US1] Reproduce #160 in `tooling/tests/test_validator_tasks.py` using `wrapper()` to check generation and per-pass analysis instructions against the contract, including the original T001 wording and planned-check control. In `tooling/tests/test_reapproval.py` use the approved fixture to contrast a tick plus an indented result with a tick plus ledger or research evidence (FR-001, FR-002, FR-004).
  Check: Run the focused check above. Only the new assertions for missing destination guidance and missing analysis findings should fail until T002. The gate control must already pass: the indented note changes the approved task; external evidence does not.
- [ ] T002 [US1] In `tooling/speckit/presets/agentic-sdd/commands/speckit.tasks.wrap.md` require a named safe destination before generation, preserving planned checks. In `tooling/speckit/presets/agentic-sdd/commands/speckit.analyze.wrap.md` flag explicit and implied task-list destinations during each read-only pass, with impact and remedy in the existing human loop (FR-001–FR-003). Follow the planned task and finding rules in [data-model.md](data-model.md). Set `tooling/speckit/presets/agentic-sdd/preset.yml` to 1.4.1 and align `tooling/speckit/presets/agentic-sdd/README.md`, `docs/process.md` stage 5 and `CHANGELOG.md` (Unreleased).
  Check: Repeat T001's focused check; all tests must pass. Verify Spec Kit sync and walk quickstart steps 1–2 on the rendered tasks and analyze skills. Expect a named external destination and exactly the three unsafe cases flagged, without rewriting tasks.

## Phase 4: User Story 2 - Preserve evidence without reapproval (P1)

**Independent test:** Apply the guidance to the original approved T001 in
both session types. Reviewers must be able to find both observations, with
only the checkbox changed (SC-003).

- [ ] T003 [US2] First extend `tooling/tests/test_agent_rules.py` and `tooling/tests/test_validator_tasks.py` for the shared and pre-core implementation rules. Then update the marked implementation section of `.github/copilot-instructions.md` and `tooling/speckit/presets/agentic-sdd/commands/speckit.implement.wrap.md` to redirect even conflicting older instructions to the three alternatives in FR-001 while preserving approved text and ticks (FR-003, FR-004; [evidence lifecycle](data-model.md)). Keep the profile and gates unchanged. Align `tooling/speckit/presets/agentic-sdd/README.md` and the #160 `CHANGELOG.md` entry.
  Check: Run the focused check; all tests including the unchanged profile pointer test must pass. Verify Spec Kit sync and quickstart step 3 on the rendered implement skill and shared instructions. Both paths must direct results and allocations outside the list. Report verification on the pull request.

## Phase 5: Polish & Cross-Cutting Concerns

Checks and documentation ship with each change. No separate polish push.

## Dependencies & Execution Order

T001 → T002 → T003. No parallel tasks: T002 restores the regression and
T003 builds on the same test module, preset documentation and changelog.

## Implementation Strategy

Deliver prevention and detection first, then protect already approved
tasks. Let Spec Kit sync generate installed copies. Require green CI and
convergence before review.
