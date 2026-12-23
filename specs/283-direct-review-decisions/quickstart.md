# Quickstart: validate direct decisions offline

No live run is authorized (#185 hold). Everything below runs offline on
a checkout of this branch.

## Prerequisites

- Python 3.11+ (standard library only), from the repository root.
- Optional: `gh` with the gh-aw extension at the version CI pins, for
  the lock-file check.
- Optional: `node` isn't needed anymore. The pre-check is Python.

## 1. The synthetic matrix (SC-001, SC-003, SC-004)

```bash
python3 -m unittest tooling.tests.test_triage_decisions -v
```

Expected:
- every case named in SC-001 passes;
- every reader yields the same `(E<root>, state, decision URL)` set;
- incomplete cases raise `HistoryIncomplete` with zero recorded writes
  or dispatches;
- legacy cases report exactly one action per unlinked finding.

## 2. Zero lock-history reads (SC-002)

```bash
python3 -m unittest tooling.tests.test_triage_decisions -k lock_events -v
```

Expected: identical states with 0 and 1,000 unrelated lock events, and a
counter of zero for lock-history requests made for attribution.

## 3. Workflow steps

```bash
python3 -m unittest tooling.tests.test_gates -v
```

Expected:
- the extracted pre-check step runs `triage_sweep.py --precheck` from a
  stubbed trusted fetch and sets `needs_triage`;
- the snapshot step imports `finding_state` and writes `decision_line`;
- no `labelsQuery`, `locks_q`, `round_start` or `LABELS_QUERY` remains
  in the workflow or the harness (`grep` assertions).

## 4. Full harness and lock files

```bash
python3 -m unittest discover -s tooling/tests -v
gh aw compile --validate --no-check-update   # lock files must be current
```

## 5. Read the contract

Compare [contracts/decision-rule.md](contracts/decision-rule.md) with
the "Automated review triage" section of `docs/process.md`. Both show
the same inline, grouped and legacy examples and the same list of
removals (SC-005).
