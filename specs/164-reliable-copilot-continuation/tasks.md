# Tasks: Reliable Copilot continuation

**Input**: [Plan](plan.md), [spec](spec.md), [data model](data-model.md),
[dispatch contract](contracts/handoff.md) and [quickstart](quickstart.md).

## Phase 1: Recover a paused handoff safely (P1)

This bug uses the existing sweep and test harness. There is no setup or
standalone foundation work. Keep the failing reproducer, its repair and
both sides of the same handoff in one phase.

### US1 - Resume without a reminder

**Independent test**: Without subsequent activity, both simulated timelines
request the next session once within a minute of observable completion.

- [X] T001 [US1] In `tooling/tests/test_continuation_wait.py` reproduce #164 through the existing sweep with two final checks at -146/-117 and -36/-20 seconds, distinct starting and paused heads, a per-PR run title and delayed custom CI failure/success. Mock GitHub and time; expect one follow-up for each pair, no early relay. Check: `python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py' -v` (quickstart) fails only because zero waits are arranged instead of one; T002 restores green.
- [X] T002 [US1] Extend `tooling/tests/test_continuation_wait.py` and `tooling/tests/test_auto_continue.py` first through the return sweep and captured requests 3/8 and 8/8. Implement FR-001 through FR-006 together in `tooling/ci/auto_continue.py`, `tooling/ci/continuation_wait.py`, `tooling/ci/triage_sweep.py`, `.github/workflows/sdd-continuation-wait.yml` and `.github/workflows/sdd-triage-sweep.yml`. Validate [Handoff.pr](data-model.md) and [Handoff.handoff](data-model.md) with malformed and mismatched input tests, deduplicate pending waits, keep the five-minute wait outside review serialization and revalidate the relay including trusted manual takeover in the sole writer. Check: `python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py' -v` (quickstart) now passes both timelines and guard tests; `python3 tooling/ci/check_action_pins.py` (Harness checks) and the quickstart actionlint command pass for both workflows.

### US2 - Respect a change of control

**Independent test**: Change one condition during the handoff. Observe no
stale or competing request, no renewed wait and no blocked review.

- [X] T003 [US2] Exercise FR-002 through FR-007 in `tooling/tests/test_continuation_wait.py` and `tooling/tests/test_auto_continue.py`: replay duplicates, manual requests before run visibility, ordinary pushes, changed head/branch/session, opt-out, human gates, terminal work, convergence, review priority, cap/stall/no-start, timeouts, invalid input and failed verification. Check: `python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py' -v` and `python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k Triage` (quickstart) pass with no real writes, zero extra requests and at most 300 seconds waiting.

### Cross-cutting recovery guidance

- [ ] T004 [US2] Document FR-007 in `docs/setup.md`, `docs/process.md` and the Unreleased fixes in `CHANGELOG.md`. Manually follow the upgrade and timeout guidance against [the contract](contracts/handoff.md): a maintainer can name the default-branch files to upgrade together, identify the cost bound and reason for deferral, and find the scheduled and manual fallback without reading code.

## Dependencies & Execution Order

T001 precedes T002. T003 and T004 both depend on T002. The same sweep
controls both stories; do not ship a separate unguarded MVP. No parallel
code edits: T001-T003 share the fixtures. After T002 the documentation
walkthrough can run alongside offline checks.

## Implementation Strategy

Push the required failing reproducer first, then the entire safe round trip,
then the wider negative matrix and recovery guide. Do not run a live relay.
