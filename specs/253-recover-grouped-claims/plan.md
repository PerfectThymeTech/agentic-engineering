# Implementation Plan: Recover failed grouped review claims

**Branch**: `marvinbuss-grouped-review-claim-recovery` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/253-recover-grouped-claims/spec.md`

## Summary

A grouped review decision can stall after a failed round because the
preparation check uses one history source and reports a generic refusal.
The sweep then retires the claim based on elapsed time and an incomplete
view of the lock. The fix makes every grouped stage prove the claim's own
lock sequence from both existing history sources and report the first
failed check as a stable code with the next actor and action. The sweep
never retires a failed claim itself (Q18): the current contract cannot bind
a failed run and its lock pair to the exact claim or give the sweep
exclusive writer control. It keeps the claim, waits while a round is
unfinished or inside the three-hour window, and then names the manual reset:
delete the decision index after confirming that nothing was published.
Automatic retirement is [#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).
The sweep never rewrites a claimed index either (Q23): GitHub has no
conditional comment update, so a write after any reread could overwrite a
person's newer edit. A completed round keeps its claim and reports
`rotation_unproven`; the maintainer confirms the round's replies and
deletes the index. Answers Q2, Q4, Q18–Q20 and Q23 are recorded in the
spec (Q1 and Q3 are superseded by Q18); the evidence, including the PR #266
review findings, is in [research.md](research.md#pr-266-review-findings).

## Technical Context

**Language/Version**: Python 3 (GitHub-hosted `ubuntu-latest` `python3`; locally 3.13), standard library only

**Primary Dependencies**: None new. Existing `gh` CLI calls through `gh_text`/`gh_pages` and GraphQL through `_review_query`/`_pr_nodes`

**Storage**: None. State stays in existing GitHub records: the decision index comment, review threads, the PR timeline, labels and Actions runs

**Testing**: `unittest` with synthetic fixtures and mocked GitHub reads and writes (`tooling/tests/test_triage_decisions.py`, `tooling/tests/test_sweep_replay.py`)

**Target Platform**: The triage sweep job and the triage workflow's preparation and publication steps on GitHub-hosted Linux runners, loaded from trusted `main`

**Project Type**: Repository automation scripts (CLI)

**Performance Goals**: At most one additional bounded GraphQL lock-event read per grouped check. At recovery, at most one jobs listing per attempt of each #N triage run since the claim

**Constraints**: No new permissions, secrets, trust source, workflow change or live experiment. Bounded PR-scoped reads (lock events: at most 10 requests of 100; an 11th is never issued) under existing read deadlines. Never unlock, dispatch, retry or replay. Output contains no logins, comment bodies, codes or tokens

**Scale/Scope**: 1–30 entries per grouped response; one decision index per PR; PR timelines up to about 1,000 events

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
| --- | --- | --- |
| I. Specification before code | Bug #253 → `specs/253-recover-grouped-claims/`; restores FR-003, FR-004, FR-008 of #154 | Pass |
| II. Humans own decisions | Clarify Q1–Q4, Q18–Q20 and Q23 answered by a human (Q1, Q3 superseded); analyze and approval pending for this revision. The sweep never retires a failed claim or rewrites a claimed index; a maintainer decides the reset | Pass |
| III. Test-first | Each behavior gets a failing offline test before the change (tasks.md) | Pass |
| IV. One issue, one branch | Only this feature directory plus the tooling and docs that are the fix itself, as in #215 | Pass |
| V. Separation of duties | Copilot code review, spec review and CI remain independent | Pass |
| VI. Secure by default | No new permissions or secrets; hostile and malformed history tests; no sensitive output | Pass |
| VII. Simplicity | Reuses existing readers and writer controls; removes the completed-round reread and rotation; rejected alternatives in research.md | Pass |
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
   identities, a reordered history or a tenth page that still reports more
   are `lock_incomplete`. The lock pager stops before an eleventh request;
   the routine readers keep their paging (E7).
   A mismatch is `lock_disagrees`. See [the lock-sequence
   contract](contracts/lock-sequence.md).
   - **Selection**: both lists end with the same release, or both are
     empty. Otherwise do not claim (`lock_disagrees`, or wait if held).
   - **Preparation and publication**: since the claim time (inclusive),
     exactly one acquisition and no release (`lock_missing`,
     `lock_multiple`, `lock_released`).
   - **Recovery**: since the claim, starting with an acquisition, strictly
     alternating and ending with a release. A held lock means wait. The
     result only selects the wait or the reported reason; it never proves a
     run owned the pair and never retires a failed claim (E5).
2. **First failed check (FR-003, FR-004).** A `GroupRefusal` exception,
   a subclass of `ValueError`, carries stage, code, next actor and action.
   `View.choose` records why it returned nothing, so a selection that
   checks the claim keeps its real cause. `validate_group` raises one coded
   refusal in the existing order: selection, claim, response, lock history,
   original, checkout, threads. The step error and the sweep row show one
   line ([status contract](contracts/grouped-status.md)). New codes:
   `reset_required` and `rotation_unproven` at recovery; `original_unverified`
   also at selection (Q20). `recovered` and `index_unreadable` (the reread
   that Q23 removes) are removed.
3. **Claim evaluation (FR-005, FR-006, Q18, Q19, Q23).** The sweep's claim
   branch runs before any selection work and uses only recovery evidence
   ([recovery rules](contracts/recovery-rules.md)):
   - Block on unreadable or disagreeing lock history; wait while the lock is
     held or any #N triage run since the claim is unfinished.
   - Block as `run_unverifiable` on any incomplete run or job listing.
   - Block as `publication_possible` when a run of unknown kind ran its
     publisher in any attempt, success included (Q19, E2). This comes before
     the completed-round check.
   - Report a completed round without writing (Q23, E5009900275): exactly
     one grouped run whose `safe_outputs` succeeded and never ran without
     success. The claim stays, nothing is read again or written, and the
     line is `rotation_unproven` with the manual step: confirm the round's
     replies, then delete the index. The sweep makes no claimed-index write
     at all, so a person's edit can never be overwritten; the
     `fetch_index_comment` reread goes.
   - Block as `publication_possible` when a grouped publisher started
     without success or a trusted triage reply cites the claim.
   - Wait inside the three-hour window (`waiting` with the recheck time).
   - After it, report the specific blocker that applies (`run_missing`,
     `run_ambiguous`, `lock_missing`, `run_unverifiable`), otherwise
     `reset_required`. None of them writes; every one names the manual
     reset. There is no automatic retirement (Q18, E1, E3, E4, E5, E9).
   - A claimed index reaches no `refresh_index` call: every claimed outcome
     returns before it. Only an unclaimed index is refreshed or rotated, and
     the dispatch path writes the claim to an unclaimed index as before.
4. **Manual reset (Q4, Q23, FR-007).** Document it: after confirming the
   round published nothing, or for `rotation_unproven` after confirming the
   round's replies, delete the **Review decisions** comment; the next
   sweep posts a fresh one. Preparation and publication already refuse a
   claim whose index is gone. Tests pin that. The guide links #267 for
   automatic retirement.
5. **Selection lookup (FR-003, Q20, E8).** Only an unclaimed index chooses a
   response and checks its original. A lookup that fails or returns
   malformed data is `original_unverified` at the selection stage: nothing is
   claimed, nothing is written, and the line goes to the sweep row. A
   verified edited or hidden original stays `selection_missing`.

### Intended behavior changes

| Situation | Before #253 | After |
| --- | --- | --- |
| Failed round, lock released, inside 3 h | Rotates at once | Waits (`waiting`, recheck time) |
| Failed round, after 3 h, no other blocker | Rotates | Keeps the claim: `reset_required`, manual reset |
| Expired claim, no run evidence | Rotates | Blocked: `run_missing`, reset |
| Grouped publication started, then failed | Rotates | Blocked: `publication_possible`, reset |
| Run of unknown kind whose publisher ran (even successfully) | Rotates | Blocked: `publication_possible`, reset |
| Grouped round published successfully | Rotates | Keeps the claim, no write: `rotation_unproven`, manual reset after confirming the replies (Q23) |
| Hosted histories disagree about lock events | Generic refusal at preparation; later time-based rotation | Not claimed at selection, or a coded refusal and a block |
| Hidden second acquisition since the claim | Accepted (REST count 1) | Refused: `lock_disagrees` |
| Original unreadable while selecting | Sweep error or abort | No claim: `original_unverified` at selection |
| Lock history longer than 10 pages | 11th page requested, then refused | 10 requests, then `lock_incomplete` |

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
├── triage_sweep.py       # lock sequence and pager cap, GroupRefusal, validate_group, claim evaluation in grouped_decision, sweep row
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
