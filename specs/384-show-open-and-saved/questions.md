---
feature: 384-show-open-and-saved
gate: clarify
round: 1
status: answered
presentation_id: P384a
---

# Questions: clarify round 1

Answered: Q1: A, Q2: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/388#issuecomment-8128652627)), chosen by the Copilot app under
@marvinbuss's standing instruction.

**P384a**: answer both in one pull request comment, for example
`@copilot P384a Q1: A, Q2: yes`. This is not the implementation approval.

```json
{"presentation": {"gate": "clarify", "revision": "ea698ca4854233cc554c749ba50513900d4feba5", "presentation_id": "P384a", "ready_ids": ["Q1", "Q2"], "prior_ids": []}}
```

## Ready

- None.

## Blocked

- None.

## Settled

## Q1: Where the person reads the context of a choice

**Question:** Where should the reason, the known facts, the sources, the
explanation and the open gaps appear? (AC-001, AC-002, AC-004)

Why it matters: in the live test, Cowork's dialog showed only the question,
the option names and their descriptions. The field for further text stayed
invisible, and the written rule to post that text before the dialog was mostly
not followed.

**Recommended:** Option A: it puts the text where the dialog showed text in
every captured case, and doesn't depend on the model.

| Option | Description |
| --- | --- |
| A | In the question field itself, in this order: question, explanation (after **Explain**), why it matters, what is known, sources. For Stop or Continue: question, open points, save state. The short heading, the options and their order stay. The dialog gets longer, and Cowork repeats the longer text after the answer |
| B | Only in the `message` field. Dialogs stay short, but the live test showed that nobody sees that field |
| C | Only as a chat message before the dialog, with a stricter rule. Dialogs stay short, but the live test showed that the rule isn't followed reliably |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: AC-001, AC-002, AC-004.
Scope, premises and consequences: all registered questions and the Stop or
Continue dialog. How Cowork lays out a longer question isn't tested yet; the
live retest checks it. No approval rule changes.

## Q2: Diagram

**Question:** Is a diagram needed for this change? (AC-001 to AC-010)

Why it matters: the rules ask for a diagram when a dialog changes, unless a
person says that none is needed.

**Recommended:** Option A: the dialogs change only in their text, and the plan
shows that text as an example.

| Option | Description |
| --- | --- |
| A | Not required |
| B | Required: a flow diagram of the question and Explain steps |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: AC-001 to AC-010.
Scope, premises and consequences: this change only; no new flow or stage.
