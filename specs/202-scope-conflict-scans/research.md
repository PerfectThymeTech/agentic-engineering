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

## Current scope after analysis pass 6

The human's [scope decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804796579)
keeps targeted head/base discovery in #202 with one direct, non-replacing
route, full/manual reconciliation, independent freshness, exact notices,
active writers and manual recovery. Report job costs and burst regressions.
Pending-run replacement and the runner-allocation target are deferred to
#220; SC-005 is not claimed as met or waived and does not gate #202. No trial,
activation or implementation approval is implied.

The following analysis records the earlier replacement proposal and its
feasibility evidence for the separate #220 discussion. It is not a design
requirement or validation gate for #202.

## Historical option: bounded replacement eligibility

The earlier answer to analysis pass 3 kept GitHub-native operation,
allows pending replacement only for a bounded set with provably safe exact
ref identity and role, and requires all other refs to remain scannable via a
non-replacing path. Branch creation is unrestricted. Replay actual `main`
and `copilot/*` pushes separately, including collisions and default-role
changes, and disclose regressions. Synthetic-only evidence or fewer API
reads cannot establish job-start savings.

**Documented behavior.** GitHub's [workflow concurrency documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
states that default `queue: single` replaces an existing pending workflow or
job, `queue: max` permits up to 100 pending items, and concurrency group names
are case-insensitive. Workflow-level concurrency can hold an entire workflow
run; job-level concurrency can protect an individual publisher. The current
design's `queue: max` protects pending conflict and freshness jobs but cannot
coalesce them.

