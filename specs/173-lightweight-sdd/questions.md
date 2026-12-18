---
feature: 173-lightweight-sdd
gate: analyze
round: 3
status: answered
presentation_id: P173c
revision: 50907f4da92d879a9adacc9f374be1a887254705
---

# Analysis pass 3 · P173c

Reply on [PR #237](https://github.com/PerfectThymeTech/agentic-engineering/pull/237)
with `@copilot P173c Q7: A` or substitute your choice. This is a design
decision, not implementation approval.

**Answer:** [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7840321081):
bind final ledger proof to the checked snapshot and verify it for all tracks.
Implementation approval remains separate.

### Analysis scan

```json
{"revision":"50907f4da92d879a9adacc9f374be1a887254705","pass":3,"finding_ids":["C2"]}
```

## Ready

## Q7: Fresh evidence after convergence

**Question:** How should a later code change invalidate completion for a scoped non-repair? (C2, HIGH)

Why it matters: A feature with an explicit scope can change after convergence.
T009 directs the agent to reassess, but a merge check can still accept the
earlier result if the agent never reruns. The [maintainer's direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838082594)
already requires this PR to reassess and reconverge after its fixes.

**Recommended:** Option A. Use the existing ledger and apply the same rule
locally and in CI.

| Option | Description |
| --- | --- |
| A | Bind final ledger proof to the checked snapshot and verify it for all tracks. |
| B | Require independently verified check evidence for the exact revision for scoped non-repairs. |
| Short | Another resolution in ten words or fewer. |

Depends on: none. Covers: [FR-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/50907f4da92d879a9adacc9f374be1a887254705/specs/173-lightweight-sdd/spec.md#L173), [US3 scenario 6](https://github.com/PerfectThymeTech/agentic-engineering/blob/50907f4da92d879a9adacc9f374be1a887254705/specs/173-lightweight-sdd/spec.md#L125-L127) and SC-003.

**C2 · HIGH · [tasks.md:102–108](https://github.com/PerfectThymeTech/agentic-engineering/blob/50907f4da92d879a9adacc9f374be1a887254705/specs/173-lightweight-sdd/tasks.md#L102-L108)**:
The final reassessment instructions cover this PR but no task enforces
fresh completion evidence for scoped non-repairs after later code changes.
See [E4976764518](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#discussion_r4976764518).
Update the evidence contract and add a test-first task covering a changed
snapshot, refreshed proof and unrelated queue entries in source and installed
checks. Neither option permits stale proof.

### Frozen presentation

```json
{"gate":"analyze","revision":"50907f4da92d879a9adacc9f374be1a887254705","presentation_id":"P173c","ready_ids":["Q7"],"prior_ids":["P173a","P173b"]}
```

No blocked choices or accepted risks. [Q6](https://github.com/PerfectThymeTech/agentic-engineering/blob/9e7e63e0602092ec517937083bc37afc54365681/specs/173-lightweight-sdd/questions.md)
applied only to the earlier design and is superseded.
