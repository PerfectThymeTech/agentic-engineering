---
feature: 202-scope-conflict-scans
issue: 202
awaiting: agent
clarify: passed
clarify_rounds: 3
plan: done
tasks: done
analyze: passed
analyze_passes: 7
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 4
converge_gap_passes: 1
review_rounds: 4
updated: 2026-12-17
---

# Gate ledger: 202-scope-conflict-scans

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

- 2026-12-17 — clarify round 1: 3 questions posted
- 2026-12-17 — clarify round 1: 3 answered, 0 deferred (PR #211 comment 7791475844: Q1 A, Q2 A, Q3 A)
- 2026-12-17 — clarify passed after 1 round; fresh scan found no remaining questions (16/16 checklist items)
- 2026-12-17 — plan created or updated
- 2026-12-17 — tasks created or updated
- 2026-12-17 — analyze pass 1: 2 findings posted as questions (I1: total polling time; C1: field references). All 8 FRs and 5 SCs mapped across 8 tasks; no accepted risks.
- 2026-12-17 — PR #211 comment 7799474357: @marvinbuss chose Q1 A (I1, shared polling rounds) and Q2 A (C1, named validation fields). Recheck tasks and analysis after plan revision; implementation approval remains pending.
- 2026-12-17 — Updated plan and tasks for I1 and C1: shared polling deadline and 24-unknown replay; 24 named model fields matched to task citations. All 8 task IDs retained, 64 focused baseline tests passed.
- 2026-12-17 — analyze passed after 2 passes; waiting for approval. I1 and C1 resolved, 13/13 requirements and outcomes mapped, 0 outstanding findings or accepted risks, 0 unchecked checklist items.
- 2026-12-17 — approved for implementation by @marvinbuss (PR #211 comment 7799687833; 0 unchecked checklist items)
- 2026-12-17 — implement session: T001 (Phase 1: Setup)
- 2026-12-17 — T001: simulated d071f5d staggered pushes (0/30/60 s): 3 runs, 3 conflict and 2 freshness starts, 1 pending freshness replacement, 0 skips, 13 conflict + 13 freshness reads, 2 notices at 20/50 s (20 s each from eligibility). Feature burst with deletion: 4 runs, 2 starts, 1 replacement, 5 skips, 8 reads, 2 notices (20/24 s). No live timing or savings inferred.
- 2026-12-17 — paused after T001: Phase 1: Setup done
- 2026-12-17 — resumed: T002
- 2026-12-17 — implement session: T002 (Phase 2: Foundation)
- 2026-12-17 — T002: 24 focused conflict/freshness tests passed (124 related tests total). Simulated 24 persistent unknowns: PR #25 notified before the first sleep, six polls per unknown and five shared waits (25 s); incomplete scans exit 1 with manual recovery. Verified shrinking 480 s CLI budget, no late work, and manual missing-repository and unavailable-client exits. Harness polling and workflow routing unchanged.
- 2026-12-17 — paused after T002: Phase 2: Foundation done
- 2026-12-17 — resumed: T003
- 2026-12-17 — implement session: T003 (Phase 3: US1 — Check only affected PRs (P1))
- 2026-12-17 — T003: 31 focused conflict/freshness tests passed (82 related tests total). Mock branch scans combined both paginated directions by PR number and checked current refs case-sensitively. Empty lookup: 2 list calls, 0 PR/comment reads. Failed base lookup: 2 attempts, 1 head-match notice, exit 1 with recovery and no full fallback. Invalid CLI inputs made no API calls. Workflow routing unchanged.
- 2026-12-17 — paused after T003: Phase 3: US1 — Check only affected PRs (P1) done
- 2026-12-17 — resumed: T004
- 2026-12-17 — implement session: T004–T005 (Phase 4: US2 — Publish one current notice (P1))
- 2026-12-17 — T004: 39 focused conflict/freshness tests and 139 related tests passed. Mock supersession changed head, base and requester: one shared wait, two history checks and only the new notice. Missing revisions, exhausted revalidation and ambiguous writes reported incomplete without a second POST.
- 2026-12-17 — T005: 8 workflow/baseline tests and 137 related tests passed, as did the action pin check and pinned actionlint on both workflows. Executed the pre-checkout step (480 s monotonic budget); mock checkout of 20 s and push settling left 445 s. Shell traces: manual feature dispatch ran both helpers, Main against main ran branch-only, missing metadata failed with recovery. Queue policy checked statically, not live runner allocations.
- 2026-12-17 — paused after T005: Phase 4: US2 — Publish one current notice (P1) done
- 2026-12-17 — resumed: T006
- 2026-12-17 — implement session: T006–T007 (Phase 5: US3 — Recover and measure (P2))
- 2026-12-17 — T006: 20 replay and 39 notifier/freshness tests passed. Like #201 (PR #208, 252ab2f), distinguish created runs, executed jobs, pre-start cancellations and skips. One attempt each; deterministic FIFO, independent 20/90 s conflict/freshness jobs, notices at job end. Live pickup, execution and savings unavailable: #201’s 34 conflict runs are not allocations and its 684 s median pickup describes sweeps.
- 2026-12-17 — T006 before → after (d071f5d baseline): redundant 3 runs, starts 3+2 → 2+2, one pending freshness → one pending workflow replaced, 0 skips, reads 13+13 → 10+13, 2 notices, delays [20,20] → [20,80] s. Mixed 8 runs, starts 8+2, 0 replaced, 6 skips, reads 38+14 → 28+14, 2 notices at [20,20] s delay both. Distinct 3 runs, starts 2+0 → 3+0, 1 → 0 replaced, 3 skips, reads 8 → 12, 2 notices at [20,24] s delay both.
- 2026-12-17 — T006 recovery: zero missed, duplicate, stale or ineligible notices after recovery. Each full path recovered a conflict and a freshness reminder once. Simulated overflow and legacy gaps required reconciliation. With 24 unknowns the confirmed notice preceded five shared polling waits; slow reads stopped at 480 s, head churn at 476 s without posting. Empty branch: 2 lists and no detail reads with 0 or 101 unrelated PRs.
- 2026-12-17 — T007: traced both guides against the workflow steps and admission fixtures. Exact and alternate defaults and manual dispatch ran both helpers; case variant and slash branch ran conflict only. Deletion and Dependabot skipped jobs, tags and merge queue refs created no runs, missing metadata failed with recovery. Verified paired rollback against d071f5d including dispatch; 4 recovery tests and 3 setup documentation checks passed.
- 2026-12-17 — paused after T007: Phase 5: US3 — Recover and measure (P2) done
- 2026-12-17 — resumed: T008
- 2026-12-17 — implement session: T008 (Phase 6: Cross-cutting verification)
- 2026-12-17 — T008: 39 conflict/freshness tests, 20 replay tests, action pins (19 files), pinned actionlint on both workflows and all 560 harness tests passed. Local fixture failures cleared with the complete pinned dependency-review bundle and PSScriptAnalyzer 1.24.0 from the official release, without changing checks. Harness job 154175955751 at 5479c18 also passed. Diff against main leaves review triage, required checks and merge policy unchanged.
- 2026-12-17 — T008: push run 50015615776 at 5479c18 started one conflict job and skipped freshness. Reproduced all T006 workload totals and recovery cases; live before/after savings, notification latency and post-rollout default/manual recovery remain unmeasured. No live comments or dispatches used for testing.
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 1: F1 (HIGH, FR-005 partial), appended T009. For refs/heads/main the caller at sdd-conflicts-push.yml:22–23 folds both main and Main defaults into the same true group. Traced the actual shell steps: full conflict and freshness for main, branch-only for Main. The latter can evict a required pending full scan. The replay fixes the default at main and keys by branch only.
- 2026-12-17 — paused in converge after pass 1: T009 awaits a fresh implementation session after Phase 6
- 2026-12-17 — resumed: T009 pending full coverage across default changes
- 2026-12-17 — implement session: T009–T009 (Phase 7: Convergence)
- 2026-12-17 — T009: reproduced loss of run 2 for main ↔ Main; ordinary changes passed. Isolated ambiguous roles by run ID. Six transitions now preserve full and freshness coverage, two filtered reads on branch-only pushes, one full-only notice each. All 23 replay and 39 focused notifier tests, pins and pinned actionlint passed.
- 2026-12-17 — T009 simulation supersedes T006 for main. Tuples are workflows/starts/replacements/skips/reads/notices; delays in seconds. Staggered main: 3/5/1/0/26/2 → 3/6/0/0/35/2, 20,20 both. Same times and runners with digit-only default 2026: 3/5/1/0/26/2 → 3/4/1/0/23/2, 20,20 → 20,80. Repeated fix: 3/2/1/3/10/2 → 3/2/1/2/14/2, 20,19 both. Distinct starts 2 → 3, mixed reads 52 → 42 as before. No missed or duplicate eligible notices after recovery. No live savings or latency inferred.
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 2 checked 8 FRs, 5 SCs, 11 scenarios, 9 tasks, 3 plan areas and 7 principles: no remaining findings. 62 focused tests, action pins, pinned actionlint and 563 harness tests passed with the complete pinned dependency-review dist and PSScriptAnalyzer 1.24.0. No change to CI requirements, review triage or merge policy.
- 2026-12-17 — converged after 2 pass(es); tests green
- 2026-12-17 — review round 1: 0 applied, 1 rejected, 1 escalated
- 2026-12-17 — PR #211 review thread (discussion_r4960161540): @marvinbuss chose option 1 for the SC-005/FR-008 savings finding. Keep SC-005 and FR-008 unchanged; reopened plan, tasks, analyze, approval, implement and converge. Redesign native Actions queuing so redundant pushes to main and copilot/* each start fewer jobs than the d071f5d baseline under identical runner availability, preserving full reconciliation, freshness checks, notification coverage and active writers. Add before/after replay totals for both workloads; fewer API reads or a digit-only default don't count. If the constraints conflict, return the trade-off to a human instead of relaxing the requirement. Wait for fresh analysis and implementation approval.
- 2026-12-17 — review round 2: 0 applied, 0 rejected, 1 escalated (gates reopened per human decision; redesign handed to the SDD developer)
- 2026-12-17 — Option 1 planning revision recorded; native per-ref workflow replacement remains blocked by case-folded group collisions
- 2026-12-17 — analyze pass 3: 1 HIGH feasibility finding posted as a human question; no safe native queue design or implementation task is approved
- 2026-12-17 — PR #211 comment 7802943391 answered analysis Q1: preserve GitHub-native constraints and limit replacement to provably safe refs; spec and design gates reopened
- 2026-12-17 — clarify round 2: 1 answered, 0 deferred
- 2026-12-17 — clarify passed after 2 rounds; fresh scan found no remaining requirement questions
- 2026-12-17 — plan revised for bounded replacement eligibility; default-role ambiguity and branch-filter evidence remain explicit trade-offs
- 2026-12-17 — bounded replacement design and tasks updated; analyze reset
- 2026-12-17 — analyze pass 4: 2 findings posted as questions
- 2026-12-17 — PR #211 comment 7803725313: @marvinbuss answered analyze pass 4 Q1 A (retain the provisional lowercase subset, exclude defaults and disclose the main regression) and Q2 A (plan reversible, separately authorized pre-merge validation). Reopen tasks and downstream gates for the plan revision; no implementation or activation approval.
- 2026-12-17 — Pass 4 remediation: revised plan, contract and T010–T014 for default-off admission, isolated paired traces and mandatory recovery. Historical T001–T009 unchanged. Actual runner availability and savings remain unverified.
- 2026-12-17 — analyze pass 5: 2 HIGH findings posted as questions. F1 (T010–T011): both single-pending policies start three jobs at 0/98/160 s with available runners and 20 s jobs. E1 (T010/T014): no independent runner availability evidence confirmed for the isolated trial. 9 FRs, 5 SCs and 28 model fields mapped to 14 tasks; no accepted risks. No implementation or activation approval.
- 2026-12-17 — PR #211 comment 7804114347: @marvinbuss answered pass 5 Q1 A (revisit scheduling) and Q2 B (no independent runner capacity source). Reopened plan, tasks and downstream gates. Compare recorded traces with identical modeled runners; live observations are separate. Keep replacement off and propose a scope split if savings remain unproven. No approval to split, implement or activate.
- 2026-12-17 — Pass 5 remediation: separated identical-condition replay from live observations in the plan, model, contract, quickstart and T010–T014. Calculated starts tie on both recorded traces; no observed comparison establishes allocation savings. Proposed a discovery-only split for human decision. FR-008, SC-005 and completed tasks remain unchanged.
- 2026-12-17 — analyze pass 6: 1 HIGH finding posted as Q1. F1 persists (FR-008/SC-005, T010–T011): 23 existing replay tests passed; baseline and current schedules tie at 4 starts on main and 3 on the recorded copilot ref. The proposed caller predicts the same. E1 resolved by separating modeled availability from live observations, not by proving savings. All 9 FRs, 5 SCs and 28 model fields map to tasks; 0 accepted risks. Awaiting explicit split or hold decision; no approval to implement or activate.
- 2026-12-17 — clarify round 3: 1 answered, 0 deferred
- 2026-12-17 — PR #211 comment 7804796579: split runner-allocation savings and pending replacement to #220; #202 keeps targeted discovery and a non-replacing route; no implementation approval
- 2026-12-17 — plan created or updated
- 2026-12-17 — tasks created or updated
- 2026-12-17 — analyze passed after 7 passes; waiting for implementation approval
- 2026-12-17 — review round 3: 0 applied, 0 rejected, 2 escalated (replay head model and forwarding caller both belong to unapproved T010)
- 2026-12-17 — approved for implementation by @marvinbuss (PR #211 comment 7805914866); normal push scans and notices on this PR branch authorized by comment 7806156902; no manual trial, dispatch, setting change, #220 activation, default rollout or merge
- 2026-12-17 — implement session: T010 (Phase 8: One direct, non-replacing route)
- 2026-12-17 — T010: test-first reproduced the caller and stale-head failures. Removed caller and direct-routed all supported pushes; modeled each shared ref head at scan time. 27 replay tests, 39 notifier tests, action pins and pinned actionlint passed. Recorded modeled main 4→4 and copilot 3→3 starts; synthetic main 5→6 and copilot 2→3 burst starts. No live savings claimed.
- 2026-12-17 — paused after T010: Phase 8: One direct, non-replacing route (US1, US2) done; T011 documentation and T012 verification remain before convergence and fresh reviews
- 2026-12-17 — implement session: T011 (Phase 9: Cost and recovery guidance)
- 2026-12-17 — T011: setup.md and process.md manually traced against quickstart admission/exclusion/recovery cases; direct route, exact full/branch scopes, freshness, non-replacing queues, missed/overflow/unknown recovery, and single-unit rollout/rollback align. Documented modeled main/copilot costs, notice delays, burst regressions, and no SC-005 or runner-savings claim. git diff --check and guide content checks passed.
- 2026-12-17 — paused after T011: Phase 9: Cost and recovery guidance done
- 2026-12-17 — T012: 39 conflict/freshness tests, 27 replay tests, action pins for 19 files, and pinned actionlint passed locally. The replay verifies current shared-head PR/SHA expectations and no active-writer cancellation. The 723-test full suite ran with the exact dependency-review fixture (both dist files matched the pinned GitHub blob SHAs); its only local failure was the PowerShell lint fixture because this environment has PSScriptAnalyzer 1.25.0 instead of CI's 1.24.0 and PSGallery is unavailable. CI Harness checks passed on the same code revision 33c81a05 (run 50057815742) with the configured fixture and analyzer install. The feature diff leaves required checks, review triage, and merge policy unchanged.
- 2026-12-17 — implementation complete
- 2026-12-17 — converged after 3 pass(es); tests green
- 2026-12-17 — Review follow-up (PR #211 comment 7808277210): verified mixed replay 52→42 reads, 10→10 starts; checked single-unit rollback and full recovery. Historical T006 clarified in research only. Pass 4: 39 notifier and 27 replay tests, action pins and pinned actionlint passed; prior T012 full-suite evidence applies to unchanged code.
- 2026-12-17 — converged after 4 pass(es); tests green
- 2026-12-17 — review round 4: 3 applied (verified existing fixes 135861a, 33c81a0, 370aba8 per maintainer triage: apply), 0 rejected, 0 escalated
