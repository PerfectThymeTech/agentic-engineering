# Research: which event does a Copilot review produce?

Source: workflow runs of this repository (GitHub Actions API, 2026-12-07).

- Copilot's `pull_request_review` and `pull_request_review_comment` events start
  `SDD review triage` and `SDD gates` runs that end as `action_required` or
  `failure` with no usable jobs. They cannot start triage.
- Each Copilot code review also appears as a workflow run named
  `Running Copilot Code Review` (event `dynamic`, actor `Copilot`) that
  completes with `success`.

Decision: add `Running Copilot Code Review` to the `workflow_run` list, so its
completion starts a sweep for the head commit. Whether GitHub delivers
`workflow_run` for this dynamic workflow is unverified; T000 checks it on the
first live Copilot review and, if it doesn't fire, the `check_run` trigger and
`CI`/`SDD gates` completion remain, and `docs/setup.md` documents the gap.
