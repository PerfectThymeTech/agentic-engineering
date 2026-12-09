## Agentic SDD: repeat-until-converged loop

Convergence is a **loop**: converge, implement the appended tasks, then
converge again until the result is `Converged`. The core procedure at the end
of this command defines **one pass**.

In this section, `gates.py <subcommand>` means
`python3 .specify/extensions/agentic/scripts/python/gates.py <subcommand> --feature-dir <FEATURE_DIR>`
(use `python` if `python3` is unavailable). Resolve `FEATURE_DIR` with
`.specify/extensions/agentic/scripts/bash/resolve-feature.sh --json`
(PowerShell: `.specify/extensions/agentic/scripts/powershell/resolve-feature.ps1 -Json`).

0. **Ingest pending answers.** If `<FEATURE_DIR>/questions.md` has
   `gate: converge` and `status: open`, read the human's direction from the
   user input or the triggering pull request comment. For example: `continue`
   (run another set of passes), guidance on the remaining gaps (add it as
   Convergence tasks), or a scope change. Set `status: answered` and log the
   decision. If there is no answer yet, stop.
   **A scope change reopens the design.** Record it in `spec.md`, then run
   `gates.py set clarify=pending plan=pending tasks=pending analyze=pending approval=pending approved_by= implement=pending converge=pending awaiting=agent`
   and `gates.py log "converge answer changed scope; design gates reopened"`.
   Commit, then continue with `__SPECKIT_COMMAND_AGENTIC_START__`, which
   runs clarify, plan, tasks, and the analyze loop again and asks the human to
   approve before anything is implemented. Never keep converging under the
   approval that predates the scope change, even if clarify later finds
   nothing more to change.
1. **Precondition.** The ledger must show `approval=approved` and
   `implement=done`. Otherwise, stop and point to
   `__SPECKIT_COMMAND_IMPLEMENT__`. Run
   `gates.py set converge=in-progress awaiting=agent`.
2. **Pass.** Run the core procedure once, then increment `converge_passes`
   (a running total across sessions; also count the passes in this session).
3. **Converged.** Run the project's tests and linters, as defined by the
   constitution and `plan.md`. If they pass, run
   `gates.py set converge=converged implement=done awaiting=agent` and
   `gates.py log "converged after <n> pass(es); tests green"`. Commit the
   final ledger and other convergence changes before the post-execution
   hooks, which refresh the pull request and mark it ready. If tests fail,
   treat each failure like an appended task (step 4).
4. **Tasks appended.** Run `gates.py set converge=in-progress implement=in-progress`,
   then run `__SPECKIT_COMMAND_IMPLEMENT__` scoped to the new tasks under the
   Convergence section. The implement gate accepts this because approval
   already exists. Then run the next pass (step 2).
5. **Safety valve.** After five passes **in this session** without
   convergence, stop. Run `gates.py set awaiting=human` and log the remaining
   gaps, then ask the human how to proceed (live) or post the question to
   `questions.md` with `gate: converge` (async). Never stop the loop by
   declaring the remaining gaps acceptable on your own.

---

## Core converge procedure (one pass)

{CORE_TEMPLATE}
