# Research: what can the report prove?

## Run and job boundaries

**Decision:** Use the [Actions runs](https://docs.github.com/en/rest/actions/workflow-runs)
and [attempt jobs](https://docs.github.com/en/rest/actions/workflow-jobs)
read endpoints. Keep the original run for window membership, not as a
replacement for a retry's missing timing origin. Check every attempt.

**Rationale:** In [run 49931511257](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49931511257),
job 153906559146 was created at 23:44:41 UTC, started at 23:58:20 and
finished at 23:58:29 on December 16: 819 seconds to pickup and 9 running.
Skipped job 153906561047 also had start and finish timestamps, but no runner
or executed steps. This is a boundary example, not a performance target.

**Alternatives:** Latest-attempt listings lose retries. Workflow start hides
second-stage queues. The configured review timeout is not observed waiting;
use the executed [review wait step](../../.github/workflows/sdd-triage-sweep.yml#L176)
and label its elapsed time as including polling. A mixed dispatch step
cannot establish how much of it was spent waiting.

## Independent handoff evidence

**Decision:** Match on source identities, not proximity. Use the original
review thread and [trusted triage reply rule](../../tooling/ci/triage_sweep.py#L289)
for publication. A directly referenced dispatch can establish initiation
independently. The [continuation relay](../../tooling/ci/auto_continue.py#L259)
names the preceding run, not the next session. Require separately linked
session timestamps. Keep unavailable links visible in live reports.

**Rationale:** A [held trigger](../../.github/workflows/sdd-triage-sweep.yml#L1)
may have no jobs and a later dispatch may serve several threads. A timeout
or missing reply is not an explicit final record of nonfulfillment.

**Alternatives:** Reject title/time matching, `updated_at` as session end,
or the next branch run as proof of continuation. Do not scrape logs or
introduce instrumentation. Allow a small, optional set of source-referenced
GitHub observations when direct history is incomplete; identify these
separately rather than treating them as verified by the live collector.

## Collection and comparison

**Decision:** Follow the [read-only Python CLI](../../tooling/repo/doctor.py)
and existing `gh api` conventions. Use explicit GET pages with deduplication,
coverage checks and bounded requests. Replay the same reduction offline.

**Rationale:** The [events feed](https://docs.github.com/en/rest/activity/events)
is limited and can lag. Reviews, pushes and task transitions require distinct
source identities and coverage for the window. Show gaps rather than
extrapolating rates from a partial feed.

**Alternatives:** Run counts cannot stand in for pushes. Current checked
boxes do not date completion. A scheduled collector or database adds writes
and operational dependencies. Keep #195's distinction between zero, missing
and conflicting endpoints without importing code from that branch.
