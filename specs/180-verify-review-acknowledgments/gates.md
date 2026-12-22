---
feature: 180-verify-review-acknowledgments
issue: 180
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 5
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 7
converge_gap_passes: 1
review_rounds: 31
updated: 2026-12-23
---

# Gate ledger: 180-verify-review-acknowledgments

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

- 2026-12-20 — clarify round 1: 5 questions posted (P57057207, Q1–Q5, spec 9791c2b)
- 2026-12-20 — clarify round 1: 5 answered, 0 deferred. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004) chose A for Q1–Q5 on [P57057207](https://github.com/PerfectThymeTech/agentic-engineering/blob/e78b3a234e272f63ddc8dd9b84e7a4b973660889/specs/180-verify-review-acknowledgments/questions.md); update proof, layout, dismissal, mixed group and retry requirements before planning.
- 2026-12-20 — clarify passed after 1 round; fresh scan at 784a07c confirmed Q1–Q5 against the original reply, no remaining questions, checklist 16/16.
- 2026-12-20 — plan created: design and publication contract follow Q1–Q5. Recheck #185 integration and coordinate #181 before implementation. Baseline: 81 ledger/status/decision tests and 121 triage tests passed.
- 2026-12-20 — tasks created: tests first within each change; workflow compilation and checks travel with each source edit.
- 2026-12-20 — analysis started at ed78d66; approval pending, no earlier approval carried forward.
- 2026-12-20 — analyze pass 1: 3 HIGH findings posted as questions (Pd7a98363, Q6–Q8, design ed78d66): writer activation order, original inline revision evidence and constrained field references. All 10 requirements and 4 success criteria have tasks. No risks accepted.
- 2026-12-20 — Resumed analysis at 8137916 for Pd7a98363. Approval remains pending; no earlier approval carried forward.
- 2026-12-20 — Analyze pass 1: [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896962572) chose A for Q6–Q8 on [Pd7a98363](https://github.com/PerfectThymeTech/agentic-engineering/blob/81379161ff4f2e7fd3c115d668d1883dee2ac95a/specs/180-verify-review-acknowledgments/questions.md) at design ed78d66. I1: fixture only until T008; U1: confirm the original inline binding in the index; C1: cite canonical fields. Reset analysis and approval for reworded tasks; this is not implementation approval.
- 2026-12-20 — Analysis pass 2 started at 352f56e after integrating all three decisions; approval pending.
- 2026-12-20 — analyze passed after 2 passes; waiting for approval. [Answered round 1](https://github.com/PerfectThymeTech/agentic-engineering/blob/352f56e04763efdcd5dfceaa9d357cb3d49e2250/specs/180-verify-review-acknowledgments/questions.md) preserved. Pass 2 at 352f56e: no findings or accepted risks. I1 resolved by T006–T008 ordering, U1 by confirmed index readback and live rechecks, C1 by 50/50 field references. 14/14 requirements and success criteria mapped; 16/16 checklist items complete. 308 existing focused tests passed.
- 2026-12-20 — Q9 posted separately for implementation approval at 352f56e04763efdcd5dfceaa9d357cb3d49e2250. Awaiting an explicit human response.
- 2026-12-21 — Scope revision at 05c0f79 (spec only): split into read-only Delivery 1 against main (FR-011-FR-018, SC-005-SC-008) and deferred integration keeping FR-001-FR-010 and SC-001-SC-004 verbatim. Reason: #185 is open and conflicting, #253 has no design and #249 is unapproved, so the publisher stays deferred. Q9 approval never answered; superseded. Q1-Q5 stay binding; Q6-Q8 govern the deferred integration. Reset clarify and every later gate; no approval carried forward.
- 2026-12-21 — clarify round 2: 5 questions posted (P5c5d4a3c, Q10-Q14, spec 52b48c6): delivery split, result surface, ledger restriction timing, body-only findings, unclear grouped claims. decisions.py: 5 ready, 0 blocked, 0 reply issues. Q1-Q8 settled and preserved; Q9 superseded.
- 2026-12-21 — clarify round 2: 5 answered, 0 deferred. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7910301179) chose A for Q10–Q14 on [P5c5d4a3c](https://github.com/PerfectThymeTech/agentic-engineering/blob/056fe2a348d8f031b73cc72b5a0cf0b705c213ea/specs/180-verify-review-acknowledgments/questions.md) at 52b48c6. Narrow to offline Delivery 1; regenerate design and tasks, then repeat analysis and request separate approval.
- 2026-12-21 — clarify passed after 2 rounds; fresh scan at 3b658f7 found no remaining questions. Requirements checklist 16/16 → 16/16, no regressions. Q10–Q14 define Delivery 1 only.
- 2026-12-21 — Plan updated for offline Delivery 1 against d2e215c (FR-011–018, SC-005–008). The design at 352f56e is historical, not authorized for implementation. Regenerate tasks and repeat analysis.
- 2026-12-21 — tasks created or updated: T015–T022 replace superseded T001–T014 for Delivery 1. Analysis and approval remain pending.
- 2026-12-21 — Analysis pass 3 started at e42a2bd for offline Delivery 1 only; Q9 remains superseded, no prior approval carried forward.
- 2026-12-21 — analyze passed after 3 passes; waiting for approval. Pass 3 at e42a2bd: no findings or accepted risks; 12/12 active requirements and success criteria mapped, 29/29 field citations, 16/16 checklist items. Eight tasks, two story phases, largest three; no limits exceeded. [Answered clarify round 2](https://github.com/PerfectThymeTech/agentic-engineering/blob/e42a2bdf69fc1e6a8a7d51e4f7b9e98d4cf9d7cc/specs/180-verify-review-acknowledgments/questions.md) preserves [Q10–Q14](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7910301179) and earlier decisions.
- 2026-12-21 — Q15 posted separately for implementation approval of offline Delivery 1 at e42a2bdf69fc1e6a8a7d51e4f7b9e98d4cf9d7cc. No live publication or ledger policy change is in scope.
- 2026-12-21 — approved for implementation by @marvinbuss (PR #250 comment 7913975076; design revision e42a2bd)
- 2026-12-21 — implement session: T015–T015 (Phase 1: Setup)
- 2026-12-21 — T015 baseline at main d2e215c: 209 focused tests green (test_triage_decisions, TriageWorkflowTest, TriageSweepTest, StatusBlockTest); PR diff is feature artifacts only; planned offline paths (tooling/ci/triage_report.py, tooling/tests/test_triage_report.py, tooling/tests/fixtures/triage_report/) absent; reuse points triage_decisions.parse, View.choose and triage_sweep.is_triage_reply present; no live changes needed
- 2026-12-21 — paused after T015: Phase 1: Setup done
- 2026-12-21 — resumed: T016 (Phase 2: Foundational prerequisites)
- 2026-12-21 — implement session: T016–T016 (Phase 2: Foundational prerequisites)
- 2026-12-21 — T016: offline snapshot reader in tooling/ci/triage_report.py; 10 tests in tooling/tests/test_triage_report.py green (duplicate keys, NaN, bad UTF-8, deep nesting and envelope errors exit 2 with fixed diagnostics and no echo; timeout/missing_page/rate_limit/read_failure/untrusted/unrecorded sources are gaps, not empty; input not mutated; 0 network, subprocess, model or write requests under instrumented boundaries; no live caller). 209 focused baseline tests green; full harness 1305 tests with only the 2 pre-existing environment failures in test_supply_chain (also failing without this change)
- 2026-12-21 — paused after T016: Phase 2: Foundational prerequisites done
- 2026-12-21 — resumed: T017–T019 (Phase 3: User Story 1)
- 2026-12-21 — implement session: T017–T019 (Phase 3: User Story 1 - Classify acknowledgments (P1, MVP))
- 2026-12-21 — T017: inline precedence and whole-group validation in tooling/ci/triage_report.py; 20 tests in tooling.tests.test_triage_report green, input unchanged after selection
- 2026-12-21 — T018: six.json fixture and exact-head proof; six inline and six grouped fixes proven with 0 boundary requests, five with one missing verdict, 13 lookalike variants earn no credit; 27 tests green
- 2026-12-21 — T019: CLI renders fixed state/reason/actor/step, validated public links, finding and history-gap rows; six.json gives six linked proven_fix items; hostile and misshapen input do not leak; 34 report tests and 209 focused baseline tests green
- 2026-12-21 — paused after T019: Phase 3: User Story 1 - Classify acknowledgments (P1, MVP) done
- 2026-12-21 — resumed: T020 (Phase 4)
- 2026-12-21 — implement session: T020–T021 (Phase 4: User Story 2 - Read earlier effects)
- 2026-12-21 — T020: interrupted.json reads reply confirmed and resolution absent; effect cases separate interruption before reply, failed or lost resolution and confirmed transition; duplicate receipts count once; lost readback, copied receipts, mismatched thread, source, attempt, action or reason, self-contradicting receipts, untrusted or edited replies and closure alone stay uncertain; 45 report tests and 209 focused baseline tests green, zero requests
- 2026-12-21 — T021: report effects carry ordinal, item, revision, current, state, blocking, missing, observations and validated links; interrupted.json links the resulting reply; a changed head keeps the grouped instruction and earlier reply as history (current false, no effect at the new head); threads, publications or runs gaps and untrusted coverage give blocking uncertain effects with missing history and unknown counts; replay through main twice and the script gives identical output with zero requests; 50 report tests and 209 focused baseline tests green
- 2026-12-21 — paused after T021: Phase 4: User Story 2 - Read earlier effects (P1) done; session scope used
- 2026-12-21 — resumed: T022 (Phase 5)
- 2026-12-21 — T022: quickstart run end to end. six.json: 6 proven_fix (matching_proof), 12 effects absent, current, non-blocking; interrupted.json: 1 proven_fix, reply confirmed, resolution absent; replay byte-identical. Model requests 0, network 0, writes 0, branch pushes 0 (Boundaries counts in tests). 50 report tests and 209 focused baseline tests green; full harness 1345 tests with only the 2 environment-only test_supply_chain failures (DEPENDENCY_REVIEW_ACTION and PSScriptAnalyzer set only in CI). Diff vs main: 10 feature artifacts, tooling/ci/triage_report.py, its test and 2 fixtures; no workflow, permission, live reader, ledger rule or merge blocker change; git diff --check clean
- 2026-12-21 — implement done: 8/8 tasks
- 2026-12-21 — converge pass 1 (full, initial) at 569ead3 vs main d2e215c, approval 2a53eb1: 44/44 keys checked; checks triage_report, focused_baseline, diff_check (local) and harness (CI run 50820733459 attempt 1) succeeded; next=repair. Gap FR-013 (HIGH): an edited, minimized, author-less or wrong-bot triage reply that names the instruction reads absent instead of uncertain when no receipt exists (contracts/publication.md effect readings, US2/AC2). Matched T020; reopened T020.
- 2026-12-21 — paused in converge after pass 1: T020 repair waits for a fresh session (this session implemented T022)
- 2026-12-21 — resumed: T020 repair (converge pass 1 gap FR-013)
- 2026-12-21 — implement session: T020–T020 (Phase 4: User Story 2 - Read earlier effects (P1)), converge repair for FR-013
- 2026-12-21 — T020 repair (FR-013): an attributed reply that is untrusted, edited, minimized, author-less, or lacks a run origin or id now reads uncertain(observation) without receipts, never absent; trusted verdicts and handoffs stay absent. 51 report tests, 209 focused tests pass; six.json and interrupted.json outputs unchanged and replay-identical; full suite 1346 run, only the 2 CI-tooling test_supply_chain tests fail locally
- 2026-12-21 — implementation complete
- 2026-12-21 — T020 repair (FR-013) completed before pass 2: an attributed reply with no readable timestamp or body also reads uncertain(observation), never absent. 51 report tests, 209 focused tests pass; fixture outputs unchanged
- 2026-12-21 — converge pass 2 (full, intermediate: missing baseline or impact evidence) at f555fa0 vs main d2e215c, approval 2a53eb1, tree 0176af1: 44/44 keys checked, 0 omitted; gaps 0 (FR-013 from pass 1 resolved by T020 repairs 829b1c5 and f555fa0); open tasks 0; checks triage_report (51 tests), focused_baseline (209), diff_check (local) and harness (CI run 50822834339 attempt 1) succeeded; next=eligible
- 2026-12-21 — converged after 2 pass(es); tests green
- 2026-12-21 — review round 1: 7 applied, 0 rejected, 4 escalated
- 2026-12-21 — review round 2: 7 applied, 0 rejected, 0 escalated; 4 prior escalations unchanged. Offline report 62 tests, focused harness 209 tests, both quickstart reports and diff checks passed; full local harness invocation denied.
- 2026-12-21 — review round 3: 4 applied, 0 rejected, 0 escalated; 4 prior escalations unchanged. Offline report: 67 tests passed, including both recorded fixtures.
- 2026-12-21 — review round 4: 0 applied, 0 rejected, 2 escalated; triage round limit reached
- 2026-12-21 — review round 5: 0 applied, 0 rejected, 3 escalated; triage round limit reached
- 2026-12-21 — review round 6: 0 applied, 0 rejected, 3 escalated; triage round limit reached
- 2026-12-21 — review round 7: 0 applied, 0 rejected, 2 escalated; triage round limit reached
- 2026-12-21 — review round 8: 11 applied, 2 rejected, 2 escalated; 77 offline report and 209 compatibility tests passed
- 2026-12-21 — review round 9: 0 applied, 0 rejected, 3 escalated; triage round limit reached
- 2026-12-21 — review round 10: 0 applied, 0 rejected, 1 escalated; triage round limit reached
- 2026-12-21 — review round 11: 0 applied, 0 rejected, 2 escalated; triage round limit reached
- 2026-12-21 — review round 12: 6 applied, 2 rejected, 1 escalated
- 2026-12-21 — review round 13: 1 applied, 0 rejected, 0 escalated; offline authority requires agreeing case-insensitive permission records; 294 focused tests passed
- 2026-12-21 — review round 14: 0 applied, 0 rejected, 7 escalated; triage round limit reached
- 2026-12-21 — review round 15: 5 applied, 2 rejected, 0 escalated
- 2026-12-22 — review round 16: 0 applied, 0 rejected, 3 escalated; triage round limit reached
- 2026-12-22 — review round 17: 0 applied, 0 rejected, 2 escalated; triage round limit reached
- 2026-12-22 — review round 18: 0 applied, 0 rejected, 3 escalated; triage round limit reached
- 2026-12-22 — review round 19: 7 applied, 1 rejected, 0 escalated; 305 focused tests and both offline quickstart snapshots passed; production workflow and live triage unchanged
- 2026-12-22 — review round 20: 0 applied, 0 rejected, 1 escalated; triage round limit reached
- 2026-12-22 — review round 22: 4 applied, 1 rejected, 0 escalated
- 2026-12-22 — review round 23: 0 applied, 0 rejected, 1 escalated; triage round limit reached
- 2026-12-22 — review round 24: 3 applied, 0 rejected, 0 escalated
- 2026-12-22 — review round 25: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 26: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — review round 27: 0 applied, 0 rejected, 2 escalated; triage round limit reached
- 2026-12-22 — review round 28: 5 applied, 0 rejected, 0 escalated; 108 offline report tests (317 with focused compatibility checks) passed on the matching patch; both offline CLI fixtures returned the expected results
- 2026-12-22 — review round 29: 0 applied, 0 rejected, 1 escalated; triage round limit reached
- 2026-12-22 — review round 31: 1 applied, 0 rejected, 0 escalated; 318 focused tests passed, including both offline fixtures. Full harness: 1404 run, 2 failures from missing dependency-review action and PSScriptAnalyzer CI prerequisites.
- 2026-12-22 — author-side repair batch (maintainer-authorized, offline report only): E5016016088+E5016098751 conflicting verdict copies withhold proof and link; E5016016093+E5016098858 receipts require this PR ref and the triage workflow run; E5016016101 unverified target IDs omitted, rows and ordinals kept; E5016467766 non-confirming matching transition is uncertain, not absent; triage_report 112 OK, harness 1407 run (2 known env-only supply-chain failures)
- 2026-12-22 — author-side repair batch 2 (maintainer-authorized, offline report only): E5016901544 thread and index comments without both isMinimized and lastEditedAt mark that source untrusted (history_gap, no proof, effects uncertain), mistyped fields still exit 2; E5016901650 effects carry the data-model thread identity (node/root), render prints only the verified public root as thread and never the node or an unverified target; E5016901732 receipts deduplicate on effect, run/attempt and observed fields, disagreeing copies of one attempt stay uncertain; triage_report 115 OK, fixtures replay byte-identical, focused 214 OK, harness 1415 run (2 known env-only supply-chain failures)
- 2026-12-22 — Design revision for E5019016575 at 8bdf44c, per @marvinbuss (PR #250 comment 7957527787; Project form approval of the design revision only): a timeline comment without recorded minimized and last_edited_at must make timeline history untrusted even when coverage says complete, so no grouped command, index/claim or publication evidence is trusted. Plan, data model, contract, quickstart and a new task T023 change; spec FR-011/FR-013/FR-014 and US2/AC2 already require it, so clarify stays passed. Reset tasks, analyze, approval, implement and converge; the approval at e42a2bd does not cover this revision. Review-history hold unchanged.
- 2026-12-22 — tasks updated: T023 (shared Phase 6) adds the E5019016575 repair with six missing-metadata cases, fixture fields and quickstart rechecks; T015–T022 unchanged. Plan item 1, data-model Comment metadata, contract Inputs and trust and quickstart step 4 document the required fields and the untrusted outcome. Size 9 tasks, 2 story phases, largest 3; no limit exceeded. Analysis and approval pending.
- 2026-12-22 — Analysis pass 4 started at f89e0a6 for the E5019016575 design revision; approval pending, the e42a2bd approval not carried forward.
- 2026-12-22 — analyze pass 4 at f89e0a6: 4 finding(s) posted as questions Q16-Q19 (P1e4f017e): U1 HIGH edited grouped command, I1 HIGH claim conflict under an untrusted timeline, L1 MEDIUM instruction link with unknown visibility, C1 MEDIUM precise T023 outcomes; decisions.py reconciled 4 ready, 0 reply issues; implementation not started
- 2026-12-22 — Analyze pass 4: [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7958288232) chose A for Q16–Q19 on [P1e4f017e](https://github.com/PerfectThymeTech/agentic-engineering/blob/01d854a66a063570c9bfcf0349e549b05bc26563/specs/180-verify-review-acknowledgments/questions.md) at design f89e0a6 (Project form selection). decisions.py: 4 settled, 0 reply issues, U1/I1/L1/C1 each one disposition. Q16 U1: recorded grouped-command edits or minimization earn no credit in offline selection and attribution, live parser unchanged; Q17 I1: bound claim conflict checked before the coverage gap, unclear_claim kept with the timeline history_gap row; Q18 L1: grouped instruction link only with recorded minimized false; Q19 C1: exact per-fixture outcomes and the inline ReaderTest literal. Data model, contract and quickstart changed, so tasks reset; spec and plan unchanged, clarify stays passed. Not implementation approval; review-history hold unchanged.
- 2026-12-22 — tasks updated: T023 reworded for Q16–Q19 with per-case outcomes (four six.json removals, two interrupted.json removals, recorded edits, both claim paths, link gating); T015–T022 unchanged. Size 9 tasks, 2 story phases, largest 3; no limit exceeded. Analysis and approval pending.
- 2026-12-22 — analyze pass 5 at 84ed457: 0 findings (decisions.py clean; Q16–Q19 applied); analyze passed after 5 passes; waiting for approval
- 2026-12-22 — Q20 implementation approval posted for design 84ed457 (round 5); awaiting human
- 2026-12-22 — approved for implementation by @marvinbuss (PR #250 comment 7959991197, Q20: A, Project form; design revision 84ed457, spec/plan/tasks unchanged since; head 7ddf7b0, sole writer). Scope: T023 offline report, its tests and two fixtures; review-history hold unchanged
- 2026-12-22 — implementation complete: T023 at b4f6fbc under approval 84ed457 (Q20). triage_report 119 OK (4 new TimelineMetadataTest cases failed before the fix); both fixtures add only minimized:false and last_edited_at:null and replay byte-identical with unchanged six proven_fix and confirmed reply/absent resolution; focused compatibility suite OK; harness 1466 run, 2 known env-only supply-chain failures; git diff --check clean
- 2026-12-22 — converge pass 3 (full, intermediate: missing baseline or impact evidence) at e76c13d vs main 51e397b, approval 84ed457, tree 602c440: 45/45 keys checked, 0 omitted; gaps 0 (T023 implemented at b4f6fbc); open tasks 0; checks triage_report (119 tests), focused_baseline, diff_check (local) and harness (CI run 51120489505 attempt 1) succeeded; next=eligible
- 2026-12-22 — converged after 3 pass(es); tests green
- 2026-12-22 — review-history hold preserved: SDD gates run 51120489131 on e76c13d failed closed (round starts disagree); not changed by this feature
- 2026-12-22 — author-side repair batch 3 (maintainer-authorized, PR #250 comment 7961553555, offline report only; sole writer at d10571a, approved design 84ed457 unchanged): nine threads checked at d10571a. Fixed at 2cb6548: E5021107028 a non-list thread or index-state comments collection or a non-object comment exits 2, unrecorded comments mark the source untrusted; E5021107080 a non-list entries collection, non-object entry or state exits 2, unrecorded entries or state mark indexes untrusted with a history_gap row; E5021107158 a newer verdict with an unreadable triage author withholds the older proof and verdict link. Already fixed, regression added: E5020381710 (b4f6fbc, reply effect uncertain and blocking); E5021179075 (edited or minimized inline source, current and historical, confirms no effect; unedited history still confirmed). Already fixed earlier: E5016016088, E5016016093, E5016016101 (72cd649). No change: E5020003141 (live refresh_index PATCHes the index, so lastEditedAt is expected; binding requires the exact canonical render), and wrong-bot or person lookalike verdicts in E5021107158 stay ignored per FR-003. No design change. triage_report 122 OK (3 new tests, 12 subtests failed before the fix); fixtures replay byte-identical; focused compatibility OK; harness 1469 run (2 known env-only supply-chain failures); git diff --check clean
- 2026-12-22 — converge pass 4 (full, intermediate: missing baseline or impact evidence) at 5e8c68d vs main 51e397b, approval 84ed457, tree 58b7589: 55/55 keys checked (18 FR, 9 AC, 8 SC, plan:offline-report, T015-T023, constitution I-VII, 3 tests), 0 omitted; gaps 0 (repair batch 3 at 2cb6548 within T023 scope; design unchanged since 84ed457 except the T023 tick); open tasks 0; checks triage_report (122 tests), fixture_replay (byte-identical), focused_baseline (261), diff_check (local) and harness (CI run 51129803849 attempt 1) succeeded; next=eligible
- 2026-12-22 — converged after 4 pass(es); tests green
- 2026-12-22 — review-history hold preserved: SDD gates run 51129804190 on 5e8c68d failed closed (round starts disagree); not changed by this feature
- 2026-12-22 — author-side repair batch 4 (maintainer-authorized, PR #250 comment 7962560202, offline report only; sole writer at 642222d, approved design 84ed457 unchanged except the T023 tick): both findings reproduced at 642222d and fixed at 58cf536. E5021781466 a thread node outside the PRRT_ review-thread format (arbitrary, PRRT_, PRRT_<x>, legacy MDEy...) earned proven_fix inline and grouped plus a confirmed reply and absent resolution; _thread now requires the _NODE format, so proof, links, receipts, replies and transitions on that node get no credit (inline reconfirmation_required/invalid_selection, grouped context incomplete/history_gap, both effects uncertain and blocking, node never printed). E5021781526 a reply receipt with outcome failure or lost and readback confirmed read confirmed; a claimed reply receipt now needs outcome success (uncertain readback, no reply link), matching the resolution branch. Related paths checked: the resolution branch already required success; unclaimed and orphan replies already read uncertain. No design change. triage_report 125 OK (3 new tests, 18 subtests failed before the fix, valid-node controls unchanged); fixtures replay byte-identical; focused compatibility 261 OK; git diff --check clean
- 2026-12-22 — converge pass 5 (full, intermediate: missing baseline or impact evidence) at 8673e45 vs main 51e397b, approval 84ed457, tree 06dd8bd: 55/55 keys checked (18 FR, 9 AC, 8 SC, plan:offline-report, T015-T023, constitution I-VII, 3 tests); 0 gaps, 0 open tasks; checks triage_report (125), fixture_replay (six, interrupted byte-identical and repeatable), focused_baseline (261), diff_check (local) and harness (CI run 51136196241 attempt 1) succeeded; next=eligible
- 2026-12-22 — converged after 5 pass(es); tests green
- 2026-12-22 — review-history hold preserved: SDD gates run 51136196461 failed closed (round starts disagree); not changed by this feature
- 2026-12-22 — author-side repair batch 5 (maintainer-authorized, PR #250 comment 7965274441, offline report only; sole writer at b929945, approved design 84ed457 unchanged except the T023 tick): E5022187053 reproduced at b929945 and fixed at a04897d. The receipt projection turned an omitted field into null and _receipt coerced reason with _text, so a present null or non-string reason (null, 0, false, [], {}, [""]) matched a no-reason action and the reply read confirmed (resolution absent). Adjacent fields checked: reply had the same defect (a present null read as omitted); thread, action, run, attempt, outcome and readback already rejected missing, null, empty and zero values; kind, source, root and revision already exit 2. Projection now keeps omitted fields omitted, a present reason must be the exact recorded string (omitted only for a no-reason action), and a present reply must be a positive comment ID; a malformed copy beside an omitted field stays its own receipt. Such receipts read uncertain/receipt and blocking, with no reply link. The existing resolution test that wrote reply null now omits the field. No design change (T020 check: mismatched reason cannot confirm). triage_report 128 OK (3 new tests, 21 subtests failed before the fix; omitted, empty-string and exact-reason controls unchanged); fixtures replay byte-identical; focused compatibility 261 OK; git diff --check clean
- 2026-12-22 — converge pass 6 (full, intermediate: missing baseline or impact evidence) at a04897d vs main 51e397b, approval bb4e098 (design 84ed457), tree a0ab8ad: 55/55 keys checked (18 FR, 9 AC, 8 SC, plan:offline-report, T015-T023, constitution I-VII, 3 tests); 0 gaps, 0 open tasks; checks triage_report (128), fixture_replay (six, interrupted byte-identical and repeatable), focused_baseline (261), diff_check and harness (1475 OK, 2 CI-only skips) succeeded locally; CI verifies the pushed head; next=eligible
- 2026-12-22 — converged after 6 pass(es); tests green
- 2026-12-22 — review-history hold preserved; not changed by this feature
- 2026-12-23 — author-side repair batch 6 (maintainer-directed, local session, offline report only; sole writer at 07ff8a7, approved design 84ed457 unchanged except the T023 tick): all seven open threads checked at 07ff8a7, none needs a code change. Already fixed: E5016016088, E5016016093, E5016016101 (72cd649), E5020381710 (b4f6fbc), E5021179075 (existing regression), E5022187053 (a04897d). No defect: E5020003141 (16 live triage indexes sampled, all with a non-null lastEditedAt; binding requires the exact canonical render). Adjacent defect found and fixed at 766f675: recorded copies of one published reply that disagree on text, author, edit or visibility still read confirmed; they now read uncertain and blocking with no reply link, reusing the verdict-copy check. No design change (contract: conflicting observations are uncertain; T020). triage_report 129 OK (1 new test, 5 subtests failed before the fix, identical-copy control unchanged); fixtures replay byte-identical; focused compatibility 264 OK; git diff --check clean
- 2026-12-23 — converge pass 7 (full, intermediate: missing baseline or impact evidence) at 766f675 vs main b909f9e, approval bb4e098 (design 84ed457), tree 093f57c: 55/55 keys checked (18 FR, 9 AC, 8 SC, plan:offline-report, T015-T023, constitution I-VII, 3 tests); 0 gaps, 0 open tasks; checks triage_report (129), fixture_replay (six, interrupted byte-identical and repeatable), focused_baseline (264), diff_check and harness (1540 OK, 2 CI-only skips; Python 3.12, git 2.56.1) succeeded locally; CI verifies the pushed head; next=eligible
- 2026-12-23 — converged after 7 pass(es); tests green
- 2026-12-23 — review-history hold preserved; not changed by this feature
