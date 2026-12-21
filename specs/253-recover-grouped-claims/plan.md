# Implementation Plan: Recover failed grouped review claims

**Branch**: `marvinbuss-grouped-review-claim-recovery` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/253-recover-grouped-claims/spec.md`

## Summary

A grouped review decision can stall after a failed round because the
preparation check uses one history source and reports a generic refusal.
The sweep then retires the claim based on elapsed time and an incomplete
view of the lock. The fix makes every grouped stage prove the claim's own
lock sequence from both existing history sources and report the first
failed check as a stable code with the next actor and action. The existing
sweep retires an expired claim only when one grouped run provably stopped
before publication and no writer remains. Otherwise it waits or names the
manual reset: delete the decision index after confirming that nothing was
published. Answers Q1–Q4 are recorded in the spec; the evidence is in
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3 (GitHub-hosted `ubuntu-latest` `python3`; locally 3.13), standard library only

**Primary Dependencies**: None new. Existing `gh` CLI calls through `gh_text`/`gh_pages` and GraphQL through `_review_query`/`_pr_nodes`

**Storage**: None. State stays in existing GitHub records: the decision index comment, review threads, the PR timeline, labels and Actions runs

**Testing**: `unittest` with synthetic fixtures and mocked GitHub reads and writes (`tooling/tests/test_triage_decisions.py`, `tooling/tests/test_sweep_replay.py`)

**Target Platform**: The triage sweep job and the triage workflow's preparation and publication steps on GitHub-hosted Linux runners, loaded from trusted `main`

**Project Type**: Repository automation scripts (CLI)

**Performance Goals**: At most one additional bounded GraphQL lock-event read per grouped check. At recovery, at most one jobs listing per attempt of each #N triage run since the claim

**Constraints**: No new permissions, secrets, trust source, workflow change or live experiment. Bounded PR-scoped reads (lock events: at most 10 pages of 100) under existing read deadlines. Never unlock, dispatch, retry or replay. Output contains no logins, comment bodies, codes or tokens

**Scale/Scope**: 1–30 entries per grouped response; one decision index per PR; PR timelines up to about 1,000 events

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
| --- | --- | --- |
| I. Specification before code | Bug #253 → `specs/253-recover-grouped-claims/`; restores FR-003, FR-004, FR-008 of #154 | Pass |
| II. Humans own decisions | Clarify Q1–Q4 answered by a human; analyze and approval still pending | Pass |
| III. Test-first | Each behavior gets a failing offline test before the change (tasks.md) | Pass |
| IV. One issue, one branch | Only this feature directory plus the tooling and docs that are the fix itself, as in #215 | Pass |
| V. Separation of duties | Copilot code review, spec review and CI remain independent | Pass |
| VI. Secure by default | No new permissions or secrets; hostile and malformed history tests; no sensitive output | Pass |
| VII. Simplicity | Reuses existing readers, writer controls and index rotation; rejected alternatives in research.md | Pass |
| Technology constraints | Python 3 stdlib, `unittest`, CI `python3 -m unittest discover -s tooling/tests -v`; no Python linter runs in CI, so follow existing style | Pass |

Post-design re-check: Pass. The design adds no dependency, permission or
shared-asset change outside the fix (see Project Structure).

## Design

1. **Claim lock sequence (FR-002).** Build two ordered lists of lock-label
   events (`labeled` = acquire, `unlabeled` = release): one from the verified
   REST timeline, one from a new GraphQL query for labeled and unlabeled
   events, filtered to the lock label. Both are bound to the selected head
   and use the existing paging guards. Compare kind, node identity and UTC
   second one for one. Repeated identities, same-second neighbours, missing
   identities, a page cap or a reordered history are `lock_incomplete`.
   A mismatch is `lock_disagrees`. See [the lock-sequence
   contract](contracts/lock-sequence.md).
   - **Selection**: both lists end with the same release, or both are
     empty. Otherwise do not claim (`lock_disagrees`, or wait if held).
   - **Preparation and publication**: since the claim time (inclusive),
     exactly one acquisition and no release (`lock_missing`,
     `lock_multiple`, `lock_released`).
   - **Recovery**: since the claim, starting with an acquisition, strictly
     alternating and ending with a release. A held lock means wait.
2. **First failed check (FR-003, FR-004).** A `GroupRefusal` exception,
   a subclass of `ValueError`, carries stage, code, next actor and action.
   `View.choose` records why it returned nothing, so a selection that
   checks the claim keeps its real cause. `validate_group` raises one coded
   refusal in the existing order: selection, claim, response, lock history,
   original, checkout, threads. The step error and the sweep row show one
   line ([status contract](contracts/grouped-status.md)).
3. **Recovery (FR-005, FR-006, Q1, Q3).** In the sweep's claim branch,
   replace "no lock and no active run means rotate" with the [recovery
   rules](contracts/recovery-rules.md):
   - Wait while any #N triage run since the claim is unfinished or the lock
     is held.
   - Rotate at once only for a completed round: its grouped run's
     `safe_outputs` succeeded. Existing behavior is kept.
   - Block with the reset action when a grouped or unclassifiable run
     started `safe_outputs` without success, or a triage reply cites the
     claimed response.
   - Otherwise wait for expiry, then require one grouped run that ended in
     failure and whose publisher never started in any attempt, a proven
     acquisition and release, and no effect. Recheck the live index, then
     refresh it once with a new code and the existing "Previous selection
     no longer applies" notice.
   Changes by others (head, response, access, later inline rounds) do not
   block recovery.
4. **Manual reset (Q4, FR-007).** Document it: after confirming the round
   published nothing, delete the **Review decisions** comment; the next
   sweep posts a fresh one. Preparation and publication already refuse a
   claim whose index is gone. Tests pin that.

### Intended behavior changes

| Situation | Today | After |
| --- | --- | --- |
| Failed round, lock released, inside 3 h | Rotates at once | Waits; recovers after expiry with proof |
| Expired claim, no run evidence | Rotates | Blocked: `run_missing`, reset |
| Grouped publication started, then failed | Rotates | Blocked: `publication_possible`, reset |
| Grouped round published successfully | Rotates | Rotates (unchanged) |
| Hosted histories disagree about lock events | Generic refusal at preparation; later time-based rotation | Not claimed at selection, or a coded refusal and a block |
| Hidden second acquisition since the claim | Accepted (REST count 1) | Refused: `lock_disagrees` |

## Project Structure

### Documentation (this feature)

```text
specs/253-recover-grouped-claims/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── grouped-status.md
│   ├── lock-sequence.md
│   └── recovery-rules.md
├── checklists/requirements.md
├── questions.md
├── gates.md
└── tasks.md            # /speckit-tasks
```

### Source Code (repository root)

```text
tooling/ci/
├── triage_sweep.py       # lock sequence, GroupRefusal, validate_group, recovery in grouped_decision, sweep row
└── triage_decisions.py   # View.choose records its refusal reason
tooling/tests/
├── test_triage_decisions.py   # new failing-first tests; fixtures supply both lock histories
└── test_sweep_replay.py       # decision replay fixture supplies agreeing lock histories
docs/process.md           # grouped decisions: what each status means, waiting and the reset
```

**Structure Decision**: Change the existing trusted sweep and decision
modules in place. Both are fetched from trusted `main` by the sweep, the
preparation step and the publication step, so no workflow or lock file
changes.

## Complexity Tracking

No constitution violations.
