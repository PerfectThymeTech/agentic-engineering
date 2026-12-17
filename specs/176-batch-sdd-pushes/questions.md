---
feature: 176-batch-sdd-pushes
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply in one comment on [PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221)
starting with `@copilot`, or answer in a live session. Use an option letter
for each question. `yes` or `recommended` accepts that recommendation.
For example, to accept all five: `@copilot Q1: A, Q2: A, Q3: A, Q4: A, Q5: A`.
These answers clarify the specification; they do not approve implementation.

## Q1: Time at risk

**Question:** When should the ten-minute publication clock start if the first task takes longer than ten minutes to finish? (FR-002)

Why it matters: An unfinished task has no tested commit to push.

**Recommended:** Option A - Start at the first unpublished task commit. This bounds the delay for completed work without publishing unfinished changes.

| Option | Description |
| --- | --- |
| A | Start at the first unpushed task commit. Report unfinished work separately from the replay bound. |
| B | Start at the first edit. If a tested checkpoint cannot be reached in time, stop before crossing the limit and request a smaller unit of work. |

## Q2: Continuations per approval

**Question:** How many automatic restarts should one approval allow if every session makes verified progress? (FR-005)

Why it matters: The limit controls how much unattended work can run before a maintainer must intervene.

**Recommended:** Option A - Allow up to 16 automatic restarts. This permits a ninth productive restart while keeping the maximum predictable even if new follow-ups appear.

| Option | Description |
| --- | --- |
| A | Allow 16 per approval, independent of task count. |
| B | Allow one per originally approved task plus five for convergence, capped at 24 total. Freeze the allowance at approval. |
| Short | Give another finite limit above eight in five words or fewer. |

## Q3: Capacity evidence

**Question:** What should prove that another session is affordable when live spending or context readings are unavailable? (FR-005)

Why it matters: Requiring readings that a session cannot provide could prevent otherwise productive work.

**Recommended:** Option A - Accept explicit, conservative limits agreed at approval as a fallback. Stop if any required capacity cannot be bounded or is exhausted.

| Option | Description |
| --- | --- |
| A | Use live readings when available; otherwise require an approved upper bound per session and enough remaining allowance to cover it. |
| B | Require current readings for time, context and cost every time; stop if any is missing. |

## Q4: Verified convergence

**Question:** Without a newly completed task, which result of checking the work against the specification should permit another automatic session? (FR-006)

Why it matters: Repeatedly reporting the same gap must not keep the agent running.

**Recommended:** Option A - Require evidence that a previously open gap closed. A new pass number or a longer task list alone proves no improvement.

| Option | Description |
| --- | --- |
| A | Require a newly verified reduction in unresolved gaps, supported by a changed check result. |
| B | Also count the first reproducible failure for a distinct in-scope gap with a new follow-up task, once per gap per approval. |

## Q5: Status at a glance

**Question:** How should the existing pull request status group progress, replay risk, budget, stop reason and next actor? (FR-009)

Why it matters: A maintainer reading on a phone needs to distinguish confirmed work from work that might need repeating.

**Recommended:** Option A - Keep recovery information and the next action visible together without expanding the gate details.

| Option | Description |
| --- | --- |
| A | Show last published task, remaining work and replay bound together, followed by budget, stop reason and next actor in the summary. |
| B | Lead with stop reason and next actor in the summary; put the last published task, remaining work, replay bound and budget together in the gate details. |
