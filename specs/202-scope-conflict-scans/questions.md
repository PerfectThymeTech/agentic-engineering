---
feature: 202-scope-conflict-scans
gate: analyze
round: 5
status: answered
---

# Answered questions: analyze round 5

[@marvinbuss chose A/A](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7803725313):
retain the provisional boundary and plan a reversible pre-merge trial.
Neither implementation nor activation was authorized.

## Q1: Fewer starts than the original queue

**Question:** How should T010 address the tie with the original conflict
queue before T011 changes workflows? (F1, HIGH, FR-008, SC-005)

Why it matters: `d071f5d` already replaces a pending conflict job. For one
eligible non-default ref there is no freshness job to hold the caller open.
With the [recorded pushes](research.md#pass-4-replay-inputs) at 0/98/160 s
and the existing replay's available runner and 20 s jobs, both policies
start **three** jobs. Even a burst during one active job can leave just one
pending job under both policies. This is model reasoning, not a live result.
Comparing against the PR's `queue: max` instead would change the baseline.

**Recommended:** Option A: revisit scheduling before implementation. Keep
the bounded admission rule and require a concrete reason the candidate
avoids a start the baseline cannot avoid under the same conditions.

| Option | Description |
| --- | --- |
| A | Reopen the queue design in `plan.md` and T010–T011; retain both recorded traces, exact coverage and the native-only constraints. |
| B | Supply another actual eligible push series and the observed scheduling difference to test in T010, in addition to both existing traces. Keep the stop on no savings. |
| Short | Provide another resolution (10 words or fewer). |

## Q2: Evidence of identical runner availability

**Question:** How can T014 verify identical runner availability for the
[isolated pre-merge trial](quickstart.md#pre-merge-trial)? (E1, HIGH, SC-005)

Why it matters: The evidence gap reappeared after remediation. The trial
now controls admission, workload and rollback, but GitHub run/job records
show assignments, not when unused runners were available. Equal labels,
drained queues and equal push intervals cannot establish that independently.
No existing isolated test environment with those records is confirmed.

**Recommended:** Option A if an independent source exists; otherwise choose
B. Do not authorize a trial or provide credentials in the answer.

| Option | Description |
| --- | --- |
| A | Identify an existing isolated GitHub test environment and the independent capacity records to compare in T010 and T014. |
| B | No such source is available. Return the measurement design to planning; keep replacement off and SC-005 unmet. |
| Short | Provide another resolution (10 words or fewer). |

[@marvinbuss answered Q1 A, Q2 B](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7804114347):
revisit scheduling, use identical modeled conditions for recorded traces
and report live measurements separately. Propose a split if savings cannot
be demonstrated. No split, implementation or activation was approved.
