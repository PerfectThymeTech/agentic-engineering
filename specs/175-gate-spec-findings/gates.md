---
feature: 175-gate-spec-findings
issue: 175
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 12
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: in-progress
converge: in-progress
converge_passes: 13
converge_gap_passes: 4
review_rounds: 3
updated: 2026-12-18
---

# Gate ledger: 175-gate-spec-findings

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

- 2026-12-16 — clarify round 1: 5 questions posted
- 2026-12-16 — clarify round 1: 5 answered, 0 deferred (PR #185, comment 7776876135)
- 2026-12-16 — clarify round 2: 2 questions posted (review after a push and who acts first on body-only findings)
- 2026-12-16 — clarify round 2: 2 answered, 0 deferred (PR #185, comment 7777255218)
- 2026-12-16 — clarify passed after 2 rounds; fresh scan found no remaining questions
- 2026-12-16 — plan created or updated
- 2026-12-16 — tasks created or updated
- 2026-12-16 — analyze pass 1: 4 findings posted as questions
- 2026-12-16 — analyze pass 1: @marvinbuss answered Q1–Q4 A in [PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7778164813). U1: require completed failures for the reservation with no competing success; U2: verify prior_id; U3: compare the trusted attempt manifest; C1: cite exact model fields. Task wording updated; analysis reopened and approval remains pending.
- 2026-12-16 — analyze passed after 2 passes; waiting for approval. All 4 answered findings resolved in 7fe84b6; 14/14 requirements and success criteria mapped, 39/39 fields cited, 0 accepted risks and 0 unchecked checklist items.
- 2026-12-16 — approved for implementation by @marvinbuss on [PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7778636466) at 476c717; 0 unchecked checklist items
- 2026-12-16 — implement session: T001 (Phase 1: Setup — reproduce #175)
- 2026-12-16 — T001: python3 -m unittest -v tooling.tests.test_spec_findings reproduced #175 offline. The clean review passed; on the same head with two body-only MAJOR changes, zero threads and no lock the CLI still reported Passed (exit 0, expected 1). One intended assertion failure, no setup errors. All 20 existing SddGatesTest and test_reapproval tests passed. T002 restores the same check.
- 2026-12-16 — paused after T001: Phase 1 done
- 2026-12-16 — resumed: T002
- 2026-12-16 — implement session: T002 (Phase 2: Foundation — evaluate review evidence)
- 2026-12-16 — T002: python3 -m unittest -v tooling.tests.test_spec_findings passed all 10 tests; 118 related gate, ledger, approval, PR state, triage and sweep tests passed. Offline CLI replay: two same-head MAJOR changes failed with separate R81F1/R81F2 triage rows, MINOR advice stayed visible and passed, and a contradictory verdict failed with fresh-review instructions. No approval drift. Live collection and review history remain Phase 3 work.
- 2026-12-16 — paused after T002: Phase 2 done
- 2026-12-16 — resumed: T003
- 2026-12-16 — implement session: T003–T005 (Phase 3: US1 — see every change once (P1, MVP))
- 2026-12-16 — T003: 14 tests passed in tooling.tests.test_spec_findings. Replay of duplicate and out-of-order publications preserved two original IDs with the inline root linked once; omissions and new heads retained open findings. Missing or altered mirrors kept the body actionable with recovery. Verified invalid links, receipt, attempt, source and incomplete-history failures.
- 2026-12-16 — T004: 42 targeted tests passed (spec findings, publication lock, SDD gates, script sources, model docs and pins). Verified 32 findings with one mirror, missing/replayed/edited proposals, links and ordered run steps. Pinned gh-aw v1.4.8 compile --validate --no-check-update left the generated review lock unchanged; engine release age lookup warned. Checked schema, bot token, pre-write manifest and post-readback receipt ordering; action pins passed. Reserved dispatch is wired; coordinator routing follows in Phase 4. No live review dispatched.
- 2026-12-16 — T005: 241 targeted tests passed across snapshot, gate, ledger, workflow, approval, triage, sweep and status suites. Pinned actionlint and action pin checks passed. Offline CLI: a verified escalated mirror, a body-only MAJOR and an unrelated open root gave three distinct actionable rows and exit 1. Tested partial publication, copied footer, archive binding, missing pages and wrong run origin. Collection uses default-branch code; the reader must be installed there for eligible checks. Live reservation scheduling, check refresh and queue validation remain Phase 4; no live rollout attempted.
- 2026-12-16 — paused after T005: Phase 3 done. Merged main d9373d3; 242 targeted tests passed after the merge. Next: T006.
- 2026-12-16 — resumed: T006
- 2026-12-16 — implement session: T006–T008 (Phase 4: US2 — protect the revision being merged (P1))
- 2026-12-16 — T006: 95 scheduling, review and sweep tests passed. Offline replays verified PR and queue selection, competing success and active runs, unrelated failures, one rerun per input, denial and lost dispatch responses. Bound the publisher to the returned run and first attempt. No live dispatch.
- 2026-12-16 — T007: 122 targeted tests, pinned actionlint and action pins passed. Offline queued CLI exited 1 naming the pending reservation and source head. Checked squash membership, revision-isolated concurrency, attempt-specific evaluation artifacts and final rejection on late lock, evidence, request, head or run changes. Live queue behavior still needs T013 evidence.
- 2026-12-16 — T008: 379 targeted tests passed, including compiled pre-activation and legacy triage shell replays. Offline PR/queue replay withheld dispatch until both pending failures matched, dispatched once and refreshed each check once after silent publication. Pinned actionlint and action pins passed; both locks recompiled identically with no permission changes. Compiler could not verify engine release age from public metadata. No live dispatch or queue change; T013 still needs authorized live evidence.
- 2026-12-16 — paused after T008: Phase 4 done. Next: T009.
- 2026-12-16 — resumed: T009
- 2026-12-16 — implement session: T009–T011 (Phase 5: US3 — act on findings without anchors (P1))
- 2026-12-16 — T009: 114 decision, sweep and replay tests passed. Mixed selections bind the complete finding and mirror context; a named BLOCKING rejection preserves the writer, reason and original comment without inventing a thread. Invalid, conflicting and reused selections fail closed.
- 2026-12-16 — T010: 181 targeted tests passed. Exercised a zero-thread sweep through preparation and the detected-output guard, rejecting changed review text, invented replies, autonomous dismissal, protected or exhausted autonomous fixes and verification-only pushes. Reserved reviewer completion routes through the sweep rather than dispatching a competing round. Both locks compiled reproducibly, pins passed and job permissions were unchanged; compiler could not check engine release age.
- 2026-12-16 — T011: 39 finding and 374 related tests passed. The gate CLI replay went 2 → 2 → 1 → 0, then 1 on mirror evidence withdrawal. Verified ordered workflow artifacts, source authority, current landing, exact-head job versus merge checkout, and partial publication across gate and index. Both workflow locks reproduced; actionlint, pins and approval drift checks passed. Live PR and queue evidence remains T013.
- 2026-12-16 — paused after T011: Phase 5 done. Next: T012.
- 2026-12-16 — resumed: T012
- 2026-12-16 — implement session: T012–T013 (Phase 6: Rollout and verification)
- 2026-12-16 — T012: Walked through quickstart 4–5 on paper for an eligible ready PR, two body-only MAJOR findings, a mirrored item, advisory MINOR, assessment handoff, failed admission and same-head legacy recovery. Checked the two recovery labels, rollout stop conditions, upgrade order and documentation links. All 31 targeted documentation, decision and gate tests passed; no permissions or rulesets changed. This is not live evidence.
- 2026-12-16 — T013 offline at 3c9bd80: 413 local tests passed, including gate exits for 2 → 2 → 1 → 0 blockers, reopening after mirror withdrawal, pending PR/queue admission, duplicate requests and bot silence. ShellCheck, action pins (18 files) and CI-pinned actionlint passed. Local PSScriptAnalyzer 1.25.0: zero errors, one existing empty-catch warning in resolve-feature.ps1:86.
- 2026-12-16 — T013: [Harness checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49882748579/job/153722483222) at 3c9bd80, attempt 1, passed 19:21 UTC, including full unittest discovery, pinned lint and gh-aw compilation with no generated drift. CI passed. All 29 local continuation tests passed; the status preview shows one open question.
- 2026-12-16 — Blocked on T013, quickstart step 4: rollout stopped. Draft PR #185 gate 49882748569 is not ready-PR evidence. Latest queue gate 49859118877 covered #190 (d9373d3), and dispatched spec review 49607770608 used 4a882c4; neither exercised these workflows. No authorized test PR or corresponding queue transitions supplied. Awaiting maintainer evidence in Q1; no enqueue, merge or paid dispatch.
- 2026-12-16 — Implementation Q1 answered by @marvinbuss in [comment 7787714832](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7787714832): offline integration plus normal hosted CI for T013 and convergence. Live GitHub enforcement: **not verified**. No separate live exercise, settings change, enqueue or merge. This changes the approved verification plan, not the spec; tasks, analysis, approval, implementation and convergence reopened.
- 2026-12-16 — Plan updated: 47 baseline tests passed at 857e71f including the 2 → 2 → 1 → 0 gate replay. Separately reproduced all three defects offline (see research.md). The eligible ready path cannot bootstrap against main d9373d3; trusted staging is separate. No fixes implemented under the old approval.
- 2026-12-16 — Tasks updated: T001–T012 unchanged. Execute new test-first tasks T014 (queue), T015 (publication), T016 (reservation and trust boundary), then revised T013 (offline integration and hosted CI). Stable IDs retained. Rewording T013 requires fresh analysis and explicit approval.
- 2026-12-16 — Analyze passed after 3 passes; waiting for renewed approval of b4608a0. Pass 3: 14/14 requirements and success criteria mapped, 40/40 constrained fields cited, no unresolved findings or accepted risks, 0/16 unchecked checklist items. All three regression fixes remain to implement; live GitHub enforcement not verified.
- 2026-12-16 — Approved for implementation by @marvinbuss in [comment 7788213836](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7788213836): analysis round 3 Q1 A, revised plan and tasks at b4608a0. Live GitHub enforcement not verified.
- 2026-12-16 — implement session: T014–T013 (Phase 6: Rollout and verification)
- 2026-12-16 — T013 at 977ab26: red then green for #187 queue membership (ce13e12), #190 publisher reference, receipt and collection (aa58641), and a second mock dispatch on queue loss (977ab26). Lost, changed, missing, stale or competing checks stop admission; matching failures dispatch once, and silent publication refreshes both checks. The ready-PR workflow step refused a PR-supplied reader when main lacked one.
- 2026-12-16 — T013: 496 local tests passed. Gate replay: 2 → 2 → 1 → 0 blockers (exits 1, 1, 1, 0), actionable IDs and evidence links; withdrawing mirror evidence reopened one. [Hosted CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49924988727) attempt 1 at 977ab26 passed including [Harness checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49924988727/job/153873361187), full discovery, pinned lints and gh-aw validation with no generated drift. [Draft gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49924988654) passed. Live GitHub enforcement: **not verified**. Trusted staging remains separate.
- 2026-12-16 — implementation complete
- 2026-12-16 — Converged after 1 pass; tests green. Checked 10 FRs, 4 SCs, 15 acceptance scenarios, 4 integration steps, 16 tasks and 7 principles; no gaps. Replayed 496 local tests and lint checks; the implementation and workflows match hosted CI 49924988727 at 977ab26. Live GitHub enforcement: **not verified**. Separate trusted staging, independent reviews, required checks and human merge remain necessary.
- 2026-12-17 — Scope reopened after convergence: [maintainer decision 7789738983](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7789738983) separates installation from activation. Reopened clarify through convergence and cleared the previous approver. Prior approvals, 16 completed tasks and CI 49928309776 at 777ba5e cover the previous design only; live enforcement not verified.
- 2026-12-17 — Clarify passed after 2 prior question rounds and the explicit installation decision in 7789738983. Fresh scan: no remaining questions or deferrals, 16/16 checklist items unchanged. FR-001, FR-010–011 and SC-005 distinguish inactive compatibility from active fail-closed review.
- 2026-12-17 — Plan updated: use literal SDD_SPEC_FINDINGS=on only alongside AGENTIC_WORKFLOWS=on. Compared native review, triage and effective PR/queue checks at d9373d3. Contract and rollout cover inactive installation, trusted active components, fresh checks and safe rollback; no runtime or repository configuration change.
- 2026-12-17 — Tasks updated: original T001–T016 unchanged. Phase 7 after renewed approval: T017 regression-first switch routing and both compiled locks, T018 trusted compatibility checks, T019 integration replay and normal hosted CI. No live rollout.
- 2026-12-17 — Analyze passed after 4 passes; waiting for renewed approval of 5c1fd07. Pass 4: 11 FRs and 5 SCs mapped to 19 tasks, 18 scenarios, 40/40 constrained fields cited. Reviewed push order, lock companions, checks and evidence destinations. No unresolved findings, accepted risks or unchecked checklist items. Implementation and convergence remain pending; live GitHub enforcement not verified.
- 2026-12-17 — Approved for implementation by @marvinbuss: [round 4 Q1, comment 7790168711](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7790168711) approves 5c1fd07, T017–T019 only. Keep #185 draft; no activation, enqueue or merge. Live GitHub enforcement not verified.
- 2026-12-17 — implement session: T017–T019 (Phase 7: US2 — install inactive, enforce only on opt-in)
- 2026-12-17 — T017: before routing, eight isolated ready-PR/queue absent and off cases demanded a missing reader against the d9373d3 contract. After routing, all 263 focused tests passed, including native locks, notices, thread decisions, retained index and structured dispatch. Both locks compiled with pinned gh-aw (cooldown metadata warning); actionlint and pins passed. No live activation.
- 2026-12-17 — T018: the pre-fix PR and queue collection steps accepted a zero-exit obsolete reader, a moved default ref passed final verification and the sweep reserved on a stale checkout. Required the trusted v1 installation, matching PR/queue gate definitions and a current pinned default revision. All 267 targeted tests passed, including missing/incompatible components and mid-run changes. Workflow pins and actionlint passed.
- 2026-12-17 — T019: SC-001–005 at dd78b37. Silent review, mirror, verified fix and authorized dismissal: 2 → 2 → 1 → 0 blockers (exits 1/1/1/0); withdrawing evidence reopens the item. Covered both targets, T014–016, absent/off and exact opt-in, excluded targets, stale requests, missing support and retained rollback index. Checked setup, process, assessment and changelog instructions: install inactive; inventory, refresh, opt in separately and verify; hold unresolved PRs through rollback. No new permissions.
- 2026-12-17 — T019: [Hosted CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49941707590) attempt 1 on dd78b371bc68d806b4a1d20faaef4c6af4ebc705 passed, including [full discovery, pins, lint and lock validation](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49941707590/job/153931170604). [Draft gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49941707547) passed. 551 local tests passed with pinned fixtures, repeated after merging d071f5d (constitution only); all five locks regenerated without drift. Live GitHub enforcement: **not verified**. No activation, test PR or queue exercise.
- 2026-12-17 — implementation complete
- 2026-12-17 — Converged after 2 passes; tests green. Checked 11 FRs, 5 SCs, 18 acceptance scenarios, 4 integration steps, 19 tasks and 7 constitutional principles. No remaining gaps. All 551 tests passed again with pinned fixtures; lint and pin checks passed, five compiled workflows without drift. Keep #185 draft for maintainers. Installation is inactive by default. Live GitHub enforcement: **not verified**.
- 2026-12-17 — Converged after 3 passes; local tests green (578). Review fix 88132ac restricts the PR fixture to verified local commit IDs; all five PR/queue comparisons and the 2 → 2 → 1 → 0 replay passed. Lint and pin checks passed, five workflows compiled without drift. Hosted CodeQL tracked separately on #185. Live enforcement not verified.
- 2026-12-17 — Converged after 4 passes; local tests green (597). Hosted CodeQL remained red on 0782513. Follow-up f9f66e5 selects only local fixture refs and verifies both commit IDs independently. Rechecked all five comparisons and the full suite after integrating 97fbc72; no lint errors or lock drift. Verify the new hosted result on #185 separately.
- 2026-12-17 — review round 1: 2 applied, 0 rejected, 2 escalated
- 2026-12-17 — plan and tasks reopened after maintainer decisions 4960161489 and 4960161511; outstanding findings persist in the bounded bot-owned reservation; expired or failed history is superseded only with complete authenticated coverage; implementation and convergence await fresh analysis and approval
- 2026-12-17 — plan created or updated
- 2026-12-17 — tasks created or updated
- 2026-12-17 — analyze pass 5 started for the revised review-history design
- 2026-12-17 — analyze pass 5: 1 finding posted as question; define trusted recovery and seeding for a missing or incomplete outstanding-finding record
- 2026-12-17 — integrated @marvinbuss Q1:C from PR comment 7802558265: restore complete history from verifiable publication evidence first; if that fails, require attributed complete #154 reconciliation persisted by the trusted coordinator before fresh review; otherwise remain blocked; revised plan, contract, tasks and research; renewed approval required
- 2026-12-17 — analyze pass 6 started after Q1:C
- 2026-12-17 — aligned Phase 8 regression coverage with Q1:C: recover publication history first, require complete attributed #154 reconciliation only as fallback, and reject unauthorized, unattributed or partial reconciliation
- 2026-12-17 — analyze passed after 6 passes; no unresolved findings or accepted risks; 11 FRs, 5 SCs and all task stories mapped; waiting for renewed implementation approval of the revised recovery design
- 2026-12-17 — approved for implementation by @marvinbuss in PR comment 7802943490; Phase 8 T020–T022 only at analysis pass 6
- 2026-12-17 — implement session: T020–T022 (Phase 8: US3 — retain findings across review attempts)
- 2026-12-17 — review round 2: 1 applied, 0 rejected, 3 escalated; acknowledged maintainer design instructions 4960161489 and 4960161511, carried out by e5ce16c, d7a24ba and the Phase 8 approval
- 2026-12-17 — implement session: T020–T022 (Phase 8)
- 2026-12-17 — T020 complete: persisted and recovered only complete verified outstanding-finding history; tested coverage loss, partial evidence, safe dismissal reason rendering, footer-only inline audit binding, and dispatch ordering. Targeted unittest suite passed 140 tests; gh-aw v1.4.8 lock validation and action-pin check passed.
- 2026-12-17 — T021 complete: authenticated outstanding history restores missing prior publication artifacts; clean replacement without verifiable history remains blocked, and partial unreceipted findings cannot be discarded. 89 tests passed across test_spec_findings and test_sweep_replay.
- 2026-12-17 — T022 complete: documented history restoration first, authorized attributed #154 reconciliation only if needed, coordinator persistence before fresh review, and fail-closed recovery. Manually checked the setup rollout link, activation order, and recovery instructions against contracts/review.md; docs keep activation and settings changes out of scope.
- 2026-12-17 — implementation complete: T020–T022
- 2026-12-17 — converge pass 5: appended T023 for the missing authorized, attributed recovery when verified publication history cannot establish completeness; current coordinator fails closed and has no reconciliation path for incomplete history.
- 2026-12-17 — post-merge verification: full unittest suite passed (767 tests, 2 environment-only skips with GITHUB_ACTIONS unset); action-pin check and pinned gh-aw spec-review validation passed; CodeQL reported no alerts. The SDD gates check is expected to remain non-green while T023 is open.
- 2026-12-17 — paused in converge after pass 5: T023 was appended after this session had already implemented Phase 8 tasks; a fresh session must implement T023 before the next convergence pass.
- 2026-12-17 — implementation paused at T023: human decision required on provenance when both receipt and authenticated reservation are unavailable; verified-history restoration and grouped review fixes pushed, recovery remains fail-closed
- 2026-12-17 — review round 3: 1 applied, 2 rejected, 7 escalated
- 2026-12-17 — Integrated @marvinbuss Q1:A: independently verify surviving recovery provenance; plan and T023 revised, T024 added; reopen analysis, implementation approval and convergence.
- 2026-12-17 — analyze pass 7: 1 HIGH finding posted as Q1; no verified complete-history checkpoint or independent run-to-review evidence source is identified for receipt-and-reservation loss
- 2026-12-17 — Analyze pass 7 Q1 answered B by @marvinbuss in PR #185 comment 7808931809: restore original authenticated evidence when receipt and reservation are both lost; preserve verified recovery, require trusted latest-edit, mirror and closure evidence, and pinned-publisher rendering. Revised design only; approval pending.
- 2026-12-17 — Analyze pass 8: 2 HIGH findings posted as questions: authenticate the exact latest coordinator edit and distinguish structured-history loss from legacy fresh-review recovery. Original-evidence loss remains blocked; no implementation approval.
- 2026-12-17 — Design validation: walked receipt/reservation loss, verified surviving evidence, edited reservation, mirror mismatch, withdrawn closure, overflow and publisher rendering cases in quickstart; python3 -m unittest -v tooling.tests.test_gates passed 169 tests. These are not implementation or live-enforcement evidence.
- 2026-12-17 — integrated analyze pass 8 answers Q1=B and Q2=A; revised spec, plan, contract, tasks and recovery guidance
- 2026-12-17 — analyze pass 9: integrated reviewed requirements; no unresolved artifact findings; existing merge markers are deferred implementation work in T023 after renewed approval
- 2026-12-17 — analyze passed after 9 pass(es); waiting for renewed implementation approval
- 2026-12-17 — approved for implementation by @marvinbuss on PR #185 comment 7810257972 at analysis pass 9 (3f40b5e); scope T023–T024 only
- 2026-12-17 — implement session: T023–T024 (Phase 9: Convergence)
- 2026-12-17 — T023 complete: 168 targeted finding, sweep and triage tests passed; full local-mode discovery passed 840 tests with 2 CI-fixture skips. Action pins passed for 18 workflow files. Pinned gh-aw v1.4.8 compiled 5 workflows and validation found no drift (2 nonfatal warnings); workflow sources and locks contain no conflict markers, and #223 HARNESS_SHA is preserved.
- 2026-12-17 — T024 complete: updated docs/setup.md to require complete independently verified evidence, latest-edit, mirror and closure checks, bounded coordinator read-back, strict receipt/reservation loss and demonstrably legacy boundaries, and fail-closed maintainer recovery. Cross-checked the procedure against contracts/review.md and quickstart.md; no activation, settings, queue exercise or merge is authorized.
- 2026-12-17 — implementation complete: T023–T024
- 2026-12-17 — converge pass 6: appended T025–T026 for receipt-backed recovery after manifest expiry and verified legacy recovery
- 2026-12-17 — paused in converge after pass 6: T023–T024 were implemented this session; follow-up tasks require a fresh implementation session
- 2026-12-17 — T025: regression first reproduced expired historical manifest rejection; receipt-backed recovery validates source run/attempt, target, request, review body digest, complete retained coverage and mirror/closure evidence. 108 tests passed in tooling.tests.test_spec_findings and tooling.tests.test_sweep_replay; bad receipt digest remains blocked.
- 2026-12-17 — analyze pass 10: one HIGH finding posted as question A1. Current code authenticates structured publications only; no existing verifier proves a legacy review's original workflow revision/publication and complete unstructured finding history. T026 remains blocked; no positive legacy recovery was invented.
- 2026-12-17 — Analyze pass 10 Q1 answered B by @marvinbuss in PR #185 comment 7815565199: irreconcilable legacy history remains blocked until original authenticated evidence is restored; preserve known findings and receipt-backed recovery with sufficient proof. Spec, plan and T026 revised; gates reopened; no implementation approval.
- 2026-12-17 — Clarify re-scan after pass-10 answer: no new material questions; requirements checklist remains 16/16; pass-10 boundary supersedes earlier legacy fresh-review path.
- 2026-12-17 — Plan updated for pass-10 legacy boundary; existing T025 recovery retained; no new verifier or activation.
- 2026-12-17 — T026 revised for pass-10 fail-closed legacy boundary; T025 remains complete; tasks refreshed without implementation.
- 2026-12-17 — Analyze pass 11: one HIGH finding posted as Q1; T020 implements carry-forward but lacks the exact constrained Review attempt.complete outstanding-finding record citation. Prior approval remains pending; no implementation.
- 2026-12-17 — Integrated analysis pass 11 answer A: T020 now explicitly cites Review attempt.complete outstanding-finding record; T020 remains complete, with no behavior change.
- 2026-12-17 — Analysis pass 12 found no unresolved findings; exact task citations cover all 52 model fields, T020 retains completed status, and all feature checklists have zero unchecked items. Waiting for renewed implementation approval before T026.
- 2026-12-17 — approved for implementation by @marvinbuss on PR #185 comment 7818058160 after analysis pass 12 (9a09dde); remaining task T026
- 2026-12-17 — implement session: T026 (Phase 10: Convergence)
- 2026-12-17 — T026: reproduced missing restoration diagnostics, retry replacement of the prior reservation and missed gate refresh. Offline regressions now block irreconcilable history, preserve known findings, refresh stale PR and queue checks once without re-review, and retain T025 receipt recovery. Finding and sweep suites: 111 passed; gate and triage decision suites: 262 passed. Action pins and ShellCheck passed. Live enforcement not verified.
- 2026-12-17 — implementation complete: T026
- 2026-12-17 — T026 verification: CI 50139627219 attempt 1 on 84935bc8ffe7af8210fab10c23909deddff38b5f passed (harness, project, dependency review; pinned gh-aw compiled 5 workflows without drift). Local discovery: 953/955 passed; the pinned dependency-review checkout and PSScriptAnalyzer 1.24.0 were absent locally, covered in hosted CI. CodeQL: no Python alerts. SDD gates 50139627253 reported pending convergence and 13 threads awaiting triage. Live enforcement not verified.
- 2026-12-17 — Converge pass 7: checked 11 requirements, 5 success criteria, 18 acceptance scenarios, 5 plan steps, 26 tasks and 7 constitutional principles. Appended T027–T033: require verified current persistence before success; distinguish unrelated runs; separate historical proof from current fix credit; reconstruct mirror completions; match pinned rendering; keep advice body-only; preserve restoration diagnostics after pushes. No design or activation change.
- 2026-12-17 — paused in converge after pass 7: Phase 10 done; resume with T027–T033 in Phase 11 under existing approval
- 2026-12-17 — resumed: T027 after convergence pass 7
- 2026-12-17 — implement session: T027–T033 (Phase 11: Convergence)
- 2026-12-17 — T027: reproduced premature clean gate success and checks refreshed without persistence. Finding and sweep suites passed 113 tests; all 19 coordinator tests passed after adding failed read-back coverage. Current verified findings and closures are persisted before PR and queue refresh.
- 2026-12-17 — T028: reproduced an unrelated CI run blocking a clean publication. All 23 collection tests passed; inconsistent run identity, unavailable genuine history and mismatched reserved runs remain blocked.
- 2026-12-17 — T029: reproduced retained fix rejection after a push. 65 history, collection and coordinator tests passed, including historical authentication, reopening, new verification with both audits retained and withdrawal of original evidence.
- 2026-12-17 — T030: reproduced the changed-selection error after dismissal of an escalated mirror. 125 sweep, history and triage decision tests passed; unchanged evidence preserves the next selection while altered source, summary, reply or authorization blocks.
- 2026-12-17 — T031: reproduced three rendering failures. Checked mention matching and code-region rules against pinned gh-aw sanitize_content and sanitize_content_core. All 92 targeted tests passed, including adjacent spans, team slugs, underscores, original decision links, raw digests and altered publication rejection.
- 2026-12-17 — T032: reproduced acceptance of advisory mirrors before publication. All 76 finding tests passed, including mixed proposals, visible body-only advice and unrelated unresolved threads. Pinned gh-aw v1.4.8 compiled the review lock twice identically (engine cooldown metadata unavailable).
- 2026-12-17 — T033: reproduced generic re-review guidance after a push on PR and queue checks and missing current revision in the sweep. 180 finding, sweep and decision tests passed; prior evidence is diagnostic only, missing history preserves known findings without replacement, and receipt-backed recovery remains covered.
- 2026-12-17 — implementation complete
- 2026-12-17 — Phase 11 verification: aed4c2cf394646f1e82a2e77ed039dc2240fccd3, CI 50143315332 attempt 1 passed harness, project and dependency review, including full discovery and lock validation. Locally 961/963 passed (pinned dependency-review checkout and PSScriptAnalyzer 1.24.0 unavailable); 180 targeted tests, actionlint, action pins and 5-workflow compilation passed without drift. CodeQL: no Python or Actions alerts. SDD gates 50143315288 reported pending convergence and 13 threads awaiting triage. Live enforcement not verified.
- 2026-12-17 — Converge pass 8: checked 11 requirements, 5 success criteria, 18 scenarios, 5 plan steps, 33 tasks and 7 constitutional principles. Two HIGH partial gaps: covered receipt loss with a readable manifest can fall through to replacement (T034); a later link to a reopened item changes the row used for earlier fix verification (T035). No design change.
- 2026-12-17 — paused in converge after pass 8: Phase 11 done; resume with T034–T035 in Phase 12 under existing approval
- 2026-12-17 — resumed: T034 after convergence pass 8
- 2026-12-17 — implement session: T034–T035 (Phase 12: Convergence)
- 2026-12-17 — T034: reproduced generic retry guidance and replacement after covered receipt loss with a readable manifest. 121 finding and sweep tests passed, including deleted/expired current and historical receipts, retry, push, PR and queue diagnostics, verified surviving receipts and failed starts.
- 2026-12-17 — T035: reproduced a missing historical closure after linking a reopened finding with another mirror. 183 finding, triage and sweep tests passed. Replay validates the original digest, request interval and mirror evidence without granting current credit; changed digests, late claims, withdrawn proof and closed links stay rejected.
- 2026-12-17 — implementation complete
- 2026-12-17 — Converge pass 9: checked 11 requirements, 5 success criteria, 18 scenarios, 5 plan steps, 35 tasks and 7 constitutional principles. One HIGH partial gap (T036): before replacement, CollectionTest accepted covered review 81 intact but reported no current review with its manifest expired or missing despite the verified receipt and R81F1 coverage. Both restoration paths classify it as historical; the sweep refuses replacement. Fifth gap pass; awaiting human Q1 before more work.
- 2026-12-17 — Phase 12 verification: 50a5cc967fb3a05950e32adafe9a534ba409c198, CI 50145885378 attempt 1 passed harness (full discovery, ShellCheck, PowerShell, action pins, actionlint and gh-aw lock check), project checks and dependency review. CodeQL: no Python alerts. SDD gates 50145885304 reported pending convergence and 13 threads awaiting triage. Enforcement remains off; live enforcement not verified.
- 2026-12-17 — Converge round 9 Q1=A: @marvinbuss authorized T036 and another bounded set of passes under the approved scope at 412e7cd (PR #185, comment 7824262156). Preserve open findings, require surviving authenticated receipts and complete evidence for replacement, never credit stale reviews. No activation or live trial.
- 2026-12-17 — implement session: T036 (Phase 13: Convergence)
- 2026-12-17 — T036: retry and push both stopped before reservation read-back with a lost manifest and surviving receipt. After replacement-only replay, 219 finding, sweep and triage tests passed, including preserved findings and mirrors, failed read-back, one eligible dispatch, stale-head rejection, binding conflicts and receipt loss. Action pins, actionlint and ShellCheck passed; local PowerShell analysis reported one warning and no errors. No activation or live enforcement trial.
- 2026-12-17 — implementation complete
- 2026-12-17 — Converge pass 10: checked 11 requirements, 5 success criteria, 18 scenarios, 5 plan steps, 36 tasks and 7 constitutional principles. One HIGH partial gap (T037): CoordinatorTest carried R81F1 and coverage for run 1081 into a pending replacement. On restart with receipt reads unavailable, the pending snapshot made zero source reads and admission dispatched once with zero artifact reads. Reverify carried evidence after waiting, before dispatch. All 421 quickstart tests passed; local full discovery lacked the two CI-only fixture prerequisites (pinned dependency review action and PSScriptAnalyzer 1.24.0).
- 2026-12-17 — T036 verification: CI 50182552892 attempt 1 passed on 7e8063fd14849245c3c9ad3b2bc4788f70848fd7, including full discovery with both pinned fixtures, workflow and lock validation, project checks and dependency review. SDD gates 50182552975 reported 13 unresolved threads while convergence remained in progress. Enforcement remains off; live enforcement not verified.
- 2026-12-17 — paused in converge after pass 10: Phase 13 done; T037 starts Phase 14 in a fresh session
- 2026-12-17 — resumed: T037 after convergence pass 10
- 2026-12-17 — implement session: T037 (Phase 14: Convergence)
- 2026-12-17 — T037: reproduced a dispatch after a covered receipt expired during polling. Admission now rereads carried publications, verifies live mirrors and closures and compares the complete reconstructed record after the required failures. All 424 quickstart tests passed, including missing receipts across sweeps, conflicting bindings, omitted findings, withdrawn closure proof and one mock dispatch after restoration for PR and queue. ShellCheck, action pins and actionlint passed. No live trial or activation.
- 2026-12-17 — implementation complete
- 2026-12-17 — Converge pass 11: checked 11 requirements, 5 success criteria, 18 scenarios, 5 plan steps, 37 tasks and 7 constitutional principles. One HIGH partial gap (T038): with the whole reservation missing on a push, new_request saved no coverage or open findings. CollectionTest replay of review 81, run 1081 attempt 1, with intact manifest, receipt and mirror 501 blocked twice at admission. Carrying the verified record containing R81F1 admitted the same history. Restore verified history before persisting a replacement; never accept incomplete evidence.
- 2026-12-17 — T037 verification: CI 50184654585 attempt 1 passed on b86e43936b47259ed72796722c0e931db1f08c18, including full discovery with the pinned dependency review action and PSScriptAnalyzer missing locally, ShellCheck, PowerShell, action pins, actionlint, gh-aw lock validation, project checks and dependency review. CodeQL reported no Python alerts. SDD gates 50184654461 reported 13 unresolved threads during convergence. Enforcement remains off; live enforcement not verified.
- 2026-12-17 — paused in converge after pass 11: Phase 14 done; T038 starts Phase 15 in a fresh session
- 2026-12-17 — resumed: T038 after convergence pass 11
- 2026-12-17 — implement session: T038 (Phase 15: Convergence)
- 2026-12-17 — T038: reproduced gate reruns despite missing publication evidence and duplicate scheduling for a reviewed head after reservation loss. Replay now restores R81F1, mirror 501, coverage and verified dispositions before saving; missing source, conflicting or expired receipt and failed read-back prevent dispatch. Observed one mock replacement after both PR and queue failures and successful revalidation, and no automatic duplicate of a reviewed head. All 427 quickstart tests passed including the finding and sweep suites. ShellCheck, action pins and actionlint passed. Enforcement remains off; no live trial.
- 2026-12-17 — implementation complete
- 2026-12-17 — T038 verification: CI 50186298688 attempt 1 passed on da9a31bae7f1e40f05bbed4788a7caa8e1442fd8, including full discovery with both CI-only prerequisites, ShellCheck, PowerShell, action pins, actionlint, pinned gh-aw lock validation, project checks and dependency review. CodeQL reported no Python alerts. SDD gates 50186298661 reported 13 unresolved threads during convergence. No activation or live enforcement trial.
- 2026-12-17 — Converge pass 12: checked 11 requirements, 5 success criteria, 18 scenarios, 5 plan steps, 38 tasks and 7 constitutional principles. Two partial gaps in CoordinatorTest replays after reservation loss: CRITICAL T039, clean review 81 with successful PR 70 and queue 71 evaluations triggered zero reruns with either surviving or expired receipt. HIGH T040, after dispatch and before publication, deleting the reservation and observing fresh pending failures produced two mock dispatches for the same PR and full head without an explicit retry.
- 2026-12-17 — paused in converge after pass 12: Phase 15 done; T039–T040 start Phase 16 in a fresh session
- 2026-12-17 — resumed: T039 after convergence pass 12
- 2026-12-17 — implement session: T039–T040 (Phase 16: Convergence)
- 2026-12-17 — T039: reproduced zero reruns for a lost reservation after clean review 81 with intact and expired receipts. Sweep now reruns verified stale PR 70 and active queue 71 successes even when a review cannot start, skips changed attempts, and still refreshes the queue if the PR run is missing. Replay observed no repeat on failure and no paid dispatch. All 166 sweep and finding tests passed.
- 2026-12-18 — T040: first reproduced a second automatic dispatch for one PR head after reservation loss before publication. Prior PR gate evaluations, including superseded attempts, now veto automatic repeats; they never establish review success. Replay blocked malformed evidence, overlapping bot dispatches and stale retries, allowed a distinct head and another PR, and permitted a fresh authorized retry only after the PR and queue failures. All 433 quickstart tests passed, including 170 sweep and finding tests. ShellCheck, action pins and pinned actionlint passed. No activation or live trial.
- 2026-12-18 — implementation complete
- 2026-12-18 — Converge pass 13: checked 11 requirements, 5 success criteria, 18 scenarios, 5 integration steps, 40 tasks and 7 constitutional principles. CRITICAL partial T041: with invalid outstanding history and no receipt, CoordinatorTest reported restoration but left successes 70 and 71 untouched. HIGH partial T042: after dispatch, removing the reservation and PR evaluation 70/2 but retaining active queue evaluation 71/2 led to a second automatic dispatch for the same head. MEDIUM contradiction T043: CHANGELOG.md:20 and docs/assessment.md:148 still direct fresh review for unverifiable records; align recovery links and guidance with FR-010.
- 2026-12-18 — Phase 16 verification: CI 50187984924 attempt 1 passed on 40186cd and CI 50188724605 attempt 1 passed on ab412ecfbdcdc6ae531ab2b15a6bbe389fdb9ff5 including full discovery, lint, pinned gh-aw lock validation, project checks and dependency review. Local discovery ran 1,155 tests with two missing CI prerequisites (pinned dependency review checkout and PSScriptAnalyzer 1.24.0). CodeQL reported no Python alerts. SDD gates 50188724632 reported pending convergence and 13 unresolved threads. Enforcement remains off; live enforcement not verified.
- 2026-12-18 — paused in converge after pass 13: Phase 16 done; T041–T043 start Phase 17 in a fresh session
- 2026-12-18 — resumed: T041 after convergence pass 13
- 2026-12-18 — implement session: T041–T043 (Phase 17: Convergence)
- 2026-12-18 — T041: reproduced zero reruns after damaged history with no receipt and misleading retry guidance for malformed comments. Real comment parsing now exercises PR 70 and queue 71 refresh, including incomplete restoration, changed comments, unchanged failures and retained R81F1. No paid dispatch. All 172 sweep and finding tests passed.
