# Tasks: Azure workflows, switched off

**Input**: Design documents from `specs/483-azure-workflows/`

Each task is one commit with its test written first. The commands are in
[quickstart.md](quickstart.md).

## Phase 1: User Story 3 - A person sees what is missing (P1)

- [X] T001 [US3] Add `infra/check_stage.py` with its tests in `infra/test_scripts.py`, and run
  them in `infra/check.sh` (FR-009, FR-012).
  Check: with recorded answers of `az`, a complete stage gives exit code 0. Each missing point
  gives one sentence with its Azure term and another exit code. The stand-in refuses every
  command that isn't `show`, `list` or `exists`.

## Phase 2: User Story 2 - `int` runs the newest `main` (P1)

- [ ] T002 [US2] Remove the state container and its permission from `infra/base/previews.tf`,
  add outputs for the image and the client IDs, and adjust the tests (FR-013).
  Check: `the_permissions_of_a_place_are_exactly_these` has one entry less, and no storage
  container is planned.
- [ ] T003 [US2] Add `infra/deploy.sh` with `base` and `app` and their tests (FR-004, FR-007,
  FR-008).
  Check with stand-ins: the applied file is the planned one; the image is imported before the
  deployment; a failed check gives a failure and shows its log; deletions are in the summary.
  With real Terraform, a preview uses a state on the machine. With the real container, a
  program started by Terraform sees neither `ACTIONS_ID_TOKEN_REQUEST_TOKEN` nor
  `GITHUB_TOKEN`, and a line such as `::add-mask::` from it isn't a command (FR-010). The version of the image is the one in `versions.tf`.
- [ ] T004 [US2] Add `.github/workflows/azure.yml` with the jobs `start`, `image` and `int`,
  and the exception in `.github/actionlint.yaml` (FR-001, FR-002, FR-006, FR-008, FR-010).
  Check: actionlint accepts it, all actions are pinned, and no job can run without `AZURE`.

## Phase 3: User Story 1 - An agent tests its change (P1)

- [ ] T005 [US1] Add `empty` to `infra/deploy.sh` with its tests (FR-004).
  Check with stand-ins: it repeats until the list is empty, and fails after five times. It uses
  only the resource group from the settings of `main`.
- [ ] T006 [US1] Add the jobs `preview` and `report` to `azure.yml` (FR-003, FR-005, FR-010).
  Check: actionlint; read against the table of rights in `data-model.md`. A round for a closed
  pull request ends without a report. No step that handles
  text of a pull request has a right to write. `report` turns an unknown result into *not run*.

## Phase 4: User Story 4 - A repository without Azure notices nothing (P1)

- [ ] T007 [US4] Update `docs/azure.md`: *Turn it on*, how agents test, what isn't tested, how
  to remove it; adjust `docs/versioning.md` and `CHANGELOG.md` (FR-001, FR-011).
  Check by hand: each step for the first test says who does it and what they see. After the
  merge, name the first skipped run and a pull request without a new check as the proof.

## Order

T001 → T002 → T003 → T004 → T005 → T006 → T007.
