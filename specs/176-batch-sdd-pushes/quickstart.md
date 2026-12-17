# Validation guide

After implementation, run from the repository root with Python 3, Bash
and Git. Use isolated temporary repositories, fixed clocks and mocked
GitHub responses. No live pushes, relay comments or billable sessions.

```bash
python3 -m unittest -v tooling.tests.test_execution_policy tooling.tests.test_gates.GatesLedgerTest
python3 -m unittest -v tooling.tests.test_auto_continue tooling.tests.test_continuation_wait tooling.tests.test_reapproval
python3 -m unittest -v tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_agent_rules tooling.tests.test_validator_tasks
python3 -m unittest -v tooling.tests.test_checkpoint_replay
```

The full harness and its prerequisites are defined in `.github/workflows/ci.yml`.

## Installed command regression (SC-006)

In the isolated fixture, run each command as a subprocess from its checkout
with `DIR` pointing to the fixture feature. Exercise the normal entry point,
not an import or `main(execution=...)`. Use a bare Git remote and replay
responses at the existing GitHub CLI boundary, not a ready-made decision.

```bash
g=.specify/extensions/agentic/scripts/python/gates.py
python3 "$g" budget --feature-dir "$DIR" --event resume --format json
python3 "$g" budget --feature-dir "$DIR" --event before --duration-seconds 60 --format json
python3 "$g" status --feature-dir "$DIR" --format json
python3 "$g" status --feature-dir "$DIR"
python3 "$g" budget --format hook
```

- Check exit codes, `publish`, `next`, reason, actor and confirmed tasks
  against the [contract](contracts/execution.md). Repeat with the source
  command. Verify the hook makes no GitHub or remote Git calls.
- Start with matching PR, revisions, approval, writer/attempt, history,
  dependencies and passing checks. With genuinely verified capacity expect
  work and exit 0. Without exposed readings or verifiable fallback require
  the specific capacity stop, **not** synthetic success. Test exact coverage,
  insufficient allowance, stale readings, exhaustion, unsupported bounds
  and workflow limits; do not create a test-only production input.
- Independently remove access, truncate history, substitute an untrusted
  approval or relay, change head/base or writer mid-read, rerun a check,
  return an old green result, fail a check and obscure a dependency rename.
  Require nonzero work decisions, no relay and readable status without
  false confirmation. Distinguish unrelated base drift from affected scope.
- With telemetry absent, reconcile an already included tip and save a
  clean tested batch once. Repeat with a dirty tree, hold, takeover or
  competing writer: no publication. A manual resume still checks admission.

## Policy and recovery regressions

1. **Checkpoint boundaries:** Simulate a twelve-minute unfinished first
   task, then commits at minutes 12 and 21. A two-minute action must flush
   both before it begins. Check exactly 600 seconds, third task, every
   earlier trigger, simultaneous events, unknown timing, no pending work,
   reversible local versus shared changes and revalidation. Confirm an
   approved ready next task continues even across phase and task ten.
2. **Recovery:** Publish three tasks in a long phase, lose two local commits
   on rejection, then resume. Expect last published task 3, two replays,
   no extra credit. Lose only the acknowledgement instead: zero replays.
   Repeat with three at risk, missing history, competing writer, manual
   takeover, duplicate wake-up and a stale waiter. Expect no extra relay
   or overwritten work. Test both base checks with unrelated drift and
   each integration reason; require affected validation only when applicable.
3. **Eligibility:** Try verified progress through restart 16 and reject 17.
   Test a new approval, no first-session progress, held scope, missing or
   exhausted readings, exact and insufficient fallback, repeated and
   distinct gaps, verified closure, oscillation, ledger-only edits and
   the five-pass human stop. Compare local/remote decisions and the two
   status tables against the [contract](contracts/execution.md).
4. **Paired replay:** Use identical one-minute tasks in phases 4, 11, 2
   plus one convergence follow-up, adequate capacity, no extra risk events.
   The test-only old policy publishes 18 task pushes in five sessions
   (4 / 10 / 1 / 2 / 1). Expect eight task pushes (2 + 4 + 1 + 1)
   and one session with the new policy. Verify all 18 commits, checks
   and checkbox changes by ID in both histories. Count actual push events,
   including additional non-task publications, separately from commits,
   sessions, restarts, replayed tasks and each stop reason. Require fewer
   total pushes and avoidable pauses; repeat interruption cases separately.
   Put observed results in feature research or the PR. Use #201 if available
   for Actions runs, runner minutes and restarts per completed task; label
   unavailable data and identify concurrent #205/#206 effects.

Finally inspect the synced skills in a disposable checkout against the
source rules and their manifest hashes. Do not hand-edit generated copies.
