# Implementation Plan: Supply-chain checks

**Spec**: [spec.md](spec.md) · **Issue**: #38

## Summary

Add a required `Dependency review` job and a PowerShell lint step to CI, require the new check in the default-branch ruleset, and document both.

## Technical context

- Workflows: `.github/workflows/ci.yml` (triggers `pull_request`, `merge_group`, `push`, `workflow_dispatch`).
- Tests: `python3 -m unittest discover -s tooling/tests`; action pins checked by `tooling/ci/check_action_pins.py`.
- Constraints: every action pinned to a full SHA with a `# vX.Y.Z` comment; public repo, no secrets (FR-007).

## Constitution check

No conflicts: specification first (I), humans gate (II), test-first via tasks (III), secure by default with least-privilege permissions and pinned actions (VI), simplicity (VII).

## Design

1. **Dependency review job** in `ci.yml`, `name: Dependency review`, `permissions: contents: read`.
   - On `pull_request`: run `actions/dependency-review-action` with `fail-on-severity: high`, summary in the job output naming package and advisory.
   - On `merge_group` (and other non-PR events): the job still runs; the review step is conditioned on `github.event_name == 'pull_request'`, so the job reports success (FR-003, FR-011).
   - Rejected: a separate workflow file triggered only by `pull_request` (the required check would never report for queued commits and the queue would stall); running the review against the queue's base-to-head comparison (the pull request was already reviewed, and the action doesn't support that event).
2. **PowerShell lint** as a step in the `harness` job (`Harness checks`) using the PSScriptAnalyzer module on the runner's `pwsh`: `Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`, printing rule name and location for all findings and exiting non-zero only when an `Error` finding exists (FR-005, FR-010). `.specify/` isn't scanned, so generated upstream copies are untouched (FR-006).
   - Rejected: a settings file suppressing rules for generated scripts (hides real problems) and fixing upstream sources (outside this repository).
3. **Ruleset**: add `{ "context": "Dependency review" }` to `tooling/repo/rulesets/main.json`; `setup-repo.sh` applies that file already, so only its user-facing "require the ... checks" message is updated (FR-004).
4. **Tests**: a unit test in `tooling/tests/` asserts the ruleset requires `Dependency review`, `ci.yml` defines a job with that name that runs on `merge_group` without a job-level event filter, and that the lint step exists.
5. **Docs**: `docs/setup.md` (checks table, ruleset list) and `docs/process.md` (merge-queue and troubleshooting): describe both checks and how to handle a finding (update or replace the dependency; fix the rule violation; for a false positive, suppress in the script with `[Diagnostics.CodeAnalysis.SuppressMessageAttribute]`).

## Risks

- The dependency graph must be enabled for the action; `setup-repo.sh` setup docs note it.
- Pinning SHAs for the new action must be looked up at implementation time.
