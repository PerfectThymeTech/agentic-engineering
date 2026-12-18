---
feature: 179-validation-tiers
issue: 179
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: pending
tasks: pending
analyze: pending
analyze_passes: 6
accepted_risks: 0
approval: pending
approved_by:
implement: pending
converge: pending
converge_passes: 3
converge_gap_passes: 2
review_rounds: 6
updated: 2026-12-18
---

# Gate ledger: 179-validation-tiers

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

- 2026-12-18 — clarify round 1: 3 question(s) posted (P179a, spec b0da223): draft scope, template project validation and PR status layout.
- 2026-12-18 — clarify round 1: 3 answered, 0 deferred. Updated FR-001/004/005/007/008/009 acceptance scope and status presentation per [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826263944), [P179a](https://github.com/PerfectThymeTech/agentic-engineering/blob/7fb3e32933db2ebfbeff95e7a517c3e30cc0404e/specs/179-validation-tiers/questions.md) on b0da223. Downstream gates pending.
- 2026-12-18 — clarify round 2: 1 question(s) posted (P179b, spec 7b08f8e). Rescan confirmed Q1–Q3; Q4 asks whether a verified ready-event run can prove a tracked start under the #182 receipt rule. Start evidence is not final success.
- 2026-12-18 — clarify round 2: 1 answered, 0 deferred. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826397456) chose Q4 A in [P179b](https://github.com/PerfectThymeTech/agentic-engineering/blob/09499012c238280c442483fa84737fb5574078eb/specs/179-validation-tiers/questions.md) for 7b08f8e. Updated US2, FR-004 and SC-003 to preserve receipt-only start verification. Later gates pending.
- 2026-12-18 — clarify passed after 2 rounds; fresh scan of 23ceeb6 found no remaining questions, 4 verified human choices, no deferrals, 16/16 checklist items.
- 2026-12-18 — plan created or updated: project-only mapping, full validation routes, receipt checks and evidence contract. Constitution checked before and after design; no exception.
- 2026-12-18 — tasks created or updated: 14 tasks across six phases; full validation before draft activation.
- 2026-12-18 — analysis started for a0941cb; approval reset to pending, no prior approval.
- 2026-12-18 — analyze pass 1: 3 findings posted as questions (P179c, a0941cb): I1 → Q5 manual CI change ownership, I2 → Q6 partial reruns, U1 → Q7 queue proof. All HIGH; no risks accepted. Q1–Q4 verified, no approval requested.
- 2026-12-18 — Resumed analyze pass 1. Verified [@marvinbuss’s Q5–Q7 answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826718770) to [P179c](https://github.com/PerfectThymeTech/agentic-engineering/blob/5b9680d94662886e4c59f4d05a1fdfcdf31f22c7/specs/179-validation-tiers/questions.md) on a0941cb: I1 → Q5 A, I2 → Q6 A, U1 → Q7 A. No risk acceptance or implementation approval.
- 2026-12-18 — Reopened clarification and downstream gates: Q6 distinguishes diagnostic retries from required full reruns in FR-003. Recheck untracked routing and per-entry queue coverage alongside it.
- 2026-12-18 — clarify passed after 2 rounds; fresh scan of 6ef9ed7 found no remaining questions. Seven verified choices, no deferrals, 16/16 requirements checks unchanged.
- 2026-12-18 — plan created or updated: Q5 preflight before native or tracked routing, Q6 diagnostic retry then Re-run all jobs, Q7 named entry proof plus full group execution. Constitution checked; no exception.
- 2026-12-18 — tasks created or updated: T007–T009 cover P179c routing, partial versus full reruns and named queue entries. IDs and order unchanged.
- 2026-12-18 — Started fresh analysis of 527128a after P179c remediation; approval remains pending, no prior approval carried forward.
- 2026-12-18 — analyze passed after 2 passes; waiting for approval. Scan: {"revision":"527128a890bacaf64f95c604d226fc4051d4e862","pass":2,"finding_ids":[]}. Verified I1, I2 and U1 fixed in the design. All 13 requirements and success criteria mapped, 14 tasks, 0 accepted risks. [Answered P179c](https://github.com/PerfectThymeTech/agentic-engineering/blob/527128a890bacaf64f95c604d226fc4051d4e862/specs/179-validation-tiers/questions.md).
- 2026-12-18 — Q8: waiting for separate implementation approval of design 527128a890bacaf64f95c604d226fc4051d4e862. Requirements checklist 16/16.
- 2026-12-18 — approved for implementation by @marvinbuss: [Q8 approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826858237) for design 527128a890bacaf64f95c604d226fc4051d4e862. Requirements checklist 16/16.
- 2026-12-18 — implement session: T001 (Phase 1: Setup — reproducible targets)
- 2026-12-18 — T001: the head-only checkout failed the ordered-parent assertion before fixture setup. All 3 offline validation tests passed with the fixtures. Manual Git replay confirmed identical draft/ready commit and tree, a different first parent and tree at unchanged head, and a distinct queue commit with the same tree. Both existing reporting suites passed (221 tests); no hosted validation or timing claim.
- 2026-12-18 — paused after T001: Phase 1: Setup — reproducible targets done
- 2026-12-18 — resumed: T002
- 2026-12-18 — implement session: T002–T003 (Phase 2: Foundation — full work by default)
- 2026-12-18 — T002: runner tests failed before the CLI existed. A direct stdout write followed by early exit also reproduced false completion; isolating the result pipe fixed it. All 5 validation tests passed, including seven negative cases. Local full run: latency 111, duration 110 tests passed without a mapping.
- 2026-12-18 — T003: workflow tests failed on the placeholder and reproduced an untracked import on a matching checkout. Now 289 scoped tests pass including pinned supply-chain fixtures, readiness, setup and recovery. Action pin check (18 files) and pinned actionlint passed. Project runs full only. The base predates validation.py: keep the first-install SHA-256 in ci.yml synchronized when changing the runner (see docs/setup.md).
- 2026-12-18 — T003 hosted draft observation: [Project checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50203618219/job/154830671230) for ca1071a, candidate 27eb6f1, attempt 1: checkout assertion, Build and test, latency and duration completion steps succeeded. Not ready or queue evidence.
- 2026-12-18 — paused after T003: Phase 2: Foundation — full work by default done
- 2026-12-18 — resumed: T004
- 2026-12-18 — implement session: T004–T005 (Phase 3: US1 — targeted draft feedback)
- 2026-12-18 — T004: selection tests failed before the selector existed and exposed a malformed live PR number matching an integer. After strict ID checks, 27 validation and approval tests passed, including isolated drafts, stale targets, hidden changes and incomplete reads. Pins (18 files) and pinned actionlint passed; workflow remains full-only.
- 2026-12-18 — T005: paired local runs on the same candidate, tree and input digest passed 111 latency tests on draft (duration deferred) and 111 latency plus 110 duration on ready. Injected latency failures failed both tiers; duration failures failed ready and full fallback. Reproduced false success on wrong parents and added checkout revalidation. All 157 validation, reapproval and readiness tests passed, plus action pins (18 files) and pinned actionlint. Hosted CI remains full-only.
- 2026-12-18 — paused after T005: Phase 3: US1 — targeted draft feedback done
- 2026-12-18 — resumed: T006
- 2026-12-18 — implement session: T006–T010 (Phase 4: US2 — fresh final validation)
- 2026-12-18 — T006: new tests failed without validation_evidence. All 23 evidence and dispatch tests now pass. Offline fixtures reject stale attempts, partial pages, changes to the tree, transition or workflow and missing completion steps independently of the run title.
- 2026-12-18 — T007: reproduced missing route and a sweep claiming an untracked transition despite a workflow edit. Read-only routing now distinguishes confirmed edits from unavailable evidence; the sweep leaves native transitions untracked. All 135 readiness and evidence tests passed including lost receipts, holds, setup-only and replay cases.
- 2026-12-18 — T008: four lifecycle and parity tests failed before wiring. Now 166 targeted tests pass with the pinned dependency fixture, including same-head re-ready, partial and complete retries. Verified base imports with pinned bootstrap, 19 action pins files and pinned actionlint. The separate PowerShell fixture requires PSScriptAnalyzer 1.24.0; local 1.25.0 and unavailable gallery prevent that check here. No hosted readiness claim.
- 2026-12-18 — T009: reproduced acceptance of ambiguous queue refs, wrong bases and stale heads. All 36 validation, evidence and parity tests passed (including A and A+B, fork and skipped-scan cases); pins and actionlint passed. Hosted Harness passed on 075d754 including the pinned PowerShell check. Project checks failed at binding on that head. Reproduced stale webhook hints locally; now require actual ordered parents, GITHUB_SHA and live merge agreement and report safe progress checkpoints. Hosted recheck pending.
- 2026-12-18 — T010: four regressions exposed missing live rechecks and full-only build selection. All 176 locally runnable tests passed, including conversion and retry races, with workflow pins and actionlint. CLI: focused 111 latency tests with duration deferred; full 111 latency and 110 duration. Hosted [CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50207587980) passed on 8f1f07c, attempt 1: target marker, both suites, same-attempt confirmation and Harness including pinned PowerShell. This is draft, not readiness or queue evidence.
- 2026-12-18 — paused after T010: Phase 4: US2 — fresh final validation done
- 2026-12-18 — resumed: T011
- 2026-12-18 — implement session: T011–T012 (Phase 5: US3 — visible evidence)
- 2026-12-18 — T011: new tests failed without the observation, history and live target readers. All 177 evidence, validation and readiness tests now pass, including partial attempts, missing coverage, stale targets, queue refs and hostile workspace input. Verified refreshed bootstrap pins, action references (19 files) and pinned actionlint. Prior draft CI passed on cfe9bef, attempt 1 (run 50208191135).
- 2026-12-18 — T012: four status regressions initially failed without validation rendering. Added reader-to-renderer replay for pending work, private labels and partial pages. All 327 PR state, evidence, readiness and SDD decision tests passed. Offline CLI retained the next action and explicitly left remote CI outstanding. No hosted readiness or queue claim.
- 2026-12-18 — paused after T012: Phase 5: US3 — visible evidence done
- 2026-12-18 — resumed: T013
- 2026-12-18 — implement session: T013–T014 (Phase 6: Comparison and rollout)
- 2026-12-18 — T013: four tests failed without accounting. Replayed 111 vs 221 local tests; simulated CI totals 45 vs 54 runner-seconds, not hosted measurements (research.md). Checked cancellations, missing allocation and mismatches. All 228 targeted tests passed after restoring the complete pinned dependency fixture. Action pins (19 files) and pinned actionlint passed.
- 2026-12-18 — T014: compared event routes, reruns, receipt recovery and status examples with the contract. Quickstart: 111 focused and 221 full tests passed; local discovery passed 1156/1157 (missing pinned PSScriptAnalyzer 1.24.0); pins, ShellCheck and pinned actionlint passed. Local gh-aw lookup denied. Hosted draft 3b2b362, CI run 50211285993 attempt 1 passed all Harness steps including pinned PowerShell and workflow locks, Dependency review and both project suites; SDD gates run 50211286029 passed. No hosted matched pair or live queue test; see replay limitations in research.md.
- 2026-12-18 — implementation complete
- 2026-12-18 — Convergence pass 1: replayed three high partial gaps. EvidenceTest accepted 11:00 proof after a 12:00 reopen while status marked it stale, and accepted a native attempt 2 without routing. DispatchTest counted an unrelated target binding as started. Appended T015–T017 under Phase 7; no design change.
- 2026-12-18 — paused in converge after pass 1: Phase 6 implemented this session; resume T015–T017 in Phase 7
- 2026-12-18 — resumed: T015
- 2026-12-18 — implement session: T015–T017 (Phase 7: Convergence)
- 2026-12-18 — T015: two regressions accepted stale pre-reopen proof before the fix. All 53 validation and evidence tests now pass, including fresh same-head work. Action pins and pinned actionlint passed.
- 2026-12-18 — T016: two retry regressions failed in seven cases before enforcing current native routing. All 93 validation, evidence and status tests now pass, including ordinary three-job CI and partial retry coverage. Action pins and pinned actionlint passed.
- 2026-12-18 — T017: 12 invalid checkout/target cases counted as started or passed before the fix. All 200 readiness, evidence, status and workflow tests now pass, including an executing bound dispatch and no duplicate requests. Pins and pinned actionlint passed.
- 2026-12-18 — implementation complete
- 2026-12-18 — Convergence pass 2: isolated first-install controls raised ModuleNotFoundError in require_ready. Tracked same-head reopen replay selected stale dispatch 10 instead of complete post-reopen candidate 11. Added T018–T019 under Phase 8. Local discovery 1161/1162, missing required PSScriptAnalyzer 1.24.0; installed 1.25.0 reported no errors and one warning. Focused/full runner, pins, ShellCheck and pinned actionlint passed.
- 2026-12-18 — paused in converge after pass 2: Phase 7 implemented this session; resume T018–T019 in Phase 8
- 2026-12-18 — resumed: T018
- 2026-12-18 — implement session: T018–T019 (Phase 8: Convergence)
- 2026-12-18 — T018: isolated first-install queue proof raised ModuleNotFoundError before moving lifecycle checks into the pinned evidence reader. All 56 controller and evidence tests passed, including fresh and stale proof. Action pins and pinned actionlint passed.
- 2026-12-18 — T019: reproduced stale dispatch 10 masking candidate 11 and a same-second reopen during proof. All 238 targeted tests passed with pinned Harness fixtures; status and queue now select the fresh candidate, reject partial work and preserve receipt-only starts. Pinned actionlint and action pins passed.
- 2026-12-18 — implementation complete
- 2026-12-18 — Convergence pass 3: no remaining gaps across FR-001–009, SC-001–004, 10 scenarios and T001–T019. Local Harness discovery on d6687de passed 1166 tests without skips using the pinned dependency-review distribution and PSScriptAnalyzer 1.24.0. Focused/full CLI: 111/221 tests. Pins, actionlint and ShellCheck passed. PowerShell analysis: one warning, no errors. Pinned gh-aw validated all five locks with two warnings and no drift. Remote readiness and queue checks remain independent.
- 2026-12-18 — converged after 3 pass(es); tests green
- 2026-12-18 — review round 1: 0 applied, 0 rejected, 2 escalated
- 2026-12-18 — review round 2: 0 applied, 0 rejected, 1 escalated
- 2026-12-18 — review round 3: 0 applied, 0 rejected, 2 escalated
- 2026-12-18 — Reopened clarify through converge; cleared Q8 approval (527128a only) after [@marvinbuss design decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7837625268) on 0140820. E4974826919 staged installation, E4974827019 mixed outcomes, E4974914217 explicit ownership, E4975040217 isolated confirmation and E4975131729 lifecycle identity. Retain completed history and open threads; no implementation or rollout authorization.
- 2026-12-18 — Clarify passed after 2 published rounds: fresh scan of spec blob e928a57 reconciled Q1-Q7 (including status layout and per-entry proof), five explicit review decisions, no new questions or deferrals. All categories clear; requirements checklist 16/16 unchanged. Q8 remains historical.
- 2026-12-18 — Plan updated: stage installation before separate activation; bind the latest lifecycle identity, positive routing, independent suite steps and isolated confirmation. Constitution rechecked before and after design; no exception. No live exercise or settings changes.
- 2026-12-18 — Tasks updated: T020-T025 in Phase 9 supersede specific design assumptions without rewriting T001-T019. Six sequential test-first changes, activation excluded. Previous implementation and convergence remain pending revalidation.
- 2026-12-18 — Fresh analysis of 660f67a after consolidated review revision. Q8 superseded for this design; [previous answer and prompt](https://github.com/PerfectThymeTech/agentic-engineering/blob/01408205dd7d93d1b6747582351a9de5f6bd31c6/specs/179-validation-tiers/questions.md) remain historical. No approval carried forward.
- 2026-12-18 — Analyze passed after 3 passes; waiting for approval. Scan: {"revision":"660f67a48033ee7015294e06bc8b5978df2dc14c","pass":3,"finding_ids":[]}. Reconciled Q1-Q7 and the five review decisions. All 9 FRs and 4 SCs covered, 25 tasks, 0 unmapped, 0 unresolved design findings or accepted risks. Checklist 16/16. This is not verification of the implementation.
- 2026-12-18 — Q9: renewed implementation approval required on the published PR head carrying this prompt for design 660f67a48033ee7015294e06bc8b5978df2dc14c (T020-T025). Recheck head and design before accepting. No activation, settings change, thread closure or merge.
- 2026-12-18 — Q9 approved for implementation by @marvinbuss: https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7838127918; published head bc5784588ca8cf1ecad3b0a9028cc572a9678ba1, design 660f67a48033ee7015294e06bc8b5978df2dc14c. No rollout, settings changes, thread closure or merge.
- 2026-12-18 — implement session: T020–T025 (Phase 9: Review revision — full-only installation and trusted evidence)
- 2026-12-18 — T020: routing regression failed for all three required names before the fix. Targeted unittest passed 140 of 142 with two local skips: pinned dependency-review distribution and PSScriptAnalyzer 1.24.0 unavailable; CI-mode run failed only those fixtures. Action pin check passed. Pinned actionlint was not cached. No hosted validation claimed.
- 2026-12-18 — T020 follow-up: pinned actionlint passed for ci-ready.yml. T021 blocked pending Q10: a local probe showed checkout Python can write the inherited worker completion descriptor and exit 0 without running tests; isolated confirmation alone does not authenticate execution. No design or protection change made.
- 2026-12-18 — review round 4: 0 applied, 0 rejected, 1 escalated (round limit reached)
- 2026-12-18 — review round 5: 0 applied, 0 rejected, 1 escalated (round limit reached)
- 2026-12-18 — Reopened clarify through converge and cleared Q9 approval: [Q10](https://github.com/PerfectThymeTech/agentic-engineering/blob/c987730c1f8b4e195772fd989cca59bb4cd12ff1/specs/179-validation-tiers/questions.md) exposed an unauthenticated completion channel. [@marvinbuss requested independent review and T022 semantic parity](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7840494473), then [confirmed review and directed isolated trusted suite drivers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7841258837). Design only, no narrower coverage or implementation authorization.
- 2026-12-18 — T020 at 99947d3 retained: checked explicit native naming and execution for all three jobs. Four targeted local routing tests passed on c987730 (positive guards, parity, uncertain route, untracked changed workflow). No review threads closed.
- 2026-12-18 — Clarify passed after 2 published rounds. Q10 answered as an implementation blocker, not a new clarify presentation. Fresh spec scan 190b86b: Q1-Q7 verified, both new decisions integrated alongside the previous five, no remaining questions or deferrals, 16/16 checklist items unchanged.
- 2026-12-18 — Plan updated for Q10: independent inventories, drivers, assertion verdicts and trusted installation controls before exact-attempt confirmation. Semantic workflow parity does not replace source verification. Constitution checked before and after; no exception. Current base lacks the independent drivers; no rollout authorized.
- 2026-12-18 — Tasks updated: preserve T001-T020. T021 requires both complete driver inventories and independent confirmation, T022 checks compatible staged changes without weakening source verification, T024 consumes driver proof. All seven threads covered by T020-T024, comparison retained in T025.
- 2026-12-18 — Started analysis pass 4 at ff38cbeece07c7e8d3940cc4ea7cc8e9626ceb53. [Answered Q10 and historical Q9](https://github.com/PerfectThymeTech/agentic-engineering/blob/95ec836cc636fd372c587cc74bdacad013ed3632/specs/179-validation-tiers/questions.md); neither authorizes this revision.
- 2026-12-18 — Analyze passed after 4 passes; waiting for approval. Scan: {"revision":"ff38cbeece07c7e8d3940cc4ea7cc8e9626ceb53","pass":4,"finding_ids":[]}. Verified Q1-Q7, Q10 and seven review decisions against the design. All 9 FRs and 4 SCs mapped, 25 tasks, 0 unmapped, 0 unresolved findings or accepted risks. Model citations and checklist 16/16 verified. No claim of implementation or live validation.
- 2026-12-18 — Q11: separate implementation approval needed for T021-T025 at the head publishing this prompt. Recheck the design against ff38cbeece07c7e8d3940cc4ea7cc8e9626ceb53. No staging of trusted controls, rollout, permission change, review resolution or merge authorized.
- 2026-12-18 — Approved for local implementation by [@marvinbuss, Q11 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7844428049), T021-T025 at 4a8c4bf72bfcb33ecb4554ed884257522c46f53c. Design ff38cbeece07c7e8d3940cc4ea7cc8e9626ceb53 unchanged after merging main 332def3; requirements checklist 16/16. No installation of base controls, activation, permission changes or merge. Seven threads remain open for individual verification.
- 2026-12-18 — Implement session: T021-T025 (Phase 9: Review revision). Verified T020 on merged main 332def3: all four local ownership, routing and parity regressions passed. No competing writer or change to the approved design.
- 2026-12-18 — T021 stopped per contracts/validation.md:156-158. All 221 original latency/duration tests passed locally. A temporary SuiteRunnerTest substituting a successful subprocess result and count only for each worker reproduced a false full pass without assertions (expected failure). Removed the temporary failing test rather than push a red task or weaken the gate.
- 2026-12-18 — Q12 open: LiveHandoffTest.collect (test_actions_latency.py:944) with a synthetic private field after add_to produced the same return, evidence, stdout, stderr and fixture requests but reversed its reader-state assertion. CoverageTest.invoke (test_sdlc_duration.py:1300-1307) with one synthetic mock-only open produced the same exit, output and requests but reversed assert_not_called. A child-supplied snapshot or call trace cannot establish those facts independently. T021-T025 unchecked. Requested independent T020 recheck and observer feasibility review; no thread resolution, staging or activation.
- 2026-12-18 — T020 recheck extended: both ready-job guard and parity tests plus all DispatchTest cases passed locally (25 tests). [Maintainer-requested independent recheck](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50324488838) targets 35ce5d1.
- 2026-12-18 — Reopened clarify through converge, cleared Q11 approval. [@marvinbuss answered Q12](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845429240) for [b738d2e](https://github.com/PerfectThymeTech/agentic-engineering/blob/b738d2eb37d41f7b148d4422b471f0f94a087eb6/specs/179-validation-tiers/questions.md): only the private reader-state and mocked open non-call assertions remain Harness-only across variants. All other Project obligations retained. This changes FR-005; no implementation permission.
- 2026-12-18 — Clarify passed after 2 published rounds; fresh scan of spec blob b56334be1f2677c1e49f0dd2643880b2e17c358e. Reconciled Q1-Q7, Q10 and the Q12 correction to proof scope. No new questions or deferrals. All categories clear; requirements checklist 16/16 unchanged.
- 2026-12-18 — Plan updated for Q12: pin two Harness-only assertion identities across variants, bind all scopes into the inventory and check selected Project outcomes separately from same-attempt full Harness. No broader exclusion, new permissions or installation. Constitution checked before and after design; no exception.
- 2026-12-18 — Tasks updated for Q12: T021 enforces exact two-site ownership, independent Project evidence and mandatory Harness failure cases. T024 distinguishes Harness-only coverage from Project outcomes. T001-T020 unchanged. No execution or rollout.
- 2026-12-18 — Started analysis pass 5 of ec3a73bfb9896479edb4c889a43778d6229237ca. [Answered Q12](https://github.com/PerfectThymeTech/agentic-engineering/blob/5e1b8dca3b69e5c39f8f6fd51362338076470764/specs/179-validation-tiers/questions.md) is a scope decision, not implementation approval.
- 2026-12-18 — Analyze passed after 5 passes; waiting for approval. Scan: {"revision":"ec3a73bfb9896479edb4c889a43778d6229237ca","pass":5,"finding_ids":[]}. Verified the exact Q12 sites at test_actions_latency.py:944 and test_sdlc_duration.py:1307; all variants remain in mandatory Harness and no helper or neighboring assertion is excluded. All 9 FRs and 4 SCs covered, 25 tasks, 0 unmapped, 0 accepted risks. Requirements 16/16; no unresolved design findings.
- 2026-12-18 — Q13: separate approval required for T021-T025 on the head publishing this prompt. Compare against design ec3a73bfb9896479edb4c889a43778d6229237ca. No implementation, installation, rollout, permission changes or merge in this revision.
- 2026-12-18 — Approved for local implementation by [@marvinbuss, Q13 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845884901), T021-T025 at 06181fbe01380d260abf5ed28d6e23ee7f13686d. Design ec3a73bfb9896479edb4c889a43778d6229237ca verified unchanged, checklist 16/16. Only the two Q12 assertions are Harness-only. No installation, activation, permission change or merge.
- 2026-12-18 — Implement session: T021-T025 (Phase 9: Review revision). T020 guard, parity and DispatchTest recheck: 25 local tests passed.
- 2026-12-18 — T021 after Q13: temporary count-only worker regression still failed as expected without assertions. Local baseline: 221 original tests passed, 0 errors/skips. AST and line-event inventory reached 448 latency and 414 duration assertion-call start lines (not proof of execution). Q12 sites were reached by 18 and 6 distinct tests respectively. Kept both suites unchanged; no red test pushed.
- 2026-12-18 — Q14: stopped per contract, no new exception assumed. LiveHandoffTest.test_rate_limit_skips_uncached_run_and_permission_but_reuses_cached_permission checks retained reader.gaps at test_actions_latency.py:1002-1003. Independent append capture recorded both entries; dropping either from the final receiver alone reversed one verdict with unchanged returns, stdout/stderr and requests. No publishing call in the original case. T021-T025 remain unchecked. [T020 resolved after independent verification](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4979651227); six threads remain.
- 2026-12-18 — Q14 answered before publication: [@marvinbuss directed a design revision](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846474555) for the 69e3950 inventory. Add only the two retained reader.gaps memberships to the Q12 Harness-only sites. Reopened clarify through converge; cleared Q13 approval. No implementation or rollout authorized.
- 2026-12-18 — Clarify passed after 2 published rounds; fresh scan of spec blob ca15cc71a8c254c3fad11a9590372a70b2d0ab9a. Reconciled original choices and the Q14 addition to Q12. No new questions or deferrals; all categories clear and requirements checklist 16/16 unchanged.
- 2026-12-18 — Plan updated for Q14. Bind the four exact Harness-only sites; preserve independent evidence for emitted gaps, returns and actual driver-owned fixture interactions in the same cases. Constitution rechecked; no exceptions or new permissions.
- 2026-12-18 — Tasks revised: T021 retains all four sites in Harness and all remaining assertions in independent Project proof; T024 distinguishes those obligations from Project coverage. No change to T001-T020.
- 2026-12-18 — Started analysis pass 6 for 30892211ae19d17b1d459d766a0846ad1e416773. [Answered Q14](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d44d99bbd7d635c846800c3153e0fdf65530bb4/specs/179-validation-tiers/questions.md) authorizes design revision only; Q13 is superseded.
- 2026-12-18 — Analyze passed after 6 passes; waiting for approval. Scan: {"revision":"30892211ae19d17b1d459d766a0846ad1e416773","pass":6,"finding_ids":[]}. Matched all four exact assertions to the original suites, including the two distinct retained memberships. Verified Project obligations for emitted gaps, returns and driver-owned request behavior. All 9 FRs and 4 SCs covered; 25 tasks, 0 unmapped, 0 accepted risks, 16/16 checklist items.
- 2026-12-18 — Q15: request separate approval for local T021-T025 at the head publishing this prompt. Compare against design 30892211ae19d17b1d459d766a0846ad1e416773. No implementation, installation, activation, permission changes or merge authorized by Q14.
- 2026-12-18 — Approved for local implementation by [@marvinbuss, Q15 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846862375) at f572a6e078d708fa7a6ae6cb5369c56c11763f45. Design 30892211ae19d17b1d459d766a0846ad1e416773 unchanged. Checklist 16/16; T021-T025, four exact Harness-only assertions, no installation, activation, permission changes or merge.
- 2026-12-18 — Implement session: T021-T025 (Phase 9: Review revision), resuming after Q15 approval.
- 2026-12-18 — T021: count-only regression reproduced false success. Driver inventory and split job tests fail against the old implementation as expected; retained no failing test on the branch. Stopped at [E4980382309](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382309). Post-call mutation of the actual live event changed test_actions_latency.py:346 alone, not returned evidence, driver copy, requests or output. The original unmodified test passed. Q16 is outside the four approved exceptions.
- 2026-12-18 — Q17: verified [E4980382403](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382403) using [group run 50322554343](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50322554343) and PR 221: queue suffix beb46bd, PR head c25ab9c, group commit 332def3. No scope change, code update, rollout or resolution assumed.
- 2026-12-18 — review round 6: 0 applied, 0 rejected, 2 escalated (round limit reached)
- 2026-12-18 — Reopened clarify through converge; Q15 approval cleared. [@marvinbuss chose Q16 A and Q17 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7847588819) on [83fdf1f](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/specs/179-validation-tiers/questions.md): add only the original caller input non-mutation assertion to the four Harness-only sites; treat queue suffix as opaque and bind the actual PR head and group separately. Design revision only.
- 2026-12-18 — Clarify passed after 2 published rounds. Fresh spec scan 5569afad037a4a3f72c47d9fd97740c0030b0368: verified original sources, Q16 A and Q17 A; five exact Harness-only sites, separate queue identities, no new intent questions or deferrals. Checklist 16/16 unchanged. Check the feasibility of observation across the entire inventory in analysis.
