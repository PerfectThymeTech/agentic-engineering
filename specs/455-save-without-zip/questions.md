---
feature: 455-save-without-zip
gate: clarify
round: 1
status: answered
presentation_id: P455a
---

# Questions: clarify round 1

Answered: Q1: A, Q2: A, Q3: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/459#issuecomment-8185030154)), decided by the
coordinating agent under @marvinbuss's standing approval of 2026-12-26 for
plans with a clear recommendation.

Presentation ID: **P455a**. Answer all in one pull request comment, for
example: `P455a Q1: A, Q2: A, Q3: A`. `Q1: recommended` works too.

```json
{"gate": "clarify", "presentation_id": "P455a", "ready_ids": ["Q1", "Q2", "Q3"], "prior_ids": []}
```

## Q1: Number of files in the card

**Question:** What does the last question card of a cycle say about the upload?

Why it matters: the files are fixed only after the last review, and normally no question follows it.

**Recommended:** Option A: no extra click. The prompt lists the files, and the person needs the folder.

| Option | Description |
| --- | --- |
| A | The cards of the cycle name the full target folder, without a number. A new project names both |
| B | One more card directly before every upload names the exact number and the folder |

Depends on: none. Covers: [AC-003](spec.md#acceptance-criteria).

## Q2: Evidence file on the PC

**Question:** How does the evidence file about sync and access come about on the PC?

Why it matters: today the person or Cowork writes it by hand, and the live run needed 15 to 20 lines for it.

**Recommended:** Option A: short, tested, and only the person at the terminal can answer.

| Option | Description |
| --- | --- |
| A | A new command, `confirm-access`, asks in the terminal and writes the file after Yes |
| B | The printed block contains the PowerShell code that writes the file |
| C | As today: the guide describes the file, and the block stays incomplete |

Depends on: none. Covers: [AC-007](spec.md#acceptance-criteria).

## Q3: Where the PC path is stored

**Question:** Where is the PC path of the project stored?

Why it matters: a shared project is read by several people, and their paths differ.

**Recommended:** Option A: it is asked once and usually fits everybody who syncs the same library.

| Option | Description |
| --- | --- |
| A | In the existing field `locations.localPath`, with `%USERPROFILE%` instead of the profile name |
| B | As A, but not for shared projects; there it is asked in every cycle |

Depends on: none. Covers: [AC-008](spec.md#acceptance-criteria).
