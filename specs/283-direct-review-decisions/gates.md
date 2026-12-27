---
feature: 283-direct-review-decisions
issue: 283
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 3
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 5
converge_gap_passes: 1
review_rounds: 18
updated: 2026-12-23
---

# Gate ledger: 283-direct-review-decisions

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

- 2026-12-23 — specify: spec written from issue #283 with three clarification markers
- 2026-12-23 — clarify round 1: 5 question(s) posted (P283a on spec 83a8503)
- 2026-12-23 — clarify round 1: 5 answered, 0 deferred (P283a, @marvinbuss, PR #284 comment 7990072788)
- 2026-12-23 — clarify passed after 1 round(s); fresh scan found no remaining questions
- 2026-12-23 — plan created or updated
- 2026-12-23 — tasks created or updated
- 2026-12-23 — analyze started
- 2026-12-23 — analyze pass 1: 7 finding(s) posted as questions (P283b Q6-Q10)
- 2026-12-23 — P283b Q6-Q10 answered by @marvinbuss (https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421); data-model.md and tasks.md change, so tasks and analyze reopen
- 2026-12-23 — spec.md FR-004 and FR-011 record P283b Q7 and Q9; they codify research R5/R6 already in plan, contract and data model, so clarify, plan stay passed
- 2026-12-23 — tasks created or updated (P283b Q6, Q8: field citations, SC-001..SC-004 tests per entry point)
- 2026-12-23 — analyze pass 2 started after P283b answers (cc7dbe3)
- 2026-12-23 — analyze pass 2 at cc7dbe3: 0 findings (decisions.py clean, size.py exceeded none)
- 2026-12-23 — analyze passed after 2 pass(es); waiting for approval
- 2026-12-23 — implementation approval requested (Q11)
- 2026-12-23 — approved for implementation by @marvinbuss (https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7992625712; design cc7dbe3)
- 2026-12-23 — implement session: T001–T002 (Phase 2: Foundational)
- 2026-12-23 — T001 done: linked_decisions and none_line added; test_triage_decisions passes (5 new LinkLineTest cases)
- 2026-12-23 — T002 done: finding_state and FindingState added to triage_sweep.py; FindingStateTest matrix (18 cases) passes; full suite green apart from 2 environment-only test_supply_chain failures that also fail on the base
- 2026-12-23 — paused after T002: Phase 2: Foundational done
- 2026-12-23 — resumed: T003
- 2026-12-23 — implement session: T003–T006 (Phase 3: User Story 1)
- 2026-12-23 — T003 partial: reader rewrite drafted and reverted unpushed; ~60 legacy reader tests need migration (research.md, T003 notes)
- 2026-12-23 — paused after T003 attempt: T003 needs a full session for the test migration (research.md, T003 notes)
- 2026-12-23 — resumed: T003 in a local session after the cloud attempt stopped
- 2026-12-23 — T003 done: sweep and gates readers use finding_state; agreement test over the T002 matrix and SC-003 cases added; full suite 1458 tests, only the 50 failures the untouched base also has in this local environment (git 2.34); 43 of them (code review, final-revision gate) pass with git 2.56
- 2026-12-23 — paused after T003: local fallback scope done; next is T004
- 2026-12-23 — resumed: T004
- 2026-12-23 — implement session: T004–T006 (Phase 3: User Story 1)
- 2026-12-23 — T004 done: publication requires the guard's link line (or none) and a fix or reasoned Not applied for instructions; validate_live_decisions re-reads finding_state and the guard's edited instead of lock times, refuses repeat delivery and newer decisions; full suite 1458 tests, only the 2 environment-only test_supply_chain failures. gh-aw v1.4.8 built from module source with release ldflags reproduces all lock files, so T005/T006 can regenerate.
- 2026-12-23 — T005 done: the triage pre-check runs triage_sweep.py --precheck from the trusted default branch on finding_state (JS copy removed, contents: read added, lock regenerated and validated); incomplete reads fail the step with no needs_triage output. Lock-history reads in the shared reader go in T007.
- 2026-12-23 — paused after T005: T006 (snapshot rewrite, about 540 inline lines and 41 tests) needs a full session; notes in research.md
- 2026-12-23 — resumed: T006
- 2026-12-23 — T006 done: snapshot uses shared finding_state and decision_line; lock job gains contents: read
- 2026-12-23 — paused after T006: phase complete (Phase 3); next T007
- 2026-12-23 — resumed: T007
- 2026-12-23 — T007 done: round inference, LABELS_QUERY and the label-history read removed from the shared reader; grouped selection reads only the live lock label; the shared reader evaluates thread_state inside the read so an unreadable authority stops it; round_started_since stays for dispatch dedupe only (attributes no decision); SC-002 test and no-symbols check added; #185 replay now proves identical states with 12 or 19 visible starts
- 2026-12-23 — paused after T007: phase complete (Phase 4); next T008
- 2026-12-23 — resumed: T008
- 2026-12-23 — T008 done: legacy findings resolve only via the three link lines; gates step summary and the Review decisions index link each blocking finding with one action; LegacyFindingTest (link lines, no grandfathering, one action, SC-004) passes
- 2026-12-23 — paused after T008: phase complete (Phase 5); next T009
- 2026-12-23 — resumed: T009
- 2026-12-23 — T009: docs/process.md gains 'How a decision reaches its finding' (inline, grouped, legacy examples, removal table with API reads); 'Comparing review history' and docs/setup.md triage/gates bullets rewritten; sdd-gates.yml step comment refreshed; full suite 1464 tests, only the 2 env-only test_supply_chain failures
- 2026-12-23 — T010 quickstart on b71ccad: §1 test_triage_decisions 131 tests OK; §2 -k lock_events SC-002 test OK (0/1,000/missing/reordered lock events identical, zero lock-history requests); §3 test_gates 213 tests OK, grep finds no labelsQuery/locks_q/round_start/LABELS_QUERY in sdd-review-triage.md or triage_sweep.py; §4 full suite 1464 tests, only the 2 env-only test_supply_chain failures; gh-aw v1.4.8 compile --validate: 5 workflows succeeded, lock files unchanged; §5 process.md shows the contract's inline, grouped and legacy examples and removal table
- 2026-12-23 — implement done: 10/10 tasks
- 2026-12-23 — paused after T010: implement done (Phase 6 complete); next converge pass 1 (full, initial) in a fresh session
- 2026-12-23 — converge pass 1 (full, initial): head 67910de, base 872994a, approval cc7dbe3, tree 42ab3cc; 57/57 keys checked (FR-001..012, SC-001..005, US1-3 ACs, 6 plan, T001-T010, constitution I-VII, 4 tests); 0 gaps; checks: unittest CI run 51366698544 attempt 1 success (local 1464 tests: only the 2 env-only test_supply_chain failures), shellcheck, action pins, actionlint, gh aw compile --validate all success locally; next=eligible
- 2026-12-23 — converged after 1 pass(es); tests green
- 2026-12-23 — review round 1: 4 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 2: 4 applied, 0 rejected, 5 escalated
- 2026-12-23 — review round 3: 1 applied, 0 rejected, 12 escalated
- 2026-12-23 — review round 4: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — design reconciled for E5034843431/E5035250857 per maintainer decision https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8000299247 (US1 scenario 4; thread decision https://github.com/PerfectThymeTech/agentic-engineering/pull/284#discussion_r5035052053): contract step 9 and repeat delivery, data-model transitions, research R4 and T002 now keep an unproven linked apply follow(D); T002 reworded and reopened, so analyze, approval, implement and converge reopen; spec and plan unchanged
- 2026-12-23 — analyze started (pass 3) on the reconciled design
- 2026-12-23 — analyze passed after 3 pass(es) on 2769ca2 (scan pass 3: no findings); waiting for approval
- 2026-12-23 — implementation approval requested (Q12) for the design at 2769ca2
- 2026-12-23 — approved for implementation by @marvinbuss (https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8003670879; Q12, design 2769ca2)
- 2026-12-23 — resumed: T002
- 2026-12-23 — T002 done: finding_state keeps a linked apply without verified fix evidence in follow with the same decision (US1 scenario 4); matrix, precheck and live-publication tests updated; stale grouped edited-receipt expectation (pre-existing CI failure since c05f46b, edited replies link nothing) corrected to legacy/human
- 2026-12-23 — implement done: 10/10 tasks
- 2026-12-23 — paused after T002: implement done (10/10); next session runs converge pass 2 (expected repairs: snapshot explain-flags guard for no decision, consolidated workflow guard batch, entry-point replay handoff)
- 2026-12-23 — review round 7: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — resumed: converge pass 2 (consolidated guard and replay repair, comment 8004208539; sole writer at bb0479c, main 872994a merged)
- 2026-12-23 — converge pass 2: appended and implemented T011-T012. Snapshot rows now come from the shared observation; every acting thread is guarded with root revision and decision edit; publication refuses a root edited after the snapshot. E5036231394 disproven (newest=-1 short-circuits; no-decision control test added). Lock regenerated with gh-aw v1.4.8 (release checksum verified); unittest 1473 run, only the 2 known env-only supply-chain failures. Open for a person: E5035250832 (grouped reason/author for partial follow-through outside a claim), E5035434909, E5035500451/E5036920255, E5036993994. Converge stays pending for pass 3 after those decisions
- 2026-12-23 — merged review round 7 ledger record (39c043f) without rebase; E5037124421 (decision guards drop the edit stamp) is covered by T011 guards; E5037124503, E5037124574, E5037124644 and escalation E5036920255 await triage or a maintainer
- 2026-12-23 — review round 8: 0 applied, 0 rejected, 5 escalated
- 2026-12-23 — resumed: converge pass 3 repair (comment 8005985722; sole writer at 9b11925, main 872994a already merged)
- 2026-12-23 — converge pass 3: appended and implemented T013 (explicit none for undecided escalations, edited/minimized replies never handle an undecided open finding, review guard aligned with the snapshot, manual-closure line for open handled threads, PR binding of review roots verified as a gap and fixed, instructions prompt wording aligned with FR-004); unittest 1477 run, only the 2 known env-only supply-chain failures; grouped carry-forward (r5037318065) needs a claim-policy choice: asked as Q13 (P283c)
- 2026-12-23 — resumed: P283c Q13 answered B (comment 8006715757; sole writer at 3188100, main 872994a already merged)
- 2026-12-23 — converge pass 4 (focused, Q13): appended and implemented T014 (grouped follow outside its claim held: no replay, no guard, linked for a fresh decision; grouped unproven apply held alike); lock regenerated with gh-aw v1.4.8; unittest 1479 run, only the 2 known env-only supply-chain failures; next=final (fresh full pass)
- 2026-12-23 — review round 9: 5 applied, 0 rejected, 5 escalated
- 2026-12-23 — review round 10: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 11: 0 applied, 0 rejected, 4 escalated
- 2026-12-23 — review round 12: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 13: 0 applied, 0 rejected, 2 escalated
- 2026-12-23 — review round 14: 5 applied, 0 rejected, 5 escalated; 376 focused Python tests passed and 82/83 workflow tests passed on PR source and lock data; edited-handoff test failed, full harness and lock validation did not run, and convergence stays in progress
- 2026-12-23 — review round 15: 0 applied, 0 rejected, 3 escalated
- 2026-12-23 — review round 16: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 17: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 18: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — resumed: final repair batch (comment 8011491450; sole writer at 4ef79b4, main 5b777e9)
- 2026-12-23 — final repair batch: merged main 5b777e9 (17479e2); triage_report.py keeps the pre-#283 helpers it needs locally (95873b9, test_triage_report 170 OK); finding_state step 3 makes D stale when the latest escalation or the one D answered was edited after D (ed3a245; edited-handoff test passes, untrusted and minimized controls unchanged; FindingStateTest edited-escalation case aligned with contract step 3)
- 2026-12-23 — converge pass 5 (full, final): head ed3a245, base 5b777e9, approval 54c97a2, tree 36866e5; 61/61 keys checked (FR-001..012, SC-001..005, US1-3 ACs, 6 plan, T001-T014, constitution I-VII, 4 tests); 0 gaps; shellcheck, actionlint, gh aw v1.4.8 compile --validate (lock files unchanged) success locally; unittest 1654 run locally, only test_lint_step_on_fixture_scripts fails (PSScriptAnalyzer 1.24.0 unavailable, PSGallery blocked; dependency review test passes with the pinned action), so full-suite evidence is unavailable; next=collect_evidence (CI on the pushed head, then a fresh final pass)
