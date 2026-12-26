# Discovery evidence and comparison rules

## Records

- **Fixture set** (`Fixture.pages`, `Fixture.expected`, `Fixture.digest`):
  Canonical synthetic pages for one repository and head,
  expected outputs `[]`, `[7]`, `[7, 9]`, and a SHA-256 digest of the
  ordered inputs and expectations. Include closed, fork, unrelated and
  duplicate entries. Both labels run all cases in the same order.
- **Request** (`Request.identity`, `Request.slots`): Repository, workflow path, event (`workflow_dispatch`),
  run ID (dispatch identity), attempt number, branch, full commit SHA and
  UTC run creation. One request expects exactly two job slots. Preserve
  missing slots with a reason, not an invented job ID.
- **Job** (`Job.identity`, `Job.times`, `Job.outcome`, `Job.probe`):
  Key `(repository, run ID, attempt, job ID)`, requested label,
  job link, head SHA, UTC creation/start/completion, conclusion, compatibility
  checks, tool versions, read success and elapsed time, fixture digest and
  actual lists. Unknown facts are null with reasons. Never retain the read
  response. States: requested → running → terminal, or unavailable/unknown.
- **Window** (`Window.start`, `Window.end`): Predeclared UTC `[start, end)` containing the request creation
  and both eligibility times. Windows must not overlap. Keep all requested
  samples, not just favorable intervals or successful jobs.

## Validation and timing

1. Reject malformed records, duplicate IDs, mixed repositories or revisions,
   wrong workflow/event and overlapping windows. Group by request and
   attempt, never across attempts. Flag incomplete, repeated, out-of-window
   or extra jobs; a rerun cannot count as a fresh request or erase a failure.
2. A comparable pair needs one successful job per label at the expected
   SHA, identical inputs, expected outputs and successful compatibility
   checks. Distinguish different tool versions from an actual failed check.
   Flag uneven label counts and eligibility times crossing a window boundary
   as skew. Show the within-pair eligibility offset, not start-time differences
   as a reason to discard long waits.
3. For these independent jobs, eligibility is job creation, not run creation.
   Report creation-to-start as estimated pickup. For fixture records with a
   known prerequisite use the later of creation and prerequisite completion
   for eligibility; report eligibility minus creation as dependency wait.
   Execution is completion minus start, including the separately identified
   permission check. Reject missing, reversed or ambiguous timing for the
   affected metric and exclude that pair from decision evidence. Never
   substitute zero. A real zero pickup is valid.
4. Count failed and timed-out jobs over all successful, failed and timed-out
   jobs for that label and window, even if timings are excluded. Show
   numerator, denominator, missing, cancelled, skipped and unknown counts
   separately; an empty denominator gives `N/A`. A nonzero unknown count
   or unresolved exclusion prevents a positive recommendation.

## Decision

Use the same complete pairs for both labels' timing distributions in each
window. Sort durations; median is the middle value or mean of the two middle
values. P95 is rank `ceil(0.95 × n)` starting at one. Empty samples give
`N/A`. Round for display only.

Require at least two non-overlapping windows and at least 20 comparable
pairs **in each**. For every window let `B` be baseline median pickup in
seconds and `S` slim median pickup. Require `B > 0`, `B − S ≥ 2`,
`10 × (B − S) ≥ B`, slim p95 pickup ≤ baseline p95 pickup and slim
failure rate ≤ baseline failure rate. Do not substitute execution gains.
Any parity or compatibility failure, missing evidence, skew that invalidates
pairing or unmet threshold means retain `ubuntu-latest`. Explain insufficient
evidence separately from observed regressions. Only live, verified records
can support a real recommendation; simulated examples are illustrative.
