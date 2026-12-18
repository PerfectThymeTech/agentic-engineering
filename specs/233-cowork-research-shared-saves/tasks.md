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

- [ ] T001 [US1] Test and implement read-only `destination` in `tools/workbench.py` and the existing/new, access-first flow in `skills/arch-onboarding/SKILL.md`, `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md` (FR-001/002). Check the focused suite: a colleague's folder recovers context under another mapping; wrong identity, ambiguous or missing records, personal storage, read-only access and locks cannot trigger initialization or publication. Apply [data-model.md](data-model.md) Destination.recordId, Destination.sharepointRoot and Destination.access.
- [ ] T002 [US1] Test and implement `cycle provisional` for an actual minimal brief in `tools/workbench.py`, `schemas/cycle.schema.json` and `skills/arch-{orchestrator,discovery,visualize,meeting,review}/SKILL.md` (FR-003/012). Exercise private pack generation, review without fixture views, summary, named local commit and second-operator resumption. Check the focused suite: unknowns persist without invented decisions; missing review, stale summary, missing normal design views or non-sparse misuse fail. Apply [data-model.md](data-model.md) Provisional.brief and Provisional.eligibility.

## Phase 4: User Story 2 - Research before experiments (P1)

**Independent test**: A synthetic product question leads to a scoped,
attributed result, while inaccessible or conflicting sources leave a gap.

- [ ] T003 [US2] Test and add `skills/arch-research/SKILL.md`, route before spikes in `skills/arch-orchestrator/`, `skills/arch-{context,options,spike,review}/SKILL.md`, register the role and scoped evidence in `tools/workbench.py` and `schemas/`, and align `skills/*/SKILL.md`, `tools/package-skills.py`, `tests/test_workbench.py` and `README.md` with the 2.0.0 thirteen-role build (FR-004/005/006/012). Check the focused suite and both builds per quickstart: actual citations and CP1 required for included claims, no private query terms, no promotion to customer readiness, unavailable evidence stays open and both layouts route research. Apply [data-model.md](data-model.md) Research.sourceId, Research.scope, Research.consulted and Research.conclusion.

## Phase 5: User Story 3 - Repeat technical rounds (P1)

**Independent test**: Two lead rounds survive a restart; customer constraints
stay distinct from technical recommendations.

- [ ] T004 [US3] Test and implement technical round start, boundary, continue, stop, history and counting in `tools/workbench.py`, `schemas/cycle.schema.json`, `schemas/question.schema.json`, `skills/arch-clarify/` and `skills/arch-orchestrator/checkpoints.md` (FR-008/009). Check the focused suite: two rounds of five, ten maximum, pending resume, early stop, empty queue, skipped and explained cards, volunteered facts, checkpoints and legacy counts. Apply [data-model.md](data-model.md) Round.limit, Round.boundaries and TechnicalQuestion.audience.
- [ ] T005 [US3] Test and integrate destination-first round summaries, technical-lead product guidance and separate customer requirements in `skills/_shared/interaction-standard.md`, `skills/arch-{orchestrator,discovery,options,clarify,meeting}/`, `tools/workbench.py` and `tests/contract-tests/` (FR-007/008/009). Check the focused suite and exercise the scripted interaction: one card, no second lead, no repeated fact, concrete trade-offs and separate customer sheet, no unauthorized continuation. Apply [data-model.md](data-model.md) TechnicalQuestion.audience.

## Phase 6: User Story 4 - Reduce save friction (P1)

**Independent test**: Transfer multiple items once and verify local success,
including rejection of an intervening change.

- [ ] T006 [US4] Test and implement `cycle handoff` in `tools/workbench.py` and `skills/arch-orchestrator/commit-modes.md` (FR-010/012). Check the focused suite: a single fresh private output passes real preflight/import, rejects drift, overlap and missing review, and omits private metadata and confirmations. Preserve output-only and opt-in mediated restrictions. Apply [data-model.md](data-model.md) Save.base and Save.destination.
- [ ] T007 [US4] Test and bind per-item originals and read-back verification to `tools/workbench.py` publication and partial recovery, and align `skills/arch-orchestrator/commit-modes.md`, `docs/platform-verification.md` and `docs/operating-guide.md` with the cited grouping limits and local status (FR-010/011). Check the focused suite and `python -m unittest discover -s cowork/architecture-workbench/tests` (quickstart): three or more files, separate CP8, intervening changes, wrong bytes, failed retries and final marker order; no local result claims cloud success. Apply [data-model.md](data-model.md) Save.inventory and Save.confirmation.

## Phase 7: Cross-cutting verification and distribution

- [ ] T008 Exercise the complete combined journey in `tests/test_research_saves.py` and update `tests/README.md`, `README.md`, `CHANGELOG.md`, `docs/operating-guide.md` and repository-root `docs/architecture-workbench.md` with the tested example and limits (FR-001 through FR-012). Run all [quickstart](quickstart.md) commands and extracted helper checks: synthetic second participant recovers the provisional context, all tests, schemas and lint pass, and 13 individual installable archives plus the fallback have matching build identity. Deliver session artifacts only; no installation or live operations.

## Dependencies and delivery

T001 precedes T002. T003 can be exercised on a synthetic project. T004
precedes T005. T006 precedes T007. T008 depends on all stories. Implement
in listed order: every story modifies the same helper or packaged instructions,
so no independent parallel pushes are designated. Within each story run
read-only checks on separate fixtures in parallel where practical.
