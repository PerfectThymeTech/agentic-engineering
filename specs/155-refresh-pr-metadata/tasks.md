# Tasks: Keep SDD pull request metadata current

**Input**: [Spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [metadata contract](contracts/pr-metadata.md)
and [quickstart](quickstart.md).

**Tests**: Constitution III requires tests first or with each change. Reuse
`StatusBlockTest` and mocked GitHub reads. No live PR edits for validation.

## Setup and prerequisites

The existing renderer, gate snapshot, workflow, Git checkout and standard
library tests are already in place. No project initialization, new shared
infrastructure or dependency installation is needed.

## Phase 1: Mobile progress and safe refresh (User Story 1, P1)

**Goal**: Replace stale stage prose with current facts inside the owned block.
**Independent test**: Run `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_auto_continue`
and inspect the four-line summary for clarify, analyze, implement, pause,
converge and review. A stale or ambiguous refresh makes no write.

- [ ] T001 [US1] Add and run failing progress and guarded-refresh tests in `tooling/tests/test_pr_state.py` for the mobile layout, current round, mixed changes, pause/continuation, escalations, malformed markers, hostile text, assessment compatibility, idempotence and intervening title/body/head changes (FR-001 to FR-004, FR-007 to FR-009, SC-001, SC-004).
- [ ] T002 [US1] Guard `tooling/ci/status_block.py` with an open same-repository live snapshot, unique ordered markers, matching issue and checked-out head, second read before a changed patch, and no-write diagnostics for conflicts or invalid input; preserve outside text and the legacy CLI (data-model.md `Revision.identity`, `PR.metadata`; FR-007 to FR-009).
- [ ] T003 [US1] Render four mobile lines, change counts from the base comparison, current stage and pass, questions, existing continuation guidance, artifact links and collapsed ledger in `tooling/ci/status_block.py`; neutralize untrusted content, handle missing data explicitly and retain assessment layout (data-model.md `Gate.snapshot`, `Changes.scope`, `Questions.open`; FR-001 to FR-004, FR-009).
- [ ] T004 [US1] Pass existing thread counts in `.github/workflows/sdd-gates.yml` to `tooling/ci/status_block.py`, link the PR conversation for review decisions, preserve the token and refresh guards, and run the independent tests (data-model.md `Review.counts`; FR-004, FR-008, SC-001, SC-004).

## Phase 2: Revision evidence (User Story 2, P1)

**Goal**: Readers can inspect actual checks for this revision.
**Independent test**: `StatusBlockTest` compares two revisions, reruns and
missing or partial evidence without copying results.

- [ ] T005 [US2] Add failing evidence tests in `tooling/tests/test_pr_state.py` for matching, stale and hostile links, success, pending and failed outcomes, denied reads, truncation and missing results (FR-005, FR-009, SC-002).
- [ ] T006 [US2] Add the bounded revision check lookup, validation, explicit unavailable/partial states and stable links in `tooling/ci/status_block.py`; grant `checks: read` in `.github/workflows/sdd-gates.yml`, preserve advisory failure handling and run the evidence tests (data-model.md `Check.evidence`, `Revision.identity`; FR-005, FR-009, SC-002).

## Phase 3: Squash inputs and ownership (User Story 3, P1)

**Goal**: New PRs supply Conventional squash inputs without rewriting authors.
**Independent test**: Creation and refresh fixtures cover feature and bug
titles, a later Copilot suffix, custom edits, legacy preview and assessment.

- [ ] T007 [US3] Reproduce #142 first in `tooling/tests/test_pr_state.py` with failing creation and repeated-refresh tests for scoped feature and fix titles, opening and closing lines, author edits, CRLF, suffix movement, ambiguous ownership, read-only preview, legacy PRs and assessments (FR-006 to FR-009, SC-003, SC-004).
- [ ] T008 [US3] Implement the creation and read-only preview paths, managed footer movement and legacy-only preview in `tooling/ci/status_block.py` per `contracts/pr-metadata.md`; preserve custom titles, exact unowned content and issue identity and run the regression tests (data-model.md `PR.metadata`, `Gate.snapshot`; FR-001, FR-006 to FR-009, SC-003, SC-004).
- [ ] T009 [P] [US3] Update `tooling/speckit/extensions/agentic/commands/speckit.agentic.pr.md` for creation and safe refresh across cloud, workstation and offline paths; use stage-neutral prose and the shared generator, preserve the template and checklist, audit prefix consumers, and regenerate only matching Spec Kit command and skill copies via Spec Kit sync (FR-001, FR-006, FR-007, FR-010).
- [ ] T010 [P] [US3] Align both title prescriptions in `.github/copilot-instructions.md` and the PR and merge guidance in `docs/process.md` with `contracts/pr-metadata.md`, including legacy ownership, advisory checks, race limitations and the GitHub suffix/trailer evidence from `research.md` (FR-006 to FR-010).

## Phase 4: Cross-cutting verification

**Goal**: Confirm the three stories work together without adopter changes.

- [ ] T011 Add focused Unreleased notes in `CHANGELOG.md`, follow `specs/155-refresh-pr-metadata/quickstart.md` including both local creation previews, run the harness suite and pin check, and inspect the generated diff and issue lookup paths (FR-001 to FR-010, SC-001 to SC-004).

## Dependencies and implementation strategy

Deliver the guarded mobile block first (MVP), add links to its evidence
area, then reuse the complete block for creation. Run phases in order; within
each story run the tests first. US1 and US2 touch the same renderer and
workflow, so serialize edits; their fixture scenarios can run independently.
After T008, T009 and T010 can proceed in parallel. T011 requires both.
