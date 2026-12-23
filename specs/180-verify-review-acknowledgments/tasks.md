# Tasks: Offline review acknowledgment report

**Input:** [Delivery 1](spec.md#functional-requirements), [plan](plan.md), [offline contract](contracts/publication.md).
Paths are repository-relative. Each task is one push. For each behavior
change write its failing test first, then restore green in the same task.
Record results in ledger history or the PR, not here.

The [superseded T001–T014](https://github.com/PerfectThymeTech/agentic-engineering/blob/352f56e04763efdcd5dfceaa9d357cb3d49e2250/specs/180-verify-review-acknowledgments/tasks.md)
remain historical only. Do not implement them or add them at convergence.
All focused checks below come from the [quickstart](quickstart.md).

## Phase 1: Setup

- [X] T015 Establish the offline baseline (FR-016, FR-018) in `specs/180-verify-review-acknowledgments/gates.md` history via `gates.py log`. Compare planned paths with `specs/180-verify-review-acknowledgments/plan.md` and run `python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageWorkflowTest tooling.tests.test_gates.TriageSweepTest tooling.tests.test_pr_state.StatusBlockTest`.
  Expect green unchanged readers and only offline implementation paths. Stop for a new spec, dependency checks and fresh human gates if live changes are needed.

## Phase 2: Foundational prerequisites

- [X] T016 Test snapshot ingestion and isolation in `tooling/tests/test_triage_report.py`, then implement the pure reader in `tooling/ci/triage_report.py` (FR-014–015).
  Validate [data-model.md](data-model.md) `Snapshot.pr`, `Snapshot.head`, `Snapshot.coverage`, `Snapshot.history`. Instrument network, subprocess, model and write boundaries for reuse across both stories.
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` rejects duplicate keys and malformed input without echo, distinguishes empty from incomplete sources (timeout, missing page, rate limit) and observes no calls or mutations.

## Phase 3: User Story 1 - Classify acknowledgments (P1, MVP)

**Independent test:** Inspect the six-fix and mixed reports without any publication records (quickstart steps 1 and 3).

- [X] T017 [US1] Test inline precedence and grouped selection in `tooling/tests/test_triage_report.py`, then adapt the existing parsers to recorded inputs inside `tooling/ci/triage_report.py` only (FR-011, FR-015).
  Validate [data-model.md](data-model.md) `Instruction.source`, `Instruction.actor`, `Instruction.action`, `Instruction.reason`, `Instruction.revision`, `Instruction.targets`, `Group.index`, `Group.response`, `Group.context`.
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` selects the newest eligible inline decision, never revives an older one on uncertainty, and excludes explanations. Changes to access, block status, original text, revision or unselected context, competing ties, combined commands, duplicate IDs, reused codes and 30+1 IDs invalidate the whole group. Unclear claims require reconfirmation even alongside gaps, with no claim or code mutation.
- [X] T018 [US1] Add `tooling/tests/fixtures/triage_report/six.json` and proof variants in `tooling/tests/test_triage_report.py`, then classify valid selections per thread in `tooling/ci/triage_report.py` (FR-011–012, SC-005–006).
  Match [data-model.md](data-model.md) `Proof.thread`, `Proof.verdict`, `Proof.commit`, `Proof.checks`.
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` proves six inline or grouped fixes, five with one missing verdict. A green check alone, wrong attempt, merge ref, handoff, forged footer, edited reply, wrong bot, closed thread or other patch earns no credit. Only explicit individual or shared reasons yield dismissals; edits and judgment remain outstanding.
- [X] T019 [US1] Exercise the CLI in `tooling/tests/test_triage_report.py`, then render classifications and separate unsupported findings in `tooling/ci/triage_report.py` (FR-014–017).
  Emit [data-model.md](data-model.md) `Classification.state`, `Classification.revision`, `Classification.reason`, `Classification.actor`, `Classification.step`, `Classification.links` per the [report table](contracts/publication.md#report).
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` verifies deterministic output, safe source and proof links, fixed reasons and next steps for every state, exit 2 without leaks for invalid input, and two independent awaiting-integration rows without changing a proven thread. No unknown count becomes zero.

## Phase 4: User Story 2 - Read earlier effects (P1)

**Independent test:** Compare reply and resolution readings to recorded outcomes for each interruption (quickstart step 2).

- [X] T020 [US2] Add `tooling/tests/fixtures/triage_report/interrupted.json` and independent effect cases in `tooling/tests/test_triage_report.py`, then read both kinds in `tooling/ci/triage_report.py` (FR-013–015, SC-007).
  Match [data-model.md](data-model.md) `Effect.source`, `Effect.thread`, `Effect.revision`, `Effect.kind`, `Effect.observations`, `Effect.state` using the [effect rules](contracts/publication.md#effect-readings).
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` distinguishes interruption before reply, confirmed reply with absent or failed resolution, and confirmed transition. Deduplicate observations; lost readback, copied receipts, mismatched source, attempt or reason, conflicting evidence or closure alone cannot confirm an effect.
- [X] T021 [US2] Test replay and changes of head in `tooling/tests/test_triage_report.py`, then integrate effect readings into the offline report in `tooling/ci/triage_report.py` (FR-013–015, SC-006–007).
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` preserves historical links without current credit, reports gaps or untrusted history as blocking uncertainty with missing observations, and returns identical output on replay with zero model requests, network calls, writes or retries.

## Phase 5: Cross-cutting checks

- [X] T022 Run `specs/180-verify-review-acknowledgments/quickstart.md` end to end, including `python3 -m unittest discover -s tooling/tests -v` (Harness checks) and `git diff --name-status origin/main...HEAD` (FR-015–018, SC-005–008).
  Expect both example reports, green unchanged existing tests and no changes outside the feature artifacts, offline module, new tests and fixtures. Confirm no live entry point, permissions, counters, ledger rules or merge blockers changed. Log observed classifications, effect states and separate model and write request counts in ledger history.

## Phase 6: Design revision - timeline comment metadata (E5019016575)

- [X] T023 Test timeline comment metadata in `tooling/tests/test_triage_report.py`, then keep its validation result, reject recorded grouped-command edits, check claim conflicts before the coverage gap and gate the instruction link in `tooling/ci/triage_report.py`, and record the fields in `tooling/tests/fixtures/triage_report/six.json` and `tooling/tests/fixtures/triage_report/interrupted.json` (FR-011, FR-013–015, SC-006–007).
  Validate [data-model.md](data-model.md#comment-metadata) `Snapshot.coverage` and `Snapshot.history` per the [trust rules](contracts/publication.md#inputs-and-trust). The report's own test builders, the inline `commented` literal in `ReaderTest` and both fixtures record `minimized: false` and `last_edited_at: null` on each `commented` timeline record.
  Check: `python3 -m unittest -v tooling.tests.test_triage_report` passes these cases under complete coverage, each failing before the fix:
  - Remove `minimized`, then `last_edited_at`, from the grouped command and from the index in `six.json` (four cases): `coverage.timeline` reads `untrusted`, `complete` false, a timeline `history_gap` row, no `proven_fix` or `reasoned_dismissal`, no claim change and no effects.
  - Remove each field from the reply's cited response in `interrupted.json` (two cases): the same coverage, `complete` and row, and each effect `uncertain` and blocking with `history` missing.
  - Set `last_edited_at`, then `minimized: true`, on the grouped command: in `six.json` every named member reads `reconfirmation_required` `stale` with no effects; in `interrupted.json` no effect is `confirmed`.
  - Under an untrusted timeline, a missing index and a bound claim that conflicts with a newer eligible response each read `unclear_claim` next to the timeline `history_gap` row.
  - Without a recorded `minimized` on the response, an `unclear_claim` row and an uncertain historical effect omit the instruction link but keep their reason, state and verified thread link.

  Mistyped fields still exit 2 without echo, and thread-comment metadata cases stay green. Then run the [quickstart](quickstart.md): unchanged `six.json` and `interrupted.json` reports, byte-identical replay, the focused compatibility suite and `git diff --check`.

## Dependencies and execution order

T015 → T016 → US1 (T017–T019) → US2 (T020–T021) → T022. Build the
classification report first, then add effect readings for the same
instructions. Both stories are required before convergence. No parallel
pushes: the module and tests overlap. Within US1 compare inline and
grouped cases independently; within US2 compare lost readback and stale
revision cases independently.

T023 follows T022 as one push and repeats its quickstart checks.
