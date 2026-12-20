# Tasks: Cowork research and shared saves

**Input**: [Plan](plan.md), [specification](spec.md), [research](research.md),
[data model](data-model.md), [contract](contracts/workbench.md) and
[quickstart](quickstart.md). Paths below are under `cowork/architecture-workbench/`
unless marked repository root. Run commands from the repository root.

Write each task's failing regression first in `tests/test_research_saves.py`
and include the fix and any directly affected existing assertions in the
same commit. The focused check for each task is `python -m unittest discover
-s cowork/architecture-workbench/tests -p test_research_saves.py -v`
([quickstart](quickstart.md)); each stated outcome must pass. Record observed
results in ledger history. The Project checks job has no Workbench runner.

## Phase 1: Setup

The baseline already contains the helper, packaging and test harness.
No initialization change is necessary.

## Phase 2: Foundation

Reuse the existing identity, source, review and publication contracts.
No separate infrastructure change is necessary.

## Phase 3: User Story 1 - Reopen and preserve the first brief (P1, MVP)

**Independent test**: Two synthetic participants open the same record and
carry a one-sentence brief across a real commit with no invented design.

- [X] T001 [US1] Test and implement read-only `destination` in `tools/workbench.py` and the existing/new, access-first flow in `skills/arch-onboarding/SKILL.md`, `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md` (FR-001/002). Check the focused suite: a colleague's folder recovers context under another mapping; wrong identity, ambiguous or missing records, personal storage, read-only access and locks cannot trigger initialization or publication. Apply [data-model.md](data-model.md) Destination.recordId, Destination.sharepointRoot and Destination.access.
- [X] T002 [US1] Test and implement `cycle provisional` for an actual minimal brief in `tools/workbench.py`, `schemas/cycle.schema.json` and `skills/arch-{orchestrator,discovery,visualize,meeting,review}/SKILL.md` (FR-003/012). Exercise private pack generation, review without fixture views, summary, named local commit and second-operator resumption. Check the focused suite: unknowns persist without invented decisions; missing review, stale summary, missing normal design views or non-sparse misuse fail. Apply [data-model.md](data-model.md) Provisional.brief and Provisional.eligibility.

## Phase 4: User Story 2 - Research before experiments (P1)

**Independent test**: A synthetic product question leads to a scoped,
attributed result, while inaccessible or conflicting sources leave a gap.

- [X] T003 [US2] Test and add `skills/arch-research/SKILL.md`, route before spikes in `skills/arch-orchestrator/`, `skills/arch-{context,options,spike,review}/SKILL.md`, register the role and scoped evidence in `tools/workbench.py` and `schemas/`, and align `skills/*/SKILL.md`, `tools/package-skills.py`, `tests/test_workbench.py` and `README.md` with the 2.0.0 thirteen-role build (FR-004/005/006/012). Check the focused suite and both builds per quickstart: actual citations and CP1 required for included claims, no private query terms, no promotion to customer readiness, unavailable evidence stays open and both layouts route research. Apply [data-model.md](data-model.md) Research.sourceId, Research.scope, Research.consulted and Research.conclusion.

## Phase 5: User Story 3 - Repeat technical rounds (P1)

**Independent test**: Two lead rounds survive a restart; customer constraints
stay distinct from technical recommendations.

- [X] T004 [US3] Test and implement technical round start, boundary, continue, stop, history and counting in `tools/workbench.py`, `schemas/cycle.schema.json`, `schemas/question.schema.json`, `skills/arch-clarify/` and `skills/arch-orchestrator/checkpoints.md` (FR-008/009). Check the focused suite: two rounds of five, ten maximum, pending resume, early stop, empty queue, skipped and explained cards, volunteered facts, checkpoints and legacy counts. Apply [data-model.md](data-model.md) Round.limit, Round.boundaries and TechnicalQuestion.audience.
- [X] T005 [US3] Test and integrate destination-first round summaries, technical-lead product guidance and separate customer requirements in `skills/_shared/interaction-standard.md`, `skills/arch-{orchestrator,discovery,options,clarify,meeting}/`, `tools/workbench.py` and `tests/contract-tests/` (FR-007/008/009). Check the focused suite and exercise the scripted interaction: one card, no second lead, no repeated fact, concrete trade-offs and separate customer sheet, no unauthorized continuation. Apply [data-model.md](data-model.md) TechnicalQuestion.audience.

## Phase 6: User Story 4 - Reduce save friction (P1)

**Independent test**: Transfer multiple items once and verify local success,
including rejection of an intervening change.

