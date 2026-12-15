# Task and evidence lifecycle

No new schema or persistence. These are roles of existing records:

| Record | Contents | Invariant |
| --- | --- | --- |
| Planned task | Stable ID, checkbox, action, check and expected outcome, optional recording instruction | Name a safe destination when recording is required. Indented instructions belong to the task. |
| Analysis finding | Task ID, offending direction, approval impact and proposed correction | A human decides the correction before approval. Analysis does not edit the task. |
| Implementation evidence | Observed result or allocation associated with the task | Record outside `tasks.md` in ledger history, feature research or the PR. No new required field. |

Approval fixes the wording of each existing task. Completion changes its
checkbox only. Convergence may append a new phase of in-scope tasks with
fresh IDs. Each follows the same planned-task rule from creation. No gap
means no append. Changing the scope or wording of an existing task still
requires reapproval. Evidence is not a new task.
