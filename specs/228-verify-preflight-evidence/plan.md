# Implementation Plan: Recover ordinary cloud work from verified checkpoints

**Branch**: `copilot/fix-preflight-dependency` | **Date**: 2026-12-21 | **Spec**: [#228](spec.md)

**Proposed, not approved.** [Revised Q2](spec.md#session-2026-12-21) supersedes
the original Phase 0 stop for ordinary reliability only. The former
[blocked plan](https://github.com/PerfectThymeTech/agentic-engineering/blob/f816f79dbb008c37077fa01af18b9635d37575c8/specs/228-verify-preflight-evidence/plan.md)
is not authorization to implement. [Q6](spec.md#session-2026-12-21)
reopened this plan to separate live host integration from the completed
ordinary recovery; earlier approval covered `0b6f065` only.

## Summary

Keep the existing cloud agent as the only writer. Pair its native GitHub
reads with a read-only installed verifier for the ordinary one-task push.
Reconcile the remote before selecting work and after each publication.
One unfinished task can be lost; a confirmed task must not be repeated.
Local sessions are unsupported. [Research](research.md) distinguishes
the proposed host trust boundary from the still [missing capacity
contract](research.md#missing-contract). Neither replay nor ordinary
success enables advanced continuation. The host ships inspection-only;
live integration waits for verified native publisher identity, and advanced
continuation also needs capacity evidence. Both are
[activation prerequisites](research.md#activation-prerequisites).

## Technical Context

- Keep the existing Python 3 standard-library CLI, Git and GitHub-hosted
  Linux runner. Use the existing ledger and Git history, not a service,
  stored authorization or new credentials. This keeps the same runtime as
  the ordinary gates and works without a new framework or database.
  Use bounded, paginated reads for one PR and approval at a time; stop
  rather than infer completeness on timeout, truncation or rate limits.
- If approved, start with a failing `unittest` regression
  driving the installed subprocesses on a clean synced copy. Compare with
  the [original refusal](gates.md#history). Test ordinary decisions without
  treating fixture inputs as native capacity evidence.
- [CI](../../.github/workflows/ci.yml) runs `python3 -m unittest discover -s tooling/tests -v`,
  `shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
  PSScriptAnalyzer, `python3 tooling/ci/check_action_pins.py`, actionlint and
  `gh aw compile --validate --no-check-update`. No additional tools proposed.

## Constitution Check

Before and after design (I–VII): dedicated #228 harness change, one
branch, [human decisions](spec.md#clarifications), failing regression
first, ordinary CI and SDD gates, separate Copilot and spec reviews and
human merge. Test hostile input, retain no raw responses and add no
dependencies or access. No exception proposed. Require fresh analysis
and explicit approval; this plan and its checker cannot authorize work.

## Project Structure

Base: `main` at `7f46fc7`, including #221 (`332def3`). Keep ordinary
delivery independent of checkpoint preflight. The source CLI lives under
`tooling/speckit/extensions/agentic/scripts/python/`; `.specify/` is its
installed copy. Use #176's [contract](../176-batch-sdd-pushes/contracts/execution.md)
and `tooling/tests/` as references, not a live provider. Do not resurrect
the historical branch or duplicate the checkpoint policy. Hand off only
a verified revision and its results to #244 for separate rollout review.

## Implementation sequence

1. **Delivery stays ordinary.** Use the existing synced toolchain and
   ordinary approvals, pushes, base synchronization, shutdown and handoff
   rules throughout #228. Neither a new check nor the red regression is
   a prerequisite for starting its own fix. Only the named first bug test
   may be red until the paired fix; no waiver of a mandatory check.
2. **Installed resume first (US1, US2).** [P228b Q4 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897668091)
   requires the first regression to lose a push acknowledgement and
   resume on a fresh checkout without optional telemetry. Assert the next
   open task, not just a status count: the historical refusal left status
   readable. Restore that exact check in the next push. Add `ordinary.py` alongside `gates.py`
   in the extension source. Reuse its ledger, progress, timer and
   convergence logic. Keep `budget`, the hook and the advanced selector
   rejection unchanged. Install via the [existing sync recipe](../../.github/workflows/speckit-sync.yml#L99-L102)
   in disposable tests, not via edits to generated files. Test the
   installed entry point with `tooling/tests/test_ordinary.py`.
3. **Independent host check (P228b Q3 A, US1 and US2).** Implement the
   [host procedure](contracts/ordinary.md#host-verification) in
   `tooling/ci/ordinary_host.py` for the existing cloud publisher, separate
   from the installed command. Exercise it with a read-only native source
   and the real installed subprocess in `tooling/tests/test_ordinary.py`,
   substituting recorded host reads in tests only. No live wiring.
   Use the [contract](contracts/ordinary.md)
   at each boundary. Reuse the ordinary `tooling/ci/sdd_gates.py` approval
   history and `tooling/ci/auto_continue.py` relay rules from the same
   trusted revision. Keep API collection with the host; no subprocess
   token. Require fresh native corroboration outside the subprocess before
   acting. The test harness supplies recorded observations, never a live
   proof. The child cannot authenticate its own input, so a child-only
   check is insufficient. If no existing native binding can be substantiated,
   keep the host inspection-only, record the missing contract and stop
   short of claiming cloud acceptance. This is not a capacity requirement.
   Per Q6 none was substantiated, so the shipped default always refuses
   with inspection only. Completed T004 exercises recorded assignments
   only; a native assignment provider and its wiring are out of scope
   (FR-010).
4. **Reconcile (US2).** Follow the [state transitions](data-model.md)
   using exact advertised refs, immutable Git objects and one checked task
   delta. The current authorized publisher alone can attempt a normal
   fast-forward. Report uncertainty separately from known progress.
   Per [D1](spec.md#session-2026-12-23), verify each historical base
   integration in `ordinary.py` with the existing `merged_tree` and
   `exact_merge` helpers: accept only the exact clean merge, stop on
   other content, and stop for the maintainer when the parents conflict.
   Keep earlier confirmed tasks; credit nothing from that merge onward.
   The ordinary conflict rule, the host and its trust root are unchanged.
5. **Measure (US3).** Extend the ordinary replay in `tooling/tests/`
   using the [measurement rules](data-model.md#comparison). Report
   workload, coverage and evidence class alongside results. Do not
   change the #176 baseline or estimate credits from elapsed time.
6. **Verify and hand off (FR-010, SC-006).** On a fresh install rerun the
   quickstart suites and the harness. Confirm that host `resume`, `before`
   and `save` without a provider return `stop`, a reason, the maintainer
   and no task. Record revision, parity, evidence class, comparison and
   both activation prerequisites in [research](research.md). This
   completes #228 without cloud acceptance; no live probe or wiring.

## Alternatives and handoff

- Do not extend the offline selector or use its batch, cross-phase or
  16-restart policy: that would change ordinary limits and recreate the
  circular dependency. Do not add a dispatcher, new lock service or a
  second automatic retry path: these could create competing writers.
- Do not equate a successful CLI replay with a verified cloud invocation,
  require optional readings, or infer capacity from a workflow ceiling.
  See [source limitations](research.md#ordinary-recovery-decisions-2026-12-21).
- Leave #221 merged and untouched. Record the reviewed revision, installed
  source parity, [validation matrix](quickstart.md), confirmed task trace,
  unavailable observations and remaining identity/capacity limitations on
  #251. Reference that evidence from #244 for separate review, not rollout.
  #244 also needs both [activation prerequisites](research.md#activation-prerequisites)
  verified and separately approved.
  No change here to agent routing, hooks, workflows or live execution.
