---
feature: 472-single-prompt-test-agent
gate: clarify
round: 1
status: answered
presentation_id: P472a
---

# Open questions: clarify round 1

Presentation ID: **P472a**. Answer all in one pull request comment, for
example: `P472a Q1: A, Q2: A, Q3: A`. `Q1: recommended` works too.

```json
{"gate": "clarify", "presentation_id": "P472a", "ready_ids": ["Q1", "Q2", "Q3"], "prior_ids": []}
```

## Q1: Reviews after a new source

**Question:** How many reviews does a cycle get after a person approves a new source?

Why it matters: The limit should stop endless loops, but a review with findings needs at least one more to check the corrections.

**Recommended:** Option A: the same rule every time, and each extension needs a person's approval.

| Option | Description |
| --- | --- |
| A | Three after the newest source, as at the start of a cycle |
| B | One more. Findings of this review go straight into the next meeting |

Depends on: none. Covers: [AC-005](spec.md#acceptance-criteria).

## Q2: What counts as new

**Question:** Which new information allows further reviews?

Why it matters: Without a clear line, the limit has no effect.

**Recommended:** Option A: a note, transcript or file is new information. Public documentation is looked up by Cowork itself, and answers often react to findings.

| Option | Description |
| --- | --- |
| A | Only a source that a person approved, except public documentation |
| B | Also every answer that a person gives in the chat after the last review |

Depends on: none. Covers: [AC-005](spec.md#acceptance-criteria).

## Q3: Existing test projects

**Question:** What happens to real names that are already in test projects?

Why it matters: They stay in saved cycles, and a lock under such a name isn't released by "Test agent".

**Recommended:** Option A: saved cycles don't change, and test projects can simply be deleted.

| Option | Description |
| --- | --- |
| A | Old entries stay; only new ones say "Test agent". An old lock counts as another person's |
| B | A command replaces the names in all saved files |

Depends on: none. Covers: [AC-001](spec.md#acceptance-criteria).
