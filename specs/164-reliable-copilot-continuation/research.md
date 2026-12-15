# Research: recovering the final activity check

## What failed

[Issue #164](https://github.com/PerfectThymeTech/agentic-engineering/issues/164)
records the two anonymized timelines. The last two sweeps saw an active
run. `auto_continue.decide` correctly deferred, but `triage_sweep.main`
arranged no recheck. The workflow names only CI, SDD gates and SDD review
triage for completion; Actions checks are filtered. The
[schedule](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
can be delayed or dropped. This is a handoff race, not a CI failure.

## Decision: start from a visible pause, not an inferred event

Public [run 49519783311](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49519783311)
was `dynamic`, path `dynamic/copilot-swe-agent/copilot`, name
`Addressing comment on PR #162`, starting SHA `7a0e29e`. Its associated
[PR](https://github.com/PerfectThymeTech/agentic-engineering/pull/162/commits)
advanced to `dd8e635` during the session. This confirms that a static agent
name and matching only the current head are unsafe assumptions.
[GitHub's workflow_run contract](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run)
documents workflow chaining, not guaranteed delivery for this dynamic
Copilot task. Neither observation proves that a completion event fires.
Use the existing branch run lookup and exact agent path. No broad new
completion trigger, project-specific CI allowlist or more frequent cron.

## Decision: dispatch a separate waiter and return to the sweep

[GitHub documents explicit dispatch](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)
as an exception to suppression of events created by `GITHUB_TOKEN`.
Use it both ways on the default branch. The return dispatch gets fresh
workflow settings even when opt-in changed during the wait. Bind it to a
PR and immutable handoff; never dispatch a repository-wide retry.

[Concurrency](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency)
serializes a group but can leave a pending duplicate. Check named waiter
history including finished runs since the session started, and recheck
ownership inside the waiter. Only one wait consumes the budget. Retain
normal per-PR serialization for writes; no sleeping under it. Polling
stops at the human-selected five minutes, not five minutes per event.
Queueing, missing metadata or an unavailable API can still delay recovery;
leave ordinary sweeps and manual resumption in place.

## Decision: check trusted requests as well as sessions

An automatic marker already identifies the session it follows. A trusted
manual `@copilot continue` posted after the current session started can
precede visibility of its replacement. Check for it before scheduling and
again before writing, without counting it toward the cap. Ignore unrelated
text, quoted examples, earlier commands and untrusted users. The comment
API has no atomic check-and-create against a human posting concurrently:
serialize automated writers and make the last observable state decisive;
do not promise atomic exclusion of a human action after the final read.
