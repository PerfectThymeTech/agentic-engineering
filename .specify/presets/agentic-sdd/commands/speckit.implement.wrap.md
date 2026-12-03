## Agentic SDD: implementation gate

In this section, `gates.py <subcommand>` means
`python3 .specify/extensions/agentic/scripts/python/gates.py <subcommand> --feature-dir <FEATURE_DIR>`
(use `python` if `python3` is unavailable). Resolve `FEATURE_DIR` with
`.specify/extensions/agentic/scripts/bash/resolve-feature.sh --json`
(PowerShell: `.specify/extensions/agentic/scripts/powershell/resolve-feature.ps1 -Json`).

**Before the core procedure:**

1. The ledger must show `analyze=passed` and `approval=approved`. Otherwise,
   **stop**: implementation needs a clean analyze loop and human approval.
   Point to `__SPECKIT_COMMAND_ANALYZE__`. The only exception is a converge
   loop that sends you here to implement appended Convergence tasks; that
   exception requires approval too.
2. Run `gates.py set implement=in-progress awaiting=agent`.
3. Work test-first when the constitution or the tasks ask for tests. Commit at
   the end of each task phase through the `speckit.git.commit` hooks, using
   Conventional Commit messages that end with `Refs #<issue>`.

**After the core procedure:**

4. When every task in `tasks.md` is checked, run `gates.py set implement=done`
   and `gates.py log "implementation complete"`. If tasks remain open, keep
   `implement=in-progress`, log which tasks remain and why, and stop.
5. Unless the converge loop invoked you, or the human asked you to stop after
   implementation, continue with `__SPECKIT_COMMAND_CONVERGE__`. When the
   converge loop invoked you, return to that loop instead.

---

## Core implement procedure

{CORE_TEMPLATE}
