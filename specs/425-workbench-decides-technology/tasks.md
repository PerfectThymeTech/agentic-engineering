# Tasks: The Workbench asks what is needed and decides the technology

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`. Observed results go to the
ledger history, not here.

Each task writes its tests first, sees them fail for the expected reason and
then changes the code or text. "Focused tests" means
`python -m unittest discover -s cowork/architecture-workbench/tests -p <file>`.

## Phase 1: Questions about needs (User Story 1)

- [ ] T001 [US1] Add `skills/_shared/technology-decisions.md` with the four decisions as planned in design item 1, rewrite the 22 questions and add the 3 new ones in `skills/arch-clarify/question-bank/`, and count all shared files in `tools/package-skills.py` (FR-001, FR-002, FR-004, FR-012). Tests in `tests/test_technology_decisions.py`: every fact code in the list exists in the bank; no title or answer in the bank names a candidate, apart from the named fact questions; the list contains no price or limit; the facts of the three examples lead to three different platforms by the decision rule. Verify: focused tests with `-p test_technology_decisions.py` and `package-skills.py --layout both --check-only` pass.
- [ ] T002 [US1] Change the texts that ask for a technology to texts that ask for missing deciding facts, as planned in design item 2: `skills/_shared/interaction-standard.md`, `skills/arch-clarify/SKILL.md`, `question-contract.md`, `templates/question.template.md`, `skills/arch-discovery/SKILL.md`, `skills/arch-research/SKILL.md` and `skills/arch-meeting/SKILL.md`. In `tools/workbench.py` add the warning of `question add` and let `question follow-up` hand over an open question (FR-001, FR-003, FR-004, FR-013). Tests: a technology in a title or answer returns the warning and a plain fact question doesn't; a handed-over question no longer blocks, isn't asked again and keeps its history, and the decision waits for the new one. Verify: focused tests with `-p test_technology_decisions.py` and `-p test_contracts.py` pass, and `lint-artifacts.py --skills` reports no problem.

## Phase 2: The Workbench decides (User Stories 2 and 3)

- [ ] T003 [US2] Record a decision of the Workbench in `tools/workbench.py` and `schemas/option.schema.json` as planned in design item 3 and [contracts/cli.md](contracts/cli.md) (FR-005, FR-006, FR-009, FR-010, FR-011, FR-013). Tests: a decision has `workbench` as its author, a reason and no approval; without a reason, with another option than the recommended one or with open facts and an unconditional recommendation it is refused without a change; a changed comparison needs a new decision; `workbench` never passes as a person; `adr accept` refuses a provisional decision and accepts a final one from a named person; a new CP3 card about a technology is refused and one about a rule still works; a person's earlier selection stays valid; a cycle with a decision of the Workbench can be saved. Verify: focused tests with `-p test_technology_decisions.py`, `-p test_1_3.py`, `-p test_review_fixes.py` and `-p test_workbench.py` pass.
- [ ] T004 [US3] Record objections with their outcome in `tools/workbench.py` and `schemas/option.schema.json` as planned in design item 4, and show the decision, "Provisional" with the open facts and the last objection in `render handoff` (FR-005 to FR-008). Tests: an objection that changes the decision and one that doesn't are both recorded with name, words, time, outcome and reason; an objection without a name is refused; earlier objections can't be changed or removed; after an accepted record the change stays a proposed replacement; markup in the words stays plain text. Verify: focused tests with `-p test_technology_decisions.py` and `-p test_visible_state.py` pass.
- [ ] T005 [US2] Change `skills/arch-options/` (`SKILL.md`, `evaluation-criteria.md`, template), `skills/arch-orchestrator/` (`SKILL.md`, `checkpoints.md`, `modes.md`), `skills/arch-adr/SKILL.md` and `skills/arch-review/` (`QQ-04`, `DQ-07`) so that the Workbench decides, shows the decision text of the plan, names a provisional direction in a first conversation and handles objections (FR-001, FR-005 to FR-011, FR-013). Tests: `arch-options` no longer says that it never decides, and CP5 and CP8 still name a person. Verify: `lint-artifacts.py --skills` reports no problem, which includes the limit of 20,000 characters, and a search finds no text that asks a person to select a technology.
- [ ] T006 [US2] Add the example projects `handbook-helper`, `service-desk` and `claims-check` in `tests/golden-projects/` with inputs, both stages, `facts.md`, `README.md` and `expected.json`, and the checks for the expected technology and for technology questions in `tests/golden.py` (FR-014, SC-002). Tests: all three pass the existing checks for example projects; neither the prepared project nor its inputs name a candidate as the answer; one example runs from its facts through the decision, a named acceptance and a save; the new checks fail for another platform and for a technology question. Verify: focused tests with `-p test_golden_projects.py` and `-p test_technology_decisions.py` pass.

## Phase 3: Finish

- [ ] T007 Update `docs/implementation-design.md`, `docs/operating-guide.md`, `README.md`, `tests/README.md` and `CHANGELOG.md` for the new questions, the decision, objections and the example projects (FR-001 to FR-014). Verify: a search finds no text there that says a person selects a technology, except in history sections.
- [ ] T008 Take in the current base including #418, then run the complete local checks once on the final code: every `tests/test_*.py` file as its own process, at most four at once with low priority, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` (FR-001 to FR-014). Verify: every command exits with 0; record the counts in the ledger and the steps for the live test in the pull request.

## Dependencies

T001 before T002, T002 before T003, T003 before T004, T004 before T005, T005
before T006, T006 before T007, T007 before T008. T001 includes the facts of the
examples as test values; T006 moves them into the example projects. T008 also
needs the merge of #418.
