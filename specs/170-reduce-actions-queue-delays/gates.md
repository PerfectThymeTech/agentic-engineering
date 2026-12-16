---
feature: 170-reduce-actions-queue-delays
issue: 170
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 2
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 3
converge_gap_passes: 1
review_rounds: 1
updated: 2026-12-16
---

# Gate ledger: 170-reduce-actions-queue-delays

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

- 2026-12-15 — clarify round 1: review pickup timing requested in live session
- 2026-12-15 — clarify round 1: 1 answered (Q1 A in live session), 0 deferred
- 2026-12-15 — clarify passed after 1 round(s); fresh scan found no remaining questions
- 2026-12-15 — plan created or updated
- 2026-12-15 — tasks created or updated
- 2026-12-15 — analyze pass 1: H1 recovery waiter supersession and timing evidence require a human decision
- 2026-12-15 — H1 resolved by @marvinbuss (A): isolate recovery request waits and confirm live evidence; T006 reworded, analysis and approval reset
- 2026-12-15 — analyze passed after 2 pass(es); waiting for approval
- 2026-12-15 — approved for implementation by @marvinbuss
- 2026-12-15 — implement session: T001–T003 (Phase 3: User Story 1 - Preserve real work during bursts)
- 2026-12-15 — T001–T003: synthetic replay at c698dfee vs grouped admission: 48 to 48 framework runs, 55 to 46 sweep-family jobs (29 to 20 resolvers), 9 to 1 redundant checks, 920 to 920 runner-held seconds, same 9 modeled effects. Interim, not live timing. 86 focused tests, pins and pinned non-lock actionlint passed after syncing main 1c12885.
- 2026-12-15 — paused after T003: Phase 3 (preserve real work during bursts) done
- 2026-12-15 — resumed: T004 remove redundant triggers
- 2026-12-15 — implement session: T004 (Phase 4: User Story 2 - Remove redundant triggers)
- 2026-12-15 — T004: synthetic replay vs T003: 48 to 47 framework runs (one synthetic merge-queue completion avoided), 46 to 43 sweep-family allocations (closed comment skipped and queue resolver avoided), 920s held wait unchanged, all nine effects retained. 88 focused tests, action pins and pinned workflow lint passed. Main 1c12885 includes #162.
- 2026-12-15 — paused after T004: Phase 4 (remove redundant triggers) done
- 2026-12-15 — resumed: T005 direct routing for known PRs
- 2026-12-15 — implement session: T005 (Phase 5: User Story 3 - Route a known PR directly)
- 2026-12-15 — T005: identical synthetic trace vs T004: 47 framework runs unchanged, 43 to 36 sweep-family jobs (18 to 11 resolvers), 920 runner-held seconds unchanged, all nine modeled effects retained. Passed 94 focused tests, 40 additional offline guard/matrix scenarios using @actions/expressions 0.3.62, pinned actionlint for non-lock workflows and action pin checks. No live timing measured.
- 2026-12-15 — paused after T005: Phase 5 (route a known PR directly) done
- 2026-12-15 — resumed: T006 avoid unnecessary handoff waits
- 2026-12-15 — implement session: T006–T007 (Phase 6: User Story 4 - Avoid unnecessary waiting)
- 2026-12-15 — T006–T007 vs T005: identical synthetic trace, 47 framework runs and 36 sweep-family jobs unchanged, held waiting 920s to 320s (review 680s to 80s, shutdown 210s and visibility 30s unchanged); nine modeled outcomes retained. Actual offline waiter replay from first observation issued relays 3 and 8 once, 4s and 24s after completion. 104 focused tests, non-lock actionlint and pins passed. No live timings.
- 2026-12-15 — paused after T007: Phase 6 (avoid unnecessary waiting) done
- 2026-12-16 — resumed: T008 net replay and operator guidance
- 2026-12-16 — implement session: T008 (Phase 7: Cross-cutting evidence and operator guidance)
- 2026-12-16 — T008: original vs net synthetic replay: 48 to 47 runs (2.1%, short of proposed 50%), 55 to 36 jobs, 9 to 1 redundant executions (88.9%, above proposed 75%), 920s to 320s held (65.2%); all 9 effects including 6 triage dispatches retained. No live latency inference. 104 focused tests passed. Full suite 277 passed, 1 skipped (PSScriptAnalyzer 1.24.0 unavailable); PSScriptAnalyzer 1.25.0 had no errors. ShellCheck, pins, actionlint and five gh-aw locks passed.
- 2026-12-16 — Synced main 567bcd9 including #161 and #158; preserve single-use grouped decision IDs through the writer and recheck the live target before claiming. Combined 139 sweep, grouped-decision and continuation tests passed with unchanged replay totals.
- 2026-12-16 — implementation complete
- 2026-12-16 — Converge pass 1: 8 requirements, 5 success criteria, 13 scenarios, 4 design decisions, 8 tasks and 7 principles checked. One partial medium gap (T009): upgrade list needs the grouped-decision dependency introduced by main. Combined full suite: 336 passed and one PSScriptAnalyzer 1.24.0 fixture skipped; installed 1.25.0 reported one warning, no errors. Pins, ShellCheck, actionlint and all 5 lock validations passed.
- 2026-12-16 — paused in converge after pass 1: T008 phase done; T009 is a fresh convergence phase
- 2026-12-16 — resumed: T009 grouped-decision upgrade guidance
- 2026-12-16 — implement session: T009 (Phase 8: Convergence)
- 2026-12-16 — T009: compared local Python imports against the upgrade list, loaded the documented set in isolation, and verified all 9 replay outcomes and 34 grouped-decision tests.
- 2026-12-16 — implementation complete
- 2026-12-16 — converged after 2 pass(es); tests green (336 passed, 1 local skip: pinned PSScriptAnalyzer 1.24.0 unavailable; 1.25.0 tooling lint passed with one existing warning). 8 requirements, 5 success criteria, 13 scenarios, 4 design decisions, 9 tasks and 7 principles checked; no remaining findings. Action pins, actionlint, ShellCheck and 5 gh-aw lock validations passed.
- 2026-12-16 — Review round 1: applied Copilot thread 4939245866 within FR-005/T003. A competing run visible in the final snapshot now leaves the human response unclaimed; a clear sweep records it immediately before one matching dispatch. Reproduced on 1d5c890, verified with 140 focused tests on the candidate patch and a real-selection fixture.
- 2026-12-16 — FR-003/004/005 integration following #167 (main 84dd8b0): preserve one protected recovery target for open human PR comments and numbered dispatches after a successful direct sweep. No new permissions, opt-in or resolver. 38 offline routing scenarios and 5 invalid lookup controls passed; duplicate signals shared one simulated retry, no relay. All 269 focused tests and nine replay outcomes passed.
- 2026-12-16 — Converged after 3 passes; no gaps after integration. Full local suite 467 passed, one unavailable PSScriptAnalyzer 1.24.0 fixture skipped. Installed 1.25.0 had one existing warning and no errors. ShellCheck, pins, actionlint and all 5 compiled locks passed.
