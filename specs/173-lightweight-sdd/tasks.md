# Tasks: Scale SDD evidence with repair risk

**Input**: [Plan](plan.md), [scope](data-model.md), [contract](contracts/evidence.md)
and [validation cases](quickstart.md). One push per task, tests first within
that task. Do not start without recorded constitutional review of the proposed
obligation change and separate implementation approval. If an amendment is
needed, stop for the governance process in the plan.

## Checks and path conventions

- `A` = `tooling/speckit/extensions/agentic`; `P` = `tooling/speckit/presets/agentic-sdd`.
  For **each** change under either, include the corresponding generated
  `.specify/extensions/agentic/`, `.specify/presets/agentic-sdd/`,
  `.github/skills/speckit-*/SKILL.md` and affected registry/manifest entries
  in that push. Follow `.github/workflows/speckit-sync.yml` (upgrade Copilot,
  install extension, compose preset, materialize skills, verify and smoke-test).
  Expect matching installed content and manifest hashes, no placeholders or
  symlinks, and unchanged assessment checks. No hand edits to generated files.
- **Fixture check** (quickstart): `python3 -m unittest discover -s tooling/tests -p 'test_lightweight_sdd.py' -v`.
  **Harness** (`.github/workflows/ci.yml`): `python3 -m unittest discover -s tooling/tests -v`.
  Every task runs the harness after its focused check; expect all green.
  No separate failing push for this framework feature. The red task in the
  repair fixture belongs to that simulated bug, not this task list.

## Phase 1: Setup

- [X] T001 Establish the pre-change comparison in `tooling/tests/test_lightweight_sdd.py` with temporary feature histories and fixtures under `tooling/tests/fixtures/` for the four quickstart cases. Pin the full-flow input, answers and file/question inventory from `da21287`; keep expected outcomes independent of production code (SC-001–002).
  Check: fixture check reproduces the baseline, counts repeated prompts by distinct ID and leaves the checkout untouched. Preserve actual baseline observations in this feature's ledger history.

## Phase 2: Foundation

