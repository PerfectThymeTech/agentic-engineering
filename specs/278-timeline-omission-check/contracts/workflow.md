# Contract: workflow

`.github/workflows/timeline-omission-check.yml`

- **Trigger**: `workflow_dispatch` only, with one required string input,
  `authorization`.
- **Permissions**: `actions: read`, `contents: read`, `issues: read` and
  `pull-requests: read`, and nothing else. The workflow sets no
  workflow-level write permissions.
- **Job condition**: `github.ref == format('refs/heads/{0}',
  github.event.repository.default_branch)` and `github.run_attempt == 1`. The
  script checks both again and stops with a fixed reason.
- **Limits**: `timeout-minutes: 5`. A concurrency group of
  `timeline-omission-check` with `cancel-in-progress: false`.
- **Steps**:
  1. Checkout, pinned to a full SHA with `# vX.Y.Z` and
     `persist-credentials: false`.
  2. `python3 tooling/ci/timeline_omission.py`, with env `GH_TOKEN:
     ${{ github.token }}`, `AUTHORIZATION: ${{ inputs.authorization }}`,
     `SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}`, and the default
     `GITHUB_*` variables.
- **Effects**: none. No writes, artifacts, caches, labels, comments or
  dispatches.

## Trusted entry point (FR-010, Q13: B): blocked

The job condition and the script's checks above are code from the
dispatched ref. They keep the *reviewed* definition from running on another
ref or attempt, but a changed copy on another ref can drop them, and a
checkout pin is part of the same definition ([research R9](../research.md#r9-trusted-entry-point)).
No trusted entry point can be established within FR-011, so this contract
claims none, and the hosted run is blocked:

- The workflow file stays as approved in design `0a034d8`; no further
  change is made to it.
- Nobody dispatches it, and no run's result counts.
- The ledger records the blocker, and `docs/timeline-omission-check.md` states
  it before the steps to authorize and start the run.
- Lifting the block is a separate human decision outside this feature.
