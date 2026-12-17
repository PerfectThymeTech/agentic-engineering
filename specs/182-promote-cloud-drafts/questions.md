---
feature: 182-promote-cloud-drafts
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer in one comment on [PR #225](https://github.com/PerfectThymeTech/agentic-engineering/pull/225)
starting with `@copilot`, or in a live session. To accept all recommendations:
`@copilot Q1: A, Q2: A, Q3: A, Q4: A, Q5: A`.
For each question you can give a letter, say `yes` or `recommended`, or
provide a different answer in five words or fewer.

## Q1: Eligible authors

**Question:** Whose pull requests should qualify when GitHub confirms Copilot worked on the draft in this repository? (FR-001)

Why it matters: GitHub can list a person as the author of a cloud draft, so requiring a bot author could exclude the intended users.

**Recommended:** Option A - Include Copilot and people with write access so verified cloud drafts attributed to people are not excluded.

All options require a supported branch, a finished session, repository policy allowing promotion and existing permission to mark the PR ready.

| Option | Description |
| --- | --- |
| A | Copilot or a human author with repository write access or higher. |
| B | Only Copilot as the recorded author; human-authored drafts stay manual. |
| C | Copilot or a human author on the repository's designated maintainer list. |

## Q2: Holding and releasing a draft

**Question:** How should maintainers hold a draft and allow it to leave draft again? (FR-004)

Why it matters: A new push or passing check must never undo a person's decision to wait.

**Recommended:** Option A - Use a removable hold label for temporary holds. After a human returns a PR to draft, require a person to select Ready for review so automation cannot reverse that decision.

| Option | Description |
| --- | --- |
| A | A maintainer adds or removes a hold label. After a human returns a PR to draft, only a person selecting **Ready for review** releases that separate hold. |
| B | A maintainer adds a hold label or returns the PR to draft. An explicit maintainer release comment can restore automatic evaluation after either hold. |
| C | A maintainer posts a hold comment. Only a person selecting **Ready for review** ends either kind of hold. |

## Q3: Status at a glance

**Question:** How should the existing PR status and manual notice show readiness, the revision and who acts next? (FR-005)

Why it matters: A reader on mobile needs to distinguish a ready PR from one whose reviews and checks have actually started.

**Recommended:** Option A - Lead with state, revision and next actor/action, with three separate starts below so a missing review is easy to spot.

| Option | Description |
| --- | --- |
| A | Lead with ready, held, waiting for evidence or manual action required, plus revision and next actor/action. Show code review, spec review and full validation below. Repeat the reason and action in the manual notice. |
| B | Put readiness and the three starts in one table with revision, reason and next actor/action per row. The manual notice gives the action and links to the table. |

## Q4: Checks before readiness

**Question:** Which checks must pass on the current revision before an otherwise complete draft can become ready? (FR-003)

Why it matters: Waiting for checks that only run after readiness would block every draft, while missing required draft checks must never count as success.

**Recommended:** Option A - Require the draft SDD gates and all required pre-ready checks, not optional checks. This preserves repository policy without making advisory checks mandatory.

| Option | Description |
| --- | --- |
| A | Require the completed SDD gates for the draft and all repository-required checks that apply before readiness. |
| B | Require A plus all applicable optional draft checks, even when repository policy normally treats them as advisory. |

## Q5: Missing starts

**Question:** How long after readiness should an unconfirmed review or full validation start remain pending before asking a maintainer to recover it? (FR-008)

Why it matters: Asking too soon can duplicate work, but waiting indefinitely hides a missed start when no new commit arrives.

**Recommended:** Option A - Allow ten minutes for delayed evidence, in line with the existing Copilot review wait. Show known suppression immediately in every option.

| Option | Description |
| --- | --- |
| A | Show recovery at the first recheck at or after 10 minutes. |
| B | Show recovery at the first recheck at or after 5 minutes. |
| C | Show recovery at the first recheck at or after 30 minutes. |
