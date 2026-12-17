# Implementation Plan: Scope SDD conflict scans

**Branch**: `copilot/feature-sdd-conflict-scans` | **Date**: 2026-12-17 | **Spec**: [#202](spec.md)

**Input**: Issue #202 and @marvinbuss's Q1: B answer on PR #211, which
limits pending-run replacement to a provably safe subset without restricting
branch creation or scanning.

## Summary

The human's Q1 answer keeps GitHub-native operation and allows replacement
only for a bounded set whose exact ref identity and branch role are provable.
The proposed boundary is an ASCII lowercase admission route: existing
simple-name refs plus single-segment lowercase `copilot/<slug>` refs. GitHub's
workflow syntax documents branch patterns but not their case sensitivity, so
these refs are not eligible unless a live check proves that case variants do
not enter the replaceable route. Candidate events equal or case-fold-equal to
the configured default, or failing the role guard, remain non-replacing.
Every other ref still enters the full scanner; eligibility affects queue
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
- **Unresolved trade-off**: Native groups are case-insensitive, and expression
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
- VII: Alternatives and the unresolved trade-off are recorded in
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

The approach is not approved for implementation. Fresh analysis must decide
whether limiting replacement this way is compatible with the eligible-ref
criterion and whether the disclosed `main` regression is acceptable. If a
safe route or sufficient actual scheduler evidence cannot be established,
return that trade-off to the maintainer rather than relaxing exact coverage
or representing a deterministic replay as live proof.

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
| Replace pending work for every raw ref | Rejected: case-insensitive groups can discard another exact ref's only signal. The bounded lowercase route is the only candidate retained for evaluation. |
| One shared replaceable group | Can lose distinct branch coverage unless each surviving run performs full reconciliation, which conflicts with FR-002 and may increase reads. |
| Numeric coercion or case-insensitive equality for ref roles | Not safe for arbitrary names, case-only refs or dynamic default names. Retain the conservative isolation guard and test its boundaries. |
| Add a service, durable event store or extra credential | Not within the issue's GitHub Actions-only/no-new-service-or-credential constraints; requires a human scope decision. |
| Count API-read savings as runner savings | Rejected. SC-005 counts started jobs and FR-008 requires before/after replay and recovery evidence. |

## Validation Gates

1. Before implementation approval, settle the proposed subset and model
   event-time role changes, default/case-fold collisions, numeric names and
   the `copilot/<slug>` route. GitHub's published filter documentation does
   not establish case-sensitive admission; treat the route as unproven and
   all candidate refs as ineligible until actual workflow records validate
   it. Every excluded ref must still enter a non-replacing scan path.
2. Use actual GitHub run/job records to define separate redundant `main` and
   `copilot/*` event sequences, then replay baseline and candidate models
   under identical event times and runner availability. Include exact
   notification oracles, full reconciliation, freshness, active writers,
   starts, skips, cancellations, reads and delays. Report ineligible
   workloads and regressions rather than dropping them.
3. After fresh analysis and separate implementation approval, implement only
   the approved boundary without activating it. A maintainer-authorized
   activation is required to validate candidate admission and scheduling
   against actual GitHub workflow/job records; the PR branch cannot provide
   that evidence. Do not claim SC-005 savings or proceed to rollout without
   the live evidence.
4. If the proposed safe subset cannot satisfy the eligible-workload goal, or
   no live candidate preserves exact coverage, stop and ask the maintainer
   which requirement or constraint may change. Do not implement or activate
   an unsafe candidate.
