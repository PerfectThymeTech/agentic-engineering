# Completion comparison contract

The deliverable is a reproducible Markdown audit in [research](../research.md),
not a new command, webhook or recurring report.

## Inputs

- Name the policy revision, evidence source and cutoff. Keep the two observed
  windows separate. Record missing coverage and links to supporting records
  without copying raw events, logs, comments or credentials.
- For each [workload](../data-model.md) run the unmodified control, then
  suppress only one candidate's notifications. Include whole `check_run`,
  each named `workflow_run` source and proposed narrower filters. Repeat
  any proposed combination together. Keep independent events, upstream
  runs, workload denominator and simulated clock fixed.
- Exercise both ordinary overlap and a sole useful signal. Remove or cancel
  the proposed substitute on **both** sides of a separate paired replay.
  Do not inject a timely scheduled run or manual action to hide lost work.

## Required output

1. **Observed**: window, producer or unknown, workflow/event, evidence
   of downstream actions, available counts and gaps. Do not attribute a
   particular app or upstream workflow solely from the event family.
2. **Projected**: per case, mode and candidate, give control, variant and
   signed savings (control minus variant) for creations, workflow executions
   with a started job, runner starts, runner time, skips, cancellations,
   sweep API calls, missed actions and duplicate dispatches. Identify
   discovery, writers, waiters and recovery separately from unchanged
   upstream and induced downstream work. Report raw totals and rates per
   identical workload with denominators. Count simulated requests at the
   GitHub boundary, including pages and retries; state scope. Identify
   modeled waits separately from full execution. Unobserved costs are unknown.
3. **Timing**: report matched action delays, worst extra delay, median and
   nearest-rank p95 with valid/eligible sample counts. Report queue delay
   separately. List any misses, late, stale, duplicate or unauthorized
   effects by obligation. Never average away an individual failure.
4. **Decision**: per source, retain, filter before allocation, or prevent
   creation. Name the predicate, native support, affected actions, timely
   substitute or proof of irrelevance, fallback, uncovered work and avoided
   creations and starts. A job filter saves zero creations. A non-delivered
   or already excluded event offers no incremental saving at that stage.

## Acceptance

Reject any candidate that violates [SC-002 or SC-003](../spec.md#measurable-outcomes),
depends on uncertain coverage, or saves neither a creation nor a start.
Require the same result for the proposed integrated policy. Unknown live
savings are acceptable with documented event coverage and demonstrated
replay savings; unknown safety is not. If none qualify, retain the workflow
and name each missing producer, PR/revision binding and required consumer
for #205. Include manual recovery and rollback in either outcome.
