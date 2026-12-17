---
name: speckit-agentic-budget
description: Check the session time budget; runs automatically after every tool call
  (post_tool_use event)
compatibility: Requires spec-kit project structure with .specify/ directory
metadata:
  author: PerfectThymeTech/agentic-engineering
  source: extension:agentic
  version: 1.4.0
---

# Agentic Budget Skill

# Session time budget

This command backs the `post_tool_use` runtime event. After every tool call in
a Copilot session, Spec Kit runs `gates.py budget --format hook` directly, so
the time budget is checked without the agent having to remember it.

- Without a session start there is no Actions time limit. This doesn't
  establish execution capacity. Checkpoint reminders still apply.
- While time remains, the time check prints only a one-line note with the
  minutes left after each push (a tool whose name ends in
  `report_progress`).
- Under the 12-minute reserve, it adds a stop notice to the tool's result,
  once per minute left for each agent the hook identifies. Calls without an
  agent ID share the root throttle. When you see the notice, finish the
  current step, don't start another task, round, or pass, and pause cleanly
  as the active command describes.
- Each run appends one line (time, tool name, working directory, where the
  session start came from) to the gitignored
  `.specify/extensions/agentic/.runtime/budget-hook.log`.

When invoked manually, run
`python3 .specify/extensions/agentic/scripts/python/gates.py budget` from the
repository root and relay its output. It exits non-zero under the reserve.

## Execution preflight (implementation and convergence)

Use `gates.py budget --feature-dir DIR --format json` with trusted execution
evidence (see `docs/setup.md`). Check `--event resume` before writing, then
check between actions with `--event before --duration-seconds N` (conservative
upper bound; omit if unknown). After each tested commit use `--event commit`
and supply all unpublished `--pending SHA` values oldest first. The first
unpublished task commit starts the ten-minute clock; later ones never reset it.
Flush at three tasks or before reaching 600 seconds, whichever comes first.
Repeat `--event` for phase, evidence, human, risk, shared-state, handoff,
reserve or completion. A reversible local-dependency change alone needn't
flush. Revalidate affected checks after either dependency change.

Honor `publish` separately from `next`. On `due` publish once from a clean
owned checkout and verify remote inclusion before `--event confirmed`.
On `reconcile`, lost acknowledgement or rejection, freeze batching, use
`--outcome unknown` or `--outcome failed` and follow implementation recovery.
Unreliable timing means immediate publication, not permission to skip
authority or capacity checks. Only exit 0 authorizes work. The hook reminds
but cannot push, verify publication or authorize another session.
