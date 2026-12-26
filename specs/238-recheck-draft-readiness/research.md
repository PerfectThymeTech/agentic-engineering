# Evidence and decisions

## Why #237 stalled

The [automatic job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50212662922/job/154860849796)
finished readiness by 02:52:37 UTC and skipped continuation because no
implementation or convergence work remained. [#238](https://github.com/PerfectThymeTech/agentic-engineering/issues/238)
places cloud completion eight seconds later and the timeline finish two
seconds after that. The [manual job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50255614563/job/155001297921)
ran the same readiness entry point against the same default tip.

At `332def3`, `.github/workflows/sdd-triage-sweep.yml:71-85,183-224,342-362`
selects CI, gates and triage completions or matching checks by head. It does
not subscribe to an author timeline finish. `auto_continue.py:101-109`
excludes completed work; continuation callbacks also skip readiness.
`readiness_github.py:62-86,870-896` can report activity without arranging
a follow-up. This explains the missing guaranteed recheck, not why GitHub
delayed scheduled recovery. No scheduling change is justified.

## Decisions

- **One targeted run, two jobs.** Adapt the deadline pattern from
  `tooling/ci/continuation_wait.py:53-92`, not its opt-in or relay. Keep
  the existing serialized writer. Waiting in it would block unrelated
  work on the same PR. A second dispatch after waiting could also be lost.
- **Persist ownership before dispatch.** `readiness_github.py:461-538,707-723`
  already verifies a bot-owned record and binds dispatch receipts. Run
  listings alone can lag. Never count the watch as a ready or CI attempt:
  `readiness.py:273-306` reconciles the last attempt by operation.
- **Verify the change, not a message.** `_gate_sources` compares trusted,
  head and tested merge trees. `_draft_action` currently collapses that
  refusal into generic evidence. Preserve the refusal and pass structured
  details only for verified differences. A PR file list cannot prove the
  merge comparison. `notify.saved_handoff` requires exact reconstruction,
  so changing only the initial notice would lose the detail on refresh.
