---
feature: 165-automatic-ci-recovery
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer one question at a time in the live session. Choosing a policy does
not enable recovery or approve implementation.

## Q1: Enabling recovery

**Question:** Which pull requests should be eligible for automatic retries and agent repairs after convergence? (FR-001)

Why it matters: This controls when repositories can spend runner minutes and agent credits.

**Recommended:** Option A. Keep recovery off unless explicitly enabled, and
limit it to ready PRs with an established implementing agent. Existing
repositories do not silently incur a new cost.

| Option | Description |
| --- | --- |
| A | Require `AGENTIC_WORKFLOWS=on` and a separate `SDD_AUTO_FIX_CI=on`, independent of `SDD_AUTO_CONTINUE`. Only ready, same-repository `copilot/*` SDD PRs with a verified implementing agent qualify. |
| B | As A, but also include converged drafts with a verified implementing agent. Never mark them ready. |
| C | As A, but require automatic continuation to be enabled as well. |
