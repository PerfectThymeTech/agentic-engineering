# Completion audit: design evidence

## Separate deliveries from work

**Decision:** Start with the [two observed windows](spec.md#feature-specification-reduce-redundant-sdd-sweep-triggers)
and [#201 measurement rules](../201-measure-actions-latency/contracts/report.md).
Record only sourced counts. The issue gives 74/85 and 339/418 creations
from completions, not the identity of each producing app or workflow, calls,
runner starts or savings. Those details are unknown without linked records.

**Rationale:** A single trigger can expose several unrelated actions.
Conversely a skipped workflow can have zero starts. The windows have different
workloads and are not a before/after comparison. Reject both extrapolating
the percentages and inferring causation from nearby timestamps.

## Map the current subscriptions

**Decision:** Pin the starting read to [the sweep on main at 9ec4833](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L59-L129).
Recheck it before implementation. This is a map of *possible* work, not
proof of any historical outcome or final removal decision.

| Source | Why it can matter | Substitute to test and where it can fail |
| --- | --- | --- |
| External `check_run` | A failed or successful check may be the only activity after a pause or missed review request. | A same-head CI or gates completion may have already run or never arrive. An empty PR list does not prove no matches. |
| GitHub Actions or unknown check producer | GitHub suppresses some deliveries; the workflow also guards against Actions checks at admission. Missing producer information is not a positive match. | Do not credit existing exclusions as savings or assume a corresponding workflow completion. |
| CI `workflow_run` | A push may expose new work; both failure and a clean result can change a recovery incident. | Gates or external checks may precede the definitive result or be absent. |
| SDD gates `workflow_run` | Ready, reopen, push or decision activity can expose a missing waiter, pending notice or stale gate. | A comment, CI or review request may be absent, held, conflicted or for another head. |
| SDD review triage `workflow_run` | A writer may have deferred a new human decision while triage was active. | The decision's own event or gates run can arrive before that lock clears. Bot-triggered follow-ups are not guaranteed. |

**Rationale:** GitHub documents [check activities and recursion exclusions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#check_run)
and [workflow names, branches and completion regardless of conclusion](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).
`check_run` already selects `completed`; it has no native app or PR-list
filter. `workflow_run` already limits names and ignores queue branches.
Reject treating a proposed app guard as prevention of workflow creation.
Do not assume GitHub delivers every potential event, including chained runs.

All admitted completions can prompt discovery for **every** matching open
same-repository head, not just a suggested PR. See [resolution](../../tooling/ci/triage_sweep.py#L587-L604)
and [operator guidance](../../docs/setup.md#copilot-code-reviews-and-the-triage-sweep).
Check triage, reply and index changes, gate refresh, waiters, continuation,
notices and optional CI reconciliation for each source. A review wait or
targeted handoff does not carry all these rights. A once-idle result,
manual run or best-effort schedule is not a timely substitute.

## Compare real policy on synthetic timelines

**Decision:** Build on the [#172 replay](../../tooling/tests/test_sweep_replay.py#L253-L338)
and existing mocks. The current side at the planning revision yields 47
framework creations including 30 sweeps, 36 sweep-family jobs and nine
effects (six triages, one notice, two relays). This is a synthetic control,
**not** a #204 saving. Its historical `c698dfee` side predates #172.

**Rationale:** The original replay appends shutdowns outside its trigger
filter and doesn't count optional recovery. Replaying only its bursts
could conceal a missed relay. Apply candidate admission to the events that
start rechecks as well, without suppressing independent targeted returns.
Do not infer API traffic from job totals or count the measurement tool's
own requests as sweep traffic. Prefer the existing offline harness to
experimental live suppression, which could lose real work.

## Coordinate before shipping

**Decision:** Treat [#185 at 3d9dd9e](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d9dd9e79137457c6ee076ef26521e4061edbf5a/.github/workflows/sdd-triage-sweep.yml#L340-L357)
as a proposed compatibility constraint, not current main. Check its inactive
path and the additional opt-in review coordination on the default branch,
including gate completions and explicit finish dispatches. Test both with
and without optional CI recovery. Reconfirm the effective contract on the
integration revision; label modeled paths as such.

**Rationale:** A change justified only by the inactive path could silently
drop an independent review. Retain a signal if the active path cannot be
verified. Do not copy #185 policy, require a later #205 handoff, introduce
new polling or use the schedule as a latency guarantee.
