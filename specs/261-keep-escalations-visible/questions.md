---
feature: 261-keep-escalations-visible
gate: clarify
round: 1
status: answered
presentation_id: P261-C1
---

# Open questions: clarify round 1

**Presentation ID: `P261-C1`** (spec revision `bb21fd8`)

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P261-C1 Q1: A, Q2: yes, Q3: A`.
- **In a live agent session**, answer in chat and include `P261-C1`.

Name any or all ready IDs in one reply. Omitted items stay open. `Q2: yes` or
`Q2: recommended` accepts that recommendation. Short answers allow five words.
Write `defer Qn: <reason>` to defer a low-impact question.

Background (see [spec.md](spec.md) Evidence): Copilot code review's native
re-review auto-resolution resolved the escalated threads on #234, not the
cloud agent and not this repository's automation. Gates, the 🔔 notice and the
docs already treat a resolved, undecided escalation as pending. The decision
index doesn't mark it, and the docs limit the cause to outdated threads.

## Ready (as presented, all answered)

## Q1: Fix scope

**Question:** What should the fix for #261 change? (FR-006)

Why it matters: It decides whether any code changes, or only the docs.

**Recommended:** Option A: it closes the only remaining visibility gap with
one small rendering change and one regression test; gates and notices stay
untouched.

| Option | Description |
| --- | --- |
| A | Index marker (FR-001, FR-002) plus docs correction (FR-004) and one regression test |
| B | Docs correction only, no code: the gates and 🔔 notice already cover it |
| C | Option A plus a leave-open request in escalation replies (see Q2) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-001, FR-002, FR-004, FR-006](spec.md#functional-requirements).
Scope, premises and consequences: B drops FR-001 and FR-002 and User Story 1.

## Q2: Leave-open request

**Question:** Should escalation replies ask Copilot code review to leave the thread open? (FR-005)

Why it matters: GitHub says Copilot code review honors such a reply, but it's
unverified for a bot's reply, and the current escalation replies didn't stop
it.

**Recommended:** Option A: verifying it needs a live experiment, which is out
of scope; an unverified prompt change adds review-triage risk for no proven
gain.

| Option | Description |
| --- | --- |
| A | No, defer until a separate change verifies it |
| B | Yes, add the line to the review triage escalation reply now, unverified |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements).
Scope, premises and consequences: B changes `.github/agents/review-triager.agent.md`.

## Q3: Index entry form

**Question:** How should a resolved, undecided entry read in the decision index? (FR-001)

Why it matters: It's what a maintainer sees at a glance in **Review decisions**.

**Recommended:** Option A: it keeps entry order, IDs and the reply format, and
says why the linked thread looks collapsed.

| Option | Description |
| --- | --- |
| A | Same entry; its state reads `undecided · resolved on GitHub, not a decision · Next: maintainer` |
| B | A separate "Resolved on GitHub" group in the index |
| C | A leading marker (such as 🔕) only, no words |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-001, User Story 1](spec.md#user-scenarios--testing-mandatory).
Scope, premises and consequences: sets the rendering and the regression test's expectation.

## Blocked

None.

## Settled

@marvinbuss answered `P261-C1` with option A for each question in the Project
clarification form. The coordinating session relayed the choices to this
session on 2026-12-22 at 09:56 CET. Approved revision: `bb21fd8`. These are
clarification choices, not approval to implement.

- Q1: A, the index marker, docs correction and one focused regression test.
  Covers: [FR-001, FR-002, FR-004](spec.md#functional-requirements).
- Q2: A, no leave-open instruction until it's verified separately.
  Covers: [FR-005](spec.md#functional-requirements).
- Q3: A, the same entry with the state `undecided · resolved on GitHub, not a
  decision · Next: maintainer`.
  Covers: [FR-001, User Story 1](spec.md#user-scenarios--testing-mandatory).
