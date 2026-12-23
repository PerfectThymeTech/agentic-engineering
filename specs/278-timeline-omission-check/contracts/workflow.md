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
