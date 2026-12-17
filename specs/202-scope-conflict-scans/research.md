# Decisions for #202

## Discover from both ends, publish from fresh state

**Decision.** Use two independent, paginated [list pull requests](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests)
queries, `head=owner:branch` and `base=branch`. Union by PR number. Only a
full run uses the unfiltered open list. Revalidate exact membership locally.

**Why.** Combining both filters would miss PRs matching only one direction.
A commit lookup conflates branches at the same revision and misses changed
bases. Listing everything then filtering would still scale with unrelated PRs.
`tooling/ci/notify.py` already paginates with `gh api --paginate --slurp`;
its shared `gh_list` also treats absent output as empty. Require a real page
sequence for conflict reads without changing other commands' defaults.

**Decision.** Retain the existing trusted comment marker and recipient helpers.
Recheck the live PR after looking up recipients and prior notices. Fail an
incomplete scan with manual instructions rather than scheduling another run.

**Why.** In `cmd_conflict`, a read failure can currently continue to a zero
exit and an unsettled result can print “no conflict”. An unverified post
must not be retried blindly. The next run checks history first. GitHub has
no atomic compare-and-comment operation: serialization protects cooperating
writers, not a branch changing after the last read.

## Replace only equivalent work

**Decision.** Use complementary native [push filters](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#filter-pattern-cheat-sheet).
Only simple lowercase alphanumeric branches (`[a-z0-9]+`, including `main`)
use a thin [same-commit caller](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations).
It holds a per-ref workflow group until both jobs finish. Other names, including
`Main`, slashes and punctuation, bypass replacement. The optimization does
not determine scope: compare the real ref to the payload default exactly.

**Why.** Actions [string comparisons](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions#operators)
and [concurrency groups](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
ignore case. A group for every raw ref could collapse `Fix` and `fix`.
Grouping by SHA loses signals when two branches share a commit. Computing a
ref digest in an extra job would already have spent a runner. A single
replaceable repository group is safe only while every run scans everything.

**Decision.** Keep one shared conflict writer group with `queue: max` and no
active cancellation. Keep freshness independent. The repository already
uses this queue in `sdd-triage-sweep.yml`; its path-specific actionlint
compatibility rule does not cover `sdd-conflicts.yml`.

**Why.** Per-branch writers race on head/base and full scans. Per-PR matrix
jobs add allocations and a discovery boundary. A shared writer costs queue
time, but both discovery and publication see current data in one allocation.
GitHub allows 100 pending jobs, not unlimited delivery. A cancellation at
capacity, old workflow version, or absent push event needs explicit full
recovery; do not count a cancelled job as a successful scan.

## Measure allocations, not just cancellations

**Decision.** Use a deterministic replay like `tooling/tests/test_sweep_replay.py`
with separate before/after accounting. Pin the old behavior to `d071f5d`.
Three default pushes at seconds 0, 30 and 60, a 20-second conflict job and
a 90-second harness job with independent runners give a testable prediction:
three conflict starts and two harness starts before, two of each after.
The middle pending workflow is replaced, not the running jobs. Expect three
workflow creations in each case. Keep the conflicts eligible through the
final check and report the latency cost of waiting.

**T009 correction.** That prediction applies to a digit-only default such
as `2026`, not `main`. An Actions equality match cannot distinguish `main`
from `Main` at admission. Use a run-specific group for ambiguous matches;
using the folded role alone could replace full work with a branch scan.
Within the caller's lowercase alphanumeric filter, prefixing `1` before
[numeric comparison](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions#operators)
prevents a hexadecimal prefix, and excluding `e` prevents exponents. Only
digits can then pass. Replay both defaults with identical push times and
runner availability, and report the extra cost on `main` separately.

**Why.** #202's 26 cancellations in 34 runs do not prove savings. The old
group already collapses many bursts. Separate mixed and distinct-branch
workloads may start more jobs. Use #201's run/job/attempt distinctions when
available. Predictions are not measurements; record observed results in
ledger history or here during implementation.
