# Validation guide

After implementation, run from the repository root with Python 3, Bash
and Git supporting `merge-tree --write-tree` even when fixtures clear `PATH`.
Use isolated temporary repositories, fixed clocks and mocked
GitHub responses. No live pushes, relay comments or billable sessions.

```bash
python3 -m unittest -v tooling.tests.test_execution_policy tooling.tests.test_gates.GatesLedgerTest
python3 -m unittest -v tooling.tests.test_auto_continue tooling.tests.test_continuation_wait tooling.tests.test_reapproval
python3 -m unittest -v tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_agent_rules tooling.tests.test_validator_tasks
python3 -m unittest -v tooling.tests.test_sdd_decisions
python3 -m unittest -v tooling.tests.test_checkpoint_replay
```

The full harness and its prerequisites are defined in `.github/workflows/ci.yml`.

## Ordinary delivery regression (SC-004, SC-006)

Run the suites above plus `python3 -m unittest tooling.tests.test_sweep_replay`.
Use ordinary implementation and convergence fixtures, including a copy of
#176 at the first approved task. Verify [startup](contracts/execution.md#scope-selection)
before running an action. Compare the pinned ordinary tools and the restored
production entry points. Observe calls and outcomes without live dispatch.

| Fixture | Expected result |
| --- | --- |
| Approved #176 and an unrelated approved feature, no checkpoint telemetry | Match `da21287`: first eligible relay, task or pass growth allows the eighth, ninth refused. Preserve immediate pushes, phase/ten-task scope, base checks, guidance and counts. No candidate import or evidence read. |
| Pinned decision helper, template, skills and status | Verify the full finding inventory before grouping. Keep partial answers, reject a stale presentation, show only ready items and request approval separately. A previous head's approval never starts work. |
| Ordinary active, then completed session | One eligible wait and one eligible relay after recheck. Suppress duplicate, stalled, held, triage-busy, manually superseded, disabled, stale or untrusted requests; keep the no-start timeout and deduplicated notice. |
| Missing or mixed-revision ordinary bundle, conflicting loaded skills, missing timed-session start, stale head or changed approval | Stop before work even if the hook itself matches. No toolchain switch, rerun under other rules, approval carryover or clock reset. |
| Plan declaration, environment override or attempted checkpoint event on the ordinary CLI | No activation. Unsupported events fail; plan text never redirects a live session. Installed hook, status and sweep never enter the candidate. |

For a manual startup check use the [pinned bundle](plan.md#selecting-the-delivery-tools-before-work)
as `TOOLS` and the absolute path to the approved **fixture** feature as `DIR`.
From its disposable Git checkout run the following with the genuine ordinary
budget context. Expect the fixture ledger, Phase 7 T014–T016 only and the
ordinary time result. A successful budget alone is not approval.

```bash
ordinary="$TOOLS/.specify/extensions/agentic/scripts/python/gates.py"
python3 "$ordinary" check --feature-dir "$DIR"
python3 "$ordinary" progress --feature-dir "$DIR" --format json
python3 "$ordinary" budget --feature-dir "$DIR"
```

## Offline command regression (SC-006)

The replay harness starts a separate subprocess for each command below
inside its disposable checkout. Set `DIR` to the fixture feature and `g`
to the absolute test-only `tooling/tests/checkpoint_cli.py`. Use recorded
responses and a local bare Git remote, never injected decisions, installed
production commands or a live repository. Reject non-fixture inputs.

```bash
python3 "$g" budget --feature-dir "$DIR" --event resume --format json
python3 "$g" budget --feature-dir "$DIR" --event before --duration-seconds 60 --format json
python3 "$g" status --feature-dir "$DIR" --format json
python3 "$g" status --feature-dir "$DIR"
python3 "$g" budget --format hook
```

- Check exit codes, `publish`, `next`, reason, actor and confirmed tasks
  against the [contract](contracts/execution.md). Verify the simulated hook
  makes no GitHub or remote Git calls. Require zero external requests,
  live effects or retries through ordinary execution on every outcome.
- Start with matching PR, revisions, approval, writer/attempt, history,
  dependencies and passing checks but no native capacity. Expect `resume`
  and `before` to exit nonzero with `next=human`, a specific missing input
  and no relay. Both status formats exit 0, preserve confirmed facts and
  make no writes. No positive live admission is required for #176.
- Independently remove access, truncate history, substitute an untrusted
  approval or relay, change head/base or writer mid-read, rerun a check,
  return an old green result, fail a check and obscure a dependency rename.
  Require nonzero work decisions, no relay and readable status without
  false confirmation. Distinguish unrelated base drift from affected scope.
- With telemetry absent, set `TIP` to one new tested task commit in the
  clean fixture. Run the first command below. Expect `publish=due` but no
  work permission. Recheck save guards, fast-forward the fixture remote
  once outside the command, verify inclusion, then run the second command.
  Require no second push after lost acknowledgement, updated status and
  no restart. Repeat with missing owner, stale attempt, untested tip,
  dirty tree, hold, takeover or competing writer: no publication. A manual
  resume still checks admission.

```bash
python3 "$g" budget --feature-dir "$DIR" --event commit --event handoff --pending "$TIP" --format json
python3 "$g" budget --feature-dir "$DIR" --event confirmed --format json
```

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
3. **Bounded eligibility:** Test the checkpoint stop with 0, 8, 15 and 16 previous
   requests, even with verified progress and a returning waiter. Expect
   zero new waits, relays or reservations. Keep the 16/17 policy boundary
   as an offline test only. Test a new approval, no progress, holds, missing or
   exhausted readings, exact and insufficient fallback, repeated and
   distinct gaps, verified closure, oscillation, ledger-only edits and
   the five-pass human stop. Compare local/remote decisions and the two
   status tables against the [contract](contracts/execution.md).
4. **Paired replay:** Use identical one-minute tasks in phases 4, 11, 2
   plus one convergence follow-up, adequate simulated capacity and no extra
   risk events. This measures batching, not production admission.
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

Finally verify ordinary skills and source rules after disposable Spec Kit
sync. Check committed skill hashes against the integration manifest. No
candidate is packaged, imported or mentioned as a live command. Do not
hand-edit generated copies.
