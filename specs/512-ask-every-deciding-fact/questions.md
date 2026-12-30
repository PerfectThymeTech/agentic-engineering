---
feature: 512-ask-every-deciding-fact
gate: analyze
round: 1
status: answered
presentation_id: P512a
---

# Question: approval

Answered: Q1: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/516#issuecomment-8219173055)). The
[ledger](gates.md) records who decided.

Design revision: `3f136852ec24b1aa51bec4a4fd3617578724a6bd`.

## Q1: Implementation approval, with the fixes for the HIGH findings

**Question:** Do you approve the spec, plan, and tasks for implementation, and confirm the fix for each of the nine HIGH findings from analyze?

Why it matters: implementation starts once you approve, and a person decides every HIGH finding.

1. A draft written by hand has to state the technologies of its round, too. Only saved cycles aren't checked.
2. A deciding fact without a question also keeps the round open, and the helper says to add one from the question bank.
3. The states of a fact have a fixed order and use the rules of #473 for "asked" and "answered".
4. A decision point says which technology it decides (`technology`). Only a final decision releases its facts.
5. The pages use the newest cycle whose round was about a technology, so the text stays after the save.
6. A fact that nobody was asked for is named with the role that likely knows it.
7. "No AI" is shown with the recorded reason and its source. The helper adds no reason of its own.
8. A provisional decision is followed by the open facts that its own text doesn't name.
9. A project whose saved round lacks the new fields is tested.

| Option | Description |
| --- | --- |
| A | Approve the design and confirm all nine fixes: start implementation (recommended) |
| B | Request changes (describe them) |
