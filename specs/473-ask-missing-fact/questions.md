---
feature: 473-ask-missing-fact
gate: analyze
round: 1
status: open
presentation_id: P473a
---

# Question: approval

Design revision: `9e976b503cf6254eec99061ce1c1dae84e3baccf`.

## Q1: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: implementation starts automatically once you approve.

Approving also confirms what analyze settled by its one recommended fix:

- `option select` refuses a condition that leads to no other technology. The helper never reinterprets a stored condition, so no decision becomes final by mistake.
- An open question that is only linked to a decision becomes a check before the acceptance. The acceptance still waits for it.
- A thin project, which has only a direction in words, keeps the order of its questions.
- A direction goes away only if it's marked "Provisional, no decision yet". Other text of people stays.
- `facts.md` of `claims-check` names the approved model, because without a name nobody can look up whether it's offered.

| Option | Description |
| --- | --- |
| A | Approve: start implementation (recommended) |
| B | Request changes (describe them) |

**How to answer:** comment on the pull request, for example `@copilot P473a Q1: A`.
