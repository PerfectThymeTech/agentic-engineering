# Tasks: Azure baseline, guide and Terraform, switched off

**Input**: Design documents from `specs/476-azure-baseline/`

Each task is one push that leaves the checks green, with its test written first.
The commands are in [quickstart.md](quickstart.md); `azure-check.yml` runs them from
T001 on.

## Phase 1: User Story 2 - A project describes its stages (P1)

**Goal**: Both layers fit all four stages and all three kinds of networks.

- [X] T001 [US2] Add the settings: `infra/stages/{int,dev,tst,prd}.tfvars.json`,
  `infra/base/versions.tf`, `infra/base/stage.tf` with the rules of
  `contracts/settings.md`, the lock file, `infra/base/tests/settings.tftest.hcl` and
  `.github/workflows/azure-check.yml` (FR-002, FR-003, FR-010, FR-011, FR-013).
  Check: `terraform test` passes for the four files and rejects each wrong
  combination with the name of the setting; actionlint accepts the workflow.
- [X] T002 [US2] Add `infra/base/network.tf` with `infra/base/tests/network.tftest.hcl`
  for `existing-vnet`, `existing-subnets` and `create` (FR-003, FR-004).
  Check: the tests see the right number of networks and subnets per variant, the
  security group in the same request as each new subnet, and the private DNS zones only
  with `create`.
- [X] T003 [US2] Add `infra/base/main.tf` with `infra/base/tests/base.tftest.hcl`:
  container environment, registry in both tiers, log workspace, `app` identity and its
  two permissions (FR-005, FR-014).
  Check: the tests see an internal environment by default, exactly these two
  permissions, and with `Premium` a private endpoint and no public access.
- [X] T004 [US2] Add `infra/app/` with `versions.tf`, `stage.tf`, `main.tf`, the lock
  file and `tests/app.tftest.hcl`; add the layer and the comparison of the two
  `stage.tf` to `azure-check.yml` (FR-002, FR-006, FR-009).
  Check: the tests pass for `copy = "app"`, and the calculated names are those that
  the base layer creates. The plan has no identity and no permission. Without a subnet
  for private endpoints, it has none and the storage still needs a sign-in (FR-013).
- [X] T005 [P] [US2] Add `infra/example/` with `Dockerfile`, `app.py`, `check.py` and
  `test_example.py`; add it to `azure-check.yml` (FR-009).
  Check: `python3 -m unittest discover -s infra/example` passes against a local
  stand-in for blob storage, and `check.py` fails if the app doesn't return the
  stored value.

## Phase 2: User Story 3 - A pull request can later be tested safely (P2)

**Goal**: The borders of a preview place exist in the base layer.

- [X] T006 [US3] Add the container environment, subnet and security rules of each
  preview place in `infra/base/previews.tf` and `infra/base/network.tf` with
  `infra/base/tests/previews.tftest.hcl` (FR-007).
  Check: the tests compare the complete list of outgoing rules with
  `data-model.md`, with and without own DNS servers. Two places get two environments and
  subnets; a stage without previews gets none of these parts.
- [X] T007 [US3] Add the two identities of each place, the sign-in from GitHub and the
  permissions to `infra/base/previews.tf` and its test; add `copy = "preview-1"` to
  `infra/app/tests/app.tftest.hcl` (FR-006, FR-008).
  Check: the test compares the complete list of permissions with `data-model.md` and
  fails if one is added. The app layer uses only the parts of its place.

## Phase 3: User Story 1 - An architect prepares Azure (P1)

**Goal**: One guide is enough to prepare the stages.

- [X] T008 [US1] Add `docs/azure.md` with the flowchart and its row in the
  documentation table of `README.md`, and one pointer in `docs/setup.md` (FR-001,
  FR-011).
  Check by hand: the guide starts the request to the platform team with the table of
  subnets per stage from `data-model.md`, followed by at most ten rows for the rest. It
  has the three kinds of networks, the consequences of fewer subnets (FR-013), the
  command for the narrow network role, the entries for Dependabot, how to turn Azure on,
  the cost, and one section with everything that is untested. It says how to remove
  Azure, including the links to the guide in `README.md` and `docs/setup.md`. All links
  work, and the diagram renders on GitHub.

## Phase 4: User Story 4 - A repository without Azure notices nothing (P1)

- [X] T009 [US4] Add the list for infrastructure to `REVIEW.md` and the entry under
  *Unreleased* in `CHANGELOG.md` (FR-012, FR-011).
  Check by hand: without `infra/`, `docs/azure.md` and `azure-check.yml`, the tests in
  `tooling/tests` still pass. `azure-check.yml` is the only new workflow and starts only
  for `infra/**`, not for a change to itself. This pull request can't show the missing run, because GitHub
  compares all its files; name the first one after the merge as the proof in the pull
  request.

## Order

T001 → T002 → T003 → T004 → T006 → T007 → T008 → T009. T005 can be done at any time
after T001.