- [X] T006 [US4] Test and implement `cycle handoff` in `tools/workbench.py` and `skills/arch-orchestrator/commit-modes.md` (FR-010/012). Check the focused suite: a single fresh private output passes real preflight/import, rejects drift, overlap and missing review, and omits private metadata and confirmations. Preserve output-only and opt-in mediated restrictions. Apply [data-model.md](data-model.md) Save.base and Save.destination.
- [X] T007 [US4] Test and bind per-item originals and read-back verification to `tools/workbench.py` publication and partial recovery, and align `skills/arch-orchestrator/commit-modes.md`, `docs/platform-verification.md` and `docs/operating-guide.md` with the cited grouping limits and local status (FR-010/011). Check the focused suite and `python -m unittest discover -s cowork/architecture-workbench/tests` (quickstart): three or more files, separate CP8, intervening changes, wrong bytes, failed retries and final marker order; no local result claims cloud success. Apply [data-model.md](data-model.md) Save.inventory and Save.confirmation.

## Phase 7: Cross-cutting verification and distribution

- [X] T008 Exercise the complete combined journey in `tests/test_research_saves.py` and update `tests/README.md`, `README.md`, `CHANGELOG.md`, `docs/operating-guide.md` and repository-root `docs/architecture-workbench.md` with the tested example and limits (FR-001 through FR-012). Run all [quickstart](quickstart.md) commands and extracted helper checks: synthetic second participant recovers the provisional context, all tests, schemas and lint pass, and 13 individual installable archives plus the fallback have matching build identity. Deliver session artifacts only; no installation or live operations.

## Dependencies and delivery

T001 precedes T002. T003 can be exercised on a synthetic project. T004
precedes T005. T006 precedes T007. T008 depends on all stories. Implement
in listed order: every story modifies the same helper or packaged instructions,
so no independent parallel pushes are designated. Within each story run
read-only checks on separate fixtures in parallel where practical.

## Phase 8: Review revision - safe shared publication and reopening

