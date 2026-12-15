---
feature: 165-automatic-ci-recovery
gate: clarify
round: 1
status: answered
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

**Answer:** A (live, 2026-12-15).

## Q2: Eligible project CI

**Question:** How should a repository specify exactly which workflows and failed jobs are safe to retry or repair? (FR-002)

**Answer:** A (live, 2026-12-15). Explicit workflow files, `pull_request` only,
exact required job names verified with GitHub and explicit mappings from
required summaries to their underlying jobs.

## Q3: Budget

**Question:** How much automatic recovery should one PR be allowed across new commits and reruns? (FR-007)

**Answer:** A (live, 2026-12-15). One retry per workflow and tested revision,
at most four automatic retries and three repair requests across the PR, no
automatic reset. Zero retries means manual handling; zero repairs is retry-only.

## Q4: Mobile status

**Question:** How should maintainers see recovery progress and the next action on a phone? (FR-010)

**Answer:** A (live, 2026-12-15). One updated recovery comment per PR,
outcome and action first, then job, revision, counts and evidence. Separate
repair requests and alert once per distinct stop.

## Q5: Tested revision

**Question:** What should recovery do when GitHub cannot prove which merge the run tested? (FR-003)

**Answer:** A (live, 2026-12-15). Declare head or merge per workflow. Verify
the exact head and applicable check for head-only CI; require independent
proof for the current merge, otherwise stop and request fresh CI.
