---
feature: 278-timeline-omission-check
gate: clarify
round: 1
status: answered
presentation_id: P278a
---

# Clarify round 1 (answered)

**P278a** — five questions on [specification `b760098`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md).

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278a Q1: A, Q2: yes, Q3: B`. Keep the presentation ID.
- **In a live agent session**, answer in chat when the agent asks.

Name any or all questions in one reply. Questions you leave out stay open.
`Q2: yes` or `Q2: recommended` accepts that recommendation. Short answers allow
five words. All five affect scope, security or acceptance, so none can be
deferred.

No answer here approves implementation, amends the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
or authorizes a hosted read.

**Answered:** [@marvinbuss answered Q1: A, Q2: A, Q3: A, Q4: A, Q5: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337)
on 2026-12-23. All five answers are in the
[specification](spec.md#session-2026-12-23). None of them approves
implementation, amends the #185 hold or authorizes a hosted read.

## Ready

## Q1: Trusted actor

**Question:** Which accounts may have added the triage lock for a review start to count, and what happens if another account added one? (FR-004)

Why it matters: This decides which starts can support the answer, and whether one manual label change on #185 prevents any answer.

**Recommended:** Option A: It matches how the lock is really added, and it never hides an unexpected event.

| Option | Description |
| --- | --- |
| A | Only GitHub Actions' bot, matched by its immutable ID. A start by any other account stops the check. |
| B | Only GitHub Actions' bot, matched by its immutable ID. Starts by other accounts are ignored in both sources. |
| C | Any account, as long as its immutable ID is the same in both sources. |
| Short | Provide a different short answer (<=5 words). |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements).

- Scope: The actor rule for this check only. It does not change trust in the live gates.
- Premises: The triage workflow adds the lock with its own job token, so its starts belong to GitHub Actions' bot. The issue forbids inferring identity from a login.
- Consequences: With A, one start by anyone else ends the run without an answer. With B, such starts are left out of the counts, which may then differ from the 12 and 19 already reported. With C, a manual label change can count as a review start.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337). Only GitHub Actions' bot, matched by its immutable ID. A start by any other account stops the check.

## Q2: Written authorization

**Question:** Where is the written authorization for the hosted run recorded, and who may give it? (FR-012)

Why it matters: The check has to find and verify this record before it reads any history, and it decides who can allow a read of #185.

**Recommended:** Option A: It keeps the permission beside the hold it depends on, and needs no new settings.

| Option | Description |
| --- | --- |
| A | A new comment on #185 by a listed maintainer who has write access or higher. |
| B | A new comment on issue #278 by a listed maintainer who has write access or higher. |
| C | An approval on a protected GitHub environment, given when the run starts. |
| Short | Provide a different short answer (<=5 words). |

Depends on: none. Covers: [FR-012](spec.md#functional-requirements).

- Scope: The authorization for the single hosted run. It does not give one now.
- Premises: The issue requires a separate, unedited, single-use authorization bound to repository, PR, head, workflow, reviewed revision and run number. The check may use only read access.
- Consequences: With A or B, the check can confirm author, access and that the text was never edited. With A the record sits next to the hold on #185. With B it sits with this feature. With C, approval uses repository settings that this feature would have to add, and it leaves no unedited written text to check.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337). A new comment on #185 by a listed maintainer who has write access or higher.

## Q3: Hold amendment

**Question:** How is it confirmed that the #185 hold was amended for the named run? (FR-012)

Why it matters: The hold forbids the read today, so someone or something must confirm the amendment before the run.

**Recommended:** Option A: The amendment is a human judgment. The link makes it traceable without adding more to verify.

| Option | Description |
| --- | --- |
| A | The maintainer confirms it. The authorization must link the amendment comment, and the check requires that link. |
| B | The check also reads the amendment and verifies its author, its named run and that it was never edited. |
| C | One comment serves as both the amendment and the authorization. |
| Short | Provide a different short answer (<=5 words). |

Depends on: none. Covers: [FR-012](spec.md#functional-requirements).

- Scope: Confirmation of the hold amendment before the single hosted run. The hold itself stays unchanged.
- Premises: The issue requires a maintainer to expressly amend the hold for one named run. The authorization is a separate record from the amendment.
- Consequences: With A, the check does not judge the wording of the amendment and relies on the maintainer for that. With B, the check needs a second fixed text format and an extra read. With C, one comment does both jobs, although the issue describes them separately.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337). The maintainer confirms it. The authorization must link the amendment comment, and the check requires that link.

## Q4: Completion

**Question:** Is this feature complete when the reviewed, offline-proven check is merged, with the hosted run still outstanding? (FR-017)

Why it matters: The check must be on the default branch before it can run, so the hosted acceptance criterion cannot be met before merge, and merging closes issue #278.

**Recommended:** Option A: It delivers everything that can be proven before merge and keeps the run a separate decision.

| Option | Description |
| --- | --- |
| A | Yes. The hosted run is a later maintainer action, recorded as outstanding in the ledger and documentation. |
| B | No. A maintainer reopens #278 after the merge and closes it once the hosted outcome is recorded. |
| C | No. Deliver only the offline comparison here, and the hosted check under a new issue. |
| Short | Provide a different short answer (<=5 words). |

Depends on: none. Covers: [FR-017](spec.md#functional-requirements).

- Scope: When this feature and issue #278 count as done. It does not authorize the run.
- Premises: The issue allows only reviewed default-branch code to run. The pull request closes issue #278 when it merges.
- Consequences: With A, #278 closes while the hosted answer is still unknown, and the documentation says so. With B, the issue shows the missing answer until the run ends, but someone has to reopen it. With C, two pull requests need review and the first gives no way to run the check.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337). Yes. The hosted run is a later maintainer action, recorded as outstanding in the ledger and documentation.

## Q5: Independent review

**Question:** Who does the independent review of identity binding, isolation, budgets and sanitized output? (FR-017)

Why it matters: The issue requires this review before the hosted run, and the pull request needs to know whose result counts.

**Recommended:** Option A: It keeps the review independent of the author and uses the process that already exists.

| Option | Description |
| --- | --- |
| A | The repository's usual review agents and the maintainer who merges, using a checklist for the four topics. |
| B | A person other than the merging maintainer, who records the result on the pull request before merge. |
| C | A separate security review after merge and before the authorization is written. |
| Short | Provide a different short answer (<=5 words). |

Depends on: none. Covers: [FR-017](spec.md#functional-requirements).

- Scope: The review of this check before the hosted run. The normal pull request reviews happen in every case.
- Premises: This repository already runs separate review agents, and a person merges. The implementing agent never reviews its own work.
- Consequences: With A, the four topics are a checklist in the normal reviews and no extra step is needed. With B, the pull request stays unmerged until a named person has recorded a result. With C, the check can merge first, but the run waits for that review.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337). The repository's usual review agents and the maintainer who merges, using a checklist for the four topics.

## Blocked

None.

## Settled

None. Answers given for #241 and #257 belong to those features and aren't reused here.

## Frozen presentation: P278a (answered)

For the agent that reads the answers.

```json
{
  "presentation": {
    "gate": "clarify",
    "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
    "presentation_id": "P278a",
    "ready_ids": [
      "Q1",
      "Q2",
      "Q3",
      "Q4",
      "Q5"
    ],
    "prior_ids": []
  },
  "choices": [
    {
      "feature": "278-timeline-omission-check",
      "id": "Q1",
      "question": "Which accounts may have added the triage lock for a review start to count, and what happens if another account added one?",
      "decision": "Trusted actor",
      "scope": "The actor rule for this check only. It does not change trust in the live gates.",
      "premises": [
        "The triage workflow adds the lock with its own job token, so its starts belong to GitHub Actions' bot.",
        "The issue forbids inferring identity from a login."
      ],
      "consequences": "With A, one start by anyone else ends the run without an answer. With B, such starts are left out of the counts, which may then differ from the 12 and 19 already reported. With C, a manual label change can count as a review start.",
      "prerequisites": [],
      "options": {
        "A": "Only GitHub Actions' bot, matched by its immutable ID. A start by any other account stops the check.",
        "B": "Only GitHub Actions' bot, matched by its immutable ID. Starts by other accounts are ignored in both sources.",
        "C": "Any account, as long as its immutable ID is the same in both sources.",
        "Short": "Provide a different short answer (<=5 words)."
      },
      "recommendation": "A",
      "rationale": "It matches how the lock is really added, and it never hides an unexpected event.",
      "requirements": [
        "https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md#functional-requirements"
      ],
      "findings": [],
      "evidence": [],
      "presented": {
        "gate": "clarify",
        "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
        "presentation_id": "P278a",
        "status": "ready"
      }
    },
    {
      "feature": "278-timeline-omission-check",
      "id": "Q2",
      "question": "Where is the written authorization for the hosted run recorded, and who may give it?",
      "decision": "Written authorization",
      "scope": "The authorization for the single hosted run. It does not give one now.",
      "premises": [
        "The issue requires a separate, unedited, single-use authorization bound to repository, PR, head, workflow, reviewed revision and run number.",
        "The check may use only read access."
      ],
      "consequences": "With A or B, the check can confirm author, access and that the text was never edited. With A the record sits next to the hold on #185. With B it sits with this feature. With C, approval uses repository settings that this feature would have to add, and it leaves no unedited written text to check.",
      "prerequisites": [],
      "options": {
        "A": "A new comment on #185 by a listed maintainer who has write access or higher.",
        "B": "A new comment on issue #278 by a listed maintainer who has write access or higher.",
        "C": "An approval on a protected GitHub environment, given when the run starts.",
        "Short": "Provide a different short answer (<=5 words)."
      },
      "recommendation": "A",
      "rationale": "It keeps the permission beside the hold it depends on, and needs no new settings.",
      "requirements": [
        "https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md#functional-requirements"
      ],
      "findings": [],
      "evidence": [],
      "presented": {
        "gate": "clarify",
        "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
        "presentation_id": "P278a",
        "status": "ready"
      }
    },
    {
      "feature": "278-timeline-omission-check",
      "id": "Q3",
      "question": "How is it confirmed that the #185 hold was amended for the named run?",
      "decision": "Hold amendment",
      "scope": "Confirmation of the hold amendment before the single hosted run. The hold itself stays unchanged.",
      "premises": [
        "The issue requires a maintainer to expressly amend the hold for one named run.",
        "The authorization is a separate record from the amendment."
      ],
      "consequences": "With A, the check does not judge the wording of the amendment and relies on the maintainer for that. With B, the check needs a second fixed text format and an extra read. With C, one comment does both jobs, although the issue describes them separately.",
      "prerequisites": [],
      "options": {
        "A": "The maintainer confirms it. The authorization must link the amendment comment, and the check requires that link.",
        "B": "The check also reads the amendment and verifies its author, its named run and that it was never edited.",
        "C": "One comment serves as both the amendment and the authorization.",
        "Short": "Provide a different short answer (<=5 words)."
      },
      "recommendation": "A",
      "rationale": "The amendment is a human judgment. The link makes it traceable without adding more to verify.",
      "requirements": [
        "https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md#functional-requirements"
      ],
      "findings": [],
      "evidence": [],
      "presented": {
        "gate": "clarify",
        "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
        "presentation_id": "P278a",
        "status": "ready"
      }
    },
    {
      "feature": "278-timeline-omission-check",
      "id": "Q4",
      "question": "Is this feature complete when the reviewed, offline-proven check is merged, with the hosted run still outstanding?",
      "decision": "Completion",
      "scope": "When this feature and issue #278 count as done. It does not authorize the run.",
      "premises": [
        "The issue allows only reviewed default-branch code to run.",
        "The pull request closes issue #278 when it merges."
      ],
      "consequences": "With A, #278 closes while the hosted answer is still unknown, and the documentation says so. With B, the issue shows the missing answer until the run ends, but someone has to reopen it. With C, two pull requests need review and the first gives no way to run the check.",
      "prerequisites": [],
      "options": {
        "A": "Yes. The hosted run is a later maintainer action, recorded as outstanding in the ledger and documentation.",
        "B": "No. A maintainer reopens #278 after the merge and closes it once the hosted outcome is recorded.",
        "C": "No. Deliver only the offline comparison here, and the hosted check under a new issue.",
        "Short": "Provide a different short answer (<=5 words)."
      },
      "recommendation": "A",
      "rationale": "It delivers everything that can be proven before merge and keeps the run a separate decision.",
      "requirements": [
        "https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md#functional-requirements"
      ],
      "findings": [],
      "evidence": [],
      "presented": {
        "gate": "clarify",
        "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
        "presentation_id": "P278a",
        "status": "ready"
      }
    },
    {
      "feature": "278-timeline-omission-check",
      "id": "Q5",
      "question": "Who does the independent review of identity binding, isolation, budgets and sanitized output?",
      "decision": "Independent review",
      "scope": "The review of this check before the hosted run. The normal pull request reviews happen in every case.",
      "premises": [
        "This repository already runs separate review agents, and a person merges.",
        "The implementing agent never reviews its own work."
      ],
      "consequences": "With A, the four topics are a checklist in the normal reviews and no extra step is needed. With B, the pull request stays unmerged until a named person has recorded a result. With C, the check can merge first, but the run waits for that review.",
      "prerequisites": [],
      "options": {
        "A": "The repository's usual review agents and the maintainer who merges, using a checklist for the four topics.",
        "B": "A person other than the merging maintainer, who records the result on the pull request before merge.",
        "C": "A separate security review after merge and before the authorization is written.",
        "Short": "Provide a different short answer (<=5 words)."
      },
      "recommendation": "A",
      "rationale": "It keeps the review independent of the author and uses the process that already exists.",
      "requirements": [
        "https://github.com/PerfectThymeTech/agentic-engineering/blob/b760098a9b7f63056ab26ecd77f10de25ee395af/specs/278-timeline-omission-check/spec.md#functional-requirements"
      ],
      "findings": [],
      "evidence": [],
      "presented": {
        "gate": "clarify",
        "revision": "b760098a9b7f63056ab26ecd77f10de25ee395af",
        "presentation_id": "P278a",
        "status": "ready"
      }
    }
  ]
}
```
