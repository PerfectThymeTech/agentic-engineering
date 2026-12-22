# Quickstart: Keep pending decisions visible on resolved threads

Run from the repository root. Python 3 is the only requirement; every check
is offline.

1. **Decision index** (FR-001, FR-002, SC-001, SC-002):

   ```bash
   python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v
   ```

   Expected: all pass. Without the fix, only the new test fails. The
   near-limit test checks the
   [size boundary](contracts/decision-index.md#size-boundary): an index
   that fit before the marker keeps every entry within 60,000 UTF-8 bytes.

2. **Full harness** (FR-003, SC-003), as in CI:

   ```bash
   python3 -m unittest discover -s tooling/tests -v
   python3 tooling/ci/check_action_pins.py
   ```

   Expected: both pass, with no existing test edited.

3. **Docs** (FR-004): read "Answering an escalation" and the paragraph on
   inline replies in `docs/process.md`, and the `SDD gates` counting rules in
   `docs/setup.md`. Expected: Copilot code review's re-review is the usual
   cause, it isn't limited to outdated threads, and resolving isn't a
   decision.

4. **Scope** (FR-005): review `git diff --stat origin/main...HEAD`. Expected: only
   the files named in the [plan](plan.md#source-code-repository-root) and
   this feature's directory.
