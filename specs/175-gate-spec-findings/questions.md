---
feature: 175-gate-spec-findings
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply in one comment on [PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185)
starting with `@copilot`, or answer in a live session. Use a letter per
question, `yes` for its recommendation, or a short alternative (≤5 words).

## Q1: Review scope

**Question:** Which ready pull requests from the same repository must have a current structured spec review before merge? (FR-001)

Why it matters: The reviewer also handles assessments and exempt changes, but they follow different review rules.

**Recommended:** Option A - Fix the reported SDD case without changing what other PRs need to merge. Keep existing thread and triage checks everywhere.

| Option | Description |
| --- | --- |
| A | Non-exempt SDD features and bugs only. |
| B | A plus idea assessments. |
| C | B plus exempt PRs, with evidence of the exemption review. |

## Q2: Automation disabled

**Question:** When a repository has deliberately switched off automated reviews, should the new check still require the structured review? (FR-001)

Why it matters: A repository that has not enabled the reviewer cannot produce the record automatically.

**Recommended:** Option A - Preserve the existing manual process before rollout. Never treat a failed, missing or delayed review in an enabled repository as an opt-out.

| Option | Description |
| --- | --- |
| A | Require the new evidence only where automation is enabled; retain existing review obligations elsewhere. |
| B | Require it even when disabled; block with instructions to enable review and request a fresh one. |

## Q3: Advisory findings

**Question:** Can a MAJOR finding explicitly marked as advice rather than a request for change be non-blocking? (FR-004)

Why it matters: The same severity could otherwise produce different merge decisions for the reviewer and the gate.

**Recommended:** Option A - Reserve MAJOR and BLOCKING for required changes. This makes conflicts visible instead of allowing a contradictory review to pass.

| Option | Description |
| --- | --- |
| A | Only lower severities may be advisory; return an advisory MAJOR for correction. |
| B | Permit explicit MAJOR advice with a consistent verdict; BLOCKING always requires change. |

In both cases, every request for change blocks regardless of severity.

## Q4: Dismissal

**Question:** Which required spec review findings may an authorized person dismiss with a reason instead of a verified fix? (FR-009)

Why it matters: A mistaken finding can otherwise strand a PR, but some findings may warrant a mandatory fix.

**Recommended:** Option A - Keep Constitution V and #154's individually attributed dismissals, including for false positives. This never waives a required review, CI or any other gate.

| Option | Description |
| --- | --- |
| A | Any severity, including BLOCKING. |
| B | MAJOR and lower only; BLOCKING always needs verified remediation. |

## Q5: Recovery instructions

**Question:** What should a maintainer see first in the required check when a finding has no inline thread? (FR-003)

Why it matters: The maintainer needs a usable next step even when there is no line on which to reply.

**Recommended:** Option A - Show the count and revision first, then one short entry per blocker with ID, next actor, action and link to the existing triage index. Keep advisory notes separate.

| Option | Description |
| --- | --- |
| A | Show the actionable list in the check and link to the index for evidence and decisions. |
| B | Show count, revision and next step in the check, with the full actionable list only in the linked index. |

Both options keep decisions in #154's process and give direct recovery steps if the index is unavailable.
