---
feature: 181-escalate-stalled-findings
gate: clarify
round: 1
status: open
presentation_id: P7K4M
---

# Open questions: clarify round 1

**Presentation `P7K4M`** — Answer any or all five in one comment on
[PR #249](https://github.com/PerfectThymeTech/agentic-engineering/pull/249).
For example, to select all recommendations:
`@copilot P7K4M Q1: A, Q2: A, Q3: A, Q4: A, Q5: A`.
Use a letter, `recommended` or a short alternative (up to five words)
per named question. Omitted choices remain open.

## Ready

## Q1: Aggregate ceiling

**Question:** How much automatic triage work should one PR allow across all revisions? (FR-005)

Why it matters: A limit on repairs alone leaves reviews that produce no fix uncounted.

**Recommended:** Option A — 30 finding evaluations. This accommodates one full batch of 30 independent threads while counting work even when no fix results.

| Option | Description |
| --- | --- |
| A | 30 distinct automatic finding evaluations, including retries. |
| B | 15 distinct automatic finding evaluations, including retries. |
| C | 30 substantive automatic repair attempts; evaluation alone is free. |
| Short | Other limit and unit (up to five words). |

Depends on: none. Covers: [FR-005, FR-006](spec.md#functional-requirements).
An evaluation means assessing one finding for automatic action, not reading
another copy of the same report. Stop new automatic work at the ceiling
and surface remaining items. Existing workflow limits and explicit
maintainer decisions still apply.

## Q2: Unsuccessful correction

**Question:** Should a distinct fix that fails a relevant check before it is pushed count toward the three attempts? (FR-003)

Why it matters: Counting only pushed fixes could allow repeated unsuccessful work.

**Recommended:** Option A — count a documented failure even without a push.

| Option | Description |
| --- | --- |
| A | Yes, if trusted history records the correction and failed check. |
| B | No, count only published corrections shown to have failed. |

Depends on: none. Covers: [FR-003, FR-004](spec.md#functional-requirements).
Both options count a pushed correction shown not to fix the defect.
Running the same check again is not a new correction. Missing proof
remains an immediate stop, not a failed check.

## Q3: Decision list layout

**Question:** What should maintainers see first in Review decisions after an update? (FR-007)

Why it matters: Maintainers need to distinguish new requests from outstanding work at a glance.

**Recommended:** Option A — show changes first, then the full list, as proposed in #181.

| Option | Description |
| --- | --- |
| A | A short change summary above one current list with reasons and next actors. |
| B | One list grouped by next actor with changes marked on rows; summary in the notice only. |

Depends on: none. Covers: [FR-007, FR-008](spec.md#functional-requirements).
Both retain individual thread links, inline fallback and the per-thread
audit. This choice changes reading order, not who can decide.

## Q4: Explicit reminder

**Question:** When may an unchanged pending decision prompt another notice? (FR-008)

Why it matters: Repeated reminders can bury requests that really changed.

**Recommended:** Option A — allow one deliberate follow-up without periodic nudges.

| Option | Description |
| --- | --- |
| A | Once per unchanged decision, only on an explicit reminder request by an authorized maintainer. |
| B | Never; keep unchanged items in the index only. |

Depends on: none. Covers: [FR-008](spec.md#functional-requirements).
New or materially changed decisions can notify independently. Duplicate
events, reruns and pushes are not explicit reminders.

## Q5: Cross-thread identity

**Question:** When may a different thread inherit a finding’s repair history? (FR-002)

Why it matters: A mistaken match can stop a new fix or give a stalled one another three tries.

**Recommended:** Option A — require a trusted link or independent proof, so a rename need not force human intervention.

| Option | Description |
| --- | --- |
| A | A trusted shared finding reference or independent proof of the same failure and requirement. |
| B | Only a trusted shared finding reference; ask about other plausible matches. |

Depends on: none. Covers: [FR-002, FR-003](spec.md#functional-requirements).
For different reports, similar prose alone is insufficient. Escalate
uncertain matches. Never transfer a human decision to another thread.

## Blocked

None.

## Settled

None. The [issue comment](https://github.com/PerfectThymeTech/agentic-engineering/issues/181#issuecomment-7778901104)
separates guidance from escalation policy; it does not select these options.

## Frozen presentation

All choices above share this feature, gate and revision. Each has no
prerequisites, findings or prior answer evidence. The headings name the
decisions; the options and recommendations above are the original choices.

```json
{
  "presentation": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","ready_ids":["Q1","Q2","Q3","Q4","Q5"],"prior_ids":[]},
  "presented": {
    "Q1": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","status":"ready"},
    "Q2": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","status":"ready"},
    "Q3": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","status":"ready"},
    "Q4": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","status":"ready"},
    "Q5": {"gate":"clarify","revision":"46d7c4bcdd7df622f4c71607b4fca29239ab4227","presentation_id":"P7K4M","status":"ready"}
  }
}
```
