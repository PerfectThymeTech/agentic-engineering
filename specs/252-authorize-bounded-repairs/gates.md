---
feature: 252-authorize-bounded-repairs
issue: 252
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 8
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: pending
converge: pending
converge_passes: 2
converge_gap_passes: 1
repair: none
review_rounds: 23
updated: 2026-12-22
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
- 2026-12-21 — resumed: T010-T011 (Phase 6: Integration and validation) under approval b38888527c4e83a8f8a12922dacbccda7603b6b3; no design drift; merged origin/main 8e65ebe (#263)
- 2026-12-21 — implement session: T010-T011 (Phase 6: Integration and validation)
- 2026-12-21 — T010 done: converge wrap step 7 (bounded repair decision: record, ask, decide, prove, repair, publish once, verify) with routing from steps 1 and 4; implement wrap repair rule (only a current preflight grant, failing regression first, matching checkbox, publish not git push or report_progress); start rule for @copilot repair/decline replies and ledgers whose repair isn't none, never clearing awaiting=human; and a Bounded repair decisions part in the sdd-agents rules. The prompts need a stable invocation, so tooling/ci/repair.py (plan item 2: read-only decision with trusted live evidence) gained a JSON command line like convergence.py: question, decide, preflight and publish read the PR, comments and runs themselves through ci_recovery_github.GitHub, take the ledger from HEAD, require the authenticated approval and no drift, refuse a dirty checkout before a decision, write a gitignored marker before the single createCommitOnBranch send so an uncertain publication is never retried, and reconcile against the observed head. status_block reads repair.AGENT_LOGINS at call time (ci_recovery imports status_block). Generated companions (installed wraps, composed commands, three skills) were updated with the same edits rendered as Spec Kit does, and the copilot manifest digests match the skill bytes; the hosted sync must be a no-op. Tests first: 4 end-to-end cases (legacy stop through recheck, no premature edit or lost blocker, uncertain publication without retry, landed repair needing a fresh full pass and convergence record, clean control) and prompt checks failed before (module attributes missing; 60+ missing phrases) and pass now. Windows module runs (PYTHONUTF8=1): test_repair 25 OK, test_agent_rules 10 OK, test_pr_state 104 OK, test_convergence 42 OK, test_validator_tasks 7 OK, test_auto_continue 30 OK, test_ci_recovery 20 OK, test_ci_recovery_github 107 OK, test_sdd_decisions 81 OK; CLI fails closed without GITHUB_REPOSITORY or BLOCKED_USERS; sync skill checks pass.
- 2026-12-21 — T011 done: docs/process.md 'Bounded repair decisions' covers the question, the exact reply syntax (@copilot repair <id>: D1, D2 / @copilot decline <id>, matching repair.render_question and contracts/repair.md), conflict replacement, staleness, the pre-edit capability stop, limits, other manual stops, separate verification and the Next/Blockers rows. CHANGELOG Unreleased names the changed human step as a major release under docs/versioning.md (new or changed human gate) and the optional repair ledger field. Full harness on Windows (PYTHONUTF8=1, per-module processes): 23 modules OK, including test_gates 210 (75 skipped), test_pr_state 104, test_repair 25, test_setup_repo 12, test_conflict_replay 27; known environment errors only: test_doctor 1 (baseline readability) and test_readiness 1 (symlink privilege WinError 1314), both also on unchanged code; test_checkpoint_replay times out locally and its status cases fail identically on origin/main. Action pins OK, git diff --check clean, sync skill and smoke checks pass, no permission or workflow changes. ShellCheck, actionlint, PSScriptAnalyzer and gh aw compile are unavailable locally and remain owed to hosted CI.
- 2026-12-21 — implementation complete
- 2026-12-21 — Pass 1: full (initial), 51 obligations checked, 0 omitted, no gaps, no open tasks; next=collect_evidence, not eligible. Snapshot head 269465d41b2916d2691859dd58c392c1d6442e9c, base 8e65ebe, approval b388885. Checks: harness modules, action pins, diff check and Spec Kit sync succeeded; checkpoint replay and hosted linters unavailable locally (research.md#convergence-pass-1).
- 2026-12-21 — blocked after pass 1: the missing evidence needs hosted CI on the pushed branch (or a Linux environment with git 2.38+ and the hosted linters); this session may not push. Waiting for a human decision.
- 2026-12-21 — maintainer chose (relayed by the coordinator): push the branch and open a draft PR so hosted CI supplies the missing pass 1 evidence; resuming converge for pass 2 on the hosted results
- 2026-12-21 — Pass 2: full (no impact baseline after pass 1), 51 obligations checked, 0 omitted, no gaps, no open tasks; next=eligible, eligible. Snapshot head e3ec3c5a665f11b7501419bdf40dc194beef0b3e, base 8e65ebe, approval b388885, no drift. Hosted evidence: CI run 50861220164 attempt 1 on merge 41fa9a9 (Harness checks job 156983304128: unittest discover 1,344 tests OK including all 71 checkpoint replay cases, ShellCheck, PSScriptAnalyzer, action pins, actionlint, gh-aw lock check; Project checks 156983304798; Dependency review 156983304774), SDD gates run 50861220237 (job 156983304324) and Spec Kit sync run 50861137721 on the head, all success; git diff --check clean. Resolves the pass 1 evidence gap.
- 2026-12-21 — converged after 2 pass(es); tests green
- 2026-12-21 — review round 1: 8 applied, 0 rejected, 11 escalated
- 2026-12-21 — review round 2: 4 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 3: 2 applied, 0 rejected, 7 escalated
- 2026-12-21 — review round 4: 0 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 5: 0 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 6: 0 applied, 0 rejected, 2 escalated
- 2026-12-21 — review round 7: 0 applied, 0 rejected, 4 escalated
- 2026-12-21 — design revision selected by the maintainer (relayed by the coordinator; not implementation approval): reconcile review rounds 1-5 and the spec-conformance reviews on #265 with the design. Triage run 50911335761 finished at 86eae2c with no other active writer. Spec changes reopen clarify and every later gate; approval b388885 and convergence pass 2 stay in history but no longer apply. The four withheld security threads (E5005987299, E5005987335, E5006420606, E5006420646) and the CodeQL disposition stay with the maintainer.
- 2026-12-21 — clarify round 2: 6 question(s) posted (Q11-Q16, presentation Pea6a5d4d on specification 040fbc1): trusted tooling source, approval proof, durable send record, defect-bound changes and evidence, explicit reply grammar, applicable open decisions. Checklist 16/16 -> 14/16 (markers open; trust-source requirements ambiguous until answered).
- 2026-12-21 — review round 6 findings folded into the spec without a new decision: questions bound to their repair episode (FR-002, E5008815751) and omitted review counts never count as agreement (FR-008, E5008815824). Presentation Pea6a5d4d is unchanged.
- 2026-12-21 — review round 7 findings folded into the spec without a new decision: repair commits keep gates and holds (FR-005, E5008955711), the feature comes from the PR ownership check (FR-004, E5008955775), scope derives from the approved tasks and hosted failure (FR-005, E5008955828; shared paths still wait on Q14), and verification-due needs consumption or disproval evidence (FR-002, E5008955865). Presentation Pea6a5d4d is unchanged.
- 2026-12-21 — review round 9: 0 applied, 0 rejected, 2 escalated
- 2026-12-21 — review round 10: 0 applied, 0 rejected, 4 escalated
- 2026-12-22 — clarify round 2: 6 answered, 0 deferred (direct live reply from @marvinbuss, Pea6a5d4d Q11-Q16: A; the coordinator relay was confirmed in-session). Round 8 proof findings E5009133120, E5009133181 and E5009133251 folded into FR-007 and SC-004 without a new decision. Checklist 14/16 -> 16/16.
- 2026-12-22 — clarify passed after 2 round(s); fresh scan found no remaining questions
- 2026-12-22 — plan created or updated: revision 2 adds plan items 5-13 (hosted CI evidence and disproval, authority and holds, defect-bound scope, writer attempt and publication record, one-line replies, trusted default-branch helper, verification resume and shared proof parser, status and stops, prompts and docs) with the rejected Q11-Q16 alternatives; contract, data model and quickstart updated to match.
- 2026-12-22 — tasks updated for revision 2: T012-T022 appended inside the existing phases (T001-T011 unchanged and ticked); 22 tasks, 3 story phases, largest phase 5.
- 2026-12-22 — analyze reset for revision 2 at c11e912; the superseded Q10 approval does not carry over
- 2026-12-22 — analyze pass 4 on c11e912: 3 finding(s) (U1 MEDIUM approval receipt forms, U2 MEDIUM change digest, D1 LOW T019 dependency); full FR-001..FR-012 and SC-001..SC-005 coverage; size 22 tasks, 3 story phases, largest 5, no SIZE; presented as P7833cd77 Q17-Q19
- 2026-12-22 — analyze pass 4 answered: direct live reply from @marvinbuss to P7833cd77, Q17: A (approval receipt forms bound to the approved revision), Q18: A (change digest over sorted path and blob IDs), Q19: A (T019 follows T015 and T016). Spec FR-004/FR-006, contract, data model and tasks updated; clarify, plan and tasks reset for a fresh scan.
- 2026-12-22 — clarify fresh scan after analyze remediation: Q17 and Q18 refine FR-004 and FR-006 with recorded human answers; no new ambiguity, marker or unchecked checklist item
- 2026-12-22 — clarify passed after 2 round(s); fresh scan found no remaining questions
- 2026-12-22 — plan created or updated: contract and data model carry the Q17 approval receipt and Q18 change digest; plan items 6 and 8 unchanged in scope
- 2026-12-22 — tasks updated: T016 cites the Approval receipt record; T019 depends on T015 and T016
- 2026-12-22 — analyze pass 5 on 8913939: no findings (Q17-Q19 remediations verified; FR-001..FR-012 and SC-001..SC-005 covered by T012-T022; 22 tasks, 3 story phases, largest 5; checklist 16/16)
- 2026-12-22 — analyze passed after 5 pass(es); waiting for approval
- 2026-12-22 — review round 9 findings folded without a new decision: repair records count only inside ## History (data model, contract, T013; E5009387445) and a question is current only when head, base and tested revision match (contract, T019; E5009387511). Approval prompt Q20 for 8913939 superseded unanswered; plan-level design and tasks updated.
- 2026-12-22 — plan created or updated: data model and contract carry the History-only record rule and the tested-revision freshness key
- 2026-12-22 — tasks updated: T013 parses History only; T019 includes the tested revision in status freshness
- 2026-12-22 — analyze pass 6 on ac38d9b: no findings (round 9 rules traced to T013 and T019; FR-001..FR-012 and SC-001..SC-005 covered; 22 tasks, 3 story phases, largest 5; checklist 16/16)
- 2026-12-22 — analyze passed after 6 pass(es); waiting for approval
- 2026-12-22 — review round 10 folded without a new decision: three findings map to planned work under Q16 (T016), Q13 (T018) and Q11 (T020); generated outputs must derive from committed sources, never a request digest (contract, T017; E5009559377). Approval prompt Q21 for ac38d9b superseded unanswered.
- 2026-12-22 — plan created or updated: contract derives generated-output bytes from committed sources
- 2026-12-22 — tasks updated: T017 refuses generated bytes not derived from their committed source
- 2026-12-22 — analyze pass 7 on 3baab4e: no findings (generated-output rule traced to T017; FR-001..FR-012 and SC-001..SC-005 covered; 22 tasks, 3 story phases, largest 5; checklist 16/16)
- 2026-12-22 — analyze passed after 7 pass(es); waiting for approval
- 2026-12-22 — review round 11 folded without a new decision: every PR comment the repair path posts (question, stop, publication record) runs after the fresh writer check (contract, T016; E5009718078); E5009717971 is by design under Q14 (hosted proof during verification); E5009559417 and E5009718040 map to Q13 (T018) and Q11 (T020). Approval prompt Q22 for 3baab4e superseded unanswered.
- 2026-12-22 — plan created or updated: contract requires the writer check before every PR comment
- 2026-12-22 — tasks updated: T016 checks the writer before the question, stop and publication record comments
- 2026-12-22 — analyze pass 8 on 5d50c06: no findings (writer check before comments traced to T016; FR-001..FR-012 and SC-001..SC-005 covered; 22 tasks, 3 story phases, largest 5; checklist 16/16)
- 2026-12-22 — analyze passed after 8 pass(es); waiting for approval
- 2026-12-22 — review round 12: 0 applied, 0 rejected, 7 escalated
- 2026-12-22 — review round 13: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — approved for implementation by @marvinbuss (PR comment 7932194879, `approve`, 2026-12-22T00:50:53Z, Q23) on design 5d50c0690501bf94d79b5d8ce620c1af1bf89b65; spec, plan and tasks unchanged since. No live repair, readiness or merge authorized.
- 2026-12-22 — paused after T013: session scope (phase 2 complete)
- 2026-12-22 — review round 16: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — review round 17: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — review round 18: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — review round 19: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 20: 0 applied, 0 rejected, 4 escalated
- 2026-12-22 — review round 21: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — resumed: T014 (phase 3) after Q23 approval check at 5d50c06; head 17a8d10, no other active writer
- 2026-12-22 — T014 done: hosted run/job/step/tested read from GitHub (test_hosted_results_come_from_github_and_a_later_pass_retires_one_defect, test_questions_bind_to_their_repair_episode_and_the_pull_requests_own_feature); test_repair 33 ok, test_pr_state+test_gates 321 ok
- 2026-12-22 — T015 done: only a comment whose trimmed body is one instruction line decides (test_only_a_whole_comment_of_one_instruction_line_decides; status 'grant with prose'/'grant in a quote' cases); test_repair + StatusBlockTest 71 ok; full tooling suite ok apart from 2 environment-only test_supply_chain failures also present on the base
- 2026-12-22 — paused after T015: session scope (phase 3 complete; next phase 4 T016)
- 2026-12-22 — review round 22: 0 applied, 0 rejected, 4 escalated
- 2026-12-22 — review round 23: 0 applied, 0 rejected, 1 escalated
