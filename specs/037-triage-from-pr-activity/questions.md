---
feature: 037-triage-from-pr-activity
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B, Q2: yes, Q3: 15 minutes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: Triggering events for a fresh Copilot review

**Question:** When Copilot posts a review and GitHub holds its own runs, which activity should start the check: only the events listed in the issue (push, person's comment or review, `ready_for_review`, check or workflow completion on the head commit), or should it also include other pull request events such as label changes? (FR-001)

Why it matters: This sets how many sweep runs start, and whether a review with no other activity is caught within 5 minutes.

**Recommended:** Option A: The listed events cover the Copilot code review's own check/workflow completion, so a review is caught without extra noise from label events (which triage itself adds).

| Option | Description |
| --- | --- |
| A | Only the events listed in the issue |
| B | The listed events plus label changes on the pull request |
| Short | Provide a different short answer (<=5 words) |

## Q2: Scope of an event-triggered check

**Question:** Should an event-triggered sweep check only the pull request(s) the event concerns, or every open pull request as the schedule does? (FR-002)

Why it matters: Checking one pull request is cheapest and limits side effects; checking all is simpler but costs more API calls per event.

**Recommended:** Option A: Check only the pull request(s) named by the event (for a head-commit event, those whose head matches), and leave the full check to the schedule.

| Option | Description |
| --- | --- |
| A | Only the pull request(s) the event concerns |
| B | Every open pull request on every event |
| Short | Provide a different short answer (<=5 words) |

## Q3: Handling bursts and the 5-minute target

**Question:** When events for the same pull request arrive while a sweep is running, should later events queue behind the running sweep (so the last one still checks), or be dropped as redundant? (FR-003, SC-002)

Why it matters: Dropping could miss a review that arrived mid-sweep; queuing everything adds runs, though dispatch dedupe prevents duplicate triage.

**Recommended:** Option A: Queue at most one pending sweep per pull request behind the running one; the existing dispatch dedupe prevents a second triage.

| Option | Description |
| --- | --- |
| A | Keep one pending sweep per pull request, never cancel a running one |
| B | Cancel older runs; only the newest event is checked |
| Short | Provide a different short answer (<=5 words) |
