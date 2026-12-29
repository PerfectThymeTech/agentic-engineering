---
feature: 430-save-with-one-zip
gate: clarify
round: 1
status: answered
presentation_id: P430a
---

# Open questions: clarify round 1

Presentation ID: **P430a**. Answer both in one pull request comment, for
example: `P430a Q1: A, Q2: A`. `Q1: recommended` works too.

```json
{"gate": "clarify", "presentation_id": "P430a", "ready_ids": ["Q1", "Q2"], "prior_ids": []}
```

## Q1: Message before the save

**Question:** How does the person learn what happens before a save with one zip?

Why it matters: Cowork's own dialog doesn't show the target folder, and nobody expects the step on the PC.

**Recommended:** Option A: it needs no extra answer, and Cowork's confirmation follows directly.

| Option | Description |
| --- | --- |
| A | One short text message in the chat, as in the [plan](plan.md#message-before-the-save), without a mockup |
| B | A question with its own dialog before Cowork's confirmation, so two dialogs |

Depends on: none. Covers: [AC-002](spec.md#acceptance-criteria).

## Q2: Diagram

**Question:** Does the plan need a diagram?

Why it matters: a diagram must be kept current with the texts.

**Recommended:** Option A: the way has two steps, and the message already names them.

| Option | Description |
| --- | --- |
| A | No diagram |
| B | A flow diagram of both saves in the plan |

Depends on: none. Covers: [AC-002](spec.md#acceptance-criteria), [AC-004](spec.md#acceptance-criteria).
