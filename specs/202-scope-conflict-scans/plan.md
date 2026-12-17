# Implementation Plan: Scope SDD conflict scans

**Branch**: `copilot/feature-sdd-conflict-scans` | **Date**: 2026-12-17 | **Spec**: [#202](spec.md)

**Input**: Issue #202, the bounded-ref clarification and
[analysis pass 4, A/A](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7803725313).

## Summary

The human's Q1 answer keeps GitHub-native operation and allows replacement
only for a bounded set whose exact ref identity and branch role are provable.
The proposed boundary is an ASCII lowercase admission route: existing
simple-name refs plus single-segment lowercase `copilot/<slug>` refs. GitHub's
workflow syntax documents branch patterns but not their case sensitivity, so
these refs are not eligible unless a live check proves that case variants do
not enter the replaceable route. Candidate events equal or case-fold-equal to
the configured default, or failing the role guard, remain non-replacing.
Other feature refs still get exact head/base scans; eligibility affects queue
replacement, not branch creation or scan scope.

If the filter's case behavior is verified, this boundary could coalesce
eligible repeated `copilot/*` pushes while avoiding case-fold collisions. A
default `main` push is deliberately ineligible, so the proposed policy does
not demonstrate fewer starts for the actual `main` workload. If the route
cannot be proven, none of its refs can be eligible. The required replay must
report these outcomes separately rather than claim SC-005 is met for them.
No workflow change, activation, or implementation is authorized by this
planning revision.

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
- **Acceptance invariant**: Preserve FR-001–009 and SC-001–005. The replay
  must compare `d071f5d` and the proposed boundary under identical event
  times and runner availability, separately for actual redundant `main` and
  `copilot/*` pushes, including case collisions and default-role changes. It
  must count actual job starts, not just workflow creations, pending
  replacements or API reads, and disclose any workload that is ineligible or
  regresses.
- **Retained trade-off**: Native groups are case-insensitive, and expression
  comparisons cannot prove exact role for every possible default ref. The
  conservative boundary avoids those collisions by routing ambiguous refs
  through non-replacing execution; it may therefore fail the main-workload
  start-savings goal. See
  [research](research.md#option-b-bounded-replacement-eligibility).
- **Live validation**: A deterministic replay is necessary but not sufficient
  to claim GitHub scheduler behavior. Once a safe candidate is approved, run
  controlled baseline and candidate pushes through GitHub Actions and compare
  workflow/job run records under the same runner availability. Do not activate
  an unapproved design or infer live results from a simulator.

## Constitution Check

- I–II: The human clarification updates replacement eligibility; branch
  creation, scan scope and notification guarantees remain intact. No
  implementation approval is implied.
- III: Replay tests must cover both runner-start savings and notice/freshness
  coverage before a workflow change.
- IV–V: Changes stay in this feature; separate reviews and human merge remain.
- VI: No permission expansion, secret, active-writer cancellation or
  untrusted-ref interpolation.
- VII: Alternatives and the retained trade-off are recorded in
  [research](research.md). No exception requested.

## Proposed Boundary and Decision Gate

Evaluate workflow-level single-pending replacement only for events admitted
by an ASCII lowercase route: existing `[a-z0-9]+` names and single-segment
`copilot/[a-z0-9-]+` names. GitHub's filter documentation does not state
whether matching is case-sensitive; prove that case variants take the
non-replacing route before using this boundary. A candidate may join a
per-ref replacement group only when event ref metadata is present and
consistent and the full ref is case-insensitively unequal to the configured
default. Isolate all equality cases, including exact defaults, case-only
variants and numeric names; this avoids relying on numeric coercion to infer
role. Deleted pushes, Dependabot events, missing metadata and unrecognized
names remain non-replacing. The reusable workflow continues to apply exact
case-sensitive scan and freshness guards. Never use a group match as evidence
that two refs are equal.

The boundary does not prevent creation of any branch and does not skip
scanning any push. The lower-case `copilot/<slug>` subset is the candidate
for coalescing; uppercase, nested, punctuation-bearing or otherwise
unrecognized `copilot/*` refs remain on the existing non-replacing path.
Default `main` is excluded because case-only default-role changes cannot be
proven safe before workflow-level scheduling. It must still be replayed and
reported as a start-savings regression. If a live filter check cannot prove
case-sensitive admission, all candidate refs remain ineligible. Keep the
existing independent writer and freshness queues and never cancel an active
writer.

Q1 retains this boundary for evaluation, not as proof of savings. Q2 requires
a reversible pre-merge trial. A push uses the workflow at the pushed commit:
this PR can supply live evidence for its own ref but cannot reproduce a
default `main` push. Neither implementation approval nor a PR push authorizes
replacement.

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
   after the replay screens for coverage and plausible savings.
3. `tooling/ci/notify.py` and `tooling/tests/test_pr_state.py`: change only if
   the approved queue design requires notifier behavior changes.
4. `docs/setup.md` and `docs/process.md`: update measured costs and recovery
   instructions with the workflow change.

## Rejected or Blocked Alternatives

| Alternative | Decision |
| --- | --- |
| Keep job-level `queue: max` | Safe for pending work, but does not coalesce redundant jobs and has not met SC-005. |
| Replace pending work for every raw ref | Rejected: case-insensitive groups can discard another exact ref's only signal. The bounded lowercase route is the only candidate retained for evaluation. |
| One shared replaceable group | Can lose distinct branch coverage unless each surviving run performs full reconciliation, which conflicts with FR-002 and may increase reads. |
| Numeric coercion or case-insensitive equality for ref roles | Not safe for arbitrary names, case-only refs or dynamic default names. Retain the conservative isolation guard and test its boundaries. |
| Add a service, durable event store or extra credential | Not within the issue's GitHub Actions-only/no-new-service-or-credential constraints; requires a human scope decision. |
| Count API-read savings as runner savings | Rejected. SC-005 counts started jobs and FR-008 requires before/after replay and recovery evidence. |

## Validation Gates

1. **T010, after implementation approval:** replay the [recorded sequences](research.md#pass-4-replay-inputs)
   against `d071f5d` and the candidate with identical runner windows. Model
   the baseline's own single pending conflict slot, not just the current
   branch's `queue: max`. If no eligible trace saves a start while preserving
   coverage, stop for redesign before changing workflows.
2. **T011–T013, replacement off:** test the [admission guard](contracts/conflict-scan.md#admission)
   before the first workflow push. Check that the opt-in is absent, including
   inherited variables; stop if uncertain. Ship complementary filters and
   the guard together. All candidate calls, including simple refs, use unique
   per-run groups while off. The two independent job queues still run.
3. **T014, pre-merge only:** require separate written maintainer authorization
   naming the tested SHA, isolated GitHub test repository, refs, time window,
   runner evidence and rollback owner. The maintainer performs the
   [paired trial and recovery](quickstart.md#pre-merge-trial); no production
   pushes, settings changes or merge for the experiment. First verify
   admission with replacement off, then test replacement only in isolation.
4. **Stop conditions:** no suitable environment, unverifiable admission or
   runner availability, fewer than one saved eligible start, lost coverage or
   failed recovery leaves T014 incomplete. Return to human analysis; never
   substitute simulation, read savings or post-merge evidence. Even success
   leaves production off pending convergence, independent reviews, human
   merge and a separate rollout decision.
