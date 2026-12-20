# Advisory classification and measurement model

These are descriptive records for advice and retrospective analysis. They
are not check evidence, validation results or authority to change CI.

## Draft classification

| Field | Meaning and invariant |
| --- | --- |
| Repository | Repository identity used to bind the PR. Missing or conflicting identity makes the advice unavailable. |
| Pull request | Positive PR number; advice belongs to this PR only. |
| Draft state | Live draft state read for the same PR head. A ready PR receives no draft-focused suggestion. Missing state is unavailable. |
| Base and head | Immutable commit IDs used to derive the complete changed-path set. A changed or unreadable base/head invalidates classification. |
| Changed paths | Complete path set for the change, including both sides of renames. Empty, partial or ambiguous input never qualifies for focused advice. |
| Change status | Trusted status for each changed path, such as modification or deletion. Missing, unknown or mixed status never qualifies. |
| Old/new file modes | Trusted old and new modes for the sole changed file. Focused advice requires an ordinary regular file before and after with unchanged permissions. |
| Mapping revision | Reviewed, fixed mapping revision. Initially the only entry is `tooling/repo/actions_latency.py`; other paths are not inferred from directory or name similarity. |
| Advice | `focused-suggestion`, `full-coverage`, `not-a-draft` or `unavailable`. This is display-only and never a check result. |
| Reason | Stable explanation such as `sole-mapped-path`, `unknown-path`, `mixed-change`, `shared-or-policy-path`, `incomplete-input` or `not-a-draft`. |

A `focused-suggestion` is possible only when the live PR is a draft, both
revisions and the complete path list are available, and the change contains
only the single mapped regular-file modification. Every other case returns
full-coverage advice or unavailable advice. No record contains a command to
execute.

## Retrospective sample

| Field | Meaning and invariant |
| --- | --- |
| Sample window | Fixed inclusive creation-time window `2026-11-20` through `2026-12-20`; record the collection timestamp. |
| Candidate PRs | Exact IDs returned by the repository's draft-PR search in that window. Record all candidates, not only eligible ones. |
| Eligibility | Whether a candidate's complete historical diff satisfies the single mapping. Missing history is unknown, not eligible. |
| Included/excluded reason | Safe reason for counting or excluding each candidate; never omit a candidate because it has no timing data. |
| Observation completeness | Whether PR state, changed paths, workflow attempts and timing fields are available. Missing fields remain explicitly unavailable. |
| Outcome | Counts for total, eligible, ineligible and unknown candidates. Zero is a valid result. |

## Attempt timing observation

| Field | Meaning and invariant |
| --- | --- |
| PR and target | Candidate PR number, head and tested tree, plus the workflow event and attempt. Never combine different targets. |
| Run and attempt | Actual workflow run ID and attempt number; include retries as distinct observations. |
| Queue delay | For attempt 1, `run_started_at - created_at` when both exist. For retries, unavailable unless an independently verified attempt-specific origin exists. A missing timestamp or origin is unavailable, not zero. |
| Elapsed execution time | `completed_at - run_started_at`. It excludes queue delay and is separate from runner time. |
| Job runner time | Sum of actual job intervals for jobs that acquired a runner. Parallel jobs may make the sum exceed elapsed time. |
| Outcome | Successful, failed, cancelled, skipped, pending or unavailable as observed. A cancellation retains observed runner consumption. |
| Comparable pair | Two actual runs with the same target/input and applicable work, one per tier. No estimate or simulation qualifies. |

The current base has no trusted focused execution. Therefore sample timing
may describe actual observed jobs, but it cannot establish a focused-versus-
full speedup without a comparable measured pair.
