---
feature: 252-authorize-bounded-repairs
issue: 252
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
implement: in-progress
converge: pending
converge_passes: 0
converge_gap_passes: 0
repair: none
review_rounds: 0
updated: 2026-12-21
---

# Gate ledger: 252-authorize-bounded-repairs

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

- 2026-12-21 — Offline baseline 7f46fc7: synthetic approved feature, 2/2 tasks, pass 4 in progress, awaiting human, last analysis answered. An unmapped failed check returned investigate; two mapped defects returned repair for T001/T002, not eligibility. With zero open questions, status still directed the maintainer to an open decision; relay and CI recovery both stopped. No live PR changed.
- 2026-12-21 — clarify round 1: 3 questions posted locally (P7ea67936; spec 641af4af934de4276d8068f94a84a2f430640171); no answers. Local-only handoff, no push or PR.
- 2026-12-21 — clarify round 1: 3 answered, 0 deferred. Direct live reply from @marvinbuss P7ea67936 Q1: A, Q2: A, Q3: A (spec.md#session-2026-12-21); frozen list 1e3c3fdd076b9c2241b096d6a258c606e7e582b2, design 641af4af934de4276d8068f94a84a2f430640171. Refined FR-003, FR-006 and FR-008; downstream gates pending.
- 2026-12-21 — clarify passed after 1 round; fresh scan found no remaining questions. At a3fed6babdab40a603769d16777c6771b008d00d all three live answers matched; quality checklist 16/16. Answered questions.md and spec.md#session-2026-12-21 preserved at that revision.
- 2026-12-21 — plan created: scoped ledger, revision-bound PR decision, one verified writer and independent reassessment. Constitution I-VII checked before and after design.
- 2026-12-21 — tasks created: 11 scoped tasks, 3 story phases, largest phase 2, no exceeded size limit. Logical field names added to data-model.md for traceable checks.
- 2026-12-21 — Starting analysis of 9de69a25cf1982c653600fbcf8fa5acb12cd1762; approval pending, no earlier approval prompt. Round 1 clarification source and options retained at a3fed6babdab40a603769d16777c6771b008d00d.
- 2026-12-21 — analyze pass 1: 2 HIGH findings posted as local questions Pcf96016d Q4 (U1) and Q5 (I1) against 9de69a25cf1982c653600fbcf8fa5acb12cd1762. No accepted risks, remediation or implementation approval. Prior clarification evidence remains in spec.md#session-2026-12-21.
- 2026-12-21 — analyze round 1 answered: Pcf96016d Q4: A (U1), Q5: A (I1) by @marvinbuss (research.md#analysis-decisions) on 9de69a25cf1982c653600fbcf8fa5acb12cd1762. Applied to contracts/repair.md, data-model.md, plan.md and quickstart.md; plan changed, so tasks, analyze and approval reset to pending.
- 2026-12-21 — tasks updated after the plan change: T005 (conflict replacement), T006 (pre-edit capability check), T007 (race test), T010 and T011 (integration and docs) reworded; IDs stable, no tasks added or removed.
- 2026-12-21 — analyze pass 2 on 79ba530dbe74c5b9b0e2c5ec8578ff978276787e: U1 and I1 resolved. 4 findings posted as Pc2755219: Q6 (C1 CRITICAL, constitution VI hostile-input tests for T004/T009), Q7 (G1 MEDIUM, CHANGELOG entry), Q8 (U2 MEDIUM, T008 file paths), Q9 (I2 LOW, task header expected failures). Answered round 1 preserved in questions.md at 79ba530. No accepted risks or approval.
- 2026-12-21 — analyze round 2 answered: Pc2755219 Q6: A (C1), Q7: A (G1), Q8: A (U2), Q9: A (I2) by @marvinbuss (research.md#round-2) on 79ba530dbe74c5b9b0e2c5ec8578ff978276787e. Reworded tasks.md header, T004, T008, T009 and T011; IDs stable, none added or removed; analyze and approval reset to pending. Merged origin/main d2e215c (model names only; no design impact).
- 2026-12-21 — analyze passed after 3 pass(es); waiting for approval. Pass 3 on 23a2690cc8f1bfc6e7d926b259976f64f7eac0f7: C1, G1, U2 and I2 resolved, inventory empty, 16/16 checklist items, 11 tasks within size limits. Answered round 2 preserved in questions.md at 23a2690.
- 2026-12-21 — approval round 3: Q10 implementation approval posted locally for design 23a2690cc8f1bfc6e7d926b259976f64f7eac0f7. No push or PR.
- 2026-12-21 — approved for implementation by @marvinbuss (direct live reply Q10: A, 2026-12-21 11:39:25 +01:00) on design 23a2690cc8f1bfc6e7d926b259976f64f7eac0f7. Local implementation only; no push, PR or merge authorized.
- 2026-12-21 — implement session: T001-T001 (Phase 1: Setup)
- 2026-12-21 — T001 done: tooling/tests/test_repair.py adds 4 characterization tests for the pass-4 fixture. They pass on current code (unittest -v and discover: 4 OK). Unmapped failure routes to investigate and two mapped defects to repair T001/T002, both ineligible. The human wait has no open question and fails the merge check. Relay and recovery start no writer. The agent-wait control still needs full convergence.
- 2026-12-21 — paused after T001: Phase 1: Setup done. Local commits only (no push or PR, per the approval terms).
- 2026-12-21 — resumed: T002-T003 (Phase 2: Foundational safeguards) under approval b38888527c4e83a8f8a12922dacbccda7603b6b3; no design drift.
- 2026-12-21 — implement session: T002-T003 (Phase 2: Foundational safeguards)
- 2026-12-21 — T002 done: gates.py adds repair (none, repair-required, verification-due; default none) with recorded transitions, a converge=converged contradiction check, a lost-history check and a merge blocker; template documents it. 4 new GatesLedgerTest cases failed first (7 failures) and now pass. Pinned Spec Kit 1.4.7 could not be installed (PyPI TLS handshake failure via uvx, git tag and pip), so the installed copies were mirrored from source after proving the install is a verbatim mirror (17/17 blobs identical at HEAD); gates.py and gates-template.md blobs match their sources, and the sync verify and smoke steps pass. The hosted Spec Kit sync must be a no-op after publication. Windows module runs (PYTHONUTF8=1): test_gates 199 OK (74 skipped), test_pr_state 100 OK, test_sdd_decisions 81 OK, test_reapproval 11 OK, test_agent_rules 9 OK, test_convergence 41 OK, test_validator_tasks 7 OK, test_repair 4 OK. test_doctor has 1 error that also occurs on the unchanged baseline. test_feature_size has intermittent 10s subprocess timeouts on this machine (bare interpreter startup 3.5s; no slowdown from the change in interleaved timing). Full Linux harness is still due in CI.
- 2026-12-21 — T003 done: auto_continue.repair_problem refuses repair-required and malformed repair states (unknown value, missing or mismatched history record, contradiction with converge=converged); waiting_reason and ci_recovery.approved_feature (Stop.DESIGN, also used by readiness) call it. verification-due continues only while awaiting=agent and stays paused, never complete. New relay, recovery and readiness regressions failed first (4 failures plus Ineligible not raised) and now pass. Windows runs (PYTHONUTF8=1): test_auto_continue 30 OK, test_ci_recovery 20 OK, test_readiness 156 with 1 error that also occurs on the unchanged baseline (symlink privilege, WinError 1314), test_ci_recovery_github 107 OK, test_sweep_replay 48 OK, test_repair 4 OK. Full Linux harness is still due in CI.
- 2026-12-21 — paused after T003: Phase 2: Foundational safeguards done. Local commits only (no push or PR, per the approval terms).
- 2026-12-21 — resumed: T004-T005 (Phase 3: User Story 1 - Decide what may be repaired) under approval b38888527c4e83a8f8a12922dacbccda7603b6b3; no design drift.
- 2026-12-21 — implement session: T004-T005 (Phase 3: User Story 1 - Decide what may be repaired (P1))
- 2026-12-21 — T004 done: tooling/ci/repair.py builds a read-only repair obligation (identity, failures, scope) only on a consistent repair-required ledger with approval. Named stops cover missing facts, transient or infrastructure failures, review gates, stale head, base, tested or attempt, unreproduced failures, unapproved or mixed tasks and duplicates. It renders one escaped question bound to head, base and tested revision and reuses an unchanged question. Stale questions are superseded explicitly; other tasks stay untouched. Forged, impersonated, edited, cross-PR or tampered questions and hostile names never become questions or defects. 3 new tests failed first (module missing) and now pass; test_repair 7 OK.
- 2026-12-21 — T005 done: repair.decide accepts only one unquoted, unfenced instruction per original comment, `@copilot repair <question>: <defects>` or `@copilot decline <question>`, from an unedited human with write access on this PR, posted after its question. Selections must be a non-empty, duplicate-free subset of the question defects. Identical answers are idempotent; silence waits. Conflicting answers, replies to earlier questions after a replacement, or an incomplete replacement list stay blocked, and repair.replacement asks a fresh question listing every reply. 3 new tests failed first (decide missing) and now pass; test_repair 10 OK (unittest -v and discover).
- 2026-12-21 — paused after T005: Phase 3: User Story 1 - Decide what may be repaired done. Local commits only (no push or PR, per the approval terms).
- 2026-12-21 — resumed: T006-T007 (Phase 4: User Story 2 - Repair only named failures) under approval b38888527c4e83a8f8a12922dacbccda7603b6b3; no design drift.
- 2026-12-21 — implement session: T006-T007 (Phase 4: User Story 2 - Repair only named failures (P1))
- 2026-12-21 — T006 done: repair.observe reads the PR, every page of agent runs, owners, comments and triage runs through ci_recovery_github; incomplete or malformed reads stop. repair.writer stops before any edit without a native run and attempt, or without a documented changed-head-rejecting route (only GraphQL createCommitOnBranch expectedHeadOid). It reuses ci_recovery.attributed_agent so competing, queued or later-requested sessions and active triage are concurrent work, and other branches, unattributed runs or another run or attempt are unverifiable. repair.preflight rechecks open state, head and base, a granted current decision, the original approval, design drift, the ledger obligation and gates, open questions, the five-pass limit and prior consumption. Only the first run after the decision may use it. 4 new tests failed first (API missing) and now pass; test_repair 14 OK (unittest and discover).
- 2026-12-21 — T007 done: repair.check_delta allows only the scope paths, the feature tasks.md (only the repaired task checkbox may change) and gates.md (only repair, implement, converge, awaiting and updated; append-only history with exactly one consumption record). Repair stays repair-required unless every defect is fixed. Generated copies must match listed digests. Evidence must cover exactly the authorized defects: the same reproduction test fails, then passes, plus a failing negative control. repair.publish sends one GraphQL createCommitOnBranch with expectedHeadOid set to the grant head; errors are rejected and transport failures uncertain, never retried. repair.reconcile counts a repair as landed only when the observed head carries its consumption record. 4 new tests failed first (API missing) and now pass; test_repair 18 OK (unittest and discover).
- 2026-12-21 — paused after T007: Phase 4: User Story 2 - Repair only named failures done. Local commits only (no push or PR, per the approval terms).
- 2026-12-21 — resumed: T008-T009 (Phase 5: User Story 3 - Distinguish repair from completion) under approval b38888527c4e83a8f8a12922dacbccda7603b6b3; no design drift
- 2026-12-21 — implement session: T008-T009 (Phase 5: User Story 3 - Distinguish repair from completion)
- 2026-12-21 — T008 done: gates.py merge check needs, after the last repair record (transition into repair-required or verification-due, or consumption), a convergence pass whose last next= is eligible and a later converged-after record; stale, claimed-only, focused (next=final), previous-input (next=restart) and superseded passes fail merge but not the plain check. sdd_gates.repair_audit fails a feature whose committed history (the PR head in the queue) recorded repair lines the ledger lost, so a rewritten ledger cannot pass as a clean control; ready PRs with missing, non-numeric or inconsistent thread counts (escalated > unresolved, negative) fail as not agreement, drafts unchanged. convergence.py unchanged; RepairVerificationTest pins restart, final, eligible from the existing assess. 7 new tests failed first (13 failures, 3 errors) and now pass. Windows module runs (PYTHONUTF8=1): test_convergence 42 OK, test_gates 205 OK (74 skipped), test_reapproval 11 OK, test_pr_state 100 OK, test_repair 18 OK, test_sdd_decisions 81 OK. Installed gates.py blob matches source (eeb1f9c); sync smoke steps pass. Full Linux harness is still due in CI.
- 2026-12-21 — T009 done: while repair is not none, status_block reads repair questions read-only (unedited, on this PR, by the Copilot agent identities; replies through repair.decide with the strict write check and the triage blocklist; without BLOCKED_USERS or on read errors it shows them as unverified) and adds a Blockers row after Next plus Repair evidence details (question, reply and conflicting-reply links, failing run/job links, required checks, published consumption and stop records). Next distinguishes no question, waiting, declined, disputed, authorized subset, stale question, stopped repair (ledger 'repair stopped:' record), verification due and unverifiable; it replaces 'see the open decision' and never claims completion. Blockers always list full verification due and treat missing or inconsistent thread counts as not agreement. Hostile question, reply and stop text renders as plain text with no extra cells; unaffected PRs keep their rows and read no comments. 4 new StatusBlockTest cases failed first (7 errors) and now pass. Windows module runs (PYTHONUTF8=1): test_pr_state 104 OK, test_gates 205 OK (74 skipped), test_auto_continue 30 OK, test_sdd_decisions 81 OK, test_repair 18 OK, test_ci_recovery 20 OK, test_readiness 156 with the known symlink-privilege error (WinError 1314). test_checkpoint_replay times out at 900s here; its status CommandTest cases fail identically on origin/main (invalid or unavailable checkpoint fixture). git diff --check clean. Full Linux harness is still due in CI.
- 2026-12-21 — paused after T009: Phase 5 done. Merged origin/main d081219 (#247) cleanly; after the merge test_gates 210 OK (75 skipped) and test_convergence 42 OK. Local commits only: nothing pushed, no PR, #237 untouched. Next session: Phase 6 (T010-T011).
