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

## Option 1 review: GitHub-native queue feasibility

The maintainer selected Option 1 on PR #211 and directed that SC-005 and
FR-008 remain unchanged. The requested workloads are repeated pushes to the
actual default (`main`) and to `copilot/*`, each compared with the
`d071f5d` baseline under identical runner availability. A digit-only default
or fewer API reads is not a substitute.

**Documented behavior.** GitHub's [workflow concurrency documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
states that default `queue: single` replaces an existing pending workflow or
job, `queue: max` permits up to 100 pending items, and concurrency group names
are case-insensitive. Workflow-level concurrency can hold an entire workflow
run; job-level concurrency can protect an individual publisher. The current
design's `queue: max` protects pending conflict and freshness jobs but cannot
coalesce them.

**Candidate, not approved.** Put a replaceable concurrency group on each
workflow run, keyed by its ref and held until all required jobs complete.
This could reduce starts on a repeated `main` burst (where the conflict and
freshness jobs both hold the run) and on a repeated `copilot/*` burst (where
the scoped conflict job holds it). Keep the existing shared conflict-writer
lock to serialize publication across different refs.

**Blocking counterexample.** Concurrency groups compare without regard to
case. A raw-ref group can collapse two distinct refs such as
`copilot/x` and `Copilot/X`; if one pending run replaces the other, the
surviving exact-branch scan cannot cover both. A case-variant default ref can
likewise replace a required full scan or freshness check. Workflow expression
string equality is also case-insensitive. Numeric coercion is only safe for a
restricted name set and cannot distinguish arbitrary slash refs or dynamic
default names. No collision-free, case-sensitive group-key construction has
been identified in the documented workflow expression features.

**Alternatives and disposition.**

| Alternative | Why it does not currently satisfy all constraints |
| --- | --- |
| Per-ref workflow-level replacement | May lower starts for both target bursts, but case-folding can drop a distinct branch's sole event. |
| Shared replaceable group | A surviving run would need full reconciliation to cover every replaced ref; this violates FR-002's scoped lookup requirement and can increase reads. |
| Job-level `queue: max` | Preserves pending signals up to capacity, but does not replace redundant pending jobs and cannot prove SC-005. |
| Add a durable, case-sensitive event queue or external coordinator | Could preserve distinct refs while coalescing, but violates GitHub Actions-only/no-new-service-or-credential constraints and needs separate approval. |
| Relax SC-005/FR-008 or constrain branch names | Could make native coalescing possible, but changes the accepted requirement and is not authorized by the Option 1 decision. |

**Conclusion.** No safe candidate is established under all current
constraints. Do not implement or activate the raw-ref candidate, and do not
publish estimated after totals. Ask the maintainer which constraint can
change, or for a different safe design. Keep the prior replay measurements
below as historical evidence only.

## Historical design and replay evidence

The currently implemented routing and shared writer queue remain the
baseline while this redesign is blocked. The earlier deterministic replay
shows the existing behavior and its regressions; it does not establish a safe
Option 1 design or live GitHub scheduler savings.

### Earlier replacement decision

Only simple lowercase alphanumeric branches used a thin same-commit caller.
The default-branch role was isolated when string comparison could be
ambiguous, and `queue: max` protected conflict and freshness jobs. This
preserved branch coverage but produced extra starts on repeated `main` and
`copilot/*` pushes. This policy is retained as current code, not recommended
as the resolution to SC-005.

## Measure allocations, not just cancellations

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

**Required next replay.** Model the actual GitHub pending-replacement
semantics and run separate baseline/after cases for repeated `main` and
repeated `copilot/*` pushes with identical event times and runner
availability. Add distinct-ref and case-collision cases; include expected
notifications, full scans, freshness reminders, active writers and exact
branch scopes. Validate modeled scheduling against actual GitHub workflow
and job run records before asserting native start savings. Record live
unavailability instead of fabricating candidate totals.
