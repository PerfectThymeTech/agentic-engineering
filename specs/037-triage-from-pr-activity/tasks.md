# Tasks: Start review triage from pull request activity

**Input**: `specs/037-triage-from-pr-activity/` (spec.md, plan.md)

**Tests**: Required by the constitution (test-first). Run with
`python3 -m unittest discover -s tooling/tests`.

## Phase 0: Confirm the review event (analyze Q1 = B)

- T000 (post-merge rollout check, tracked in `research.md`, not a merge blocker; still pending)  Record in `research.md` the event a Copilot review produces (done from run history: a `dynamic` run named `Running Copilot Code Review`), and verify after the workflow merges (live check left to the maintainer) that its completion starts a sweep; adjust the `workflow_run` list if not (FR-001, FR-007)

## Phase 1: Tests first (US1, US2, US3)

- [x] T001 [US1] Add failing `TriageSweepTest` cases in `tooling/tests/test_gates.py` for `select_prs`: a number selects one pull request; a head SHA selects only open pull requests whose head SHA matches; neither selects all (FR-002)
- [x] T002 [P] [US2] Add test cases that a second activity event after a dispatch or a started round yields `skip` through `plan()` (FR-003, FR-004)
- [x] T003 [P] [US3] Add test cases that a fork pull request and a draft are skipped when selected by head SHA (FR-005)
- [x] T004 [P] [US2] Add a test case that a pull request without untriaged Copilot threads is skipped without loading runs (FR-006)

## Phase 2: Script (US1, US2, US3)

- [x] T005 [US1] Implement `select_prs` and the `HEAD_SHA` environment variable in `tooling/ci/triage_sweep.py`; keep `PR` and the all-pull-requests default; update the module docstring (FR-002, FR-007)

## Phase 3: Workflow (US1, US2, US4)

- [x] T006 [US1] Add `pull_request_target`, `issue_comment`, `workflow_run` (`CI`, `SDD gates`, `Running Copilot Code Review`), and `check_run` (no review-event triggers) triggers to `.github/workflows/sdd-triage-sweep.yml`; keep `schedule` and `workflow_dispatch` (FR-001, FR-009)
- [x] T007 [US2] Set the per-target concurrency group, pin checkout to the default branch, pass `PR` or `HEAD_SHA` through `env`, and gate comment events on `github.event.issue.pull_request` (FR-003, FR-004, FR-008)
- [x] T008 [P] Verify all `uses:` stay pinned by running `python3 tooling/ci/check_action_pins.py` (FR-010)

## Phase 4: Docs (US4)

- [x] T009 [P] Update `docs/setup.md` (table row and the triage sweep section) and `docs/process.md` (sweep paragraph and troubleshooting row) with the new triggers and the schedule as fallback (FR-011)

- [x] T011 [US2] Resolve every trigger to pull request numbers (`resolve_numbers`, `--resolve`) and run one per-PR `sweep` job under the shared `sdd-triage-sweep-pr-<n>` concurrency key; add an overlapping-input test (FR-002)

## Phase 5: Verify

- [x] T010 Run the full test suite and CI checks; run `/speckit-converge`

## Amendment (#56)

- [x] T012 Drop `pull_request_target` and the `Running Copilot Code Review` trigger; add the `review_requested` wait job and `--wait-review` with tests; update spec, plan, research, and docs (FR-001, FR-007)

## Dependencies

T001-T004 before T005; T005 before T006-T007; T009 after T006.
