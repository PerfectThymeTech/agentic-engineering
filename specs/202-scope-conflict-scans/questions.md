---
feature: 202-scope-conflict-scans
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply on [PR #211](https://github.com/PerfectThymeTech/agentic-engineering/pull/211)
in one comment, for example `@copilot Q1: A, Q2: B, Q3: A`.
Use a letter for each choice, `yes` for its recommendation, or a short
alternative (five words or fewer).

## Q1: Pull requests targeting the pushed branch

**Question:** When a non-default branch changes, should we check pull requests that merge into it as well as those that merge from it? (FR-002)

Why it matters: A push to `release` can create a conflict in `fix → release` even though nobody pushed to `fix`.

**Recommended:** Option A - Both directions can introduce conflicts. Checking both preserves that signal without checking unrelated branches.

| Option | Description |
| --- | --- |
| A | Check all eligible PRs from or into the pushed branch. |
| B | Check only PRs from the branch. PRs targeting it wait for their own push or full reconciliation. |

## Q2: Inconclusive checks

**Question:** If GitHub still cannot confirm which pull requests match or whether they conflict after bounded retries, what should happen next? (FR-004)

Why it matters: A conflicted PR may get no normal checks, so the next opportunity to notify someone could be a manual run.

**Recommended:** Option A - Make the gap visible and give maintainers an immediate recovery action without creating more background work.

| Option | Description |
| --- | --- |
| A | Fail the incomplete run with instructions for manual reconciliation; the next applicable push can also recover it. |
| B | Also require an automatic follow-up for the affected scope without waiting for another push. If still inconclusive, fail visibly with manual recovery steps. |

## Q3: Runner savings

**Question:** How should we judge runner savings when a push alone cannot tell us whether a pull request exists? (FR-008)

Why it matters: A workflow can start no jobs, or it can use a runner just to discover that no PR matches.

**Recommended:** Option A - Require demonstrable savings where work can be skipped, but allow a lookup when it is needed to avoid missing a conflict.

| Option | Description |
| --- | --- |
| A | Require fewer started jobs on a reproducible workload with redundant pushes; allow a lookup job for an unmatched branch. Report results separately for bursts across different branches. |
| B | Require fewer started jobs across the entire mixed replay, including independent branches; allow individual unmatched pushes to start a lookup job. |
| C | Require zero started jobs for every unmatched branch push, even if a workflow is created. |