**Scope:** [Maintainer decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7844427168)
for US4 and US1. T001-T008 describe the previous increment. Their checks
do not establish this revision. Start only after fresh implementation approval.
Use the [revised contract](contracts/workbench.md#review-revision) and
[acceptance matrix](quickstart.md#review-revision-acceptance-matrix-after-implementation).
These changes share one writer and destination guard. Implement in order,
one checked commit per task, not in parallel. The focused check above
applies to every task; put observed results only in ledger history.

- [X] T009 [US4] Reproduce abrupt termination and reversion, then implement durable per-item recovery (E4978965034, FR-010/011/013, SC-004/006) in `tools/workbench.py`, `schemas/project-manifest.schema.json`, `schemas/cycle.schema.json`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md`. Bind [data-model.md](data-model.md) `Save.binding`, `Save.progress`, `Save.inventory` and `Save.confirmation` to the original immutable publication and named CP8. Persist intent before dispatch and progress after read-back. Check the focused suite and `python -m unittest discover -s cowork/architecture-workbench/tests -p test_contracts.py` (quickstart runner). Test child-process exits on either side of intent, replacement and progress; only exact attempted bytes can be acknowledged without replay. Update directly affected partial-retry fixtures in `tests/test_contracts.py`, `tests/test_workbench.py` and `tests/test_review_fixes.py` to distinguish proven non-dispatch from uncertain writes. Keep positive verified-recovery tests and add negative cases for missing evidence, wrong confirmer, reverted, missing and conflicting items.
- [X] T010 [US4] Reproduce a new participant entering after failed final verification, then implement the shared barrier and final manifest transition (E4978965095, FR-002/010/011/012/014, SC-004/007) in `tools/workbench.py`, `schemas/project-manifest.schema.json`, `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md`. Apply [data-model.md](data-model.md) `Save.phase`, `Save.binding`, `Save.progress` and `Save.finality`. Gate every shared mutation, including direct entry, takeover and forced release. Cover the two terminal manifest states, interrupted or mismatched verification, original-operator recovery, lost final reply, missing private state, legacy partial records and verified owner restoration. Run the focused check, `python -m unittest discover -s cowork/architecture-workbench/tests -p test_1_3.py` and `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py` (quickstart runner); update affected `tests/test_1_3.py` and `tests/test_contracts.py` assertions without relaxing finality. Expect no new writer during either blocked phase, a single final advance and no duplicate approval or cloud success.
- [X] T011 [US1] Reproduce a valid organizational shortcut being rejected, then share one fail-closed mapping and access classifier across readiness, destination, opening and writing (E4978965222, FR-001/002/015, SC-001/008). Update `tools/workbench.py`, `schemas/project-manifest.schema.json` for bound R5/R6 evidence, `skills/arch-onboarding/SKILL.md`, `skills/arch-onboarding/readiness-checklist.md`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md`. Apply [data-model.md](data-model.md) `Destination.mapping`, `Destination.verification`, `Destination.recordId`, `Destination.sharepointRoot` and `Destination.access`. Check the focused suite and `python -m unittest discover -s cowork/architecture-workbench/tests -p test_workbench.py` (quickstart runner). Exercise different participant mappings, current read-only and write capabilities, revoked access and every negative mapping case in the matrix, including bypassing the picker. Require no writes or promotion for rejected mappings and no change to test-only or private-work safeguards.
- [X] T012 [US1] Extend the shared synthetic journey in `tests/test_research_saves.py` through direct and imported recovery, second-operator blocking and verified reopening (also US4, FR-001/002/010 through FR-015, SC-001/004 through SC-008). Update `tests/README.md`, `README.md`, `CHANGELOG.md`, `docs/platform-verification.md`, `docs/operating-guide.md` and repository-root `docs/architecture-workbench.md` with supported boundaries, recovery steps and limitations. Run every [quickstart](quickstart.md) command and both extracted-layout scenarios. Require passing focused and full Workbench tests, skill lint, schema checks, matching helper and schema identities for all 14 installable ZIPs and no changes to the pilot. Refresh the candidate and guide only in session storage. Report verification evidence for each review finding on the landed revision; leave any unresolved escalation open until its separate human decision and independent verification.

## Phase 9: Convergence

- [X] T013 [US4] Add failing terminal-replacement/read-back regressions, then implement a `lastPublication` receipt in `cowork/architecture-workbench/tools/workbench.py` and `cowork/architecture-workbench/schemas/project-manifest.schema.json`, updating `specs/233-cowork-research-shared-saves/data-model.md`, `contracts/workbench.md`, `quickstart.md`, `skills/arch-orchestrator/commit-modes.md`, `docs/operating-guide.md` and `docs/platform-verification.md` as needed. Keep the final manifest as the last shared write and bind the receipt to the exact manifest (with its receipt field omitted from the fingerprint), full inventory, record/work/cycle identity, existing named CP8 and confirmer. Require every destination, status and mutation entry to verify the receipt before treating the cycle as committed or permitting another write; exact state must not replay or ask for another confirmation, while missing, mismatched or unreadable state remains blocked for owner reconciliation or verified base restoration. Run `python3 -m unittest discover -s cowork/architecture-workbench/tests -p test_research_saves.py -v` and require exact-receipt recovery and mismatch blocking to pass; run `python3 cowork/architecture-workbench/tools/validate-schemas.py --self-check` and require `ok: true` with no problems; build both layouts with `out="$(mktemp -d)"; python3 cowork/architecture-workbench/tools/package-skills.py --layout both --out "$out"` and require 13 role archives plus the single-skill fallback. Extract each of the 14 installable archives, run `python3 scripts/workbench.py build-info` from each extracted root, and compare with `python3 cowork/architecture-workbench/tools/workbench.py build-info`; require every helper to validate its bundled schema digest and report the same build ID and role versions as the source build per FR-011/014, SC-007, and [data-model.md](data-model.md) `Save.finality`.
- [X] T014 Normalize only temporary absolute roots in synthetic golden manifests in `cowork/architecture-workbench/tests/golden.py` to stable fixture-only paths; keep source bytes, validation and portability assertions unchanged in `cowork/architecture-workbench/tests/test_golden_projects.py`. Run `python3 -m unittest discover -s cowork/architecture-workbench/tests -p test_golden_projects.py -v` and require all golden cases to pass on Linux without fixture paths leaking into the copied tree per plan: Testing and T012.
- [ ] T015 Add child-process crash/reversion cases in `cowork/architecture-workbench/tests/test_research_saves.py` using at least three changed files and later intent/verified ordinals; revert an earlier verified item while a later item is pending and assert retry refuses without rewriting bytes or changing durable journal evidence. Run `python3 -m unittest discover -s cowork/architecture-workbench/tests -p test_research_saves.py -v` and require recovery to remain fail-closed per FR-013/014 and SC-006.
- [ ] T016 Add read-only mapping and unresolved-receipt regressions before changing `cowork/architecture-workbench/tools/workbench.py` so `render current-status` works for verified readers and accurately reports a blocked terminal candidate without writing, promoting it or bypassing the mapping guard for mutations. Run `python3 -m unittest discover -s cowork/architecture-workbench/tests -p test_research_saves.py -v` and require read-only status with no mutation and blocked writes per FR-002/015.
