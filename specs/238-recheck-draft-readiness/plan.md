# Implementation Plan: Recheck tracked drafts when Copilot finishes

**Branch**: `copilot/fix-draft-readiness-check` | **Date**: 2026-12-18 | **Spec**: [#238](spec.md)

**Input**: [P7M4K decisions](spec.md#clarifications) and the [#182 readiness contract](../182-promote-cloud-drafts/spec.md#functional-requirements).

## Summary

When the trusted sweep publishes an activity wait for an otherwise complete
cloud draft, reserve one targeted run of the same workflow. Its read-only
job waits outside the per-PR queue for up to five minutes. On confirmed
inactivity the existing sweep job takes the queue and runs only readiness
with fresh evidence. A finish never authorizes a write. Use the same
verified script-change guidance for automatic and manual rechecks.

## Technical Context

- **Runtime:** Python 3 standard library and the existing `gh` transport on
  GitHub-hosted Ubuntu. No new framework, service, dependency or credential.
- **Storage:** Extend the verified bot tracking comment, not the editable PR
  body. A watch reservation is separate from ready and CI attempts.
- **Budget:** One dispatch per draft identity and session. Poll immediately,
  then every 30 seconds within one 300-second monotonic deadline including
  API reads and sleeps. Queue time is not monitoring time.
- **Verification:** Offline `unittest` fixtures, `check_action_pins.py`
  and CI's pinned actionlint for ordinary workflows. See [commands](quickstart.md).

## Constitution Check

Before research and after design: compatible with I–VII. This dedicated bug
PR owns #238 only. Human clarification precedes planning; implementation
needs separate approval. Start with a failing offline replay. Keep independent
reviews, CI, trusted default-branch execution, existing grants, pinned actions
and human merge authority. Test untrusted inputs and lost responses. Use
scoped Conventional Commits ending in `Refs #238`. No exceptions requested.

## Project Structure

### Documentation (this feature)

[Evidence](research.md) · [Watch identity and lifecycle](data-model.md) ·
[Workflow and notice contract](contracts/recheck.md) · [Offline replay](quickstart.md)

### Source Code (repository root)

1. **Observe and reserve (FR-001/002).** In `tooling/ci/readiness_github.py`
   distinguish a uniquely attributable final agent run from generic activity
   (including triage and pending requests). Retain the run identity across
   the active-to-finished race. Reuse the attribution checks in
   `tooling/ci/ci_recovery.py` without relaxing its completed-session rule.
   After successful activity publication, verify the current tracking record,
   reserve through `tooling/ci/readiness.py` and dispatch with the existing
   receipt-returning API. A completed run with a lagging timeline still needs
   coverage. Check immediately if the finish raced publication.
2. **Wait and return (FR-001/002/003).** Add a distinct `readiness` input
   and read-only job to `.github/workflows/sdd-triage-sweep.yml`. Use
   `tooling/ci/readiness_wait.py` for bounded observation. Return through
   job dependencies, not a second dispatch. Require a positive result and
   revalidate identity under the existing sweep lock. Only a normal sweep
   can arm monitoring; the return cannot start another wait.
3. **Decide and publish (FR-003/004/005).** Reuse `sweep`, `promote_tracked`,
   hold history, reservations and start verification without shortcuts.
   Carry a typed verified tree difference from `_gate_sources` rather than
   parsing exceptions. Compare immutable trees for bounded, safe names.
   Extend `tooling/ci/notify.py` rendering and canonical reconstruction;
   clear details when `tooling/ci/status_block.py` supersedes the decision.
4. **Prove recovery.** Extend `tooling/tests/test_readiness.py` and
   `tooling/tests/test_sweep_replay.py` and document the limit and existing
   manual recovery in `docs/setup.md`. No live rollout.

## Alternatives rejected

- Scheduled or unrelated wakes alone reproduce the stale wait. A broad
  cloud completion trigger cannot establish the final PR head.
- Sleeping inside the sweep blocks other work and exceeds the readiness
  step timeout. The continuation waiter requires unfinished work and a
  separate opt-in. A second workflow or return dispatch adds another handoff.
- Run-list deduplication alone cannot rule out a lost dispatch response.
  A new writer or external store would duplicate existing ownership checks.
- Inferring script changes from a failed check or PR diff alone can mislabel
  missing evidence and misses differences in the tested merge.
