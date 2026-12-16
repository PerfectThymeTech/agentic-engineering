# Tasks: Stabilize Cowork handoff

**Input**: [Plan](plan.md), [spec](spec.md), [model](data-model.md),
[contract](contracts/handoff.md), [verification](quickstart.md).
Paths below are relative to `cowork/architecture-workbench/` unless noted.
Start each change with its failing regression. Use disposable fictional
records only. Keep the implementation and both verification passes in the
same worktree session, resuming at phase boundaries.

## Phase 1: Setup

- [X] T001 Reproduce simultaneous acquisition with a failing two-process regression in `tests/test_1_3.py` against 1.3.0; serialize local ownership changes in `tools/workbench.py` and prove one winner across three controlled races, crash release and partial retry (FR-006; `Writer.ownership` in [data-model.md](data-model.md)).

## Phase 2: Foundational

- [X] T002 Add red import/preflight parity and unsafe staging controls in `tests/test_review_fixes.py`; reuse the exact overlay in `tools/workbench.py` for read-only draft checks, before-copy staging checks and truthful status. Test identity, build, cycle shape, authorization order, real chronology and immutable history; align `schemas/cycle.schema.json` and `skills/arch-orchestrator/commit-modes.md` (FR-001/002/003/006; `Cycle.identity`, `Cycle.events` in [data-model.md](data-model.md)).

## Phase 3: US1 - Trust a pending handoff (P1)

**Goal and independent test**: import a legitimate round-three amendment and
refuse missing receipts, reversal, post-review edits and a fourth review.

- [X] T003 [US1] Reproduce historical date, diagram and brief-only settlements in `tests/test_1_3.py`; bind complete revision evidence and receipts, enforce pre-last-round checks and preserve stage recovery in `tools/workbench.py`, `schemas/finding.schema.json` and `skills/arch-review/SKILL.md` (FR-001/002/003; `Review.iteration`, `Review.evidence` in [data-model.md](data-model.md)).

## Phase 4: US2 - Keep decisions with people (P1)

**Goal and independent test**: refuse a blocked acceptance or wrong disposition;
retain the effective option through revised advice, deferral and supersession.

- [X] T004 [US2] Exercise CP3 and CP5 refusals and three-cycle replay in `tests/test_1_3.py`; enforce linked prerequisites and separate revised advice from accepted and legacy choices in `tools/workbench.py`, `schemas/`, `skills/arch-options/SKILL.md` and `skills/arch-adr/SKILL.md` (FR-004; `Decision.blockers`, `Decision.selection` in [data-model.md](data-model.md)).
- [X] T005 [US2] Add CP6 mismatch and script controls in `tests/test_contracts.py`; validate actor, card, subject, review and answer at recording and transfer in `tools/workbench.py`, `schemas/` and `skills/arch-orchestrator/SKILL.md` without owner fallback (FR-005; `Event.binding` in [data-model.md](data-model.md)).

## Phase 5: US3 - Resume an accurate conversation (P1)

**Goal and independent test**: exercise all native payloads, Skip, two Explain
repeats, early stop, one pending card, resume and gate reopen.

- [X] T006 [US3] Extend `tests/test_contracts.py` first; centralize presentation and persistence in `tools/workbench.py`, `skills/_shared/interaction-standard.md` and calling skills, preserving conflict statements and count categories. Align `tests/contract-tests/default-unknown.test.md` and `tests/contract-tests/six-choice-order.test.md` (FR-007/008; `Question.state` in [data-model.md](data-model.md)).

## Phase 6: US4 - Continue from the final record (P2)

**Goal and independent test**: change an answer, ranking and flow; check
linked decision-first output and preserved notes, then inject stale views.

- [X] T007 [US4] Add stale text, attribution, tie and link controls in `tests/test_review_fixes.py`; refresh and verify managed sections of brief, options, decision links, meeting materials and pending summary in `tools/workbench.py` and associated `skills/` templates, preserving manual content (FR-008/009; `View.content` in [data-model.md](data-model.md)).
- [X] T008 [US4] Replace placeholder coverage in `tests/test_review_fixes.py`, verify actual maturity-specific sources, formats, labeled flows, confirmation paths, trust boundaries and rendering state in `tools/workbench.py`, `skills/arch-visualize/SKILL.md` and `tests/golden.py` (FR-010; `View.content` in [data-model.md](data-model.md)).

## Phase 7: Distribution and verification

- [X] T009 Align all twelve `skills/` versions, `tools/workbench.py`, `tools/package-skills.py` as needed, `tests/golden.py`, `tests/run-golden.py`, `tests/evaluation-rubric.md`, `tests/README.md`, `README.md`, `docs/operating-guide.md`, repository `docs/architecture-workbench.md` and `CHANGELOG.md`; exercise all four pending handoffs, negative controls, full suite, schemas, lint and package layouts (FR-011, SC-001 through SC-006).
- [X] T010 Follow [quickstart.md](quickstart.md) on clean exports of the exact candidate: compare archive bytes and build identity, repeat controls and all four fresh packaged transfers. Separately observe live handoffs and native UX only with authorized installation and confirmed standard Opus 5.5 each time. Record pass/fail/blocked privately; leave live acceptance outstanding if blocked (SC-001 through SC-006).

## Dependencies and execution order

T001 precedes T002 to protect the import path. T002 enables US1 and the
transfer checks for US2. US3 reuses US2 event semantics. US4 consumes their
final state. T009 and T010 follow all four stories, in that order.

## Implementation strategy

The first useful increment is a reliable pending handoff (US1). Keep edits
sequential because the helper is shared. Independent checks can run together:
receipt and lock controls (US1), selection and disposition refusals (US2),
native payload and count cases (US3), text and view checks (US4). Do not
delegate implementation or verification. No simulated result counts as live.

## Phase 8: Convergence

- [ ] T011 Reproduce an absent answer and an explicit Skip in `tests/test_contracts.py`; require an explicit event in `tools/workbench.py` and `skills/`, preserve one pending card on silence, and verify unknown, conflict and gate outcomes without inferred consent per FR-007/008 (partial).
- [ ] T012 Reproduce a sheet-only correction in `tests/test_1_3.py`; bind the current question sheet to the reviewed revision in `tools/workbench.py`, `schemas/finding.schema.json` and `skills/arch-review/SKILL.md`. Verify rechecks, reject unrelated sheets, reversals and unreviewed edits per FR-003/008 (partial).
- [ ] T013 Reproduce a baseline quality finding disappearing before the first review in `tests/test_review_fixes.py`; check the original record before repairs, preserve detection and verify settlement through import in `tools/workbench.py`, `skills/` and `tests/golden.py` per FR-003/011 and SC-001/002 (partial).
- [ ] T014 Repeat `quickstart.md` on the corrected candidate, including failure controls, both layouts and four fresh transfers. Check actual native interactions, rendered views, reviewer separation and timed onboarding where available per FR-010/011 and SC-001/004/005/006 (partial). Record results or blockers in ledger history without private details; do not infer runtime evidence from simulation.
