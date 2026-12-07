---
feature: 037-triage-from-pr-activity
gate: analyze
round: 1
status: answered
---

# Open questions: analyze round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B, Q2: yes, Q3: 15 minutes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: Reaching the 5-minute target when no listed event follows a Copilot review

**Question:** How should we resolve that a Copilot review with no later push, person's comment, or check completion starts no event, so the 5-minute target (FR-002, SC-001) is met only if Copilot's own review also completes a `CI`/`SDD gates` run or a check? (A1, MEDIUM)

Why it matters: Without a triggering event, the schedule fallback (hours late) is the only path, so the headline outcome could still fail in that case.

**Recommended:** Option A: Accept the risk and document it. The `check_run` and `workflow_run` triggers cover most reviews, and `sdd:re-triage` stays as the immediate override; verify on a live review after merge.

| Option | Description |
| --- | --- |
| A | Accept the risk; document it in `docs/setup.md` and verify after merge |
| B | Add a task to confirm which event Copilot's review produces before implementing, and adjust triggers |
| Short | Provide a different short answer (<=5 words) |

## Q2: Workflow files taken from the pull request branch

**Question:** Should we keep the `pull_request_review` and `pull_request_review_comment` triggers, whose runs use the workflow file from the pull request branch with a write-scoped token, or drop them and rely on `issue_comment`, `pull_request_target`, `workflow_run`, and `check_run`, which run from the default branch? (FR-005, FR-008, MEDIUM)

Why it matters: A branch writer could edit the workflow file for those two triggers; a person with push access can already do that with any workflow, but the default-branch-only set avoids adding a path.

**Recommended:** Option B: Drop the two review triggers. A person's review also fires `check_run`/`workflow_run` activity or the next comment, and the default-branch-only set keeps the sweep's workflow file trustworthy.

| Option | Description |
| --- | --- |
| A | Keep both review triggers (the checkout is pinned to the default branch) |
| B | Drop them; use only triggers that run from the default branch |
| Short | Provide a different short answer (<=5 words) |

## Q3: Overlap between the scheduled sweep and an event sweep

**Question:** Should the scheduled sweep and event sweeps share one concurrency group so they never overlap, accepting that a pending run for another pull request can be replaced, or keep per-target groups and accept a rare double dispatch that triage's lock label stops? (FR-003, Q3 answer, MEDIUM)

Why it matters: One shared group can drop a pending check for another pull request (the schedule catches it later); per-target groups can overlap with the scheduled run.

**Recommended:** Option B: Per-target groups. A dropped event is a worse failure than a duplicate dispatch, which triage's lock label and pre-check already stop.

| Option | Description |
| --- | --- |
| A | One shared group for all sweeps |
| B | Per-target groups (pull request number, head SHA, or `all`) |
| Short | Provide a different short answer (<=5 words) |
