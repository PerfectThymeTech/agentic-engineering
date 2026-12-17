# Data model: Actions latency

All identities are scoped to one repository. Parse zoned instants as UTC.
Select original run creation or request trigger in `[start, end)` and keep
linked observations through `observed_at` inclusive. Mark each later-window
observation as spillover without moving the originating work. Never truncate
durations at the window end. Missing origins go in unattributed coverage.

## Field constraints

- `Window.start`, `Window.end`, `Window.observed_at`: UTC instants with
  start < end ≤ observation. `Window.repo` is one owner/repository slug.
- `Run.id`, `Run.workflow_id`, `Attempt.number`, `Job.id`: positive integers
  when present. `Run.created_at`, `Attempt.created_at`, `Job.created_at`,
  `Job.started_at`, `Job.completed_at` are independently evidenced instants.
- `Event.kind`, `Action.kind`, `Action.final`, `Coverage.complete`: use the
  [contract's enumerations and booleans](contracts/report.md#evidence).
  `Event.id`, `Action.id`, `Action.obligation` are nonempty scoped identifiers.
  `Action.trigger_id` must resolve to `Event.id` for the same PR and kind
  of trigger. `Event.at` and `Action.at` are sourced instants.

## Runs and jobs (FR-001–005)

| Record | Identity | Observations |
| --- | --- | --- |
| Run | run ID | workflow ID (path fallback), event, created time, status, conclusion |
| Attempt | run ID + attempt number | attempt origin if available, state, job coverage |
| Job | attempt + job ID | name, creation, actual start, finish, state, runner, timed steps |

Count created runs once, including held runs with no jobs. Group attempts
by workflow, event, job and attempt number. Distinguish waiters by the
specific wait path, never use display titles as workflow keys. Normalize
only the known sweep PR-number suffix for job comparisons. Keep individual
job IDs. Never merge missing identities by name.

Separate explicit holds, skips, cancellations and outstanding work at both
applicable levels. Queued jobs have not executed; running jobs count as
started but lack final execution time. Exclude skipped jobs and unallocated
cancellations even with placeholder timestamps. Require a start with runner
or executed-step evidence. If cancellation timing relative to pickup cannot
be established, mark unknown, not zero. Count a started cancellation as
both started and cancelled, using a verified end if available.

Measure creation delay from the corresponding creation instant (original
run for first attempt, explicit attempt creation for retries) to job creation,
pickup from job creation to actual start, execution from start to finish.
Union verified wait spans within each job; reject spans outside execution.
Waiting is a subset, not an addition or an estimate of idle CPU. Sum job
execution only as runner-seconds, never as elapsed wall time.

## Requests and actions (FR-006–007)

Key a request by PR, kind and source review or paused session ID. Require
eligibility evidence (e.g. a review with a triage-eligible thread or a
verified relay identifying an eligible pause). Track separately:

| Trigger | Initiation | Subsequent result |
| --- | --- | --- |
| Submitted review | Linked dispatch timestamp | First published triage outcome for that review |
| Eligible session end | Linked continuation comment creation | Linked next session start |

Measure both endpoints from the trigger, independently. A timestamped
dispatch receipt or directly linked dispatched run creation (label the
observed boundary) is not a workflow start. Require an explicit review
association, not just PR and time. Resolve replies to original threads and
review IDs. Check the Actions bot and last gh-aw footer for triage, and
verify the relay author's write access and `after` identity for continuation.
Do not infer session boundaries from branch activity or a run's last update.

Deduplicate identical deliveries by ID before ordering. Use the earliest
verified action per endpoint. Distinct expected thread replies or different
stages are not duplicates. Count extra distinct actions for the same
single obligation only. Count actionable results and no-ops on explicit
evidence, never on run success. An explicit final unfulfilled record for
that obligation alone proves a miss. Conflicts are ambiguous; otherwise a
known pending request stays outstanding and insufficient evidence is unknown.

## Comparisons (FR-008–010)

Keep sample provenance and gaps per metric. Missing endpoint → incomplete;
unreadable or absent source → unavailable; conflicting identity, reversed
times or multiple plausible links → ambiguous. Omit only affected samples.
Equal endpoints count as zero. For sorted seconds use ordinary median and
one-based rank `ceil(0.95 × n)` for p95. Empty samples have neither.

Count distinct push IDs, submitted review IDs and first evidenced task
completions (feature + task ID, unchecked to checked with dated revision)
by their own event times. Divide each of runs, started jobs and runner-seconds
by each positive, fully covered denominator. Retain counts but suppress
unsupported rates when numerator or denominator is partial. Flag mismatched
groups, coverage, spillover and workload differences before interpreting deltas.
