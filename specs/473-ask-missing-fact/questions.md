---
feature: 473-ask-missing-fact
gate: analyze
round: 2
status: answered
presentation_id: P473b
---

# Question: HIGH findings and additions to the plan

Answered: Q1: A, Q2: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/475#issuecomment-8206146920)). The
[ledger](gates.md) records who decided.

Design revision: `ab9335be10844968322f1dc38259ea305211761c`.

## Q1: Fixes for the HIGH findings from analyze

**Question:** Do you confirm the fix for each of the 11 HIGH findings?

Why it matters: a person decides every HIGH finding. The first approval question
named only five points.

1. Stored conditions stay as they are. `option select` refuses a condition that leads to no other technology; the helper never reinterprets one.
2. An unconfirmed product fact after `Check before acceptance:` is a hint for the person who accepts and doesn't block.
3. A question counts as asked by its recorded round, not by its audience.
4. Continue works after a round that ended by itself.
5. Thin projects stay as they are.
6. Only a direction marked "Provisional, no decision yet" goes away.
7. The finding card gets its answers when it's bound to the review.
8. `evaluate` recognizes the missing fact by words from its answer, not by a code of the question bank.
9. No test computes which facts change the choice; the examples state it.
10. The new answers on the finding card have their own consequences.
11. `DQ-03` no longer demands a condition for a check before the acceptance.

| Option | Description |
| --- | --- |
| A | Confirm all 11 fixes (recommended) |
| B | Change some of them (describe which) |

## Q2: Additions to the plan

**Question:** Do you approve the additions to `plan.md` that the review fixes need?

Why it matters: the code follows the plan, so the plan has to say it, too.

- **Item 1:** a condition in words has the form "{fact} ({role} can know it)", and the route to another option repeats the fact. Stored ones without this form stay valid.
- **Item 3:** a check goes away once all questions that it names are answered. If the choice changed after an objection, the line says so instead of the old reasoning.
- **Item 4:** the direction stands between two comment lines, and only what stands between them goes away. Without them, only the line that starts with "Provisional, no decision yet" goes away.
- **Item 7:** `conditionMatches` in `expected.json` is a pattern for the awaited question. "Must be final" applies to the expected decisions only.

| Option | Description |
| --- | --- |
| A | Approve: go on with the implementation (recommended) |
| B | Request changes (describe them) |

# Earlier round

P473a is answered: Q1: A, implementation approval for the design at
`9e976b503cf6254eec99061ce1c1dae84e3baccf`
([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/475#issuecomment-8202711844),
[published question](https://github.com/PerfectThymeTech/agentic-engineering/blob/0918898e2b50335371c2b0f3d6eecb5c8bee96a0/specs/473-ask-missing-fact/questions.md)).