- [X] T002 Test then implement shared classification and obligation calculation in `A/scripts/python/gates.py` and `tooling/tests/test_lightweight_sdd.py` (FR-001, FR-003–004). Validate `Scope.repair`, `Scope.expected`, `Scope.source`, `Scope.impact` and `Impact.internalOnly`, `Impact.intentChanged`, `Impact.interaction`, `Impact.interface`, `Impact.data`, `Impact.access`, `Impact.security`, `Impact.privacy`, `Impact.breaking`, `Impact.destructive`, `Impact.irreversible` per [data-model.md](data-model.md#records-in-existing-documents).
  Check: fixture check selects the lightest proven track, unions impacts and rejects unsupported reductions for malformed, duplicate, absent, conflicting or hostile inputs, including unsafe references and symlinks. No network access.

## Phase 3: US1 — Restore one documented behavior (P1, MVP)

**Independent check:** count once, retaining the requirement and both results without placeholder designs.

- [X] T003 [US1] Test and integrate the [stage contract](contracts/evidence.md) into `A/scripts/python/gates.py` status JSON and check operations with `tooling/tests/test_lightweight_sdd.py` and `tooling/tests/test_gates.py` (FR-002–005, FR-007–008). Validate [data-model.md](data-model.md#records-in-existing-documents) Observations.requirement, Observations.test ID, Observations.revision, Observations.expected, Observations.actual and Observations.result in ledger history, not task text. Keep existing gate and assessment checks.
  Enforce scope by clarification, including the [verified prior approval](data-model.md#approvals-that-predate-scope-records) case. Test an unchanged full-path approval with logged facts, a deleted record and missing history. Apply that reassessment to this feature before the first enforcing push and record verified facts in ledger history with `gates.py log`; stop if scope cannot be confirmed.
  In this same push, update the “Smoke-test agentic scripts” step in `.github/workflows/speckit-sync.yml` with a minimal valid standard scope inline.
  Sync check: with `clarify=passed`, `python3 "$g" check --feature-dir "$dir" --require any` in that step must pass with the scope and fail specifically for missing scope when only that record is removed. Restore the valid fixture and retain the existing merge rejection, resolver and assessment checks.
  Check: fixture check accepts justified omissions and future evidence not yet due; rejects empty due evidence and stale, reversed, missing or mismatched results. Draft and merge checks retain their other requirements.
- [X] T004 [US1] Test then align `.github/copilot-instructions.md` (shared SDD block), `A/commands/speckit.agentic.start.md`, `P/commands/speckit.specify.prepend.md`, `P/preset.yml` and `P/commands/speckit.plan.append.md` (convert to plan wrapper) with automatic scope capture and pre-generation selection. Update `P/README.md`, `tooling/tests/test_agent_rules.py` and `tooling/tests/test_lightweight_sdd.py` together. Replace the blanket artifact assertion with positive full and narrow requirements, retaining constitution checks, common plan reset and sync markers (FR-001–003, FR-008).
  Check: fixture check and sync checks show a short spec and plan for each proven source kind, no placeholder creation or deletion, and full planning otherwise. Inspect generated plan ordering before core and ledger update after core.
- [X] T005 [US1] Test and adapt `P/commands/speckit.{clarify,tasks,analyze,implement,converge}.wrap.md`, `tooling/tests/test_validator_tasks.py` and `tooling/tests/test_lightweight_sdd.py` to consult the same obligations, preserve applicable questions and validator companions and require the first failing reproducer, linked fix and ledger results (FR-002, FR-007–008).
  Check: fixture check verifies generated and appended tasks, observed results outside tasks, no questions solely about omissions, and no bypass of clarification, analysis, approval or convergence. Harness retains decision and #156 coverage.

## Phase 4: US2 — Explain and verify evidence (P2)

**Independent check:** compare navigation and shared-format changes against an internal repair.

- [X] T006 [US2] Test and render the same evidence in `A/scripts/python/gates.py`, `tooling/ci/status_block.py`, `tooling/tests/test_pr_state.py` and `tooling/tests/test_lightweight_sdd.py` (FR-006). Preserve Next, open choices, author content and assessment output.
  Check: fixture check shows track, reason and named gaps or “none due” together without expanding details; links resolve at the checked revision in gate details. Hostile text cannot inject markup, rows or mentions.
- [X] T007 [US2] Test independent reviewer expectations in `tooling/tests/test_lightweight_sdd.py`, then align `REVIEW.md` and `.github/workflows/sdd-spec-review.md` with the contract, source verification, full diff, visual/accessibility and index rules. Regenerate `.github/workflows/sdd-spec-review.lock.yml` in the same push (FR-003–004, FR-006–008).
  Check: fixture check distinguishes an allowed omission from a missing design or unsafe downgrade. Per CI, `gh aw compile --validate --no-check-update` yields no further workflow drift and `python3 tooling/ci/check_action_pins.py` passes. Keep independent review and permissions unchanged.

## Phase 5: US3 — Reassess changed scope (P2)

**Independent check:** introduce the irreversible overwrite on resume and before completion.

- [X] T008 [US3] Test then enforce the [approval floor and resets](data-model.md#decision-and-transitions) in `A/scripts/python/gates.py` and `tooling/ci/sdd_gates.py` with `tooling/tests/test_lightweight_sdd.py`, `tooling/tests/test_gates.py` and `tooling/tests/test_reapproval.py`. Compare Approved obligations.track, Approved obligations.reason and Approved obligations.required evidence names per [data-model.md](data-model.md#records-in-existing-documents) using PR approval history, including in the queue (FR-005, FR-008).
  For [prior approvals without records](data-model.md#approvals-that-predate-scope-records), derive and log the facts from the approved design and current diff on reassessment. Do not rewrite approved artifacts to add metadata.
  Check: fixture check in PR and queue histories retains unchanged verified approval and at least full evidence, including stricter prior obligations. Changed or unprovable scope, deleted records and missing history block advancement and reopen affected gates. A tick or in-scope addition alone does not reset approval.
- [X] T009 [US3] Test then require reassessment in `A/commands/speckit.agentic.start.md`, `P/commands/speckit.implement.wrap.md`, `P/commands/speckit.converge.wrap.md` and `.github/copilot-instructions.md` with `tooling/tests/test_lightweight_sdd.py`. Check issue, authority and actual diff before further work, follow-ups and final completion, logging escalation and reopening affected human gates (FR-005, FR-008).
  Check: fixture check covers both escalation points and direct entries, repeated checks and concurrent impacts. The rewrite needs a model, rollout and recovery; no stale approval advances.

## Phase 6: Cross-cutting validation

- [X] T010 Exercise [quickstart.md](quickstart.md) end to end with installed commands, extend `tooling/tests/test_lightweight_sdd.py` for cross-surface agreement and document usage, limitations and examples in `docs/process.md` and `CHANGELOG.md` (SC-001–004). Record the paired file and clarification lists, counts, differences and actual verification in `gates.py log` ledger history.
  Check: fixture check and manual comparison show fewer repair files, zero placeholders, no irrelevant questions, matching stage requirements across all four surfaces and all existing gates retained. Run the remaining [CI checks](plan.md#technical-context); expect clean generated files and green checks.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004 → T005 establishes the narrow path first.
T006 → T007 verifies its explanation and review, T008 → T009 protects
resumption, then T010 compares the complete paths. Execute in order: each
phase builds on the previous fixtures. No parallel pushes: US1 shares
generated commands, US2 shares status expectations and US3 shares the
approval fixtures. Independent case inspections may run concurrently.

## Phase 7: Convergence

- [X] T011 [US1] Require the complete stable `path::case` ID in the first repair task and match it exactly in both observations per FR-002, FR-006 and SC-004 (partial). Add failing cases in `tooling/tests/test_lightweight_sdd.py` first, fix `A/scripts/python/gates.py` and regenerate the installed copy in the same push.
  Check: fixture check rejects a bare path or empty case by the tasks gate and rejects a truncated dotted case in either result, including when both observations use the same prefix. Exact IDs including `test_count.py::Counter.test_once` still pass local, PR and queue checks. Run sync checks and the harness above; expect matching content and green checks. Record results in ledger history.

## Phase 8: US3 — Review safeguards

After fresh approval, execute T012 → T013 → T014 in order. Each changes
the shared validator; run the fixture, sync and harness checks above for
each push. Regenerate `.specify/extensions/agentic/scripts/python/gates.py`
from `A/scripts/python/gates.py` through Spec Kit in that same push and
compare source and installed behavior. Never edit the installed copy.

- [X] T012 [US3] Test then implement the [queue contract](contracts/evidence.md#queue-evidence) in `tooling/tests/test_lightweight_sdd.py`, `tooling/tests/test_gates.py`, `.github/workflows/sdd-gates.yml`, `tooling/ci/sdd_gates.py` and `A/scripts/python/gates.py` (FR-008, E4975753427). Document the two checks in `docs/process.md`. Preserve workflow permissions and existing non-queue behavior.
  Check: quickstart review case 1 preserves PR-head proof for unrelated entries but rejects a bad combined result, unverified base, membership or revision, ambiguous attribution and reuse on overlap. Cover both regressions and pre-scope reassessment, including renames and deletions. Run `python3 tooling/ci/check_action_pins.py` and the plan's actionlint check; expect no violations.
- [X] T013 [US3] Add failing reset/reapproval cases in `tooling/tests/test_lightweight_sdd.py` and `tooling/tests/test_reapproval.py`, then retain [historical obligations](data-model.md#approvals-that-predate-scope-records) in `A/scripts/python/gates.py` and document them in `docs/process.md` (FR-005, E4975753574 and installed duplicate E4975914914).
  Check: quickstart review case 2 keeps repair, interface and high-risk evidence due for an inactive grant without verified facts. Only verified history resolves uncertainty; established obligations survive. Check local, PR and multi-entry queue paths. T019 separately covers recovery from malformed plan metadata.
- [X] T014 [US3] Test loss of approved non-task lines across reapproval in `tooling/tests/test_reapproval.py` and `tooling/tests/test_lightweight_sdd.py`, then align `A/scripts/python/gates.py`, `tooling/ci/sdd_gates.py`, `A/commands/speckit.agentic.start.md`, `P/commands/speckit.converge.wrap.md`, `.github/copilot-instructions.md` and `docs/process.md` with the [reset rules](data-model.md#decision-and-transitions) (FR-005, E4976189335).
  Evaluate every transition between approvals and the final working design, preserving the strongest outstanding reset (E4977696001). A partial reset or later weaker edit cannot hide a stronger requirement.
  Check: quickstart review case 3 detects loss even with intact IDs and indented lines, rejects partial resets and requires tasks onward with fresh approval. Test successive task and spec edits in both orders, including an outstanding analysis reset followed by spec drift. Require clarification onward until a complete reset and fresh approval. Ordinary ticks and in-scope additions still pass. Verify generated instructions and CI agree.

## Phase 9: Convergence — Review evidence integrity

After fresh approval, execute T016 → T019 in order. These test-first tasks
add the open review safeguards; preserve every earlier task and generated-copy
rule.

- [X] T016 [US1] Test then implement substantive due-evidence validation in `A/scripts/python/gates.py` with `tooling/tests/test_lightweight_sdd.py` and `tooling/tests/test_gates.py` (FR-006, SC-002, E4976613223, E4976613350 and E4976694617). Reject empty structural labels, header-only tables and bracketed clarification placeholders before stripping Markdown. Validate every required document and each contract independently, including one valid contract plus one invalid contract. Regenerate the installed validator.
  Check: focused negative and mixed sets fail at the due stage, populated documents pass, and source and installed checks match.
- [X] T017 [US1] Test then enforce the repair reproduction file pin in `A/scripts/python/gates.py` with `tooling/tests/test_lightweight_sdd.py` (FR-002, SC-004 and E4976613288). Keep whole-file pinning; an unrelated edit to the reproducer module invalidates the old failure. Accept either a separately isolated stable reproducer or a fresh failing reproduction, and document the rule in `docs/process.md`. Regenerate the installed validator.
  Check: fixtures cover the same changed module, stable isolation and refreshed failure, with matching pass evidence.
- [X] T018 [US3] Test then use the existing safe regular-file reader for the current specification and approval ledger in `A/scripts/python/gates.py` and `tooling/ci/sdd_gates.py`, with `tooling/tests/test_lightweight_sdd.py` and `tooling/tests/test_gates.py` (FR-008 and E4976293743). Reject symlinked files and resolved paths outside the repository in local, PR and queue checks. Regenerate the installed validator.
  Check: regular repository files still pass while symlink and escape fixtures cannot establish lightweight eligibility or approval history.
- [X] T019 [US3] Test then enforce conservative recovery from malformed approval metadata in `A/scripts/python/gates.py` and `tooling/ci/sdd_gates.py`, with `tooling/tests/test_lightweight_sdd.py`, `tooling/tests/test_reapproval.py` and `tooling/tests/test_gates.py` (FR-005 and E4976764452). Continue replaying after an invalid record while retaining its plausible obligations; permit corrected metadata only after a complete reset and fresh valid approval, without accepting missing proof as a downgrade. Regenerate the installed validator.
  Check: historical invalid, complete-reset, fresh-valid-approval and multi-entry queue histories agree in source and installed checks; established obligations remain.

## Phase 10: Convergence — Fresh completion proof

- [X] T015 [US3] After T012–T014 and T016–T019, test then enforce the [two-stage completion contract](contracts/evidence.md#completion-proof) for every track in `A/scripts/python/gates.py`, `tooling/ci/sdd_gates.py`, `P/commands/speckit.implement.wrap.md` and `P/commands/speckit.converge.wrap.md` (FR-005, SC-003, C2, E4976764518, E4977467993). Update `docs/process.md` and regenerate the installed validator, composed commands, skills and matching metadata through Spec Kit in the same push.
  Test the first implementation-to-convergence transition in `tooling/tests/test_lightweight_sdd.py`, `tooling/tests/test_gates.py` and `tooling/tests/test_convergence.py`. Verify source and installed commands use `check --through implementation` before `implement=done`, without future proof. Retain repair checks and current scope. Only after an eligible full pass records final proof may `check --through completion` authorize `converge=converged`.
  Check: run quickstart case 4 and the fixture, sync and harness checks above. Reject initial, focused, missing or stale proof at final completion and merge, including scoped non-repairs after a code change. Accept fresh full proof for the checked snapshot. Exercise local and PR checks, unrelated queue entries and overlapping changes.

## Phase 11: Convergence — Conservative binding proof and diagram choice

After fresh approval, execute T020 → T021 in order. Each changes the shared
validator; run the fixture, sync and harness checks above for each push and
regenerate the installed copy through Spec Kit in the same push.

- [X] T020 [US1] Test then require at least standard for `manual` and `contract` sources in `A/scripts/python/gates.py` with `tooling/tests/test_lightweight_sdd.py` (FR-001, SC-002, Q11 A, E5009727995 and installed duplicate E5009728101). First change `test_binding_versioned_manual_and_contract` to expect standard with a valid requirement link and add an arbitrary self-asserted `notes.md` manual case; both must fail on the current validator. Keep approved-spec lightweight cases unchanged. Align `P/commands/speckit.specify.prepend.md`, `A/commands/speckit.agentic.start.md`, `REVIEW.md`, `.github/workflows/sdd-spec-review.md` (recompile its lock), `docs/process.md` and `CHANGELOG.md`.
  Check: fixture check shows standard with the binding-proof reason for verified manual and contract citations, no "Unverified requirement source" problem for them, lightweight for a verified approved spec and no lightweight for unverified sources. Source and installed results match; `gh aw compile --validate --no-check-update` yields no drift.
- [X] T021 [US2] Test then parse the human `Diagram decision:` line for interaction work in `A/scripts/python/gates.py` with `tooling/tests/test_lightweight_sdd.py` and `tooling/tests/test_gates.py` (FR-003, FR-006–007, SC-002, Q12 A, E5009728137). Add failing cases first for `required`, `not required`, missing, duplicate and unknown values and for a prior grant that required a diagram. Require `diagram` and `diagram index` at plan stage as `Diagram:` and `Diagram index:` plan labels unless the decision is `not required`. Align `P/commands/speckit.clarify.wrap.md`, `P/commands/speckit.plan.wrap.md`, `P/commands/speckit.tasks.wrap.md`, `REVIEW.md`, `.github/workflows/sdd-spec-review.md` (recompile its lock), `docs/process.md` and `CHANGELOG.md`. Agents never write the decision without the human answer.
  Check: fixture check omits the diagram only for `not required`; every other case lists both items as required and blocks `check --through plan` until both labels are substantive. Nonvisual work gains no diagram. Source and installed results, status and reviewer guidance agree.

**Completion after all fixes (E4975923745, SC-003):** After T020 and
T021, reassess the final diff, authority, approved design and installed copies. Check implementation
readiness, then run `/speckit-converge` on the final inputs. Require the full
comparison and checks in quickstart case 4. During that pass record fresh
snapshot evidence with `gates.py log` and verify it through completion before
declaring convergence. Any subsequent substantive change invalidates stale
results. A task tick never substitutes for the convergence gate.
