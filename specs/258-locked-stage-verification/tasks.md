# Tasks: Controlled verification of the two locked review stages on #185

**Input**: Design documents from `specs/258-locked-stage-verification/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Design only.** These tasks write documents in this directory. None of
them runs, locks, dispatches, retries, reads #185's private data, changes
#185 or its hold, changes settings, marks the pull request ready or merges.
Completing them verifies no stage. Implementation starts only after
`approval: approved` in [gates.md](gates.md).

**Tests**: No code, so no executable tests (plan, Complexity Tracking).
Each task names a [quickstart](quickstart.md) check or a manual check.
Record observed results in ledger history (`gates.py log`) or the pull
request, never in this file.

**Already delivered by the plan**: US2 (disjoint sets) in
[data-model.md](data-model.md) and [contracts/procedure.md](contracts/procedure.md);
US4 (refusals) in [contracts/fixtures.md](contracts/fixtures.md), executed
by the verification-round feature (Q15). The runtime entities of
[data-model.md](data-model.md) are implemented by that feature too (Q12);
here they are review scope (T002). The independent review checks all of
them (R1–R9).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story from spec.md (US1, US3)

---

## Phase 1: User Story 1 - Assess a future run before deciding on the hold (Priority: P1) 🎯 MVP

**Goal**: The maintainer sees every open blocker with its owner and every
separate approval a future run needs (FR-017).

**Independent Test**: Reading `blockers.md` alone, the maintainer names
each FR-017 approval once, sees that none implies another, and finds an
owner for every blocker.

- [ ] T001 [US1] Create `specs/258-locked-stage-verification/blockers.md`
  with two tables. Approvals: each FR-017 item as its own row (design
  approval; review-report approval; the verification-round feature with
  its own issue, gates and merge; #257 merge, implementation and digest
  file; each Level 1 run; written authorization for exactly one Level 2
  run; that run's report approval, which needs a `complete` post-run
  check with no unexpected effect (FR-012a); any decision to resume
  #185), each with
  owner, state `open` and "implies no other approval". Blockers: #257 not
  approved or merged; verification-round feature not opened; independent
  review pending after #257; the publication-reader verdict (R4, FR-002);
  Level 1 ordering (Q3); and, each owned by the verification-round
  feature, execution of the offline fixture catalog (Q15), rate-limit
  pre-funding feasibility including the 250 step-request estimate and the
  gates runs' own use G (Q16), availability of the authorized
  `run_number` (Q11) and gates-run attribution feasibility (FR-009a,
  Q19), including whether any method shows that V1's separate status
  lists missed no run (Q22; until the review accepts one, every run
  refuses at V1 with `overlap coverage uncertain`, Q24) and whether the post-run check's five
  single-page reads suffice (Q20); each with owner and the task or feature that clears it. Link it
  from the Output section of `contracts/procedure.md`. Check: manual
  comparison against FR-017 in spec.md shows every approval and every
  named blocker exactly once; quickstart §7 (non-claims) shows only
  negations or conditions.

**Checkpoint**: US1 deliverable complete; the design can be judged without
a review.

---

## Phase 2: Review packet (blocks US3)

**Purpose**: Fix what the independent reviewers receive.

- [ ] T002 Create `specs/258-locked-stage-verification/review/packet.md`:
  the files under review (spec.md, plan.md, research.md, data-model.md,
  quickstart.md, blockers.md and every file in contracts/), the reused
  #257 parts listed in [contracts/review.md](contracts/review.md), the
  reviewer requirements (different model family from the author's
  Anthropic Claude family, plus the spec-conformance reviewer), a report
  skeleton with one empty row for each of R1–R9, and the statement "This
  report reviews a design. It verifies no stage and authorizes no run."
  Add a review-scope table that cites every runtime and post-run check field of
  [data-model.md](data-model.md) as `Entity.field` with the criterion that
  checks it (Q12): `Own start.action`, `Own start.label`,
  `Own start.time`, `Own start.actor`, `Own start.presence`,
  `Own start.state`; `Own release.action`, `Own release.label`,
  `Own release.actor`, `Own release.time`, `Own release.confirmation`,
  `Own release.state`; `Gates-run effect.kind`,
  `Gates-run effect.gates run`, `Gates-run effect.overlap`,
  `Gates-run effect.target`, `Gates-run effect.multiplicity`,
  `Gates-run effect.state`, `Gates-run effect.classified by`;
  `Overlap coverage.lists`, `Overlap coverage.state`;
  `Post-run check.start`, `Post-run check.reads`, `Post-run check.state`,
  `Post-run check.result`, `Post-run check.report approval`;
  `Stage observation.outcome`,
  `Stage observation.per view`, `Stage observation.own start`,
  `Stage observation.release`, `Stage observation.unexpected writes`,
  `Stage observation.gates-run effects`; `Run authorization.location`,
  `Run authorization.run number`, `Run authorization.effects`,
  `Run authorization.state`; `Request ledger.verification requests`,
  `Request ledger.timeline pages`, `Request ledger.phase allowance`.
  State that the verification-round feature implements the runtime
  fields and supplies the post-run checklist.
  Depends on T001. Check: quickstart §2 prints `no long IDs` and
  `no credentials`; manual check shows each of R1–R9 exactly once in the
  skeleton and every runtime field row of data-model.md exactly once in
  the review-scope table, plus each Post-run check field row.

**Checkpoint**: Packet ready; US3 waits for #257's merge.

---

## Phase 3: User Story 3 - Independent review of the procedure (Priority: P2)

**Goal**: A sanitized, revision-bound review report approved by a
maintainer (FR-014, SC-004).

**Independent Test**: quickstart §5 on `review/report.md`.

**⚠️ Blocked until #257 is approved and merged (Q9).** If it isn't, pause
the session cleanly; do nothing else.

- [ ] T003 [US3] Confirm #257 is merged and compare its reused parts at
  the merge commit with the cited `1bd0d58`. Check:
  `gh pr view 257 --json state,mergeCommit` shows `MERGED`;
  `git diff 1bd0d58 <merge commit> -- specs/254-review-history-diagnostic/contracts/`
  shows whether a reused part changed. Record the merge commit and the
  result with `gates.py log`. If a change affects this design, stop: the
  spec changes and its gates reopen.
- [ ] T004 [US3] After the maintainer starts the reviewers with
  `review/packet.md` at a fixed design commit, save their sanitized
  combined report unchanged as
  `specs/258-locked-stage-verification/review/report.md`, per
  [data-model.md](data-model.md) `Review report.design revision`,
  `Review report.#257 revision`, `Review report.reviewers`,
  `Review report.verdicts`, `Review report.blockers` and
  `Review report.state` (`submitted`). Never edit verdicts or review it
  yourself. Leave `blockers.md` unchanged: the report's blocker list is
  authoritative after review, and blocker status changes go to ledger
  history (`gates.py log`) or the pull request (Q13). Check: quickstart §5
  (both commits, both model families, R1–R9 each with a verdict) and
  quickstart §2 (`no long IDs`, `no credentials`).
