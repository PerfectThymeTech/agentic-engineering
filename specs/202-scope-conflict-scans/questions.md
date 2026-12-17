---
feature: 202-scope-conflict-scans
gate: analyze
round: 1
status: open
---

# Open questions: analysis pass 1

The [clarification answers](spec.md#clarifications) are recorded. These are
new findings, not an implementation approval request. Answer both in one
comment on [PR #211](https://github.com/PerfectThymeTech/agentic-engineering/pull/211),
for example `@copilot Q1: A, Q2: A`. Both findings require a fix.

## Q1: Time left for other pull requests

**Question:** How should a scan keep checking other PRs when GitHub is slow to determine whether several PRs conflict? (I1, HIGH)

Why it matters: Waiting 25 seconds each for 24 PRs uses the entire ten-minute job, so a later known conflict can go unreported and the job can time out before printing recovery steps.

**Recommended:** Option A - Check every candidate once before waiting, then retry only unresolved PRs in rounds with one shared delay.

The [plan](plan.md#technical-context) retains the timeout. The
[contract](contracts/conflict-scan.md#command) caps retries per PR, but not
the total wait in T002/T004. See FR-004, `sdd-conflicts.yml:41,60` and
`tooling/ci/notify.py:493–514`. Both options must bound reads and restarts
against a scan deadline, leave time for manual recovery instructions, and
test 24 unknowns followed by a confirmed conflict using a simulated clock.

| Option | Description |
| --- | --- |
| A | Update the plan, contract and T002/T004/T006 to retry unresolved PRs in rounds. Keep the existing per-PR limit. |
| B | Keep sequential polling but divide the remaining retry time among outstanding candidates. Update the same artifacts and test that later PRs still get checked. |
| Short | Propose another fix in ten words or fewer. |

## Q2: Validation rules in implementation tasks

**Question:** How should the tasks identify exactly which PR fields must be validated before posting? (C1, HIGH)

Why it matters: A task that only names “Current PR” does not distinguish a missing draft flag from a confirmed non-draft, or identify both revisions to recheck.

**Recommended:** Option A - Bind each implementing task directly to the relevant fields without duplicating validation rules.

The [model](data-model.md#conflict-scan-state) groups constraints in rows
5–8. [T002–T005](tasks.md) reference whole records or transitions rather
than the required `Entity.field` references for scope, PR number, state,
draft, repository, refs, revisions, mergeability and trusted notice identity.

| Option | Description |
| --- | --- |
| A | Name the fields in `data-model.md` and cite each in its implementing task, e.g. `CurrentPR.draft` and `Notice.head_sha`. |
| B | Use the original GitHub response field paths in the model and cite those qualified names in each task instead. |
| Short | Propose another fix in ten words or fewer. |
