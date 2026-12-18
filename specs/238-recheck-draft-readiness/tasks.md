# Tasks: Recheck tracked drafts when Copilot finishes

**Input**: [Spec](spec.md) · [Plan](plan.md) · [Contract](contracts/recheck.md)

Use existing Python fixtures. One commit per checkbox, tests first within
each change. T001 is the only intentionally failing push. Record results
in ledger history, not here.

## Phase 1: Setup and shared handoff

**Goal:** Reproduce the missing wake-up and restore a safe automatic path
before changing the detail shown to maintainers.

- [X] T001 Reproduce #237 in `tooling/tests/test_readiness.py` using the offline sweep fixture: a tracked, converged draft waits at second 0, the run ends at +8, the timeline ends at +10, no push or schedule occurs, and unrelated completions cannot substitute. Drive the automatic case only from captured dispatch and job outputs; compare a separate manual control for changed gate sources (FR-001, SC-001).
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_sweep_replay -v` (quickstart.md) must fail only because no targeted recheck is requested, not because a future module is missing. T002 restores this check with one in-place manual outcome and no promotion.
- [X] T002 Restore T001 with a single end-to-end route. First extend `tooling/tests/test_readiness.py` and `tooling/tests/test_sweep_replay.py` for trusted inputs, legacy records, ownership, malformed receipts, activity attribution, expiry, job dependencies and isolation. In `tooling/ci/ci_recovery.py` share attribution without weakening completed-session checks. In `tooling/ci/readiness.py` and `tooling/ci/readiness_github.py` reserve and verify the watch after activity publication, bind one dispatch receipt and revalidate under the existing lock. Implement the read-only deadline in `tooling/ci/readiness_wait.py` and wire both jobs in `.github/workflows/sdd-triage-sweep.yml` per contracts/recheck.md, including all normal-route exclusions and no recursion (FR-001–003, FR-005).
  Apply [data-model.md](data-model.md) `Tracking.watches`, `Watch.key`, `Watch.history`, `Watch.attempt` and `Watch.run_id`. Preserve canonical legacy bytes, fail closed on corrupt or oversized state, and keep ready/CI reservations independent.
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_sweep_replay -v` (quickstart.md) passes including T001, with no wait under the PR lock, no fallback from malformed input and no duplicate dispatch. Run `python3 tooling/ci/check_action_pins.py` and the pinned `go run` actionlint command in quickstart.md (CI Harness checks); expect no violations.

## Phase 2: User Story 1 — Show the maintainer what changed (P1)

**Independent test:** Both automatic and targeted manual rechecks leave the
changed-source PR in draft with matching guidance and one existing notice.

- [ ] T003 [US1] In `tooling/tests/test_readiness.py` first cover verified head and merge differences, invalid IDs, incomplete enumeration, unsafe or excessive names, generic failures, publication denial, holds and refresh. Carry verified script changes from `tooling/ci/readiness_github.py` to `tooling/ci/notify.py` using [data-model.md](data-model.md) `Handoff.scripts` and the notice contract. Preserve the compact first line, canonical restoration and safe fallback. Clear superseded details in `tooling/ci/status_block.py` (FR-004, SC-001).
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_sweep_replay -v` (quickstart.md) passes. Both surfaces retain exactly one separate verified line after refresh; no unsupported claim, injected markup, replacement comment or ready call.

## Phase 3: User Story 2 — Advance eligible drafts once (P1)

**Independent test:** Repeat the timeline with unchanged sources, overlapping
recovery and one disqualifying change at a time.

- [ ] T004 [US2] Extend `tooling/tests/test_readiness.py` and `tooling/tests/test_sweep_replay.py` with the eligible control and duplicate, delayed and reordered events. Exercise a finish during publication, timeline lag, competing sessions and triage, changed head or round, closed or manually advanced PR, both holds, revoked approval, failed checks, disabled policy, uncertain writes, slow calls, timeout and subsequent normal recovery (FR-001–005, SC-002–004).
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_sweep_replay -v` and `python3 -m unittest tooling.tests.test_continuation_wait tooling.tests.test_auto_continue -v` (quickstart.md) pass. Expect early stop on idle or a single 300-second cap, one eligible transition, no stale write, continuation or duplicate CI/review request, and no claim of a start without actual proof.

## Phase 4: Documentation and final validation

- [ ] T005 Document the five-minute window, verified script line, ordinary recovery after expiry or uncertain dispatch and manual recheck without resending writes in `docs/setup.md` under Cloud draft readiness. Run the offline scenarios in `specs/238-recheck-draft-readiness/quickstart.md` and compare both outcomes with the documented guidance.
  Check: `python3 -m unittest discover -s tooling/tests -v` (CI Harness checks) passes. Verify the existing default-branch PR-number-only manual recovery remains documented; no live rollout.

## Dependencies and implementation strategy

T001 → T002 → T003 (US1 minimum handoff) → T004 (US2 controls) → T005.
No parallel pushes: both stories share the replay fixtures. Within US1,
compare manual and automatic fixtures independently; within US2, run
eligible and stale variants independently. Neither story waives the other
or the final checks.