- [ ] T005 [US3] Present the report for maintainer approval in the pull
  request and wait. Record only an approval comment that names
  `review/report.md` and the full design commit, with `gates.py log`.
  Check: manual check that the comment's commit equals the report's
  design commit and that no file in this directory changed after it
  (`git diff <design commit> -- specs/258-locked-stage-verification/`
  shows only `review/` and `gates.md`). A returned or stale
  report goes back to T004.

**Checkpoint**: Review report approved. Nothing is verified and no run is
authorized.

---

## Phase 4: Polish & Cross-Cutting Concerns

- [ ] T006 Run quickstart §1–§7 on the final commit of
  `specs/258-locked-stage-verification/`. Check: §1 `no markers`, §2
  `no long IDs` and `no credentials`, §3 identical effects lists, §4
  `caps consistent`, §5 complete report, §6 every case of SC-002, US2,
  US4, FR-015, the FR-011 foreign-event rules, `opening unverified`,
  FR-009a (including overlap coverage and the `overlap coverage
  uncertain` refusal, distinct from a later `unexpected write`) and
  FR-012a maps to one of the 47
  fixtures and `blockers.md` assigns fixture execution to the
  verification-round feature (Q15), §7 only negations or conditions.
  Record the results with `gates.py log`.

---

## Dependencies & Execution Order

- T001 → T002 → T003 → T004 → T005 → T006.
- T003–T005 wait for #257's merge (external) and for maintainer actions;
  pause cleanly while waiting.
- No task depends on the verification-round feature, and no task starts
  it, a Level 1 run or a Level 2 run.

## Parallel Opportunities

None. Each task builds on the previous one, and T001 and T002 both touch
the review inputs.

## Implementation Strategy

1. MVP: T001 (US1). The maintainer can judge the design and its blockers.
2. T002 prepares the review.
3. After #257 merges: T003–T005, then T006.
