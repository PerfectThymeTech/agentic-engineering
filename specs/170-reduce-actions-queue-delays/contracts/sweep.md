# Sweep routing and timing contract

## Admission

Keep `AGENTIC_WORKFLOWS=on` mandatory. Use distinct workflow concurrency
namespaces with `cancel-in-progress: false`. A workflow group can replace
only its one pending, reconstructable evaluation. Invalid or filtered events
never share an eligible group. Never depend on queue order.

| Input | Pre-allocation treatment | Scope |
| --- | --- | --- |
| Completed CI, SDD gates or SDD review triage | Ignore `gh-readonly-queue/**` at trigger; skip merge-group results; group other completions by source head | Paginate matching open same-repository PRs, including draft continuation candidates |
| Completed external check | Skip Actions checks and positively identified synthetic queue checks; share the same revision group as equivalent workflow completions | Same discovery even for empty or partial PR associations |
| Created issue comment | Only a human on an open PR; group eligible comments by PR | Direct; read all current decisions, including unrelated intervening threads |
| Schedule | Independent scan group | All open same-repository PRs |
| Review requested | Same-repository, ready Copilot requests only; isolate from activity | After successful read-only wait, direct PR even on timeout |
| Manual invocation | Isolate from activity | Direct positive canonical PR, or explicit all-PR scan if empty without wait or handoff |
| Recovery wait | Isolate; require PR, `wait=true`, no handoff | Optional `requested_at` from the latest observed request, verified before use; direct after wait |
| Continuation recheck | Isolate; positive PR, exact lowercase 64-hex digest, no wait | Direct; only the original handoff may authorize continuation |

Retain accepted noncanonical single-PR forms through the normalizing resolver
where necessary. Never evaluate user text as a matrix expression. Bad scope,
absent completion SHA, failed or cancelled lookup, ineligible or cancelled
wait and an empty result cannot become a broad sweep. Report invalid inputs.
The discovery job is read-only; all routes share one default-branch checkout
and existing `sdd-triage-sweep-pr-<number>` writer lock. Use `queue: max`
only there and never cancel active publication. Preserve `fail-fast: false`.

## Publication and handoffs

- Activity and schedule alone may initiate new waits. Recheck current PR,
  authorization, lock, review state and head before effects. Preserve
  existing opt-outs, blocked users, marker trust, failed retry limits,
  stale-gates refresh and visibility checks for a newly dispatched run ID.
- Keep native request waits separate from recovery waits. A recovery wait
  is scoped by PR and observed request time, never by PR alone. No recovery
  input may cancel a native wait or a different request's wait. Distinguish
  recovery runs by request time when checking which missing requests are
  covered. Preserve recognition of legacy wait names.
- A recovery timestamp is a hint, not authority. Only an exact match to
  the latest trusted request and its corresponding review, corroborated
  by the live PR showing no outstanding Copilot request, may satisfy the
  wait early. Retain the run-creation floor on uncertain evidence and never
  count a demonstrably superseded recovery as a waiter for a new request.
  Keep the existing review-only job read-only. Charge
  reads and sleeps to 600 seconds and begin successive checks within 20
  seconds under normal service. Keep the final sweep on timeout.
- Continuation waits stay off the writer lock, on the default branch,
  without relay authority. Verify earliest ownership, the live paused head,
  all dynamic branch sessions and trusted comments. Check completion after
  potentially slow comment reads, including the first poll. Keep the
  five-minute deadline and 30-second maximum interval. A fresh locked sweep
  alone may relay. Preserve the cap, progress, no-start notice and manual
  takeover checks and both [shutdown timelines](../../164-reliable-copilot-continuation/spec.md).

## Measurement

Freeze a synthetic trace against `c698dfee9a6dab21ffaab96c85bb2c00ad5dd575`.
Count workflows created including skipped and replaced runs; count runner
jobs actually admitted, not matrix entries skipped; sum waiting seconds
separately for review, shutdown and visibility. Count dispatch attempts,
notices, trusted decisions, and starts by distinct effect identity. Compare
to an explicit expected effect list; a missed effect fails even if cheaper.

For the 75% proposal count redundant sweep executions (runs allocating a
resolver or sweep for repeated identical state without a new obligation),
not every no-op. Count necessary negative probes separately. For the 50%
proposal count all framework workflows created in the trace, including
unchanged upstream and follow-up runs. Show both raw denominators, the
absolute differences and percentages relative to baseline. Do not extrapolate
from an illustrative mix to live queue latency, cost or production volume.
