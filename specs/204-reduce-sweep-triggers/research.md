# Completion audit: design evidence

## Observed sweep creations, not savings

[Issue #204](https://github.com/PerfectThymeTech/agentic-engineering/issues/204)
supplies both event splits. [Issue #201](https://github.com/PerfectThymeTech/agentic-engineering/issues/201)
supplies the first window and identifies 85 sweeps **including waiters** out
of 213 repository runs. Use the sweep workflow, not a display title or the
repository total, as the denominator. Other = all sweeps minus completions.

| Original creation window (UTC, 2026) | `check_run` | `workflow_run` | Completions / sweeps | Other |
| --- | ---: | ---: | ---: | ---: |
| Dec 16 22:17:20 – Dec 17 00:17:20 | 34 | 40 | 74 / 85 | 11 |
| Dec 17 09:00 – 11:30 | 125 | 214 | 339 / 418 | 79 |

Apply [#201's coverage rules](../201-measure-actions-latency/data-model.md):
count a run ID once in `[start, end)`, keep attempts and later jobs with
that run and count only evidenced starts. The issues do not supply complete
run, job, event or action records through a common observation cutoff.
Neither split gives per-producer counts, matching PR heads, whole-window
executions, allocations, runner time, API calls, misses, duplicates or action
latencies. These are **unknown**, not zero. The windows are not matched.

**Linked evidence in the first window.** [Sweep 49931511257](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49931511257)
was created at 23:26:30 UTC by `workflow_run` (workflow ID 442420569,
attempt 1). [Discovery](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49931511257/job/153906559146)
ran for 9 s and the [PR #194 writer](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49931511257/job/153914128713)
for 10 s. Review wait and CI recovery skipped. That is **one creation,
one execution, two starts and 19 runner-seconds**, not four starts. The
writer ran, but success proves neither a dispatch nor a no-op. Its run
metadata identifies neither the upstream workflow nor the triggering PR SHA.
Do not add this example to the issue totals. Likewise #201's 684 s median
pickup and 7 s median execution describe only 13 jobs from ten successful
ordinary sweeps, not either event family.

## Map the current subscriptions

**Pre-change control (2026-12-17):** The [sweep on main at 9ec4833](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L59-L130),
its Python helper and the replay are unchanged at the approved `0bcc8e9`.
The workflow file matches [#172](https://github.com/PerfectThymeTech/agentic-engineering/commit/5bd9a4ff2000ecc21c43d5ffb35f31d4c5676bba),
which preceded both windows. Do not credit existing exclusions as new savings.
This records configured behavior, not live variable values or deliveries.

| Stage | Existing policy |
| --- | --- |
| Before creation | `check_run.completed`; `workflow_run.completed` for CI, SDD gates and SDD review triage except `gh-readonly-queue/**`. Also `pull_request.review_requested`, `issue_comment.created`, `workflow_dispatch` and the 15-minute schedule (UTC minutes 8, 23, 38, 53). |
| [Job admission](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L184-L201) | Require `AGENTIC_WORKFLOWS=on`, no cancellation and a head SHA for completions. Exclude `merge_group` workflow runs, `github-actions` checks and checks on `gh-readonly-queue/` branches. Missing app or branch alone does not exclude a check. These skips prevent no creations. |
| Pending work | Eligible completions share a head key across producers. Open PR comments from users group by PR; schedules have their own group. Other runs have unique keys. Pending replacement does not cancel a running job or undo creation. |
| [PR work](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ec4833ce9b12bfc29df7a6343f999a784c06e1e/.github/workflows/sdd-triage-sweep.yml#L226-L359) | Empty or failed discovery cannot authorize a writer. Successful review waits, human PR comments and numbered dispatches have direct routes. Serialize writers per PR without replacement. Optional `SDD_AUTO_FIX_CI=on` recovery requires a successful sweep on the default branch and excludes review requests, waits and handoffs. |

**Attribution decision:** Retain the existing policy for each source pending
matched replays. No downstream action in either window can be attributed
to a particular producer from the supplied counts. The examples below name
work that can become eligible, not observed frequencies. An earlier check
cannot cover a review or decision that only becomes visible afterwards.

| Completion source | Possible consumer and evidence gap | Alternative and why it may fail |
| --- | --- | --- |
| External `check_run` | Success or failure can uncover a missed review request, late thread or paused agent. No app or check ID breakdown. | CI or gates may finish earlier or never run. Empty PR hints do not exclude matching heads. |
| GitHub Actions `check_run` | No discovery for a known `github-actions` slug. Platform suppression and job skips cannot be separated from aggregate counts. | Only named workflow completions are subscribed; no one-to-one delivery guarantee. Keep the existing guard. |
| Unknown `check_run` producer | Missing app data does not identify Actions. A delivered check with a valid head can still prompt all eligible work. | Without producer and revision linkage, no corresponding workflow completion is established. |
| CI `workflow_run` | A push can prompt triage or continuation. Optional recovery needs definitive failure **and** clean incident closure. The linked writer above cannot be assigned to CI. | Gates or an external check may precede the final CI result or be absent. |
| SDD gates `workflow_run` | Ready, reopen, push or decision activity can expose a missing waiter, notice or stale gate. No linked gate run IDs. | A comment, CI or review request may be missing, held, conflicted or for another head. |
| SDD review triage `workflow_run` | Once active triage ends, a deferred human decision or index update may be actionable. No linked finish receipts. | The reply or gates event can precede lock release. Sweep-dispatched triage with `GITHUB_TOKEN` cannot be assumed to emit another completion. |

**Known effect outside both samples:** [#56](https://github.com/PerfectThymeTech/agentic-engineering/issues/56)
attributes [a triage dispatch](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/47938627729)
to CI completion after a Copilot review whose own runs were held without
jobs. That observed ordering is not a guarantee. The blocked
`pull_request_target` route is not a substitute either.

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

**Measurement check only:** The [offline #201 fixture](quickstart.md)
gave 12 starts and 116 runner-seconds over four pushes versus 6 and 58
over two. Both normalize to 3 starts and 29 runner-seconds per push.
The retry stays with its original run; unavailable intervals remain unknown.
Neither these synthetic rates nor the observed creation shares measure #204 savings.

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
