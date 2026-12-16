# Research: fewer queued sweeps

## Which events can be removed?

**Decision:** Exclude synthetic merge-queue branch completions from the
`workflow_run` subscription. Reject `merge_group` completions as a backstop,
synthetic queue checks with positive branch evidence, and closed-PR comments
at the job boundary. Keep external checks with incomplete PR lists, failed
checks, human comments on open PRs and the three existing named completions.

**Rationale:** [CI](../../.github/workflows/ci.yml) and
[SDD gates](../../.github/workflows/sdd-gates.yml) both run on merge groups
whose combined revision is not the PR head. The repository already reserves
`gh-readonly-queue/**` in [SDD conflicts](../../.github/workflows/sdd-conflicts.yml).
[GitHub's trigger filters](https://docs.github.com/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run)
can prevent creation by source branch; `if` only skips jobs. The two public
examples in the spec were `check_run` and `workflow_run` respectively. A
no-match lookup does not establish that the same event class is always noise.

**Alternatives:** Dropping all CI completions loses an independent later
chance to observe a pause or recover a missed request after the one-minute
grace period. Replacing individual checks with whole-suite completions can
leave unrelated pending checks blocking the only timely signal. A command
allowlist would drop ordinary activity that reveals a held review. An empty
PR list is not evidence that no PR shares the commit. No expansion to
`pull_request_target`, new agent triggers or changes to application checks.

## Where does coalescing belong?

**Decision:** Use non-cancelling workflow concurrency for interchangeable
activity, partitioned by exact revision for completions, PR for eligible
comments and a separate scheduled scan group. Isolate every other run by
run ID. All writers use the same per-PR job group with `queue: max`. Keep
supersession of the separate read-only review wait only.

**Rationale:** [Concurrency groups](https://docs.github.com/actions/using-jobs/using-concurrency)
normally replace pending work. A handoff has stricter authority than a
general recheck and a manual or waiting run cannot initiate recovery waits.
A single pending writer could therefore discard a different obligation.
[Larger queues](https://github.blog/changelog/2026-05-07-github-actions-concurrency-groups-now-allow-larger-queues/)
allow 100 pending jobs per group; do not rely on start order or mix policies
on the writer group. Narrow activity groups bound routine work upstream.
The platform can still cancel excess jobs at saturation; manual, activity
and scheduled recovery remain necessary. There is no unlimited delivery
guarantee during platform outages or saturation.

**Alternatives:** A global key blocks unrelated PRs. Per-run keys alone do
not deduplicate. An association list of length one cannot prove no other
open head shares the revision. A revision lock alone would permit conflicting
writes across revisions. Separate writer groups for different trigger types
would break mutual exclusion. Cancelling a running sweep risks partial writes.

**Validation constraint:** The repository's pinned actionlint v1.7.12
rejects `queue: max` in a minimal job (`unexpected key "queue" for
"concurrency" section`). Compiled agent workflows already use this syntax.
Use the [path-specific configuration](https://github.com/rhysd/actionlint/blob/v1.7.12/docs/config.md)
only for that exact diagnostic in the sweep and test the location, value,
group and cancellation policy independently. No broad exclusion, CI
workflow edit or linter replacement.

## Which waits are avoidable?

**Decision:** Preserve read-only polling when a completion signal is not
reliable. Short-circuit a provably finished recovery review, closed or
ineligible review, and disabled or repeated continuation attempt. Order
continuation reads to observe shutdown during verification before sleeping.
Preserve the separate dispatch-visibility hold and the final timeout sweep.

**Rationale:** [Held review events](../../docs/setup.md#copilot-code-reviews-and-the-triage-sweep)
can start no job. `needs_waiter` already knows the missing review request's
time. Pass it to the dispatched wait to handle a review that landed between
discovery and run creation. The native request lacks this proof; keep its
creation floor. A previous review or stale timeline cannot discharge a newer
request. [Paused-session tests](../../tooling/tests/test_continuation_wait.py)
require recovery without later events. An active session can finish during
comment reads. Waiting another interval in that case is unnecessary.

**Alternatives:** Increasing intervals does not release the runner and
violates the 20-second decision. Cron, dynamic workflow display names, and
session start revisions are not reliable completion signals. Removing the
visibility hold permits a second triage dispatch while the first is unlisted.

## Parallel changes

**Decision:** Design against the pinned baseline. Preserve live comment
reads for the pending grouped-decision work and one matrix of verified PRs
for the pending CI-recovery work. Neither is installed here. If those
changes land, reconcile their gates against both routes: a downstream
consumer of `needs.resolve.outputs.prs` alone would miss direct PRs. Do not
enable recovery, change its environment or bypass its separate lock.
