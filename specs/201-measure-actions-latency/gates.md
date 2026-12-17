---
feature: 201-measure-actions-latency
issue: 201
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 1
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 5
converge_gap_passes: 1
review_rounds: 8
updated: 2026-12-17
---

# Gate ledger: 201-measure-actions-latency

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

- 2026-12-17 — clarify round 1: 4 question(s) posted
- 2026-12-17 — clarify round 1: 4 answered, 0 deferred (PR #208, issuecomment-7791475944: A, C, A, A)
- 2026-12-17 — clarify passed after 1 round(s); fresh scan found no remaining questions
- 2026-12-17 — plan created or updated
- 2026-12-17 — tasks created or updated
- 2026-12-17 — analyze passed after 1 pass(es); waiting for approval
- 2026-12-17 — approved for implementation by @marvinbuss (PR #208, issuecomment-7799323728)
- 2026-12-17 — implement session: T001–T001 (Phase 1: Setup)
- 2026-12-17 — T001: tests first failed on missing parser, then on repeated flags; 7 CLI and 51 adjacent tests passed. Manual paired input exited 0, reversed bounds, traversal and duplicate options exited 2 without echoing values.
- 2026-12-17 — paused after T001: Phase 1: Setup done
- 2026-12-17 — resumed: T002
- 2026-12-17 — implement session: T002–T003 (Phase 2: Foundational reads and coverage)
- 2026-12-17 — T002: 7 new mocked pagination tests failed before the adapter existed; all 14 CLI tests then passed. A manual mocked attempt-jobs timeout on page 2 preserved 100 records with a timeout gap. No live reads.
- 2026-12-17 — T003: tests first exposed ignored files and missing loader, then future jobs, cross-PR identity collisions and equivalent coverage timestamps. All 24 focused tests passed after fixes. Manual replay retained one action for two deliveries; supplemental facts were labelled and attempted history replacement exited 2 with fixed stderr.
- 2026-12-17 — Phase 2 validation: 111 tests passed across actions_latency, doctor and triage_decisions after syncing main (97fbc72); git diff --check clean.
- 2026-12-17 — paused after T003: Phase 2: Foundational reads and coverage done
- 2026-12-17 — resumed: T004
- 2026-12-17 — implement session: T004–T006 (Phase 3: User Story 1 — Locate a delay (P1, MVP))
- 2026-12-17 — T004: tests exposed missing collection and collapsed ordinary/wait paths. All 30 tests passed including 102 jobs across two attempts, adjacent-window spillover, capped splits, denied reads and stable groups.
- 2026-12-17 — T005: failing tests for counts and timing, conflicting retry origins and reserved counter names now pass (38 focused tests). Manual two-stage example yielded 12/30/8/5 seconds, including 5 seconds of unioned polling inside 8 runner-seconds. Parallel example yielded 20 runner-seconds.
- 2026-12-17 — T006: report tests failed before CLI integration; additional cases caught partial coverage formatting, missing steps, unattributed runs and rate-limit handling. All 47 focused and 87 adjacent tests passed. Two offline CLI runs matched exactly: pickup 4/5, median 15 s, p95 90 s, one incomplete; mocked unreadable primary history exited 1.
- 2026-12-17 — Phase 3 validation: branch current with main; git diff --check clean; CodeQL found no Python alerts.
- 2026-12-17 — paused after T006: Phase 3: User Story 1 — Locate a delay (P1, MVP) done
- 2026-12-17 — resumed: T007
- 2026-12-17 — implement session: T007–T008 (Phase 4: User Story 2 — Verify handoffs (P1))
- 2026-12-17 — T007: tests first exposed missing discovery, deferred linkage and incorrect draft-comment and cancellation boundaries. All 57 focused and 77 adjacent tests passed. Mocked reads verified original thread and footer, referenced dispatch creation, writer-checked relay, pre-window session completion, supplied start and independent gaps without retaining bodies.
- 2026-12-17 — T008: tests exposed conflicting deliveries marked pending, missing duplicate links and cross-source double counting. All 66 focused and 116 adjacent tests passed after fixes. Offline CLI replay in two input orders matched exactly: review to dispatch/publication 180/480 s, pause to request/start 60/300 s, two spillover endpoints.
- 2026-12-17 — Phase 4 validation: branch current with main; git diff --check clean; CodeQL found no Python alerts.
- 2026-12-17 — paused after T008: Phase 4: User Story 2 — Verify handoffs (P1) done
- 2026-12-17 — resumed: T009
- 2026-12-17 — implement session: T009–T010 (Phase 5: User Story 3 — Compare equivalent workloads (P1))
- 2026-12-17 — T009: initial tests exposed discarded PushEvents and missing rates, then cross-window job conflicts. All 73 focused and 116 adjacent tests passed. Synthetic 12/4 and 6/2 both give 3 started jobs per push. Partial job history preserves run rates, and repeated task transitions count at first completion.
- 2026-12-17 — T010: tests exposed separate reports, discarded readable windows, missing mix warnings and unlabelled supplied task counts. All 79 focused and 116 adjacent tests passed. Two quickstart CLI reports matched byte for byte, including 3 started jobs and 29 runner-seconds per push on both sides, four separate handoff delays and one baseline spillover retry. Reversed records produced identical output. Missing coverage suppressed only affected rates.
- 2026-12-17 — Phase 5 validation: branch current with main; git diff --check clean; CodeQL found no Python alerts; all 195 targeted and adjacent tests passed together.
- 2026-12-17 — paused after T010: Phase 5: User Story 3 — Compare equivalent workloads (P1) done
- 2026-12-17 — resumed: T011
- 2026-12-17 — implement session: T011 (Phase 6: Polish and cross-cutting checks)
- 2026-12-17 — T011: verified the guide command against the quickstart. Two offline reports matched byte for byte: 12/4 and 6/2 both yielded 3 started jobs and 29 runner-seconds per push. Removing coverage retained counts but withheld rates and flagged an inconclusive comparison. All 79 focused tests and 596 full harness tests passed with the pinned dependency-review bundle and PSScriptAnalyzer 1.24.0.
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 1: appended T012–T014. Replay variants showed missed 1 despite conflicting publication times for the same obligation, running 0 despite a verified start and later-than-observation finish, and suppression of both push rates for a conflict wholly in the baseline. Approval and the original 11 tasks are unchanged.
- 2026-12-17 — paused in converge after pass 1: Phase 6 done; T012–T014 await a fresh implementation session
- 2026-12-17 — resumed: T012
- 2026-12-17 — implement session: T012–T014 (Phase 7: Convergence)
- 2026-12-17 — T012: reproduced false misses in both orders. All 81 focused tests passed: disputed publication plus final miss is unknown, independent dispatch, other threads and request timings survive.
- 2026-12-17 — T013: both runner- and step-backed cutoff cases initially missed running work. All 82 focused tests passed: pickup 30 s, running and outstanding 1, no future execution or cancellation, no start for future or unallocated timestamps.
- 2026-12-17 — T014: reproduced lost comparison rates for baseline-only conflicts. All 85 focused tests passed: comparison keeps 6/2 = 3 started jobs and 29 runner-seconds per push, boundary-spanning and undated conflicts suppress both rates, and run/job and action gaps follow their origins.
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 2: all 14 tasks and 11 acceptance scenarios checked. All 602 harness tests passed, including 85 latency tests. Identical quickstart replays; combined conflict/cutoff replay retained the dispatch, one running job and 3 comparison jobs per push without a false miss. ShellCheck and diff checks passed; PowerShell lint had one unrelated warning, CodeQL no alerts.
- 2026-12-17 — converged after 2 passes; tests green
- 2026-12-17 — review round 1: 4 applied, 0 rejected, 1 escalated
- 2026-12-17 — review round 2: 1 applied, 0 rejected, 1 escalated
- 2026-12-17 — review round 3: 4 applied, 0 rejected, 0 escalated (follow-up rounds after human input reported as ambiguous follow-up per @marvinbuss option 2; PR discovery cutoff; case-insensitive dispatch link; explicit zero runner for cancelled before start). 94 actions_latency tests pass.
- 2026-12-17 — review round 4: 1 applied, 0 rejected, 2 escalated (option 2 decision verified as already landed in 5edbdb0; run-state cutoff and per-thread dispatch obligation escalated at the triage round limit)
- 2026-12-17 — review follow-up (PR #208, issuecomment-7805914831, @marvinbuss decisions in discussion_r4961566686, discussion_r4961566635 and the request for discussion_r4961583152): run state now follows its latest attempt's jobs at the observation cutoff (running/queued job -> outstanding run; partial or inconclusive jobs -> unknown); a later triage run serving only other threads of the same review is an ambiguous batch gap, while a run repeating a thread stays a duplicate; spec-conformance reviews from github-actions[bot] with a final sdd-spec-review footer and their root threads are eligible. 3 new regressions failed before the fix; all 97 actions_latency tests pass. Quickstart replay output is byte-identical to 796e234.
- 2026-12-17 — Convergence pass 3: all 14 tasks and FR-001/003/006/007 rechecked after the review follow-up; no tasks appended. 614 harness tests ran: 612 passed, 2 test_supply_chain failures need CI-only DEPENDENCY_REVIEW_ACTION and PSScriptAnalyzer 1.24.0 (unchanged area). git diff --check clean.
- 2026-12-17 — converged after 3 passes; tests green
- 2026-12-17 — converged after 4 pass(es); focused future-cutoff, continuation-miss and unknown-status regressions green
- 2026-12-17 — review round 5: 0 applied, 0 rejected, 3 escalated (triage round limit reached; @marvinbuss decisions on run-state cutoff option 1 and overflow-batch option 2 verified as landed in db1726d)
- 2026-12-17 — converged after 5 pass(es); focused 108 tests green; local suite 781 tests green with 2 CI-prerequisite skips; deterministic replay matched; independent GitHub review and CI pending
- 2026-12-17 — review round 6: 0 applied, 0 rejected, 2 escalated (triage round limit reached; @marvinbuss decisions on rate-limit stream gaps, earlier-attempt relay matching and events-feed scoping verified as landed in 8f5be69)
- 2026-12-17 — review round 7: 0 applied, 0 rejected, 1 escalated (triage round limit reached; start plus final miss for the same pause obligation escalated)
- 2026-12-17 — review round 8: 3 applied, 0 rejected, 0 escalated (@marvinbuss decisions in discussion_r4964078677, discussion_r4964078688 and discussion_r4964224192: later retries no longer hide an earlier pause; complete empty job lists keep their final run state; a verified start plus final miss for one pause obligation is ambiguous). 9 new regression subtests failed before the fix; all 111 actions_latency tests pass.
