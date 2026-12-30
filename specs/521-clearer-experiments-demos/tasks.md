# Tasks: Experiments and demos with fewer and clearer questions

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a folder are
under `cowork/architecture-workbench/`. Observed results go to the ledger history,
not here.

Each task writes its tests first, sees them fail for the expected reason and then changes
the code or text. New tests are in `tests/test_optional_work.py`. "Focused tests" means
`python -m unittest discover -s cowork/architecture-workbench/tests -p <file>`.

- [ ] T001 [US2] Switch experiments and demos on at the start of a cycle, as planned in design item 1 (FR-001, FR-002, FR-003, FR-011). Tests: with both off, a start with `--enable` leaves the project unchanged, and the save switches them on, once directly and once through an upload; already on stores nothing; resume is refused with the way out; a discarded cycle leaves them off; an entry added after the start, a changed permission for customer data and a capability that is on without an entry are refused as before; a draft written by hand with the entry works; the last summary names what was switched on, and has no such line otherwise; the reasons of the gates name the option. Verify: focused tests with `-p test_optional_work.py`, `-p test_contracts.py`, `-p test_save_block.py` and `-p test_direct_upload.py` pass.
- [ ] T002 [US1] Accept a clear request as the answer, and offer prototype and video as one choice, as planned in design item 2 (FR-005, FR-006, FR-010, FR-011). Tests: with `--from-request`, choices 2 to 4 of both variants count and store the person and "answered in the person's request"; both gates open only after their approvals; every other approval, "I don't know yet", a delegated and a transferred answer are refused; they count as answered from the request and not as a shown card; the demo card shows the new labels with the old codes, and a question with the old labels is still answered and valid. Verify: focused tests with `-p test_optional_work.py`, `-p test_contracts.py`, `-p test_final_decisions.py` and `-p test_research_saves.py` pass.
- [ ] T003 [US1] Change the texts named in design item 3 and check every command, as planned in design item 4 (FR-004, FR-006 to FR-009). Tests: every command written with `workbench.py` passes the helper's parser with example values, and a missing `--root` or an unknown option fails; short mentions name existing commands and options; the walk through both gates from #508 takes its commands from the new texts. Verify: focused tests with `-p test_optional_work.py` and `-p test_final_decisions.py` pass, `lint-artifacts.py --skills` and `package-skills.py --layout both --check-only` report no problem, and all skill texts together aren't longer than at the base.
- [ ] T004 Take in the current base, follow the new texts once with the real helper as in [quickstart.md](quickstart.md), and run the complete local checks once on the final code: every `tests/test_*.py` file as its own process, at most two at once with low priority, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` (FR-001 to FR-011). Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

The order is T001 to T004; each one needs the one before.
