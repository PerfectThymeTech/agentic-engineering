# Validate scoped conflict scans after implementation

From the repository root with Python 3, Git and Go as in Harness checks:

```sh
python3 -m unittest tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest
python3 -m unittest -v tooling.tests.test_conflict_replay
python3 tooling/ci/check_action_pins.py
go run github.com/rhysd/actionlint/cmd/actionlint@914e7df21a07ef503a81201c76d2b11c789d3fca -color .github/workflows/sdd-conflicts*.yml
python3 -m unittest discover -s tooling/tests -v
```

Run the full suite with the dependency-review fixture configured as in
`ci.yml`. The focused tests use simulated GitHub responses and time, not
live comments or credentials. No separate build. Check these outcomes:

1. In the [admission table](contracts/conflict-scan.md), every supported push
   enters the one workflow directly or is excluded. Exercise `main`, `Main`,
   `fix`, `Fix`, slash and punctuation names, deletion, an alternate default
   and manual dispatch from a feature ref. Verify empty matches read no PR
   details and no push is forwarded through an additional caller.
2. Replay interleaved pushes with unrelated PRs, head and base matches,
   forks, rename, drafts, closure/reopening, supersession and clearance.
   Compare posts to the fixture oracle, including a previous trusted marker
   on a later page. Expect zero missed, duplicate, stale or ineligible notices.
3. Inject an incomplete page, unknown mergeability and a refused or ambiguous
   post. Expect failure with recovery guidance, unaffected matches processed,
   and no duplicate after manual recovery. Test both full recovery paths and
   independent freshness reminders. Model queue overflow separately.
   With a simulated clock, put 24 persistently unknown PRs before a confirmed
   conflict. Expect its notice before the first polling wait, six polls per
   unknown PR, five shared waits total and a nonzero result with recovery
   steps. Simulate a slow read and repeated head changes near the deadline:
   no work starts past the cutoff and no stale notice is sent.

## Deterministic replay

Replay the [recorded offsets](research.md#pass-4-replay-inputs) for `main`
and `copilot/*` separately. Keep event order, PR state changes, modeled job
windows, job durations and tie-breaking identical across `d071f5d` and the
single-workflow non-replacing candidate. Release completed jobs before
same-time arrivals. Drain the queues; count every start, including unmatched
lookups and recovery jobs (break out recovery costs). Report the metrics
below as **modeled**.

Add mixed and distinct branches, case collisions, exact `main`/`Main` role
transitions and numeric defaults. Update all PRs sharing a head ref when
it moves; compare against independently expected current PR/SHA pairs.
Require exact coverage, zero missed, duplicate, stale or ineligible notices,
both full recovery paths, intact freshness and no active cancellations.
Report workflow creations, started jobs, reads, notices, job durations and
delays separately for both traces. Disclose extra starts and distinct-branch
burst costs. These modeled metrics are cost reporting only: no reduction in
starts or runner-allocation savings is required or claimed by #202.

## Live observations

Use existing Actions records, not modeled totals. Group by exact ref,
role, workflow/helper revision and observation window. Link run, attempt
and job IDs. Report event counts and actual spacing, workflow creations,
skips, proven pre-start cancellations, unknowns and confirmed starts
(runner assignment and executed steps). Include started cancellations and
empty lookups. Report separately:

- Runner seconds: sum job completion minus start for confirmed starts,
  including overlapping jobs. Queue delay: job start minus creation per
  confirmed job. Neither measures unused capacity.
- API reads: count recorded requests including retries and pages, not
  inferred PR counts. Count trusted notices by PR/head and freshness change.
  Measure event-to-notice latency from the qualifying event to publication;
  label any workflow-creation proxy separately.
- Mark missing timestamps, request counts, ambiguous cancellations and
  uncorrelated outcomes unknown, never zero. Disclose load, timing and
  revision differences. Observed deltas are descriptive, not proof of
  identical runner availability or causal savings.

## Rollout and rollback

No isolated live trial, replacement setting or activation is part of #202.
After implementation approval, review and human merge, update the single
workflow, its tests and the recovery guides together. Let active jobs finish
and update active branches so stale copies do not continue using the old
route. Run **SDD conflicts** manually on the default branch; confirm both
full conflict reconciliation and freshness checks succeed, then repeat to
verify no duplicate notice. For rollback, revert the workflow/helper change
together, refresh active branches and repeat manual full recovery. Never
cancel active writers.
