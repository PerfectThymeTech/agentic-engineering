# Implementation Plan: Consistent pending review decisions

**Branch**: `copilot/bug-fix-sdd-gates-count` | **Date**: 2026-12-17 | **Spec**: [#215](spec.md)

## Summary

Remove the short label window, not the pending-decision safeguard. Before
using a round boundary to decide a resolved thread, corroborate it against
an independent history. Keep diagnostic prefix counts separate from
verified results that can drive a gate or agent.

## Technical Context

- Existing GitHub-hosted Linux Actions jobs, Python 3 standard library and
  `gh` for gates, sweep and snapshot; JavaScript in pinned `github-script`
  for the pre-check. Retain workflow trust boundaries and permissions.
- No persistent state, new services, packages or retries. Reuse one primary
  history per observation and at most one corroborating traversal shared
  across decisive threads. Never reuse results across jobs or rounds.
- Offline Python `unittest` with the existing Node and snapshot adapters.
  See [quickstart](quickstart.md) for CI commands including actionlint,
  action pins and gh-aw compilation.

## Constitution Check

Before and after design: I–II, #215 and the recorded Q1 answer define
scope; implementation requires separate approval. III, failing regression
first. IV–V, one dedicated harness bug, independent reviewers and human
merge. VI–VII, fixed diagnostics, synthetic fixtures, existing pinned tools,
no new permissions or persistent state. No exceptions.

## Project Structure

### Documentation (this feature)

[Investigation](research.md) · [Decision model](data-model.md) ·
[Reader contract](contracts/review-history.md) · [Validation](quickstart.md)

### Source Code (repository root)

1. Extend `tooling/tests/test_gates.py` with one deterministic fixture
   exercising page traversal, decisions, workflow pre-check and locked
   snapshot. First show the missing-lock failure. Recheck #185 before
   shared edits and preserve its separate finding checks.
2. In `tooling/ci/triage_sweep.py` keep `awaited_decision` and
   `pending_escalation` as policy. Verify the observation at the input
   boundary for gate counting, sweep dispatch and live decision validation.
   Use the paginated REST timeline already needed for grouped history;
   independently page GraphQL label additions only for decisive cases.
   Do not change the unrelated review waiter.
3. In `.github/workflows/sdd-review-triage.md` page GraphQL label
   additions separately from threads in the pre-check and snapshot.
   Corroborate decisive cases via the paginated REST issue timeline.
   Apply the same contract in both embedded runtimes; test parity rather
   than loading executable code from a PR in a privileged job. Regenerate
   `sdd-review-triage.lock.yml` with the CI compiler on each source change.
4. In `.github/workflows/sdd-gates.yml` pass the actual revision selected
   by the harness picker without changing selection. Emit safe coverage
   diagnostics in both readers. Fail the count step before publishing
   counts on uncertainty; avoid stale triage advice. Document recovery
   in `docs/process.md`.

## Alternatives

Increasing a window or trusting the final page misses silent truncation.
Always fetching two histories wastes requests on invariant decisions.
Comparing raw totals conflates different event types. Accepting resolution
or retrying a no-work round loses genuine instructions. None meets Q1.
