# Tasks: Shorter cards, visible answers and the right next step

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a folder are
under `cowork/architecture-workbench/`. Observed results go to the ledger history,
not here.

Each task writes its tests first, sees them fail for the expected reason and then changes
the code or text. New tests are in `tests/test_short_cards.py`. "Focused tests" means
`python -m unittest discover -s cowork/architecture-workbench/tests -p <file>`.

## Phase 1: The cards (User Story 1)

- [X] T001 [US1] Write the two lines *New* and *Open* and keep today's text as the complete list, as planned in design item 1 (FR-001, FR-002, FR-003). Tests: one table covers a cycle with answers, sources, decisions, an experiment and a demo, one that switches demos on for the project, one in which only a record is accepted, one with none of them, one with nothing open, one with contradictions, undecided and provisional technologies with and without a round, a proposed replacement, a decision that isn't accepted, a rule that waits for a person, and more than three long names; "I don't know yet", a proposal and a checkpoint are no answers, one from a file or in the request is; the card before the upload has at most five lines and 120 words and no question, statement or ID; `details` has every point of today's text and a sixth question. Verify: focused tests with `-p test_short_cards.py`, `-p test_readable_pages.py`, `-p test_deciding_facts.py`, `-p test_missing_facts.py` and `-p test_direct_upload.py` pass.
- [X] T002 [US1] Shorten the card at the end of a round and count the questions that wait, as planned in design item 2 (FR-002, FR-004). Tests: the text of the question names what follows Stop, the target (also of a test record) and both numbers; one waiting question gives "1 question", more than a round "5 of 9", a deciding fact without a question counts, a question in two lists counts once, and after the last review none can come; `decision.details` has every open question with who can know it. Verify: focused tests with `-p test_short_cards.py`, `-p test_deciding_facts.py`, `-p test_discovery_answers.py`, `-p test_research_saves.py` and `-p test_readable_pages.py` pass.

## Phase 2: What comes next (User Stories 2 and 3)

- [X] T003 [US3] Change what the terminal shows, and return the sentence for the next conversation, as planned in design item 3 (FR-001, FR-006, FR-007, FR-009). Tests: before the question, the terminal has the two lines of the card and the complete list; one table covers a save, a repeated run after a failed write, a cycle that is already saved, a new project, and a save whose upload can't be compared: each has the sentence, and a line to copy back stays last and unchanged; a run that didn't save has no such sentence; no warning about a missing image, every other warning stays; handoff and upload preparation return the sentence. Verify: focused tests with `-p test_short_cards.py`, `-p test_save_block.py` and `-p test_direct_upload.py` pass.
- [X] T004 [US2] Change the skill texts named in design item 4, and `docs/operating-guide.md`, `docs/implementation-design.md`, `tests/README.md` and `CHANGELOG.md` (FR-003, FR-005 to FR-008, FR-010, FR-011). Tests: the texts name `details` and `continueWith`, and no text says to list every open question on a card. Verify: `lint-artifacts.py --skills` and `package-skills.py --layout both --check-only` report no problem, all skill texts together have at most 503,487 characters, and `arch-orchestrator/SKILL.md` has at most 19,295 characters.
- [ ] T005 Take in the current base with #527 and #530. Then run the complete local checks once on the final code: every `tests/test_*.py` file as its own process, at most three at once with low priority, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` (FR-001 to FR-011). Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

The order is T001 to T005; each one needs the one before.
