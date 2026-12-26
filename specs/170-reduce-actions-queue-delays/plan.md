# Implementation Plan: Reduce Actions queue delays

**Branch**: `marvinbuss-reduce-actions-queue-delays` | **Date**: 2026-12-15 | **Spec**: [#170](spec.md)

**Input**: [Clarified specification](spec.md), including the 20-second review pickup limit.

## Summary

Reduce queue entries before selection, keep one trusted per-PR writer and
remove waits when live evidence already answers the question. Work only on
the sweep and its handoffs. Measure identical event streams before and after
without starting agents. No rollout or project CI change.

## Technical Context

- **Language and dependencies:** GitHub Actions YAML, existing pinned
  checkout, Bash, `gh`, Python 3 standard library. Use existing clients,
  timeline and continuation helpers; no new service or package.
- **Storage:** existing PRs, timelines, comments, ledgers and run history.
  No persistent event store. Synthetic fixtures live only in tests.
- **Testing:** `unittest`, fake time, stubbed GitHub calls, workflow contract
  checks and pinned actionlint. [Quickstart](quickstart.md) lists CI commands.
- **Platform:** existing GitHub-hosted Linux runners on GitHub.com; framework
  automation, not the adopter's application. No new credentials or settings.
- **Performance and scale:** one allocation per direct sweep; one running
  and at most one pending equivalent activity run per identity. Preserve
  pagination and independent per-PR progress. One 600-second review wait
  with 20-second pickup, one 300-second continuation wait per handoff, and
  the existing 30-second dispatch visibility hold. External queues excluded.

## Constitution Check

| Principle | Before research | After design |
| --- | --- | --- |
| I. Specification first | Dedicated issue and spec | All behavior mapped below |
| II. Human control | Q1 answered | Analysis and approval required before implementation |
| III. Test first | Deterministic evidence required | Each change begins with regression cases; separate convergence and CI |
| IV. Isolation | One branch, one issue | Only this feature and the shared harness it exists to change |
| V. Separation | No self-review or merge | Independent reviews remain required |
| VI. Secure defaults | No new permissions or pins | Trusted writer, read-only discovery, validated inputs, narrow lint check |
| VII. Simplicity | Reuse existing workflow | No new service; alternatives and rationale in [research](research.md) |

## Project Structure

### Documentation (this feature)

[Research](research.md), [data model](data-model.md), [routing contract](contracts/sweep.md),
[quickstart](quickstart.md), specification, checklist, questions, gate ledger
and task list live under `specs/170-reduce-actions-queue-delays/`.

### Source Code (repository root)

- `.github/workflows/sdd-triage-sweep.yml`: filter subscriptions and jobs,
  group safe activity before allocation, bypass discovery for known PRs,
  and retain one matrix writer. `.github/actionlint.yaml` scopes the
  compatibility rule to this file only.
- `.github/workflows/sdd-continuation-wait.yml`: avoid disabled and rerun
  checks before allocation; retain script guards for settings changes.
- `tooling/ci/triage_sweep.py` and `tooling/ci/continuation_wait.py`:
  validate scope, avoid unnecessary waiting and preserve fresh decisions.
- `tooling/tests/test_sweep_replay.py`, `test_gates.py`,
  `test_continuation_wait.py` and `test_auto_continue.py`: fixture-driven
  coverage, including the current shutdown races and safety boundaries.
- `docs/setup.md`, `docs/process.md`, `CHANGELOG.md`: operator behavior,
  upgrade constraints, recovery and measured results.

## Design and verification

1. **FR-001, FR-002, FR-003:** Remove redundant merge-group wakeups at
   subscription time. For each remaining event, evaluate the same eligibility
   conditions for grouping and job admission. An excluded event must never
   evict actionable work. Re-read the complete state rather than retaining
   just the last event's contents. Keep both CI and independent recovery:
   [research](research.md) explains why removing an entire event family,
   replacing checks by suites or limiting comments to commands is unsafe.
2. **FR-004, FR-005:** Use a single writer matrix fed by a safe singleton or
   successful nonempty discovery. Require explicit direct eligibility if
   discovery was skipped; a skip is not permission to write. Keep the same
   per-PR lock with non-replacing publication backlog. Never inject raw
   input into a matrix, shell or lock key. Preserve legacy PR spellings
   through validated discovery. Reject malformed or unscoped handoffs.
   Reject stale publication using a fresh head and eligibility comparison
   before dispatch or notice, preserving the relay's final verification.
3. **FR-006, FR-007:** A missed-request wait carries the observed request
   timestamp; only corroborated evidence can shorten the existing floor.
   With normal service, schedule reads from the last poll start, charging
   reads to the deadline. Stop on verified ineligibility. For continuation,
   check comments before the last session observation to avoid sleeping
   through shutdown, retain positive ownership and recheck before relay.
   Keep all necessary bounded waits off the writer lock except dispatch
   visibility. Reject slower polling, cron-only recovery and unverified
   completion shortcuts as detailed in [research](research.md).
4. **FR-008:** Freeze the baseline event trace before production changes.
   Test actual workflow conditions and helper outcomes, not just a table of
   desired totals. Keep raw counts, assumptions and shortfalls with the
   operator documentation. Report fewer opportunities to queue, not measured
   live latency or cost savings.

## Complexity Tracking

No constitutional exception. A path-specific lint compatibility rule is
needed only because the pinned linter rejects the documented queue key.
Removing that rule after linter support lands must not change queue behavior.
