# Tasks: Ask for every deciding fact before a round ends, or name it

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a folder are
under `cowork/architecture-workbench/`. Observed results go to the ledger history,
not here.

Each task writes its tests first, sees them fail for the expected reason and then changes
the code or text. New tests are in `tests/test_deciding_facts.py`. "Focused tests" means
`python -m unittest discover -s cowork/architecture-workbench/tests -p <file>`.

## Phase 1: Ask (User Story 1)

- [X] T001 [US1] Compare the facts that decide with what is known and asked, as planned in design item 1: `DECIDING_FACTS`, `_fact_states`, `question start --decision --known`, the fields `decides` and `technology` and the three schemas (FR-001, FR-002, FR-010). Tests: the constant equals the codes under *Ruled out by* in `technology-decisions.md`; a start without `--decision`, with an unknown technology, an unknown code or a statement that doesn't count is refused and changes nothing; `none` works; one table covers each state: known, answered, partly answered with a follow-up, "I don't know yet", handed over, never asked, an outdated file answer, asked in an earlier cycle, and a known source next to a question that was never asked; a technology decided as final and an AI platform without the topic AI aren't looked at, one with an empty or provisional decision is; a technology decision without `technology` is refused during such a round; a project with a saved round that lacks the new fields opens and saves its next cycle, and its history doesn't change. Verify: focused tests with `-p test_deciding_facts.py`, `-p test_discovery_answers.py` and `-p test_research_saves.py` pass.
- [X] T002 [US1] Ask for these facts first and don't end the round without them, as planned in design item 2 (FR-003, FR-004, FR-007). Tests: with the questions of the live run, the approved model comes before the fixed date and the sign-in, the round can't end by itself, and the message names the predictability of the steps; the whole way full round, automatic stop, fact without a question, Continue, new question, answer, save works; no other question is eligible while one is open; with all slots used, Continue comes first; the person's Stop ends it, and the save works; the check before the last review and before a save refuses an open fact, and a round of a hand-written draft that doesn't state its technologies; nothing changes for a round about no technology; after the last allowed review `ask` is empty. Verify: focused tests with `-p test_deciding_facts.py`, `-p test_missing_facts.py`, `-p test_contracts.py` and `-p test_live_run_findings.py` pass.

## Phase 2: Name it (User Story 2)

- [X] T003 [US2] Name each technology without a decision and its missing facts, as planned in design item 3 (FR-005, FR-006). Tests: with every answer "I don't know yet", both cards, `option text` and section 4 name each missing fact and who can know it; after the person's Stop, a fact without a question is named in words with its role; a decided technology isn't named as undecided, and a provisional one is followed by the open facts that its own block doesn't name; the text stays after the save and in the next cycle, before and after a round about nothing; if fixed rules are enough and the skill records it, the same places say so with the source, and another recorded reason is shown as it is; text of a person in section 4 stays below its label, and repeated refreshes change nothing. Verify: focused tests with `-p test_deciding_facts.py`, `-p test_readable_pages.py`, `-p test_final_decisions.py` and `-p test_direct_upload.py` pass.

## Phase 3: Examples, texts and finish

- [ ] T004 [US2] Let the example projects fail for a deciding fact that is neither known, asked nor named, and correct the false alarm, as planned in design item 5 (FR-008, FR-009). Tests: `claims-check` and `sparse-first-call` fail with the questions of the live run and pass with the facts asked, and with the facts named after a Stop; a round about other technologies, a removed block and a block without a role fail; the card about the documentation and the question of the live run about the licence plan pass `no-technology-question`, and a question that offers products still fails, also with licences in its answers. Verify: focused tests with `-p test_deciding_facts.py`, `-p test_golden_projects.py` and `-p test_technology_decisions.py` pass.
- [ ] T005 [US1] Change the skill texts named in design item 4, and `docs/implementation-design.md`, `docs/operating-guide.md`, `tests/README.md` and `CHANGELOG.md` (FR-001 to FR-009). Tests: the commands in the skill texts exist. Verify: `lint-artifacts.py --skills` and `package-skills.py --layout both --check-only` report no problem, all skill texts together have at most 505,706 characters, and `arch-orchestrator/SKILL.md` at most 19,295.
- [ ] T006 Take in the current base. Then run the complete local checks once on the final code: every `tests/test_*.py` file as its own process, at most three at once with low priority, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` (FR-001 to FR-010). Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

The order is T001 to T006; each one needs the one before.
