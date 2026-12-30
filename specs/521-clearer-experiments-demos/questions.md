---
feature: 521-clearer-experiments-demos
gate: analyze
round: 1
status: answered
---

# Question: approval

Answered: Q1: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/527#issuecomment-8222913342)). The
[ledger](gates.md) records who decided.

Design revision: `72f95c925e3afc11049c3b900628a0ca016f3d89`.

## Q1: Implementation approval, with the fix for the HIGH finding

**Question:** Do you approve the spec, plan, and tasks for implementation, and confirm the fix for the HIGH finding from analyze?

Why it matters: implementation starts once you approve, and a person decides every HIGH finding.

- **Switching on:** `cycle start --enable spike` or `demo`. The cycle takes the setting to the project with the save, also after an upload. No step of its own on the PC.
- **A clear request is the answer** to "whether". The approvals of plan, storyboard and final media stay.
- **HIGH finding:** somebody could add the entry later in a running cycle. Fix: the working copy remembers the list from the start, and a difference is refused.
- **Files of the other session:** short changes in `arch-orchestrator` (steps 2, 5, 8, `checkpoints.md`, `routing-table.md`), `arch-clarify` (two labels, one sentence), `arch-discovery` (one command) and `interaction-standard.md` (one sentence), after #516 is merged.

| Option | Description |
| --- | --- |
| A | Approve the design and confirm the fix: start implementation (recommended) |
| B | Request changes (describe them) |
