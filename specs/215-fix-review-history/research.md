# Review history investigation — #215

## Observed versus inferred

Both [triage](https://github.com/PerfectThymeTech/allegro/actions/runs/50030279406/job/154225964302)
and [gates](https://github.com/PerfectThymeTech/allegro/actions/runs/50030279359/job/154225960984)
were PR runs created at 10:20:42 UTC on 2026-12-17 for head `63262491`
(base `97e30144`). The reads were **not simultaneous**.

| Reader | Evidence at the call site | Events / locks actually seen | Result |
| --- | --- | --- | --- |
| Triage pre-check | Compiled PR workflow; result at 10:21:22 UTC | unknown / unknown | 0 need triage |
| Gates | Extracted harness; count step 10:21:41–47 UTC | unknown / unknown | 5 blocking, 0 escalated |

The consumer's base and head counter blobs both match v1.6.0
(`e4caccc6`); the head's compiled triage workflow (`58e68c14`) differs
from the release (`b7b005f3`). A matching PR head is not proof of matching
runtime code or history. The counts in the replay below are **not** counts
measured in those jobs. Other gates also blocked the hosted PR.

## Offline comparison

Used the v1.6.0 counter and the release pre-check through the existing
`TriageWorkflowTest.precheck` Node adapter. The release and local pre-check
blocks agree. The fixture is synthetic, not an export of Allegro history:

- 35 resolved threads, each with a review, an eligible `triage: apply`
  and a trusted application reply. Same eligible writer throughout.
- 741 ordered events in pages of 100. Use one-second steps; place 24
  earlier lock acquisitions at multiples of 24 through 576 and the four
  reported late ones at **615, 655, 702, 721** (one-based). Other events
  do not affect decisions. Assign 30 threads to lock 24 and the last five
  to the four late locks with multiplicities 2, 1, 1, 1. Place each decision
  one second before its lock and the reply one second after.
- Supply the pages to `fetch_timeline`, enrich the fixed threads with
  `with_group_history` and compare `review_thread_counts` and
  `awaited_decision` with the workflow pre-check on the same visible locks.

| Events | Locks | Gates blocking / escalated | Awaited | Pre-check pending |
| ---: | ---: | ---: | ---: | ---: |
| 600 | 24 | 5 / 0 | 5 | 5 |
| 614 | 24 | 5 / 0 | 5 | 5 |
| 615 | 25 | 3 / 0 | 3 | 3 |
| 655 | 26 | 2 / 0 | 2 | 2 |
| 700 | 26 | 2 / 0 | 2 | 2 |
| 702 | 27 | 1 / 0 | 1 | 1 |
| 721 | 28 | 0 / 0 | 0 | 0 |
| 741 | 28 | 0 / 0 | 0 | 0 |
| 741 + one later inline instruction | 28 | 1 / 0 | 1 | 1 |

The first difference that changes the 600-event result is lock 615.
With only 600 events the latest visible start before each late reply is
576, so five already handled decisions appear newer than their round.
Giving gates that prefix and triage the full history yields 5 versus 0.
Identical lock lists do **not** reproduce a disagreement here.

The first structural difference is how the readers obtain those lists.
The [release counter](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/tooling/ci/triage_sweep.py#L1081-L1093)
reads a paginated issue timeline before fetching threads. The
[pre-check](https://github.com/PerfectThymeTech/agentic-engineering/blob/v1.6.0/.github/workflows/sdd-review-triage.md#L95-L120)
takes the last 100 label additions with the first thread page. Neither a
successful read nor the presence of pagination establishes equivalent
coverage. No evidence establishes a six-page cutoff in the hosted job.

## Independent failure at the label boundary

Keep 741 events and 28 locks. For one thread assigned to lock 24, move
the decision to second 25, before the trusted reply at 26. It was not
acknowledged by that round. Replace neutral events after the first lock
with unrelated label additions. Model the pre-check query by selecting
the last 100 additions **before** filtering for locks.

| Label additions | Gates locks / pending | Pre-check locks / pending | Pre-check given all locks |
| ---: | ---: | ---: | ---: |
| 100 | 28 / 1 | 28 / 1 | 1 pending |
| 101 | 28 / 1 | 27 / 0 | 1 pending |

At 101 the first lock drops out. With no visible start before the reply,
the pre-check uses reply time, hiding the instruction. This demonstrates
a real visibility defect on the same underlying history; it does not
establish that this window caused the five hosted blockers.

## Coordination

PR #185 also changes the gate workflow, triage pre-check, sweep and
decision helpers. Recheck its current state before editing those paths;
preserve finding accountability and isolate the decision-history fix.
The first implementation task must fail on today's handling of incomplete
evidence, not just assert the already passing full-history totals.

## Decision after clarification

**Decision:** Use the existing REST issue timeline and a separately
paginated GraphQL label history as independent observations of the same
round starts. Compare the latest applicable start for each decisive reply
or escalation, not the number of objects. Only seek corroboration when
moving that boundary could change a resolved thread's disposition.

**Rationale:** The release comparison above separates a visibility defect
from a policy difference. The current pre-check and snapshot both use
`last: 100`; `fetch_timeline` already uses `gh_pages`. The snapshot and
pre-check also treat failed permission reads as denial, unlike
`permission_checker`. Preserve known denials, but surface uncertainty if
the author could decide the result. The two views share GitHub as an
upstream: agreement cannot rule out a common upstream omission.

**Alternatives considered:** A repeated request to the same endpoint is
not independent. A persisted cross-job snapshot can go stale as replies
arrive, and comparing totals cannot detect different locks at equal counts.
Use the same decision examples in each runtime instead of executing
PR-supplied policy in the pre-check.
