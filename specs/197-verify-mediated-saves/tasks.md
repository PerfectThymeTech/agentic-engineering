# Tasks: Verify agent-mediated OneDrive saves

**Input**: [Spec](spec.md), [plan](plan.md), [research](research.md),
[contract](contracts/mediated.md), [data model](data-model.md) and
[quickstart](quickstart.md). All implementation paths are relative to
`cowork/architecture-workbench/`; run checks from the repository root.

## Phase 1: Setup

Existing packaged helper, standard library and test harness suffice. No
installation, infrastructure or separate setup change.

## Phase 2: Foundation

Reuse the existing validators, cycle gates, commit groups and test support.
No new shared infrastructure. Write failing examples first within each task.

## Phase 3: User Story 1 - Check eligibility (P1, MVP)

**Goal**: Show what the connector can prove before any record write.
**Independent test**: A listing-only connection stops with named gaps;
a separate sample comparison proves bytes only. No mode switch.

- [X] T001 [US1] Test first in `tests/test_mediated.py`, then add opt-in `mediated check` and `mediated compare` in `tools/workbench.py` (FR-001, FR-002, FR-006, FR-008). Check all missing capabilities without accepting caller-declared trust. Compare separate regular files, reject aliases, missing or changed data and never label byte equality a save. Apply [data-model.md](data-model.md) `Target.identity` and `Observation.contents`.
  Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) passes refusal, text and binary comparisons, invalid paths, mismatches and no-write cases.
- [X] T002 [US1] Test first in `tests/test_mediated.py`, then prepare and check a controlled empty-target C000 inventory in `tools/workbench.py` (FR-001 to FR-003). Use existing onboarding fixtures and validators; reject nonempty or incomplete inventory, non-test records, unsafe paths and conflicting entries. Bind [data-model.md](data-model.md) `Target.identity`, `Target.inventory`, `Request.binding`, `Request.entries`, `Entry.path`, `Entry.condition`, `Entry.content` and `Entry.group`. No live request from local inputs.
  Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) passes generated C000 and rejects invalid targets without mutation.
- [X] T003 [US1] Add routing checks first in `tests/test_mediated.py`, then update `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md`, `README.md` and `docs/operating-guide.md` (FR-001, FR-002, FR-008). Show status, evidence, one next action and at most one native decision. Preserve direct, draft-only and output-only constraints; no implicit fallback. Document separate sample checks and actual live limitations.
  Check: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills` and `python -m unittest discover -s cowork/architecture-workbench/tests` (quickstart) pass including existing mode contracts. Manually check a missing guarantee is named before writes.

## Phase 4: User Story 2 - Check the exact publication (P1)

**Goal**: Verify an ordered, reviewed and confirmed update in a controlled
rehearsal. **Independent test**: Feed a generated C001 and vary one gate
or saved observation at a time. No rehearsal is a cloud result.

- [X] T004 [US2] Test first in `tests/test_mediated.py`, then extend `tools/workbench.py` to bind an update inventory to the existing Workbench base, identity, build, reviewed inputs and exact displayed summary (FR-003, FR-004). Require separate reviewer evidence and human disposition and confirmation, rejecting missing, substituted, stale and same-author evidence. Apply [data-model.md](data-model.md) `Request.binding`, `Decisions.review` and `Decisions.confirmation`.
  Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) accepts only the matching controlled candidate and refuses altered gates.
- [X] T005 [US2] Test first in `tests/test_mediated.py`, then reconcile connector observations in `tools/workbench.py` for C000 and C001, using existing manifest-last order (FR-005, FR-006, FR-008). Bind [data-model.md](data-model.md) `Observation.binding` and `Observation.contents` to `Request.binding`, `Entry.condition` and `Entry.content`. Test mismatched item, target, operation and revision. Reject incomplete, duplicated, unexpected, changed, cached or unbound evidence and check final marker and released lock. Report only rehearsed success for controlled evidence.
  Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) passes the controlled round trip and negative matrix including premature publication.

## Phase 5: User Story 3 - Reconcile interruptions (P1)

**Goal**: Resume only the original save or stop safely. **Independent
test**: Reload progress after every simulated write and after a lost
response; check no duplicate publication or confirmation.

- [X] T006 [US3] Test first in `tests/test_mediated.py`, then implement restart reconciliation in `tools/workbench.py` and document recovery in `docs/operating-guide.md` (FR-005, FR-007, FR-008). Use [data-model.md](data-model.md) `Progress.binding`, `Progress.prefix` and `Progress.outstanding`. Reject changed bases, competing writers, lost evidence, conflicting versions and unrelated same-numbered publications. Preserve partial state and return only safe remaining work or an already-completed rehearsal.
  Check: `python -m unittest discover -s cowork/architecture-workbench/tests` and `git diff --check` (quickstart) pass, including restart at every boundary and unchanged existing mode coverage.

## Phase 6: Cross-cutting verification

Checks are paired with the corresponding change above. Re-run the quickstart
at convergence. Keep observations in ledger history, not in this task list.

## Dependencies and execution order

T001 → T002 → T003; T002 → T004 → T005 → T006. Finish US1 before US2,
then US3. No `[P]` commits: every task touches the same test file. Within
each story, independent control cases (US1: sample and target, US2: review
and byte mismatch, US3: conflict and lost acknowledgment) can be exercised
separately. Deliver the MVP first; never enable a cloud success path from
synthetic results.

## Phase 7: Convergence

- [ ] T007 Include a stable privacy-safe record reference alongside the cycle in completed and already-completed rehearsal results in `cowork/architecture-workbench/tools/workbench.py` per US2/AC4 and FR-008 (partial). Test first in `cowork/architecture-workbench/tests/test_mediated.py` that distinct records with the same cycle are distinguishable without exposing raw identities, paths or URLs. Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) passes initial, update and resumed outcomes with `cloudVerified` false.
- [ ] T008 Report an interrupted status, last verified boundary and one safe next action without private identifiers when a mediated exchange stops in `cowork/architecture-workbench/tools/workbench.py` per FR-007, FR-008 and SC-004 (partial). Test first in `cowork/architecture-workbench/tests/test_mediated.py` for a failed mid-cycle read, lost recovery evidence and a final inventory mismatch. Never count an outstanding write as verified or trust damaged progress. Check: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_mediated.py -v` (quickstart) reports passing rejection cases, preserved checkpoints and no extra write.
