# Implementation Plan: Scope SDD conflict scans

**Branch**: `copilot/feature-sdd-conflict-scans` | **Date**: 2026-12-17 | **Spec**: [#202](spec.md)

**Input**: Issue #202 and the scope clarification in
[PR #211 comment 7804796579](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804796579).

## Summary

Keep #202 focused on targeted head/base discovery. One workflow directly
handles supported branch pushes and manual dispatch; do not forward pushes
through an additional caller. Keep pending work non-replacing and active
writers running. Preserve exact head/base checks, full recovery, independent
freshness, serialized publication and current-head deduplication. Report job
costs and burst regressions separately from read savings. Defer the
runner-allocation target and pending-run replacement to #220; SC-005 is not
satisfied or waived, and #202 does not depend on #220.

## Technical Context

- **Language/runtime**: GitHub Actions YAML, Bash and Python 3 standard
  library on GitHub-hosted Ubuntu.
- **Dependencies/storage**: Existing `gh`, checkout and workflow token only.
  No new package, service, credential, database or durable store is approved.
- **Testing**: Existing Python `unittest`, pinned actionlint and
  `tooling/ci/check_action_pins.py`; commands are listed in
  [quickstart](quickstart.md).
- **Scope**: `.github/workflows/sdd-conflicts.yml`,
  `.github/workflows/sdd-conflicts-push.yml` (remove the forwarding caller),
  `.github/actionlint.yaml`, `tooling/tests/test_conflict_replay.py`,
  `tooling/ci/notify.py` only if route integration requires it, and the two
  recovery guides. Notification semantics and review/CI policies stay fixed.
- **Acceptance invariant**: Preserve FR-001–008 and SC-001–004. Every
  supported branch push is routed once, uses exact head/base scope where
  non-default, never replaces accepted pending work, and leaves default/manual
  full reconciliation and independent freshness intact. Queue overflow is
  recoverable by a later full/manual scan. Replay costs separately for
  recorded `main` and `copilot/*` pushes, including case collisions,
  default-role changes, distinct-branch bursts and recovery. Compare the
  `d071f5d` baseline and direct-route candidate under identical modeled
  conditions. Report workflows, started jobs, reads, notices and delay; do not
  claim SC-005 or runner savings.
- **Retained trade-off**: A non-replacing route can start more jobs during
  bursts. Preserve distinct signals and report the resulting modeled and
  observed job costs; no live runner-availability comparison or activation
  trial is required for #202. The pending-replacement optimization is deferred
  to #220.

## Constitution Check

- I–II: The human clarification narrows #202 to targeted discovery and
  non-replacing routing. Branch coverage and notification guarantees remain
  intact. No implementation approval is implied.
- III: Replay tests must cover route coverage, job costs, burst regressions
  and notice/freshness coverage before a workflow change.
- IV–V: Changes stay in this feature; separate reviews and human merge remain.
- VI: No permission expansion, secret, active-writer cancellation or
  untrusted-ref interpolation.
- VII: Alternatives and the retained trade-off are recorded in
  [research](research.md). No exception requested.

## Routing and Queue Decision

The conflict workflow directly handles supported branch pushes and manual
dispatch. A push to the exact configured default gets full reconciliation;
other branch pushes use exact current head/base discovery. There is no
forwarding caller or branch-name subset. Deletion, Dependabot and merge-queue
exclusions remain unchanged. Missing or inconsistent push metadata fails
visibly rather than widening scope.

Conflict jobs use the existing non-replacing queue. Freshness remains a
separate non-replacing job and runs only for exact default pushes and manual
dispatch. Case-folded scheduler matching is not used to replace or discard
signals; branch-role and scan-scope checks remain exact. Never cancel an
active writer. The replay reports additional starts and execution costs for
redundant and distinct-branch bursts, but neither a tie nor a regression
blocks #202, and no runner-allocation savings are claimed.

## Project Structure

### Feature artifacts

```text
specs/202-scope-conflict-scans/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/conflict-scan.md, tasks.md, questions.md, gates.md
└── checklists/requirements.md
```

### Source paths, only after fresh implementation approval

1. `tooling/tests/test_conflict_replay.py`: route and cost replay for `main`,
   `copilot/*`, mixed pushes, case-colliding refs and recovery.
2. `.github/workflows/sdd-conflicts.yml`,
   `.github/workflows/sdd-conflicts-push.yml` and
   `.github/actionlint.yaml`: directly route pushes through one workflow,
   remove the caller and preserve non-replacing concurrency.
3. `tooling/ci/notify.py` and `tooling/tests/test_pr_state.py`: change only if
   needed to preserve the existing exact-scope notification contract.
4. `docs/setup.md` and `docs/process.md`: document route behavior, job costs,
   burst regressions and full/manual recovery.

## Rejected or Blocked Alternatives

| Alternative | Decision |
| --- | --- |
| Keep the forwarding caller | Rejected for #202: it adds a route without reducing starts and complicates exact branch coverage. |
| Replace pending work for selected refs | Deferred to #220; case-insensitive groups can discard distinct branch signals or a required full scan. |
| Sleep or check supersession on a runner | Already allocated; holding a writer longer delays notices and does not reduce starts. |
| One shared replaceable group | Can lose distinct branch coverage unless each surviving run performs full reconciliation, conflicting with targeted discovery. |
| Add a service, durable event store or extra credential | Outside the GitHub Actions-only/no-new-service-or-credential constraints. |
| Claim runner savings from fewer API reads | Rejected; #202 reports reads and job costs separately and does not claim SC-005. |

## Validation Gates

1. **T010, after implementation approval:** follow the
   [deterministic replay](quickstart.md#deterministic-replay). Verify every
   supported push uses one direct, non-replacing route; default and manual
   scans remain full, branch scans remain exact, and recovery covers all
   expected notices and freshness reminders. Record workflow starts, job
   starts, reads and burst costs for `main` and `copilot/*` separately.
2. **T011:** update both recovery guides and validate every admission,
   exclusion and recovery case in the [quickstart](quickstart.md). Confirm
   costs and regressions are reported without claiming SC-005 or requiring
   live capacity evidence.
3. **T012:** run the targeted tests, pinned actionlint, action-pin check and
   full harness suite. Preserve CI requirements, review triage and merge
   policy.
4. No live trial, setting, opt-in or activation is part of #202. A future
   replacement proposal belongs to #220 and requires its own approved design.
