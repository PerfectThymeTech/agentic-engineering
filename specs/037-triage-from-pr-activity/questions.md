---
feature: 037-triage-from-pr-activity
gate: analyze
round: 2
status: answered
---

# Open questions: analyze round 2

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B, Q2: yes, Q3: 15 minutes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: A person's review is no longer a direct trigger

**Question:** The issue's acceptance criteria list "a person's comment or review" as activity that starts the check, but dropping the review triggers (analyze round 1, Q2) leaves a review with no inline or conversation comment and no later check without a trigger; is it acceptable that only comments, pushes, `ready_for_review`, and check or workflow completions start the check, with the schedule as fallback? (FR-001, spec acceptance scenario 1, MEDIUM)

Why it matters: The acceptance wording and the implemented triggers should agree, so a reviewer isn't surprised by a gap.

**Recommended:** Option A: Accept the gap and word the spec and docs as "a person's comment" (a review's own comments are covered by the check that follows), since the review triggers would run from the branch's workflow file.

| Option | Description |
| --- | --- |
| A | Accept; update the spec and docs wording to match the triggers |
| B | Restore `pull_request_review` as a trigger and accept running the branch's workflow file |
| Short | Provide a different short answer (<=5 words) |
