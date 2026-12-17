---
feature: 202-scope-conflict-scans
gate: analyze
round: 6
status: open
---

# Open questions: analyze round 6

[Pass 5 A/B](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804114347)
separates deterministic replay from live observations. The proposed
replacement remains off. No implementation or trial is authorized.

## Q1: Scope of #202

**Question:** Should #202 keep targeted discovery and move runner savings
and pending-run replacement to a separate SDD issue? (F1, HIGH, FR-008, SC-005)

Why it matters: F1 reappeared after remediation. The [recorded traces](research.md#pass-5-scheduling-comparison)
predict **3 → 3** starts on the eligible `copilot/*` example even if admission
is safe, and **4 → 4** on ineligible `main`. No push arrives while a job is
pending. The baseline already replaces pending work. Live records do not
demonstrate a saving. T010 cannot justify proceeding to T011 or a live trial.

**Recommended:** Option A: split the work for replanning. Targeted discovery
can reduce reads independently. Non-replacing queues protect distinct
signals but can start more jobs during bursts.

See the [proposed scope](plan.md#summary). Report the cost; do not mark
SC-005 satisfied.

| Option | Description |
| --- | --- |
| A | Split. Reopen spec and clarification, then revise plan and tasks for one non-replacing route without the caller. Keep exact head/base discovery, full reconciliation, freshness, notices, active writers, recovery and cost reporting in #202. Defer the allocation target and optimization to a separate issue. |
| B | Keep FR-008 and SC-005 together in #202. Hold implementation until a GitHub-native scheduling rule can avoid a specific baseline start on a recorded eligible workload without reducing coverage or adding infrastructure or credentials. |
| Short | Provide another resolution (10 words or fewer). |

Comment `@copilot Q1: A` or `@copilot Q1: B` on PR #211. Neither choice
approves implementation or activation. Fresh analysis and explicit
implementation approval are still required.
