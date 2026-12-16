---
feature: 165-automatic-ci-recovery
issue: 165
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 4
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 7
converge_gap_passes: 1
review_rounds: 17
updated: 2026-12-16
---

# Gate ledger: 165-automatic-ci-recovery

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Don't mark a gate as passed
on the human's behalf.

| Key | Meaning |
| --- | --- |
| `awaiting` | Who must act next: `human` (open questions), `agent`, or `none` |
| `clarify` | `passed` only when a fresh clarify scan finds **no** remaining questions |
| `analyze` | `passed` only when a fresh analyze pass reports **no** unresolved findings |
| `accepted_risks` | LOW/MEDIUM analyze findings that the human explicitly accepted (listed below) |
| `approval` | The human approved the plan and tasks for implementation |
| `converge` | `/speckit-converge` reported `Converged` |
| `converge_gap_passes` | Nonconverging passes since the last explicit answer to the converge gate, across sessions |
| `review_rounds` | Rounds of automated review triage on the pull request (decisions are in the PR's triage summary comments) |

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-15 — clarify round 1: waiting for live Q1 on enablement and eligible PRs
- 2026-12-15 — clarify round 1: 5 answered, 0 deferred
- 2026-12-15 — clarify round 2: 3 answered, 0 deferred
- 2026-12-15 — clarify passed after 2 rounds; fresh scan found no remaining questions
- 2026-12-15 — plan created or updated
- 2026-12-15 — tasks created or updated
- 2026-12-15 — analyze pass 1 I1 HIGH: @marvinbuss chose A, bind signed state to verified GitHub edit history and restrict the signing key to default-branch recovery
- 2026-12-15 — analyze pass 1 I2 HIGH: @marvinbuss chose A, isolate recovery in a default-branch environment after triage; plan changed and downstream gates reopened
- 2026-12-15 — analyze pass 1 C1 HIGH: @marvinbuss chose A, added canonical fields and regenerated task citations without changing IDs; T011 now covers the isolated job
- 2026-12-15 — tasks created or updated
- 2026-12-15 — analyze passed after 2 passes; waiting for approval
- 2026-12-15 — approved for implementation by @marvinbuss
- 2026-12-15 — implement session: T001–T002 (Phase 1: Setup (trusted configuration))
- 2026-12-15 — T001 and T002: 10 offline settings and policy tests passed; verified the documented JSON example independently. No workflow or live setting changed.
- 2026-12-15 — paused after T002: Phase 1: Setup (trusted configuration) done
- 2026-12-15 — resumed: T003, offline Phase 2
- 2026-12-15 — implement session: T003–T004 (Phase 2: Foundational (eligibility and durable ownership))
- 2026-12-15 — T003 and T004: 30 recovery, 27 continuation and 39 triage sweep tests passed offline. Local checkpoints only; no GitHub changes.
- 2026-12-15 — paused after T004: Phase 2: Foundational (eligibility and durable ownership) done
- 2026-12-15 — resumed: T005, Phase 2 commits pushed unchanged
- 2026-12-15 — implement session: T005–T006 (Phase 3: User Story 1 - Retry transient failures)
- 2026-12-15 — T005 and T006: 49 recovery, 27 continuation and 39 triage sweep tests passed with offline fixtures. No live retry or repair requests.
- 2026-12-15 — paused after T006: Phase 3: User Story 1 - Retry transient failures done
- 2026-12-15 — resumed: T007, repair and verification
- 2026-12-15 — implement session: T007–T008 (Phase 4: User Story 2 - Repair and verify)
- 2026-12-15 — T007 and T008: 65 recovery, 9 agent rules, 27 continuation and 39 triage sweep tests passed offline. No live repair or review requests.
- 2026-12-15 — paused after T008: Phase 4: User Story 2 - Repair and verify done
- 2026-12-15 — resumed: T009, bounded stops and notifications
- 2026-12-15 — implement session: T009–T010 (Phase 5: User Story 3 - Stop and notify)
- 2026-12-15 — T009 and T010: 81 recovery, 27 continuation, 39 triage sweep and 7 notification tests passed offline. No live recovery or notification requests.
- 2026-12-15 — paused after T010: Phase 5: User Story 3 - Stop and notify done
- 2026-12-15 — resumed: T011, default-off integration and documentation
- 2026-12-15 — implement session: T011–T012 (Phase 6: Integration and documentation)
- 2026-12-15 — T011 and T012: 90 recovery, 50 sweep/notification/model documentation, 9 agent rules and 27 continuation tests passed offline. Action pins and pinned actionlint passed. No live activation.
- 2026-12-15 — implementation complete
- 2026-12-15 — converge pass 1: offline replays found F1–F4, appended T013–T016 for job-level verification, manual resolution and current status evidence
- 2026-12-15 — paused in converge after pass 1: T013–T016 require a fresh implementation session after Phase 6
- 2026-12-15 — resumed: T013, first convergence corrections
- 2026-12-15 — implement session: T013–T016 (Phase 7: Convergence)
- 2026-12-15 — implementation complete: T013–T016 passed 94 offline recovery tests
- 2026-12-15 — converged after 2 passes; tests green. F1–F4 verified. 333 tests: 329 passed in discovery and all 4 local skips passed separately with prerequisites. Action pins, pinned actionlint, ShellCheck, PSScriptAnalyzer 1.24.0 (one warning, no errors) and gh-aw validation passed. Offline recovery only.
- 2026-12-15 — review round 1: 2 applied, 0 rejected, 5 escalated
- 2026-12-15 — review round 2: 3 applied, 0 rejected, 1 escalated
- 2026-12-15 — PR #167: maintainer decision 4934572021 changes the credential design. Keep clarification, reopen tasks, analysis, approval, implementation and convergence; no configuration or permission grant authorized.
- 2026-12-15 — plan updated: protected Variables-only reader, statuses read, live opt-out and independent verification; decisions 4934572061, 4934572051, 4934572025, 4934572045 and 4934572021
- 2026-12-15 — tasks updated: T017–T020 separate settings access and review remediation; implementation remains blocked until fresh analysis and human approval
- 2026-12-15 — analyze pass 3 I3 HIGH: T020 needs a maintainer decision on the independent source of expected required checks (review thread 4934920869); no implementation approval
- 2026-12-15 — review round 3: 1 applied, 0 rejected, 7 escalated; decision 4934572021 already carried out by the plan, contract and task updates. Decided fixes 4934572061, 4934572051, 4934572025 and 4934572045 and new findings wait for T018–T020 approval
- 2026-12-15 — review round 4: 0 applied, 0 rejected, 1 escalated; decision 4936898831 answers analyze I3 (option A, active rulesets, fail closed) and waits for T020 after fresh analysis and approval
- 2026-12-15 — review round 5: 0 applied, 0 rejected, 3 escalated; decisions 4936937201 (T020: change requests stay active across revisions until the same reviewer approves or dismissal), 4936937215 (T019: every repair round's failed contributors must pass on the final revision, by workflow) and 4936937227 (T018: verification completes passing retries without refunding spend) wait for fresh analysis and approval
- 2026-12-15 — analyze pass 3 I3: @marvinbuss chose active base rulesets with provider binding and fail-closed classic protection coverage, decision 4936898831. Recheck updated tasks before approval.
- 2026-12-15 — review decisions 4936937227, 4936937215, 4936937201: settle verified retries, retain every open repair contributor and honor active cross-revision change requests; T018–T020 refined.
- 2026-12-15 — analyze passed after 4 passes; I3 resolved by maintainer, no outstanding findings or accepted risks; waiting for renewed implementation approval
- 2026-12-15 — approved for implementation by @marvinbuss: renewed live approval for revised plan, contract and T017–T020; no access grants or activation
- 2026-12-15 — implement session: T017–T020 (Phase 8: Review remediation)
- 2026-12-15 — review round 6: 0 applied, 0 rejected, 1 escalated (triage round limit reached; 4937110092 waits for a maintainer decision)
- 2026-12-15 — review round 7: 1 applied, 0 rejected, 3 escalated
- 2026-12-15 — implementation complete: T017–T020 and follow-ups for merge-source workflow, retained failed jobs and running repair timing. Preserved #166, #162 and the remote review ledger. Offline fixtures only.
- 2026-12-15 — converged after 3 passes; review corrections covered. Full suite on T020: 364 tests, four local skips passed separately. Rechecked merged task evidence rules and the final timing correction: 124 recovery/continuation-wait, 29 continuation, 50 sweep/notification/model tests passed. Workflow validation and linters passed with one existing PowerShell warning.
- 2026-12-15 — review round 8: 11 applied, 0 rejected, 0 escalated (maintainer decisions carried out; fixes already in 8355c1e, dd4f6f2, e7ad34d, d5eb7e0)
- 2026-12-16 — converged after 4 passes; 114 recovery tests passed including empty classic summaries (6eaf2a2) and multiple settled workflows (43205e6). No approval drift or live recovery.
- 2026-12-15 — review round 9: 2 applied, 0 rejected, 1 escalated
- 2026-12-16 — converged after 5 passes: checked original run source, active review clock and authenticated grouped decisions. Offline checks passed: 118 recovery, 33 grouped decision, 42 sweep, 29 continuation and 12 waiter cases.
- 2026-12-16 — review round 10: 3 applied, 0 rejected, 0 escalated
- 2026-12-16 — review round 11: 0 applied, 0 rejected, 1 escalated (triage round limit reached; 4943208110 waits for a maintainer decision)
- 2026-12-16 — review round 12: 0 applied, 0 rejected, 1 escalated (maintainer apply needs a workflow edit triage cannot push; original-branch handoff posted)
- 2026-12-16 — Converged after 6 passes. Original-branch fix for decision 4943941389 (T011/T012): only successfully discovered targets, no direct fallback. 434 local tests, 4 prerequisite skips, no failures; 70 offline routing cases, pinned actionlint, action pins and gh-aw validation passed. No live recovery.
- 2026-12-16 — review round 13: 1 applied, 0 rejected, 0 escalated (maintainer fix c404c76 for decision 4944316636 verified)
- 2026-12-16 — review round 14: 0 applied, 0 rejected, 1 escalated (triage round limit reached)
- 2026-12-16 — review round 15: 1 applied, 0 rejected, 0 escalated (maintainer decision: apply option 1)
- 2026-12-16 — review round 16: 0 applied, 0 rejected, 1 escalated (triage round limit reached)
- 2026-12-16 — review round 17: 1 applied, 0 rejected, 0 escalated (maintainer decision: apply)
- 2026-12-16 — Converged after 7 passes. Decision 4945664943 (T003/T009/T010): invalid session time, missing sole closing issue and ambiguous association with this PR preserve tracked deadlines. Reproduced all three on 7fe2536. 22 offline scenarios, 124 recovery tests and pins passed. Full local suite: 440 tests, 4 skips (2 passed separately with Bash and jq; 2 require CI prerequisites). No live recovery.
