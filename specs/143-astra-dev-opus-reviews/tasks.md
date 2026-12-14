# Tasks: Develop with GPT-6.3 Astra, review with Claude Opus

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/model-settings.md](contracts/model-settings.md), [quickstart.md](quickstart.md)

**Tests**: Required by Constitution III and SC-001: each story's test task comes first and must fail before its settings change.

Model settings are cited as `data-model.md` *Model setting* rows M1 to M16 (field **New**); invariants as contract C1 to C4.

## Phase 1: Development on GPT-6.3 Astra (User Story 1, P1)

**Goal**: The implementing agents, the intakes' assignment, the 🔔 hints, and the docs name GPT-6.3 Astra and High. **Independent test**: `python3 -m unittest discover -s tooling/tests` passes with contract C1 and the developer rows of C4, and the quickstart greps for the developer settings print nothing.

- [X] T001 [US1] In `tooling/tests/test_gates.py`, extend `AgentModelTest`: both developer profiles name one model; `notify.AGENT_MODELS` values and the model in `notify.HINTS["sdd:approval"]` are that model's display name (contract C1); and the `sdd-developer` and `idea-assessor` rows of the *Models per agent* table in `docs/setup.md` name it (contract C4). Update the *Models per agent* developer rows in `docs/setup.md` to `gpt-6.3-astra` (FR-001, FR-011), then confirm the new tests fail (FR-001, SC-001)
- [X] T002 [P] [US1] Set `model: gpt-6.3-astra` in `.github/agents/sdd-developer.agent.md` and `.github/agents/idea-assessor.agent.md` (data-model.md M1, M2; FR-001)
- [X] T003 [US1] Set `assign-to-agent.model: gpt-6.3-astra` (keep `reasoning-effort: high`) and its comment in `.github/workflows/sdd-intake.md` and `.github/workflows/assess-intake.md`; run `gh aw compile sdd-intake assess-intake` (data-model.md M3, M4; FR-001, FR-002)
- [X] T004 [P] [US1] In `tooling/ci/notify.py`, set `AGENT_MODELS` to `GPT-6.3 Astra` for both agents and the `sdd:approval` hint to "choose GPT-6.3 Astra and High" (data-model.md M5, M6; FR-002)
- [X] T005 [US1] In `docs/setup.md`, update *Cloud agent model and effort* (entry-point table, the two verified paths, the cost paragraph with research R2's developer numbers; keep the 2026-12-08 log excerpt and #81 as history labeled Claude Opus 5.5) and *Intake assignment* (both rows, the 🔔 text); name each entry point that can't set effort and its workaround (FR-002, FR-003, FR-011)
- [X] T006 [P] [US1] In `docs/process.md`, name GPT-6.3 Astra in the Assign-dialog row, the `sdd:ready` note, and the approval hint (FR-002, FR-003)
- [X] T007 [US1] Run `python3 -m unittest discover -s tooling/tests` and `gh aw compile --validate --no-check-update` with a clean diff; both pass (SC-001)

## Phase 2: Reviews on Claude Opus (User Story 2, P1)

**Goal**: Spec review, triage (strong tier, fallback, threat detection), the reviewer profiles, the intakes, and the dashboard run on `claude-opus-5.5?effort=high`; triage's cheap tier on `claude-sonnet-5.5?effort=medium`. **Independent test**: the tests pass with contracts C2, C3, and the remaining rows of C4; the locks carry the new `COPILOT_MODEL` values.

- [X] T008 [US2] In `tooling/tests/test_gates.py`, change `TriageWorkflowTest.test_the_round_runs_on_the_routed_model_and_threat_detection_stays_strong`: drop the `startswith("gpt-")` pin; check that the spec review's `engine.model` equals the strong tier and the `spec-reviewer` and `review-triager` profiles name its ID (contract C2), and that every reviewer model's family differs from the developer profile's (contract C3). Add `ModelDocsTest`: the spec-review, review-triage (both tiers), intake, and dashboard rows of the *Models per agent* table name the workflows' current models with effort (contract C4). Update those rows in `docs/setup.md` to the new models (FR-004 to FR-009, FR-011), then confirm the tests fail (SC-001)
- [X] T009 [P] [US2] Set `model: claude-opus-5.5` in `.github/agents/spec-reviewer.agent.md` and `.github/agents/review-triager.agent.md` (data-model.md M7, M9; FR-004, FR-005)
- [X] T010 [US2] Set `engine.model: claude-opus-5.5?effort=high` and its family comment in `.github/workflows/sdd-spec-review.md` (data-model.md M8; FR-004, FR-007, FR-009)
- [X] T011 [US2] In `.github/workflows/sdd-review-triage.md`, set `TIERS` to strong `claude-opus-5.5?effort=high` and cheap `claude-sonnet-5.5?effort=medium`, the `engine.model` fallback and `safe-outputs.threat-detection` model to `claude-opus-5.5?effort=high`, and the family comment (data-model.md M10 to M13; FR-005, FR-006, FR-007, FR-009)
- [X] T012 [US2] Set `engine.model: claude-opus-5.5?effort=high` and replace the "cheap, fast" comments in `.github/workflows/sdd-intake.md`, `.github/workflows/assess-intake.md`, and `.github/workflows/sdd-dashboard.md` (data-model.md M14 to M16; FR-008)
- [X] T013 [US2] Run `gh aw compile` for `sdd-spec-review`, `sdd-review-triage`, `sdd-intake`, `assess-intake`, and `sdd-dashboard`; confirm each lock's `COPILOT_MODEL` lines (agent and threat detection) carry the new values (FR-004 to FR-008)
- [X] T014 [US2] In `docs/setup.md`, update the rest of *Models per agent* (the opening paragraph's "cheap tasks use a cheap model", the verification date and method from research R1, the "How the settings apply" bullets, the rule to keep reviewers on a different family than the developer), *Review triage model tiers* (both models; why `claude-sonnet-5.5` at medium from research R3, keeping the 2026-12-11 replay findings as history; the change instructions), and *Reasoning effort, measured* (a note that the rows predate #143 and measured the old models) (FR-006, FR-007, FR-008, FR-009, FR-011)
- [X] T015 [US2] Run `python3 -m unittest discover -s tooling/tests` and `gh aw compile --validate --no-check-update` with a clean diff; both pass (SC-001)

## Phase 3: Adopters (User Story 3, P2)

**Goal**: Upgrade notes and the CHANGELOG tell an adopter what to check, what it costs, and how to switch back. **Independent test**: from `docs/versioning.md` and `CHANGELOG.md` alone, list the models per account, the cost change, and every setting with its previous value.

- [X] T016 [P] [US3] Add a *1.4.0 to 1.5.0* section at the top of *Upgrade notes* in `docs/versioning.md`: the models per account and how to check each catalog (research R1), the Copilot policy that may need to enable them in an organization, the expected cost change (research R2), what people notice (the 🔔 and the approval hint name GPT-6.3 Astra), and how to switch back (every row of data-model.md with its *Today* value, then `gh aw compile` and the tests) (FR-012, SC-004)
- [X] T017 [P] [US3] Add an **Unreleased → Changed** entry to `CHANGELOG.md`: the new models per agent and effort, the cost change, and that the release is minor and why (research R8) (FR-012)

## Phase 4: Verification

**Goal**: Offline and live evidence for SC-001 to SC-005. Live runs follow [quickstart.md](quickstart.md) step 3; record each run's model, effort, and AIC.

- [X] T018 Run quickstart step 1: compile with a clean diff, the harness tests, and the three greps (no output). Confirm the diff touches only the files in plan.md's structure and this feature's directory (SC-001, FR-014)
- [X] T019 Re-check both catalogs (quickstart step 2) and record the result in `specs/143-astra-dev-opus-reviews/research.md` R1 if it changed (FR-010)
- [X] T020 Live dashboard run: `gh workflow run sdd-dashboard.lock.yml --ref marvinbuss-143-astra-dev-opus-reviews`; record model and AIC from `gh aw audit` (FR-013)
- [X] T021 Live spec review: add `sdd:re-review` to the pull request; record model (agent and threat detection) and AIC (FR-013, SC-003)
- [X] T022 Live triage round: after Copilot code review, add `sdd:re-triage`; record the tier line, model, and AIC (FR-013, SC-003)
- [X] T023 Live developer session: create a throwaway issue with `gh issue create` (title starting "Throwaway:", label `sdd:feature` only, no `sdd:ready`, body referencing #143); a maintainer assigns it from **Assign** → **Copilot** with `sdd-developer`, GPT-6.3 Astra, and High; the session stops at its first clarify gate. Record the `[cca-engine]` model and effort lines and the AIC from the agent tasks API, then close the issue and its pull request and delete its branch (FR-013, SC-002)
- [X] T024 Put the measured runs next to research R2's expectations, the release type, and the post-merge intake check (quickstart step 3, last row) in the pull request body (SC-003, SC-005)
- [X] T025 Replay two past cheap-tier triage rounds offline (local Copilot CLI with the workflow's prompt and the `review-triager` profile, as on 2026-12-11) on `claude-sonnet-5.5` at medium effort; compare each decision with the round's actual outcome and record decisions and AIC in `specs/143-astra-dev-opus-reviews/research.md` R3 and the pull request body (FR-006, FR-013, SC-003)

## Dependencies

- Phase 1 and Phase 2 are independent of each other, except that both edit `docs/setup.md`, `tooling/tests/test_gates.py`, and the two intake sources: do them in order (Phase 1 first).
- Within a phase, the test task comes first; the compile and test-run tasks (T007, T013, T015) come after the settings they check.
- Phase 3 needs Phases 1 and 2 (the notes list their settings).
- Phase 4 needs Phases 1 to 3. T021 and T022 need the pull request's locks pushed; T022 needs Copilot code review threads; T023 needs a maintainer.

## Parallel opportunities

- Phase 1: T002, T004, and T006 touch different files after T001.
- Phase 2: T009 alongside T010 to T012.
- Phase 3: T016 and T017.
- Phase 4: T020, T023, and T025 can run while T021 and T022 wait for reviews.

## Implementation strategy

Phase 1 alone delivers the developer half (MVP for US1); Phase 2 the review half. Ship both with Phase 3 in one pull request (one release), then verify live in Phase 4 before the pull request is ready for merge.

## Phase 5: Convergence

- [X] T026 Add the live measurements (developer session 109.0, spec review 167.6, triage strong 111.6, cheap-tier replays 9.4 and 14.1, dashboard 42.6 AIC) next to the estimates in the 1.4.0 to 1.5.0 cost table of `docs/versioning.md` and the cost statements in `docs/setup.md`, and set the spec review's expectation to the measured range per FR-012, SC-005 (partial)
- [X] T027 Update the *Automatic continuation* cost bullet in `docs/setup.md` (about 30 AIC for an idle Opus session) for GPT-6.3 Astra per FR-011 (partial)

## Phase 6: Review follow-ups

- [X] T028 In `tooling/tests/test_gates.py`, check that the compiled `agent` and `detection` jobs of `sdd-spec-review`, `sdd-intake`, `assess-intake`, and `sdd-dashboard` set `COPILOT_MODEL` to the workflow's `engine.model` (with effort), comparing settings rather than model names (escalated review thread on #144; FR-007, FR-008, SC-001)
- [X] T029 In `docs/versioning.md` (1.4.0 to 1.5.0) and `docs/setup.md` (*Intake assignment*), name the account that assigns Copilot in each mode (manual: the person using the dialog; auto: the account behind `GH_AW_AGENT_TOKEN`), keep the inference account check separate, and record in research R1 that `GH_AW_AGENT_TOKEN` belongs to the verified assigning user (escalated review thread on #144; FR-010, FR-012)
