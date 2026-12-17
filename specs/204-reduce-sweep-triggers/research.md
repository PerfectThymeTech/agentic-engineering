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

**Pre-change control (2026-12-17):** The [sweep on main at 9ec4833](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L59-L130),
its Python helper and the replay are unchanged at the approved `0bcc8e9`.
This records configured behavior, not live variable values or deliveries.

| Stage | Existing policy |
| --- | --- |
| Before creation | `check_run.completed`; `workflow_run.completed` for CI, SDD gates and SDD review triage except `gh-readonly-queue/**`. Also `pull_request.review_requested`, `issue_comment.created`, `workflow_dispatch` and the 15-minute schedule (UTC minutes 8, 23, 38, 53). |
| [Job admission](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L184-L201) | Require `AGENTIC_WORKFLOWS=on`, no cancellation and a head SHA for completions. Exclude `merge_group` workflow runs, `github-actions` checks and checks on `gh-readonly-queue/` branches. Missing app or branch alone does not exclude a check. These skips prevent no creations. |
| Pending work | Eligible completions share a head key across producers. Open PR comments from users group by PR; schedules have their own group. Other runs have unique keys. Pending replacement does not cancel a running job or undo creation. |
| [PR work](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L226-L359) | Empty or failed discovery cannot authorize a writer. Successful review waits, human PR comments and numbered dispatches have direct routes. Serialize writers per PR without replacement. Optional `SDD_AUTO_FIX_CI=on` recovery requires a successful sweep on the default branch and excludes review requests, waits and handoffs. |

The table below lists possible work. In [#56](https://github.com/PerfectThymeTech/agentic-engineering/issues/56),
Copilot-triggered runs were held without jobs and a CI completion recovered
triage. Neither that older observation nor the blocked `pull_request_target`
route establishes a timely replacement in either #204 window.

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

**Synthetic control:** `python3 -m unittest tooling.tests.test_sweep_replay -v`
passed all 10 tests at the pinned policy. Use the [#172 replay's `current` row](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/tooling/tests/test_sweep_replay.py#L253-L373),
not its historical `c698dfee` baseline. Per complete fixture:

| Measure | Control |
| --- | --- |
| Workflow creations | 47: 30 sweeps, 9 upstream runs, 6 triages, 2 continuation waits |
| Sweep-family starts | 36: 11 lookups, 21 PR checks, 2 review waits, 2 continuation waits |
| Redundant executions | 1 repeated observation, not a duplicate dispatch |
| Modeled time held | 320 s: 80 review, 210 shutdown, 30 dispatch visibility; not full runner time or action latency |
| Nine effects, each once | Six triages (PR 14 decision A and new review, 15 decision B, 17 new head, 19 early and 20 delayed review), PR 16 notice, PR 21 relay 3 and PR 22 relay 8 |

Full runner time, API calls and live savings are unknown. The historical
comparison measures earlier changes, not a reduction attributable to #204.

**Rationale:** The original replay appends shutdowns outside its trigger
filter and doesn't count optional recovery. Replaying only its bursts
could conceal a missed relay. Apply candidate admission to the events that
start rechecks as well, without suppressing independent targeted returns.
Do not infer API traffic from job totals or count the measurement tool's
own requests as sweep traffic. Prefer the existing offline harness to
experimental live suppression, which could lose real work.

## Coordinate before shipping

**Open proposals, not in the control:** Both change the same per-PR writer
and replay tests without changing subscriptions. Neither was enabled or
executed for this comparison.

- [#185 at 6a5a4f5](https://github.com/PerfectThymeTech/agentic-engineering/blob/6a5a4f573c38b4b11d43e230abef0ba6258851de/.github/workflows/sdd-triage-sweep.yml#L341-L355)
  adds independent review and required-check coordination on the default
  branch outside handoffs only when `AGENTIC_WORKFLOWS` and `SDD_SPEC_FINDINGS`
  are both `on`. With findings off, ordinary sweep eligibility remains.
  Gate completions cover ready, push and label changes; explicit reviewer
  and triage finish dispatches cover bot activity, not all those changes.
  Check active and inactive paths with optional CI recovery both off and on.
- [#225 at ae0784c](https://github.com/PerfectThymeTech/agentic-engineering/blob/ae0784c1fdbe4ecd6082495708a9b3fb6d4da9ad/.github/workflows/sdd-triage-sweep.yml#L342-L362)
  adds draft-readiness reconciliation for both completion families, comments,
  schedule and dispatch on a matching trusted default-branch checkout.
  Review waits, recovered request timestamps and handoffs cannot replace it.
  Recheck both proposals against the integration revision before filtering.

**Rationale:** A change justified only by the inactive path could silently
drop an independent review. Retain a signal if the active path cannot be
verified. Do not copy #185 policy, require a later #205 handoff, introduce
new polling or use the schedule as a latency guarantee.
