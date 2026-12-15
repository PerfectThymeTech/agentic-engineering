# Implementation Plan: Recover required CI after SDD convergence

**Branch**: `marvinbuss-165-automatic-ci-recovery` | **Date**: 2026-12-15 | **Spec**: [#165](spec.md)

**Input**: [Feature specification](spec.md), eight live answers and the
maintainer's [permission decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/167#discussion_r4934572021).

## Summary

Reconcile only opted-in, ready, approved and converged Copilot PRs after
triage. Match required project CI to an exact policy and tested revision,
retry mapped failed work, then request at most one repair per persistent
incident. Reserve every external action first. Verify repaired revisions
independently, never infer approval or readiness. Stop visibly on uncertainty.

## Technical Context

**Language/Version**: Python 3.11+ standard library; existing Actions YAML.

**Primary Dependencies**: GitHub-hosted Linux, installed `gh` REST and GraphQL
clients, repository sweep, continuation and notification helpers. No new
runner, agent profile, service, package or always-on process.

**Storage**: Reviewed default-branch JSON policy; one Actions-owned PR status
comment with signed bounded state, plus a persistent initialization label
and timeline guard. No state in feature tasks or adopter code.

**Testing**: Python `unittest`, injected clock and recorded fake transports
only. [Quickstart](quickstart.md) defines focused commands. Harness CI runs
`python3 -m unittest discover -s tooling/tests -v`,
`python3 tooling/ci/check_action_pins.py`, ShellCheck, PSScriptAnalyzer,
the pinned actionlint command in `.github/workflows/ci.yml`, and
`gh aw compile --validate --no-check-update`. Project checks are a placeholder.

**Target Platform**: Separate `recover` job after the existing GitHub Actions
sweep, only with both opt-ins and the `sdd-ci-recovery` environment restricted
to the default branch. Keep its signing key and a separate repository
Variables-read-only credential exclusively in that environment;
only `schedule`, `workflow_run`, `issue_comment`, `check_run` or a dispatch
on that branch may enter recovery. Never the PR-context review waiter or
the internal unfinished-work `handoff` dispatch from the continuation waiter.

**Project Type**: Opt-in framework tooling; dedicated shared-asset change.

**Performance Goals**: No recovery calls when off. No sleeps or polling in
the recovery slot. Process one PR at a time per key, one external work request
per observation. Use a bounded subprocess timeout and remaining job deadline;
fail closed on incomplete pagination, permissions, rate limits or timeout.

**Constraints**: Never run PR code or evaluate policy from a PR. Use the
existing `contents: read`, `actions: write`, `pull-requests: write` and
`issues: read` on the isolated job, plus `checks: read` for check runs and
`statuses: read` for commit statuses in the required-check rollup. Keep
relay credentials out of ordinary reads, status writes and retries.
The job token cannot be assigned Variables read in workflow permissions.
For live settings reads only, use `SDD_CI_VARIABLES_TOKEN` (one repository,
Variables: read, implicit Metadata: read, no writes). Never broaden
`GH_AW_AGENT_TOKEN`, reuse it for variables, or fall back to queued values.
The relay may check its own identity, post the scoped repair and request
missing reviews. Pass only the selected identity to each CLI subprocess;
do not export the state key or any other credential to it. A missing,
reused or inaccessible reader fails closed with a sanitized operator error.
No active configuration or live requests during development.

**Review decisions.** A live opt-out or reduced budget must win even
after reservation, so queued `vars` alone are insufficient. Sharing the
relay would grant unrelated jobs more access. The separate reader adds
one optional environment secret instead. The [contract](contracts/recovery.md)
records the other decisions on access loss, inherited commits, effective
checks and paused repairs; none changes the original human gates. Verify
required contexts against independent branch policy, not just reported
checks. Never substitute a green summary for a repair's original contributor.

**Scale/Scope**: Four automatic retry reservations and three repair
reservations per PR lifetime, one retry per workflow and tested revision;
20-minute start/evidence and two-hour execution thresholds evaluated on
observation, not a guaranteed notification latency.

## Constitution Check

| Principle | Before research and after design |
| --- | --- |
| I. Specification first | #165 and FR-001–012 precede all code. |
| II. Human decisions | Two clarification rounds completed. Analyze and approval stay mandatory. A design change reopens gates. |
| III. Verifiable acceptance | Each behavior starts with a failing offline case in the same task; no claim of completion before convergence and green CI. |
| IV. Isolation | One feature directory and branch. Framework files change deliberately for this issue, not another feature. No PR creation without authorization. |
| V. Separation | The implementer repairs only. Current-head independent reviews and CI remain necessary; no ready, merge, queue or release action. |
| VI. Secure defaults | Off unless explicitly configured. Trusted checkout, signed history, exact bindings, metadata only, hostile input tests. No new action dependency. |
| VII. Simplicity | Reuse the sweep, trust checks and existing follow-up path. Alternatives and reasons in [research](research.md). One verified push per task. |

## Project Structure

### Documentation (this feature)

`specs/165-automatic-ci-recovery/`: `spec.md`, `questions.md`, `gates.md`,
`checklists/requirements.md`, this plan, [research](research.md),
[data model](data-model.md), [contract](contracts/recovery.md),
[validation](quickstart.md) and `tasks.md` after task generation.

### Source Code (repository root)

- `tooling/ci/ci_recovery.py`: pure policy, evidence, state machine, trusted
  status rendering and action selection. `tooling/ci/ci_recovery_github.py`:
  bounded GitHub reads and writes, compare-before-act and reconciliation.
- `tooling/ci/triage_sweep.py`, `.github/workflows/sdd-triage-sweep.yml`:
  add a short opt-in recovery job after successful resolution and sweep,
  serialized by `sdd-ci-recovery-pr-{number}` with no running cancellation.
  Do not occupy or replace a pending triage job. Recheck review activity,
  triage dispatches and session ownership on entry and before each action.
  Preserve `auto_continue.py` semantics and #164's waiter. No privileged
  recovery job on PR-controlled triggers. No new wildcard workflow.
- `.github/copilot-instructions.md`: a narrow repair path inside `sdd-agents`
  for follow-ups when a converged ledger would normally exit. No profile edit.
- `tooling/repo/labels.txt`, `docs/setup.md`, `docs/process.md`,
  `docs/versioning.md`, `CHANGELOG.md`: initialization guard, costs, operational setup,
  recovery, migration and rollback. No automatic enablement.
- `tooling/tests/test_ci_recovery.py`, `tooling/tests/test_ci_recovery_github.py`,
  relevant existing sweep and instruction tests: deterministic end-to-end
  replay, not just string matching.

**Structure Decision**: Keep decisions independent of I/O. Reuse the sweep's
PR isolation and helpers through explicit arguments rather than importing
the executing sweep from the adapter. Wire writes only after their guards
and offline scenarios exist.

## Execution boundaries

1. Prove policy, eligibility, attempt data and transitions off-line; no
   workflow can invoke them yet.
2. Read all relevant GitHub data, reserve an action and re-read authoritative
   inputs immediately before it. One changed input invalidates the proposal.
   Refresh token trust before any privileged follow-up. Pin repository and
   branch from the trusted event and reject a stale default-branch policy.
3. Connect to the sweep without extending triage waits. Use existing
   comment relay for a scoped CI repair, not `continue` or a new issue.
   Treat the repaired head as pending until independent checks and reviews.
4. Exercise full offline replay and document the opt-in path. No tests may
   dispatch workflows, post comments, enable settings or alter adopter repos.

## Complexity Tracking

No constitutional exception. The signed status and initialization guard
prevent duplicated spending after a lost or altered comment; a maintenance
stop is preferable to reconstructing the budget from untrusted text.
