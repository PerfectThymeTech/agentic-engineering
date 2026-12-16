# Tasks: Grouped decisions in escalation notices

Use the [plan](plan.md), [notice contract](contracts/notice.md) and
[quickstart](quickstart.md). For each change, write the tests first,
observe the missing behavior, then make them pass in the same commit.

## Phase 1: Setup

Reuse the existing harness and `test_triage_decisions.py` fixtures.
No setup changes, new dependencies or separate setup commit are needed.

## Phase 2: Shared eligibility rules

- [X] T001 Cover blocked, read-only, authorized and unknown writers and later valid, invalid and tied requests in `tooling/tests/test_triage_decisions.py` before extracting shared permission and later-response predicates in `tooling/ci/triage_sweep.py` (FR-006). Keep sweep selection, publication, audit and counts unchanged.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` and `python3 -m unittest discover -s tooling/tests -p test_gates.py -k TriageSweepTest -v` (quickstart) pass with identical decision and blocking outcomes.

## Phase 3: US1 — Find a current grouped choice (P1)

- [X] T002 [US1] Test a fixed current index and fresh replacement code in `tooling/tests/test_triage_decisions.py`, then add read-only eligibility and grouped guidance in `tooling/ci/notify.py` per [data-model.md](data-model.md) `View.entries`, `View.selectable`, `View.index` and `Waiting.threads` (FR-001–002, SC-001). Withhold the offer on a change to the head or any entry (even an unselected one), pending attempts, claims, incomplete or ambiguous views and empty intersections. Never invoke mutating sweep paths.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` (quickstart) passes. Only usable examples link the index and explain choosing two of three IDs, all actions and the shared rejection reason without copying a code or selecting for the reader.

## Phase 4: US2 — Distinguish mixed next steps (P1)

- [ ] T003 [US2] Test and render one compact list in `tooling/tests/test_triage_decisions.py` and `tooling/ci/notify.py` per [data-model.md](data-model.md) `Thread.id`, `Thread.root`, `Thread.reviewer` and `View.entries` (FR-003–004, SC-002). Cover mixed handoffs, resolved-but-undecided threads, pending triage and resolution, missing authors and hostile text. Keep verified details independent of index availability.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` (quickstart) passes. Compare with `contracts/notice.md`: correct link, non-mention reviewer, status and label per item, inline commands and specific recheck guidance, no extra pings or repeated decisions.

## Phase 5: US3 — Deliver safe fallback and integrate all paths (P1)

- [ ] T004 [US3] Capture `cmd_waiting` posts offline in `tooling/tests/test_gates.py` (`NotifyTest`) before wiring `tooling/ci/notify.py` and the existing blocked-user setting in `.github/workflows/sdd-gates.yml` (FR-001–006, SC-001–004). Enrich due notices only, using [data-model.md](data-model.md) `Waiting.threads` and the full paginated view. Test current, mixed, missing, hidden, duplicate, forged, stale, claimed and consumed indexes, permission/read errors, oversize and count-only input. Preserve other reasons, recipients and suppression across repeats; no waits, new permissions or index writes.
  Check: `python3 -m unittest discover -s tooling/tests -p test_gates.py -k NotifyTest -v` (quickstart) passes: one safe post when due, including inline help on failure, none on repeat. Run the quickstart's pinned `actionlint` command for `.github/workflows/sdd-gates.yml`; expect no diagnostics.

## Phase 6: Maintainer guide and verification

- [ ] T005 Update `docs/process.md` with current, mixed and fallback instructions, explicit selections, authorization, shared vs separate reasons and per-thread audit (FR-006–007, SC-004). Compare all examples with `contracts/notice.md` and captured posts; confirm no new decision or blocking rules.
  Check: `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py` (Harness checks in `.github/workflows/ci.yml`) pass in the CI environment. Record results in ledger history or the PR.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004 → T005. US1 is the smallest independently
testable grouped example. US2 adds per-thread distinctions. Only enable
delivery once US3 covers failure paths. These tasks share files or rely
on earlier behavior; no parallel pushes. The decision, notifier and
sweep suites can run concurrently to check each increment.
