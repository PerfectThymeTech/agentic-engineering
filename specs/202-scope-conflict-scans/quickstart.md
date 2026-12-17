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

For rollout, update both workflows, notifier and lint configuration together.
Drain legacy pending jobs and update active branches; stale copies can still
run the old policy. After transition, overflow, or absent push events, run
**SDD conflicts** manually on the default branch; confirm the conflict and
freshness jobs finish and a repeat produces no duplicate. To roll back,
revert the paired change together, refresh branches and repeat full recovery.
Do not cancel running writers.
