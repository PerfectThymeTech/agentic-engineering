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

## Default-branch verification (pending)

Local tests exercise the script from its `PR` and `HEAD_SHA` inputs; they do
not verify which events GitHub delivers or how the workflow maps them to
those inputs. The maintainer still needs to decide where to run the live
check. Record the Actions and review links, event type, target PR and SHA, and
timestamps for the following checks:

- Compare the Copilot completion, review submission, sweep, and triage
  dispatch. Include a case where completion precedes review visibility, and
  record whether a qualifying event with an untriaged thread dispatches once
  within five minutes (FR-001, FR-007, SC-001).
- Confirm PR activity selects only the event's PR, and head-commit events act
  only on matching open PRs from this repository that are not drafts. Check
  that follow-up activity caused by triage does not dispatch it again
  (FR-002, FR-004, FR-005).
- Record the sweep job's runner duration for a qualifying event on a PR with
  no untriaged Copilot threads; confirm no triage dispatch and less than one
  minute of runner time (SC-004).

## Rollout check (post-merge)

T000, SC-001, and SC-004 need live events on the default branch, so they are
verified after merge, not before: confirm that a Copilot review's
`Running Copilot Code Review` completion (or `CI`/`SDD gates`) starts a sweep
that dispatches triage within 5 minutes, and that a no-work sweep finishes in
under one minute. Adjust the `workflow_run` list if not.

## Rollout result and amendment (2026-12-08, #53, #56)

- The `Running Copilot Code Review` completion does start sweeps, but GitHub
  holds them (`action_required`, triggering actor `Copilot`). The first live
  dispatch came from `CI` completing one second after the review.
- `pull_request_target` runs end as `startup_failure`: GitHub's default policy
  blocks the event on public repositories since 2026-12-02.
- A Copilot review request (`pull_request` `review_requested`) is not held.
  The ruleset's requests are attributed to the pull request's author: checked
  on a throwaway pull request for becoming ready, a push by a person, and a
  push with `GITHUB_TOKEN` (#56), and seen on Copilot's own pull request #40.

Decision (maintainer, #56): drop `pull_request_target` and the
`Running Copilot Code Review` trigger; on a Copilot review request, wait up to
10 minutes for the review and sweep the pull request as soon as it lands.
