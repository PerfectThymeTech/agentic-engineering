---
feature: 274-preserve-discovery-answers
gate: analyze
round: 3
status: open
---

# Open questions: analyze round 3

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: A`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known
risk.

This pass covers the design revision for review finding E5020900844
(plan decision 9, tasks T021 to T023). The spec is unchanged: FR-004 already
says scripted responses are proposals that stay open until a person confirms.
Approval to implement is asked separately once these are answered.

## Q1: How the person reaches the same CP6 card

**Question:** After a scripted CP6 response, how should a person answer the same card? (A1, MEDIUM, plan decision 9)

Why it matters: You asked for the same card with no manual reopen. Each
option keeps the card and the finding open, but they differ in what blocks
other cards and in whether the person sees the card before answering.

**Recommended:** Option A: The person sees the exact card they answer, other
cards are not blocked, and a new review replaces the old card through the
existing rule. This is what plan decision 9 and T021 describe now.

| Option | Description |
| --- | --- |
| A | The card becomes `unknown-verify` with the proposal. `question ask` shows the same card (same ID and digest, no reopen), then the person answers it. |
| B | The card stays `asked`, and the person answers it next with no other step. Every other card waits until the person answers or skips it. T021 adds a rule that replaces the card if a new review makes it stale. |
| C | The card becomes `unknown-verify`, and the person can answer it right away without it being shown again, while its finding and review are current. |
| Short | Your own resolution (10 words or fewer) |

## Q2: Where a scripted CP6 proposal is shown

**Question:** Should a scripted CP6 proposal appear in the brief's proposals section? (A2, MEDIUM, FR-001 and FR-004)

Why it matters: FR-004 says the brief shows scripted responses as labelled
proposals. FR-001 says approval responses are not technical answers and stay
where they are. A CP6 card is an approval, so the two requirements point in
different directions for this case only.

**Recommended:** Option A: It matches FR-001 and T002 (approval responses stay
out of the brief), needs no spec change, and the proposal stays visible
where CP6 is handled.

| Option | Description |
| --- | --- |
| A | Keep it out of the brief. It shows on the card, as a pending gate in `question summary`, and in `scriptedRoutes` for a choice 2, until a person answers. Plan decision 9 cites FR-001 for this. |
| B | Also list it under the brief's proposals, labelled as a CP6 test response. This changes `spec.md` (FR-004) and reopens clarify and every later gate. |
| Short | Your own resolution (10 words or fewer) |
