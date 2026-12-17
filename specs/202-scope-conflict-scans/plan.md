# Implementation Plan: Scope SDD conflict scans

**Branch**: `copilot/feature-sdd-conflict-scans` | **Date**: 2026-12-17 | **Spec**: [#202](spec.md)

**Input**: Issue #202 and the maintainer's Option 1 decision in
[PR review](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#discussion_r4960161540).

## Summary

The existing implementation does not satisfy SC-005 on repeated `main` and
`copilot/*` pushes. A workflow-level concurrency group with the default
single-pending replacement could reduce started jobs for both same-ref
workloads, but GitHub compares group names without regard to case. A raw-ref
group can therefore replace a distinct case-sensitive ref's pending signal.
The workflow expression language also cannot safely distinguish case-only
default-branch roles. No GitHub-native candidate has yet been shown to meet
SC-005 and preserve exact branch, full-reconciliation and freshness coverage.

This plan records the candidate and the blocker; it does not authorize a
workflow change. Keep the current implementation unchanged until the
maintainer resolves the constraint conflict. Do not report projected or
simulated job savings as proof of a safe design.

## Technical Context

- **Language/runtime**: GitHub Actions YAML, Bash and Python 3 standard
  library on GitHub-hosted Ubuntu.
- **Dependencies/storage**: Existing `gh`, checkout and workflow token only.
  No new package, service, credential, database or durable store is approved.
- **Testing**: Existing Python `unittest`, pinned actionlint and
  `tooling/ci/check_action_pins.py`; commands are listed in
  [quickstart](quickstart.md).
- **Scope**: `tooling/ci/notify.py`, `.github/workflows/sdd-conflicts*.yml`,
  `.github/actionlint.yaml`, `tooling/tests/test_pr_state.py`,
  `tooling/tests/test_conflict_replay.py`, and the two recovery guides.
- **Acceptance invariant**: Preserve FR-001–008 and SC-001–005 as written.
  The new replay must compare `d071f5d` and the candidate under identical
  event times and runner availability, separately for redundant `main` and
  redundant `copilot/*` pushes. It must count actual job starts, not just
  workflow creations, pending replacements or API reads.
- **Unresolved constraint**: Native concurrency groups are case-insensitive.
  A per-ref group can merge distinct refs; a shared group can discard a
  different branch's only signal. Job-level `queue: max` retains pending
  work but does not replace pending jobs. Expressions also compare strings
  case-insensitively, while numeric coercion is not a safe discriminator for
  arbitrary refs or default names. See [research](research.md#option-1-review-github-native-queue-feasibility).
- **Live validation**: A deterministic replay is necessary but not sufficient
  to claim GitHub scheduler behavior. Once a safe candidate is approved, run
  controlled baseline and candidate pushes through GitHub Actions and compare
  workflow/job run records under the same runner availability. Do not activate
  an unapproved design or infer live results from a simulator.

## Constitution Check

- I–II: Requirements stay unchanged; the unsafe queue decision is returned
  to the maintainer. No implementation approval is implied.
- III: Replay tests must cover both runner-start savings and notice/freshness
  coverage before a workflow change.
- IV–V: Changes stay in this feature; separate reviews and human merge remain.
- VI: No permission expansion, secret, active-writer cancellation or
  untrusted-ref interpolation.
- VII: Alternatives and the unresolved trade-off are recorded in
  [research](research.md). No exception requested.

## Candidate and Decision Gate

The candidate to evaluate is workflow-level concurrency for an entire
conflict workflow run, grouped by the triggering ref, with the native
single-pending behavior and `cancel-in-progress: false`. Keeping the run in
the group until its conflict and freshness jobs finish could reduce starts
for repeated pushes to `main`; the same-ref group could reduce starts for
repeated `copilot/*` pushes. Keep a separate job-level writer lock so
different refs cannot publish concurrently.

This candidate is **not safe as specified**: GitHub treats case variants of a
concurrency group as the same group, so `copilot/x` and `Copilot/X` can
replace one another. A pending default push can also be replaced by a
case-variant ref, and the survivor's exact event does not represent both
scopes or freshness obligations. No workflow-expression discriminator has
been verified that preserves arbitrary case-sensitive refs and dynamic
default-branch names. Before implementation, the maintainer must choose which
constraint may change or provide another safe design. Do not weaken SC-005 or
FR-008 in this plan.

## Project Structure

### Feature artifacts

```text
specs/202-scope-conflict-scans/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/conflict-scan.md, tasks.md, questions.md, gates.md
└── checklists/requirements.md
```

### Source paths, only after a safe design is approved

1. `tooling/tests/test_conflict_replay.py`: scheduler model and before/after
   replay for `main`, `copilot/*`, mixed pushes and case-colliding refs.
2. `.github/workflows/sdd-conflicts.yml` and
   `.github/workflows/sdd-conflicts-push.yml`: admission and concurrency only
   if the replay proves signal coverage and start savings.
3. `tooling/ci/notify.py` and `tooling/tests/test_pr_state.py`: change only if
   the approved queue design requires notifier behavior changes.
4. `docs/setup.md` and `docs/process.md`: update measured costs and recovery
   instructions with the workflow change.

## Rejected or Blocked Alternatives

| Alternative | Decision |
| --- | --- |
| Keep job-level `queue: max` | Safe for pending work, but does not coalesce redundant jobs and has not met SC-005. |
| Replace pending work in a raw-ref concurrency group | Candidate savings are plausible, but group names are case-insensitive and can discard another exact ref's only signal. |
| One shared replaceable group | Can lose distinct branch coverage unless each surviving run performs full reconciliation, which conflicts with FR-002 and may increase reads. |
| Numeric coercion or case-insensitive equality for ref roles | Not safe for arbitrary names, case-only refs or dynamic default names; T009's restricted simple-name workaround does not solve `copilot/*`. |
| Add a service, durable event store or extra credential | Not within the issue's GitHub Actions-only/no-new-service-or-credential constraints; requires a human scope decision. |
| Weaken SC-005/FR-008 to accept read savings without start savings | Not adopted. The maintainer explicitly chose Option 1 and asked that both requirements remain. |

## Validation Gates

1. Before implementation approval, extend the deterministic replay with
   separately labeled redundant `main` and
   `copilot/*` workloads, using equal event timing and runner availability
   before and after. Keep workflow creations, starts, skips, replacements,
   API reads, notices and delay separate.
2. Include distinct case-colliding refs (including default/non-default role
   collisions), exact branch notification oracles, full reconciliation and
   freshness reminders. A candidate passes only with fewer starts in each
   required redundant workload and zero lost, duplicate, stale or ineligible
   notices. A candidate that fails this gate must not advance to approval.
3. After a candidate is approved and implemented, validate native queue
   behavior against controlled GitHub Actions workflow/job records before
   rollout. Compare the `d071f5d` baseline and candidate under matched runner
   availability; record unavailable evidence explicitly and do not represent
   the deterministic model as live evidence.
4. If no candidate meets all constraints, stop and ask the maintainer which
   constraint to revise. Do not implement or activate the unsafe candidate.
