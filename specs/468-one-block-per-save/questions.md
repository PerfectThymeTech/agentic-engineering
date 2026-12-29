---
feature: 468-one-block-per-save
gate: clarify
round: 1
status: answered
presentation_id: P468a
---

# Questions: clarify round 1

Answered: Q1: A, Q2: A, Q3: A.

Presentation ID: **P468a**. Answer all in one pull request comment, for
example: `P468a Q1: A, Q2: A, Q3: A`. `Q1: recommended` works too.

```json
{"gate": "clarify", "presentation_id": "P468a", "ready_ids": ["Q1", "Q2", "Q3"], "prior_ids": []}
```

## Q1: After No

**Question:** What happens to the private working copy and the lock when the person answers No to the final confirmation?

Why it matters: Cowork then usually corrects the cycle and uploads it again, and others may want to work in the project.

**Recommended:** Option A: nothing blocks the next step, and nothing is lost, because the upload stays.

| Option | Description |
| --- | --- |
| A | The working copy that this run imported is removed and the lock released. A working copy from an earlier run stays, because it may contain the person's own changes |
| B | Both always stay. The same upload continues, but a corrected one first needs another command |

Depends on: none. Covers: [AC-003](spec.md#acceptance-criteria).

## Q2: How Cowork checks the line

**Question:** How does Cowork know whether the copied line fits its upload?

Why it matters: Cowork continues from this line, and it must notice a mistyped or an old one.

**Recommended:** Option A: no further call, and it also works later in the chat when the prepared folder is gone. Cowork knows the expected line in advance and is told not to show it; before it relies on the save, it reads the project.

| Option | Description |
| --- | --- |
| A | The helper returns the expected line together with the block. Cowork compares both texts |
| B | A new helper command checks the copied line. Cowork doesn't know the value before, but needs the prepared folder and one more call |

Depends on: none. Covers: [AC-005](spec.md#acceptance-criteria).

## Q3: Proof of an own interrupted run

**Question:** How does the helper recognize that a lock without a working copy comes from an interrupted run of the same person on the same PC?

Why it matters: the shared lock names person and cycle, but no computer. A wrong guess would release a lock that still counts.

**Recommended:** Option A: exact, and nothing about the PC gets into the shared project.

| Option | Description |
| --- | --- |
| A | A small private marker beside the working copy, written before the lock is taken. It has to match the lock's ID, project and path. Without it, everything stays as strict as today |
| B | The lock also stores the name of the computer |
| C | The person is asked in the terminal whether the lock is their own |

Depends on: none. Covers: [AC-007 and AC-008](spec.md#acceptance-criteria).
