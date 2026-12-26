# Completion audit: design evidence

**Decision: retain the current subscriptions and guards.** Each tested
reduction can lose timely work. No event was removed or replaced, so #204
avoids **zero workflow creations and zero runner starts**. That is the
change from shipping no filter, not an estimate of how many live runs are
redundant. See [matched projections](#matched-projections-not-observed-savings)
and [missing handoffs](#missing-handoffs-for-205).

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

**Attribution limits:** No downstream action in either window can be attributed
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

## Matched projections, not observed savings

Run `python3 -m unittest tooling.tests.test_sweep_replay.CandidateMatrixTest -v`
at the [control](#map-the-current-subscriptions). `FILTERS` tests each
predicate **alone**. The test prints the 12 distinct rows below and checks
that all five candidates at each stage reproduce them (60 pairs). No
combination is proposed: each candidate already loses work on its own.

| Stage | Suppress only this notification | Possible substitute |
| --- | --- | --- |
| Native | All `check_run.completed` | CI completion |
| Native | CI, SDD gates, SDD review triage (three separate workflow name removals) | External check |
| Native | Extend `workflow_run.branches-ignore` to `feature/**` (CI witness) | External check |
| Job | Check with no PR hints; specific external app; unknown app; successful check (four separate guards) | CI completion |
| Job | Successful workflow completion (CI witness) | External check |

The job predicates have no corresponding native completion filter. They
skip discovery before allocation, not creation. Neither queue exclusions
nor an already skipped `github-actions` check offers another start to save.
Unknown app metadata stays unknown; it is **not** evidence of Actions origin.

### Workload and measurement boundary

Two ordinary same-repository PRs (#14 and #17) share a head. Held reviews
need triage at seconds 1 and 2 respectively. Successful upstream results
41 and 42, attempt 1, remain at seconds 2 and 12 on both sides. The first
notification has empty PR hints. The second arrives at 12, is absent, or
is cancelled before discovery on **both** sides. Cutoff: second 80. No
external queue delay, cron or manual intervention. Each run finishes before
the next delivery; the separate burst tests cover pending replacement.

- Each execution starts one lookup (two pages) and two parallel writers.
  Recovery on adds two `recover` starts after the writers; these non-Copilot
  branches fail the CI eligibility check without a write. No waiter starts.
  A skipped lookup counts once, not once per downstream job that never ran.
- Assume one runner-second per started job plus the modeled visibility
  wait. The first effective sweep induces two separate triage dispatches;
  each holds its writer for five seconds. A later read sees them and adds
  neither a dispatch nor a wait. Downstream triage runs and both unchanged
  upstream results are outside sweep totals. Their allocations are unknown.
- Count mocked GitHub requests: two discovery pages, one dispatch listing
  per writer, plus six per dispatch (snapshot, competing runs, live head,
  dispatch and two visibility polls). Recovery reads each PR once. Review
  history and permissions are fixture inputs. These are scoped requests,
  **not** all production API calls. The separate retry test counts a failed
  poll plus two pages as three calls. Full live costs remain unknown.

### Cost per matched workload

Each cell is **control → variant (control − variant)**. `N` is the original
number of delivered notifications, including cancellations, never the number
left after filtering. Starts, modeled runner-seconds and requests show
**recovery off / on**; the other columns apply to both modes. “Lost” below
means the substitute was either absent or cancelled.

| Stage · substitute | N | Creations | Executions | Starts | Runner-s | Requests | Lookup skips | Cancellations | Misses |
| --- | ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| Native · delivered | 2 | 2→1 (+1) | 2→1 (+1) | 6/10→3/5 (+3/5) | 16/20→13/15 (+3/5) | 20/24→16/18 (+4/6) | 0→0 (0) | 0→0 (0) | 0→0 (0) |
| Native · absent | 1 | 1→0 (+1) | 1→0 (+1) | 3/5→0 (+3/5) | 13/15→0 (+13/15) | 16/18→0 (+16/18) | 0→0 (0) | 0→0 (0) | 0→2 (−2) |
| Native · cancelled | 2 | 2→1 (+1) | 1→0 (+1) | 3/5→0 (+3/5) | 13/15→0 (+13/15) | 16/18→0 (+16/18) | 0→0 (0) | 1→1 (0) | 0→2 (−2) |
| Job · delivered | 2 | 2→2 (0) | 2→1 (+1) | 6/10→3/5 (+3/5) | 16/20→13/15 (+3/5) | 20/24→16/18 (+4/6) | 0→1 (−1) | 0→0 (0) | 0→0 (0) |
| Job · absent | 1 | 1→1 (0) | 1→0 (+1) | 3/5→0 (+3/5) | 13/15→0 (+13/15) | 16/18→0 (+16/18) | 0→1 (−1) | 0→0 (0) | 0→2 (−2) |
| Job · cancelled | 2 | 2→2 (0) | 1→0 (+1) | 3/5→0 (+3/5) | 13/15→0 (+13/15) | 16/18→0 (+16/18) | 0→1 (−1) | 1→1 (0) | 0→2 (−2) |

Per-delivery rates are the same rows divided by `N` (printed for all three
columns of each comparison). With overlap, native removal saves **0.5**
creations per delivery versus **0** for a job guard. Both save 0.5 executions,
1.5/2.5 starts, 1.5/2.5 runner-seconds and 2/3 requests per delivery. With
cancellation the apparent saving rises to 6.5/7.5 runner-seconds and 8/9
requests per delivery **because one action per delivery is lost**. Absent
rows are already per delivery. Duplicate dispatches, stale and unauthorized
writes: 0→0 (0) throughout. Visibility hold: 10→10 s (0) with overlap,
10→0 s (+10) with a lost substitute; included in runner time.

### Per-action safety

| Trace, either mode | Valid / eligible | Delay #14, #17 | Median / nearest-rank p95 | Worst extra |
| --- | --- | --- | --- | --- |
| Control | 2/2 | 3 s, 2 s | 2.5 s / 3 s | reference |
| Substitute delivered | 2/2 | 13 s, 12 s | 12.5 s / 13 s | +10 s |
| Substitute lost | 0/2 | both held reviews missed | unavailable | unavailable |

Both unbounded actions pass with overlap, not with loss. Separate
boundary cases accept +60 s and reject +61 s, even with a better median.
For fixed limits, losing the first applicable CI observation at or after
20 minutes from request or two hours from start fails even if another
notification arrives just five seconds later. No grace or new clock applies.
These counterexamples rule out the tested predicates, not every conceivable
future reduction. Do not extrapolate them to either observed window.

## Integrated result

Rechecked `main` at `9ec4833` (#208). The [workflow](../../.github/workflows/sdd-triage-sweep.yml)
and [helper](../../tooling/ci/triage_sweep.py) are unchanged. The
[offline suite](../../tooling/tests/test_sweep_replay.py) compares the
workflow's subscriptions and concurrency keys with the frozen control.
For external and unknown apps and the three named workflows, across three
substitute states and recovery off/on, all **30** comparisons match the
control rows above: **60/60** valid actions, median 2.5 s, p95 3 s, worst
extra 0 s. Every cost delta is zero, with no missed, duplicate, late or
wrong-target dispatch. This is a synthetic equality check, not a live trial.
The historical fixture still produces six triages, one notice and two relays.

Additional safety cases are separate from the cost rows:

- After a missed conflict-era request, the recovered waiter checks within
  20 s and makes the final check at 600 s. A review one second later needs
  another observation. A held review event is not a dispatched triage.
- Suppressing the post-lock observation strands a trusted inline reply
  or both items of a grouped reply. Untrusted replies do not authorize
  writes. A resolved escalation without a decision still needs the index
  and gate check; a changed head prevents the stale gate rerun.
- Suppressing both early signals leaves no shutdown waiter in either race.
  With coverage each relays once within 60 s of shutdown, never before it.
  A duplicate does not renew the five-minute limit. Manual takeover,
  changed revision, human stop or opt-out prevents the relay.
- With CI enabled, an otherwise eligible failure needs a retry and a clean
  result can close a tracked incident. With CI disabled or opted out there
  is no recovery write. Neither setting replaces the review writer.

Compared the writer again with [#185 at 9a09dde](https://github.com/PerfectThymeTech/agentic-engineering/blob/9a09ddee16bae50fe2e3ea776a36aad6f6fe0157/.github/workflows/sdd-triage-sweep.yml#L341-L355)
and [#225 at 6482f07](https://github.com/PerfectThymeTech/agentic-engineering/blob/6482f0722bf6baf78af34ab26eeec7e1f3233560/.github/workflows/sdd-triage-sweep.yml#L343-L364).
Both still use the same subscriptions. The #185 projection checks access
to the writer with coordination off/on crossed with CI off/on. It does
not execute either open proposal. With findings inactive, ordinary recovery
still matters; with findings active, losing the only completion can also
lose coordination. A wait or continuation handoff cannot replace #225's
ordinary default-branch readiness check. Revalidate after integration.

## Missing handoffs for #205

The following are coverage gaps for [#205](https://github.com/PerfectThymeTech/agentic-engineering/issues/205),
not new dispatches. For every row, bind repository, **each** open
same-repository PR and live head SHA. Revalidate before writing under the
existing PR lock. Neither a shared SHA, a PR hint nor a green conclusion
identifies a unique action. Preserve discovery for ambiguous or missing
associations and recovery after lost, cancelled or uncertain delivery.

| Producer and decision | What a replacement would have to deliver and verify |
| --- | --- |
| External or unidentified `check_run`: retain completed checks | Check ID and head must reach every matching PR. Reconcile outstanding review request/submission IDs, trusted decisions and eligible pauses even without PR hints. No app-specific equivalent is established. |
| Known `github-actions` check: retain existing job exclusion | No incremental start to save. No native app filter; do not widen the exclusion to unknown apps. Platform-suppressed events provide no coverage. |
| CI `workflow_run`: retain | Bind workflow/run, attempt and tested revision to the current PR head. Reach the incident consumer for both retry and verified closure at the original observation deadlines, plus the writer for unrelated pending work. |
| SDD gates `workflow_run`: retain | Ready, push, reopen or label changes need a current-head observation for the review waiter, stale-gate refresh, human notice and opt-in independent review/required-check coordination. A prior comment or reviewer finish does not establish this. |
| SDD review triage `workflow_run`: retain | After the active round releases the writer, re-read outstanding inline comment IDs and grouped response/item IDs, update the index and revisit unresolved gates. An earlier reply event or suppressed bot completion cannot prove the work ran. |

Across all four admitted sources, a pause also needs a verified observation
of the exact agent session and revision, followed by one eligible recheck
after shutdown. A held review needs an independently observed submission;
do not confuse a gate rerun with an independent review. Require evidence
of the consumer's effect, not just a dispatch receipt, before retiring a
signal. No new queue, polling, permissions or settings are needed here.

**Fallback and rollback:** Later activity and the existing 15-minute sweep
remain best effort, not deadline guarantees. If a due action is missing,
check the [sweep result and active writer](../../docs/setup.md#reading-sweep-results).
For a targeted recheck, run **SDD triage sweep** on the default branch
with the PR number, `wait` off and internal inputs blank. Do not cancel
the writer or bypass a human stop. No workflow rollback is needed for #204.
