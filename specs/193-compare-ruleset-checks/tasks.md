# Tasks: Compare required ruleset checks

**Input**: [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/report.md) and [quickstart](quickstart.md).
One commit per task after approval. Use only offline fixtures for tests.

## Phase 1: Setup

- [ ] T001 Extend the temporary checkout and mocked command dispatcher in `tooling/tests/test_doctor.py` with opt-in local and paged GitHub fixtures. Reuse the existing GitHub name-only test; keep unexpected commands fatal and assert no live requests in offline or compile-only mode (FR-001, FR-006).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes without installed tools, credentials or network.

## Phase 2: Foundations

- [ ] T002 Write parser tests first in `tooling/tests/test_doctor.py`, then implement shared rule validation, normalization and safe optional checkout reading in `tooling/repo/doctor.py`. Follow [data-model.md](data-model.md#evidence) for `Expected.target`, `Expected.enforcement`, `Expected.conditions`, `Expected.rules`, `Rule.type`, `Rule.parameters.required_status_checks` and [data-model.md](data-model.md#normalization-and-comparison) for `Check.context` and `Check.integration_id` (FR-003–004).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes for duplicates, multiple providers, unrelated rules, absent or empty local declarations, wrong targeting, symlinks, malformed files and invalid check fields without setting a new failure.
- [ ] T003 Test GitHub calls first in `tooling/tests/test_doctor.py`, then add metadata and all-page reads in `tooling/repo/doctor.py` per [data-model.md](data-model.md#evidence) `Target.owner.type`, `Target.default_branch` and `Effective.pages`. Adapt the existing secret-name fixture and keep owner handling independent of branch validity (FR-001–002, FR-006).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes for GET-only argument recording, `release%2Fcurrent`, inherited later pages, `[[]]` versus no pages, failed requests and unchanged organization lookups.

## Phase 3: US1 — Find missing coverage (P1, MVP)

Show exact matches and gaps on the actual branch. Independently reproduce
the four-versus-three snapshot without consulting a workflow run.

- [ ] T004 [US1] Add end-to-end mocked tests first in `tooling/tests/test_doctor.py`, then connect the helpers to `Doctor.github` in `tooling/repo/doctor.py`. Compare both directions using the [provider table](data-model.md#normalization-and-comparison). Safely quote branch and check identities, emit exact or missing findings, distinguish additions from matches, and return `UNKNOWN` on invalid evidence. Never infer a match from partial coverage (FR-001–005, FR-008).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes: #188 names only `Dependency review` missing (1), split reordered rules match (0), verified empty target lists every gap once (1).

## Phase 4: US2 — Distinguish uncertainty from absence (P1)

Give a safe next step for each unavailable input. Independently contrast
bad evidence with a complete empty target.

- [ ] T005 [US2] Test failures and hostile inputs first in `tooling/tests/test_doctor.py`, then implement input-specific unknown reasons, manual guidance and safe single-line display in `tooling/repo/doctor.py`. Cover missing/empty local policy, unreadable or malformed data, ambiguous providers, invalid branch, denied access and a failed or malformed later page. Keep other diagnostics running (FR-004–006, FR-008).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes: unknown alone exits 0, no match or differences leak through, no injected lines, raw responses or sensitive markers appear and an unrelated failure still exits 1.

## Phase 5: US3 — Recognize additional policy (P2)

Distinguish stronger policy from unmet requirements. Independently vary
provider constraints and extra inherited checks.

- [ ] T006 [US3] Test mixed outcomes first in `tooling/tests/test_doctor.py`, then render grouped additional or stricter requirements and explicit provider differences in `tooling/repo/doctor.py` per [report contract](contracts/report.md). Include both sides of replacements, deterministic ordering and non-destructive guidance (FR-003, FR-005, FR-008).
  Check: `python3 -m unittest tooling.tests.test_doctor -v` (quickstart) passes: extras or stronger pins alone exit 0, weakened pins fail, replacements and simultaneous gaps/additions show both lines and exit 1, unrelated failures remain failures.

## Phase 6: Documentation and compatibility

- [ ] T007 Document invocation, all outcomes, exit codes, limitations and manual verification in `docs/setup.md` and link this guidance from the before/after upgrade steps in `docs/versioning.md` (FR-007). Extend `tooling/tests/test_doctor.py` with combined-mode, invalid-argument and unchanged-checkout regression cases.
  Check: `python3 -m unittest tooling.tests.test_doctor -v` and `git diff --check` (plan) pass, including usage exit 2 and unchanged compile behavior. Follow the upgrade link manually and compare setup examples with [quickstart.md](quickstart.md) for SC-001–004.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004 → T005 → T006 → T007. US1 is the first usable
comparison; complete US2 and US3 before release. All phases share a test
file, so no parallel edits. Independent fixture cases can be checked side
by side: match/gap for US1, denied/empty for US2, extra/replaced for US3.
