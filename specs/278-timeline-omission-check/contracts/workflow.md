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

## Trusted entry point (FR-010, open as Q13)

The job condition and the script's checks above are code from the
dispatched ref. They keep the *reviewed* definition from running on another
ref or attempt, but a changed copy on another ref can drop them, and a
checkout pin is part of the same definition ([research R9](../research.md#r9-trusted-entry-point)).
This contract doesn't claim a trusted entry point until Q13 is answered:

- **If the result is bound through GitHub's run record**: a result counts
  only when GitHub's record of the run (run page or
  `GET /repos/{owner}/{repo}/actions/runs/{run_id}`), not the job's output,
  shows path `.github/workflows/timeline-omission-check.yml`, event
  `workflow_dispatch`, the default branch, head SHA equal to the
  authorization's `revision`, and attempt 1. The maintainer checks this
  before reading the result. The documentation states that other code can
  still run with a read-only job token, and that such runs don't count.
- **If the feature is blocked**: the workflow isn't changed further and
  isn't dispatched, and the ledger records the blocker.
