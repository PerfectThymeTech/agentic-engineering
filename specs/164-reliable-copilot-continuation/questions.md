---
feature: 164-reliable-copilot-continuation
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer in the live session. `yes` or `recommended` accepts option A.

## Q1: Wait limit

**Question:** How long should automatic continuation keep checking a recorded pause for the current session to finish? (FR-006)

Why it matters: Longer waits cover slower shutdowns but can cost extra
runner minutes in private repositories.

**Recommended:** Option A - Five minutes covers both observed gaps (up to
146 seconds) with room to spare. Stop early on completion or loss of
eligibility. After timeout, leave recovery to normal checks or a manual resume.

| Option | Description |
| --- | --- |
| A | Five minutes per handoff |
| B | Ten minutes for more margin on slow sessions |
| C | Three minutes to minimize cost with less margin |
| Short | Another limit in five words or fewer |
