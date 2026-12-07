---
feature: 037-triage-from-pr-activity
gate: analyze
round: 3
status: open
---

# Open questions: analyze round 3

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: A`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions.

## Q1: Prevent duplicate dispatches across queued sweeps

**Question:** How should the design guarantee that a queued per-pull-request sweep can see an earlier accepted triage dispatch before it decides to dispatch again? (I1, HIGH)

Why it matters: The plan relies on shared concurrency and a fresh run-list read, but the current design does not ensure the earlier dispatch is visible before the running job releases the concurrency slot.

**Recommended:** Option A: Specify and implement a coordination step that guarantees the earlier dispatch is observed before releasing the per-pull-request slot, and add a test for delayed run visibility.

| Option | Description |
| --- | --- |
| A | Add guaranteed coordination and a delayed-visibility test; update the affected artifacts |
| B | Revise FR-002/FR-003 to state that dispatch deduplication is best-effort |
| Short | Provide a different resolution (<=5 words) |

## Q2: Mark the overlap-routing task complete

**Question:** Should T011 be marked complete because its PR-number resolution, shared per-PR concurrency, and overlapping-input test are present in the branch? (I2, MEDIUM)

Why it matters: The task is currently unchecked even though the described work is already in the branch, which conflicts with the ledger's converged state.

**Recommended:** Option A: Mark T011 `[x]` and retain the converged state.

| Option | Description |
| --- | --- |
| A | Mark T011 complete |
| B | Keep T011 pending and correct the convergence state |
| Short | Provide a different resolution (<=5 words) |
