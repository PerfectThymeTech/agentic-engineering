# Implementation Plan: Advisory draft classification and validation measurement

**Branch**: `copilot/run-focused-draft-checks` | **Date**: 2026-12-20 | **Spec**: [#179](spec.md)

**Input**: Rescoped issue #179 and accepted clarifications Q22–Q23 in
[spec.md](spec.md#clarifications).

## Summary

Add a non-authoritative draft classification to the existing PR status and
record a bounded retrospective measurement of real repository drafts. Keep
the only initial mapping at `tooling/repo/actions_latency.py`; unknown,
mixed, shared, incomplete or policy-changing scope recommends full coverage.
No advice changes executed jobs, required checks, readiness, review, queue
behavior or evidence. The measurement distinguishes eligibility, elapsed
time, queue delay and actual runner time, and makes no speedup claim without
comparable observations.

The current branch also contains an experimental execution and readiness
implementation from the superseded design. After fresh human approval,
separate that work from this deliverable by restoring its production wiring
and tests to the merged `main` baseline, then add only advisory behavior.
Preserve changes already merged from #246 and #248. Do not install controls,
change permissions, activate independent execution or merge this PR.

## Technical Context

- **Language/Version**: Python 3, using the repository's existing standard-library conventions.
- **Primary Dependencies**: No new dependency. Reuse existing Git and read-only GitHub/Actions metadata access.
- **Storage**: No new database, cache or workflow artifact. Keep the bounded report in this feature's `research.md`.
- **Testing**: Existing `unittest` suite; add focused classifier and PR-status tests to `tooling/tests/test_pr_state.py`.
- **Target Platform**: Existing GitHub-hosted Ubuntu CI and the current SDD status-block refresh.
- **Project Type**: Repository CI template and Python status tooling.
- **Performance Goals**: Advisory generation must not launch work or add required jobs. Report observations only; no target speedup or savings claim.
- **Constraints**: Preserve all required check names and semantics, independent review, readiness, queue and evidence behavior. Do not alter workflow triggers or permissions. Treat incomplete path or timing data as unavailable/full-coverage advice.
- **Scale/Scope**: One mapped path and one bounded 30-day retrospective cohort of real repository drafts. No general mapping system, result cache or consumer build definition.

## Constitution Check

- **I–II**: The approved specification and clarifications precede implementation; implementation remains blocked until clean analysis and fresh human approval.
- **III**: Add failing tests for advisory classification and status rendering before code changes. Existing required checks must retain their current behavior.
- **IV**: Keep all feature artifacts in `specs/179-validation-tiers/`; make shared-asset changes only for this feature. Restore superseded execution changes without reverting merged #246/#248 work.
- **V**: Preserve independent review and human merge authority. Advice is not a check result or approval.
- **VI**: No new permissions, secrets, dependency, privileged execution or untrusted command handling.
- **VII**: Use the existing status path and a fixed one-entry mapping; reject broader execution, new infrastructure and hypothetical performance estimates.

No constitutional exception is requested. Recheck after design. This plan does
not approve implementation.

## Design

1. Implement a pure classifier over the complete base-to-head changed-path
   list, trusted change status and old/new file modes, plus the confirmed PR
   draft state. It may return only an advisory label and reason. A complete
   single regular-file content modification with unchanged permissions to the
   one mapped path may receive a focused suggestion; deletion, symlink
   replacement, mode changes, unknown metadata and every mixed, shared,
   policy-changing, incomplete, empty or ambiguous input receives full-
   coverage advice. The path condition is not isolation evidence. Missing PR identity or draft state yields unavailable
   advice, never a focused suggestion.
2. Render the advice in the existing PR status without creating a check,
   changing its conclusion, hiding remaining work or implying validation
   started. Keep check evidence separate and preserve its existing summary
   and expanded details.
3. Use a fixed historical cohort: all repository pull requests returned by
   the draft search created from 2026-11-20 through 2026-12-20. Verify each
   candidate's history, changed paths and available workflow attempts before
   including it in eligibility or timing counts. Record the cohort and
   exclusions in `research.md`; report zero or unavailable observations
   explicitly.
4. For available attempts, report queue delay (`run_started_at - created_at`)
   for attempt 1 only; retry queue delay is unavailable unless an
   attempt-specific origin is independently verified. Report elapsed execution
   (`completed_at - run_started_at`),
   and summed runner time from actual job intervals separately. Preserve attempts,
   cancellations and missing values. A focused/full comparison is valid only
   for comparable measured work on the same target and input; this baseline
   has no trusted focused execution, so do not infer savings from simulations,
   workflow counts or consumer observations.
5. Remove the superseded experimental execution path from this feature's
   eventual diff. Restore the workflow, readiness, independent driver and
   evidence changes to the current `main` baseline, preserving the existing
   required CI. Do not leave a new ready workflow, execution dependency,
   permission or activation control in the advisory deliverable.

### Alternatives considered

- **Keep experimental execution but select full coverage only**: rejected.
  Mandatory CI would still depend on experimental preparation, execution
  and confirmation.
- **Use the advisory to skip jobs or confer readiness**: rejected because it
  would replace required validation and cross the human-approved scope.
- **Expand the mapping or use directory globs**: rejected by Q22 and because
  neither proves the requested single-path scope.
- **Claim a speedup from estimated suite duration, cancelled runs or the
  consumer sample in the issue**: rejected; those are not comparable measured
  runs for this repository.
- **Add a new workflow, service, persistent cache or permissions**: rejected
  because the existing status path and read-only observations are sufficient
  for this advisory deliverable.

## Project Structure

### Documentation (this feature)

`spec.md`, `research.md`, `data-model.md`, `contracts/validation.md`,
`quickstart.md`, `tasks.md`, and `gates.md`.

### Source Code (repository root)

- `tooling/ci/status_block.py`: pure draft advice and non-authoritative status rendering.
- `tooling/tests/test_pr_state.py`: classifier, rendering and no-authority regressions.
- `docs/setup.md` and `docs/process.md`: explain the advisory label and its separation from required checks.
- `.github/workflows/ci.yml`, `.github/workflows/ci-ready.yml`, validation drivers/readers and related tests: restore the superseded execution changes to the current base behavior; no new execution workflow remains.

**Structure Decision**: Extend the existing status-block implementation and
tests. Keep sample observations as feature research, not a new runtime
service or evidence store.

## Delivery Gate

The artifacts define advisory classification and measurement only. Generate
tasks and run analysis next. Stop for every open analyze finding and request
fresh implementation approval after a clean analysis. No implementation,
installation, activation, permission change, required-check change or merge
is authorized by this plan.