**Evidence limitation.** GitHub's [branch-filter documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#filter-pattern-cheat-sheet)
defines glob pattern syntax and exact-name examples, but does not state
whether matching is case-sensitive. The [context availability table](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability)
permits `github`, `inputs` and `vars` at workflow-level concurrency, not job
outputs. GitHub [expression operators](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions#operators)
compare strings case-insensitively and use loose coercion for mismatched
types. Therefore a job step cannot establish a case-sensitive route or exact
role before workflow-level pending replacement.

**Earlier candidate boundary, never approved.** Candidate admission is the existing
`[a-z0-9]+` set plus single-segment lowercase `copilot/[a-z0-9-]+` refs.
This only becomes eligible if a live GitHub event proves that uppercase
case-variants do not enter the replaceable workflow. Require consistent event
metadata and isolate any ref that is equal or case-fold-equal to the
configured default; do not use numeric coercion to infer its role. All other
refs use the direct non-replacing scan, with no restriction on branch
creation or scanning. Keep conflict and freshness job queues independent
and do not cancel active writers.

**Known trade-off.** A default `main` event is not eligible because its role
cannot be distinguished safely from a case-only default change before the
workflow-level queue acts. The proposal therefore cannot claim fewer starts
for the actual repeated `main` workload. A lowercase
`copilot/<slug>` ref that is not default or case-fold-equivalent is a
candidate for replacement, but both filter case behavior and actual savings
remain unmeasured. If the route cannot be proven case-sensitive, no refs
qualify. Default-role changes must move the same ref between non-replacing
and replacement paths without allowing old pending work to replace full
coverage.

The existing review discussion also cautions that one example with an active
run and one pending run can start two jobs under both baseline and candidate
policies ([SC-005 finding](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#discussion_r4960093739)).
Therefore tests must use the actual push/job timing distributions and cannot
assume that pending replacement alone proves fewer starts.

**Alternatives and disposition.**

| Alternative | Why it does not currently satisfy all constraints |
| --- | --- |
| Per-ref workflow-level replacement for all refs | Case-folding can drop a distinct branch's sole event or a full scan. |
| Shared replaceable group | A surviving run would need full reconciliation to cover every replaced ref; this violates FR-002's scoped lookup requirement and can increase reads. |
| Job-level `queue: max` | Preserves pending signals up to capacity, but does not replace redundant pending jobs for eligible refs. |
| Add a durable, case-sensitive event queue or external coordinator | Could preserve distinct refs while coalescing, but violates GitHub Actions-only/no-new-service-or-credential constraints and needs separate approval. |
| Restrict branch creation or scanning to the eligible subset | Explicitly rejected by the maintainer; only replacement eligibility may be bounded. |
| Count API-read savings as runner savings | Rejected; SC-005 measures started jobs. |

**Historical pass 4 decision.** [A/A](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7803725313)
retained this candidate for evaluation only. The later analysis pass 6 scope
decision supersedes it for #202; no pre-merge trial is authorized here.

## Pass 4 replay inputs

These are historical traces retained to report job costs and regressions,
not evidence that #202 meets a runner-savings target.

Use attempt 1 of these push runs on 2026-12-17. Offsets are from workflow
creation (UTC), not runner pickup. Preserve both traces, including cancellations.

| Ref | UTC | Offset | Actions run | Conflict / freshness job IDs |
| --- | --- | --- | --- | --- |
| `main` | 10:32:35 | 0 s | [50032420651](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50032420651) | 154233335826 / 154233335562 |
| `main` | 10:34:20 | 105 s | [50032734471](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50032734471) | 154234409925 / 154234409441 |
| `copilot/feature-sdd-conflict-scans` | 10:44:57 | 0 s | [50034607834](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50034607834) | 154240857950 / 154240860007 |
| `copilot/feature-sdd-conflict-scans` | 10:46:35 | 98 s | [50034898895](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50034898895) | 154241853832 / 154241856508 |
| `copilot/feature-sdd-conflict-scans` | 10:47:37 | 160 s | [50035081100](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50035081100) | 154242480783 / 154242483402 |

The `main` pair has three confirmed starts; the PR trace has two and three
freshness skips. Each has one cancelled conflict job with `started_at` but
no runner or steps in the response. Allocation is unknown for those jobs.
The PR runs used the current design, **not** `d071f5d`. Neither series
records unused runner capacity. Equal labels or similar pickup times do
not establish matched availability.

## T010 direct-route replay

T006’s check for fewer redundant starts reflects the earlier acceptance
criteria. The [human scope split](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804796579)
deferred that target and pending replacement to #220. T010 reports job
costs and regressions under the revised FR-008, not proof of SC-005.

The recorded offsets above are replayed with identical initially idle,
independent FIFO runners, 20-second conflict jobs, 90-second freshness jobs,
15-second push settling, and fixture PR states and revisions. PR states and
SHAs are simulated, not recovered from those live runs. The baseline uses
the `d071f5d` single-pending-job behavior; the candidate queues up to 100
pending jobs without replacement. Totals are modeled, not measurements of
live runner allocations. Reads count fixture API requests, including
candidate revalidation; they are not production observations.

| Workload | Workflows before → after | Started conflict + freshness jobs before → after | Replacements before → after | Skips before → after | Reads before → after | Notices before → after | Notice delays before → after |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Recorded `main` 0/105 s | 2 → 2 | 2+2 → 2+2 | 0 → 0 | 0 → 0 | 21 → 23 | 2 → 2 | 20,20 → 20,20 s |
| Recorded `copilot/*` 0/98/160 s | 3 → 3 | 3+0 → 3+0 | 0 → 0 | 3 → 3 | 9 → 15 | 3 → 3 | 20,20,20 → 20,20,20 s |
| Synthetic `main` 0/30/60 s | 3 → 3 | 3+2 → 3+3 | 1 → 0 | 0 → 0 | 26 → 35 | 2 → 2 | 20,20 → 20,20 s |
| Synthetic `copilot/*` 0/1/2 s | 3 → 3 | 2+0 → 3+0 | 1 → 0 | 3 → 3 | 6 → 13 | 1 → 1 | 18 → 18 s |
| Synthetic distinct branches 0/16/17 s | 3 → 3 | 2+0 → 3+0 | 1 → 0 | 3 → 3 | 8 → 12 | 2 → 2 | 20,24 → 20,24 s |

Delays use the modeled eligibility event for the notified head. The mixed
fixture gives 52 → 42 reads and 10 → 10 starts. A full push and a manual
dispatch independently recover missed notices and freshness reminders; a
modeled 101-pending overflow needs a subsequent full scan. Case collisions,
changing default roles and shared moving heads are covered by replay
assertions. These results neither establish live savings nor satisfy the
deferred SC-005 target. Queue and recovery timing under real GitHub Actions
remains observationally unverified.

## Historical pass 5 scheduling comparison

[A/B](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804114347)
separates a reproducible scheduling comparison from live observations.
The existing replay's `baseline` and `schedule` functions reproduce the
first two columns of starts: neither trace uses replacement on this branch.
The bounded caller column is a **prediction**, not a candidate run.
Use the offsets above, initially idle independent conflict and freshness
runners, FIFO admission, and the [replay durations](../../tooling/tests/test_conflict_replay.py)
of 20 s and 90 s respectively. Drain each trace. Compare `d071f5d`'s single
pending job per group with non-replacing jobs, then the hypothetical
single-pending caller assuming the lowercase feature ref qualifies.

| Recorded offsets (s) | Baseline starts | Replacement off | Bounded caller | Why |
| --- | ---: | ---: | ---: | --- |
| `main` 0, 105 | 4 | 4 | 4 | Both jobs finish before the second push. Full scans are never eligible. |
| `copilot/feature-sdd-conflict-scans` 0, 98, 160 | 3 | 3 | 3 | Conflict jobs finish at 20, 118, 180; no freshness job holds the caller. |

The `main` tie here does not erase the [staggered regression](gates.md)
(5 → 6 starts). With only one eligible branch, a burst during an active
scan also leaves just the latest pending scan under **both** single-slot
policies. Moving the slot does not create a reason to skip a baseline
start. Holding a runner asleep to widen the window spends runner time and
delays notices; checking for supersession in a job already costs a start.
Neither is proposed. No beneficial native schedule has been demonstrated.

### Live observations, not an experiment

Attempt 1 job records linked above, in trace order (conflict first within
each run). Queue delay here is job `created_at` to `started_at`, not a
measurement of spare capacity. Runner time sums `started_at` to `completed_at`
for confirmed assignments with executed steps, not billable minutes.

| Trace | Workflows | Confirmed starts | Skips | Unknown cancellations | Known runner seconds | Known queue delays (s) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `main` | 2 | 3 | 0 | 1 | 27 + 40 + 31 = 98 | 235, 254, 242 |
| `copilot/feature-sdd-conflict-scans` | 3 | 2 | 3 | 1 | 20 + 21 = 41 | 135, 112 |

These are different refs and revisions, **not** before/after arms. The
job records lack API request counts and correlated notice timestamps;
reads and notification latency are unknown, not zero. Do not subtract
these rows, infer what caused cancellations or claim a live saving.

## Historical design and replay evidence

The currently implemented routing and shared writer queue are a regression
reference, not the `d071f5d` baseline. The earlier deterministic replay
shows the existing behavior and its regressions; it does not establish a safe
Option 1 design or live GitHub scheduler savings.

### Earlier replacement decision

Only simple lowercase alphanumeric branches used a thin same-commit caller.
The default-branch role was isolated when string comparison could be
ambiguous, and `queue: max` protected conflict and freshness jobs. This
preserved branch coverage but produced extra starts on repeated `main` and
`copilot/*` pushes. This policy is retained as current code, not recommended
as the resolution to SC-005.

## Historical allocation evidence (not a #202 acceptance gate)

**Previous measurement method (not sufficient for the new decision).** The
existing deterministic replay pins the old behavior to `d071f5d` and reports
workflow creations, started jobs, replacements, skips, API reads, notices
and delay. Its staggered main workload uses pushes at 0/30/60 seconds, a
20-second conflict job and a 90-second freshness job. Its results are
historical simulation, not live queue validation.

**Prior T009 correction.** The previous numeric-role guard protected
case-only default changes for the restricted simple-name caller, but it does
not solve case-folded collisions in arbitrary `copilot/*` refs. Its results
remain useful regression evidence, not proof that the new SC-005 workload
passes.

**Observed sample, not a matched baseline.** On 2026-12-17, `main` runs
50032420651 and 50032734471 were both triggered by `github-merge-queue[bot]`;
the first had two successful jobs with runner IDs, while the second had a
successful freshness job and a cancelled conflict job with no runner ID in
the returned record. These are merge-queue pushes, not direct maintainer
pushes. For `copilot/feature-sdd-conflict-scans`, 50028373364 had one
successful conflict job with a runner ID; 50030826599 and 50032910689 had
cancelled conflict jobs without runner IDs in the returned records. The
records do not provide matched runner-availability windows or candidate
behavior, so they cannot prove SC-005 savings or classification of every
cancelled job as a pre-start cancellation.
