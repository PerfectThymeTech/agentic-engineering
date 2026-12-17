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

1. In the [admission table](contracts/conflict-scan.md), every push follows
   exactly one route or is excluded. Exercise `main`, `Main`, `fix`, `Fix`,
   slash and punctuation names, deletion, an alternate default and manual
   dispatch from a feature ref. Verify empty matches read no PR details.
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
4. Compare baseline `d071f5d` and any proposed queue design under identical
   runner availability for actual repeated `main` pushes and repeated
   `copilot/*` pushes separately. Include mixed and distinct refs,
   case-colliding refs, exact `main`/`Main` role transitions, and numeric
   default names. Verify from GitHub Actions run records that case variants
   do not enter the replaceable route; if uncertain, treat every candidate ref
   as ineligible. Require zero missed, duplicate, stale or ineligible notices,
   with full reconciliation and freshness reminders intact. Report workflows,
   actual starts, skips, pre-start cancellations, reads including retries and
   pages, notices and event-to-notice delay separately. Report default-main
   and excluded `copilot/*` regressions; do not count a deterministic model's
   projected starts as live evidence or infer savings from cancellations.
   If the eligible subset cannot demonstrate the SC-005 goal, stop for a
   maintainer decision rather than relaxing FR-008 or claiming read savings.

## Pre-merge trial

This is a proposed maintainer procedure, **not authorization**. Use only an
existing, isolated GitHub test repository with the same Actions permissions,
no production recipients or unrelated automation, and existing credentials.
Obtain the [T014 authorization](plan.md#validation-gates) before any test
push. If isolation or matched runner windows cannot be established, stop.

1. Save the original refs, default, variables and workflow revisions. With
   replacement off, prepare fresh local PRs for each arm with consenting
   participants. Drain setup jobs before the first measured push. Make that
   push introduce a persistent conflict into the tested base and, for
   `main`, a watched change that leaves another PR mergeable but outdated.
   Predeclare expected PR/head pairs, recipients and reminders; discard
   fixtures with prior markers. Keep subsequent pushes redundant.
2. On the candidate SHA with the opt-in absent, push `fix`, `Fix`,
   `copilot/feature-sdd-conflict-scans`, `Copilot/feature-sdd-conflict-scans`,
   `copilot/Feature-sdd-conflict-scans` and `copilot/a/b`. Match push SHA,
   exact ref and workflow path:
   only the two lowercase candidates enter the caller, all others go direct,
   every push scans once and none replaces another. Check `main` as default,
   then `Main` and `2026` as defaults with pending full work across each
   switch. Verify both directions, including numeric and case-only matches.
   Restore `main` as default and drain these probes before measurement.
   Missing, overlapping or unexpected routes block opt-in.
3. In separate drained windows, run the `d071f5d` workflow and helper, then
   the candidate with `SDD_CONFLICT_REPLACEMENT=202-v1:<test repository ID>`
   only for the approved window. Use actual pushes (not dispatches or
   reruns), identical fixture changes and the [recorded offsets](research.md#pass-4-replay-inputs)
   for each ref separately. Confirm observed offsets and independent runner
   availability records match across arms. Repeat collision and role probes
   with pending work and an active writer. Exercise default and manual
   recovery independently, then repeat to detect duplicate notices.
4. Capture run/attempt/job IDs, revisions, refs, routes and the metrics in
   step 4 above for both arms. Count all allocations including empty lookups;
   verify starts by runner assignment and executed steps. Keep ambiguous
   cancellations unknown. Require at least one fewer eligible start, zero
   notification errors and intact full/freshness coverage. Report `main`,
   distinct refs and excluded refs separately, including regressions.
5. **Always roll back**, including on timeout, mismatch or missing evidence:
   stop test pushes, clear the opt-in, let queued and active writers finish,
   restore the saved default, refs, workflow/helper versions and configuration.
   Dispatch full recovery on the restored default twice. Confirm both jobs
   succeed and the second adds no duplicate. Record results and gaps in
   `research.md` and ledger history. Leave production untouched; on any
   failed check stop for human analysis, not a post-merge experiment.

## Subsequent production rollout

Only after review, human merge and explicit rollout authorization, update
both workflows, notifier and lint configuration together. Verify admission
with replacement off before setting the repository-specific opt-in. Clear
it first on rollback.
Drain legacy pending jobs and update active branches; stale copies can still
run the old policy. After transition, overflow, or absent push events, run
**SDD conflicts** manually on the default branch; confirm the conflict and
freshness jobs finish and a repeat produces no duplicate. To roll back,
revert the paired change together, refresh branches and repeat full recovery.
Do not cancel running writers.
