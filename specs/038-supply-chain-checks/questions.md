---
feature: 038-supply-chain-checks
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer with one pull request comment that starts with `@copilot`, for example: `@copilot Q1: A, Q2: yes, Q3: A`.
`yes` or `recommended` accepts the recommended option. Write `defer Qn: <reason>` to defer a low-impact question.

## Q1: Severity threshold

**Question:** At which severity should "Dependency review" fail a pull request? (FR-001, FR-009)

Why it matters: it decides what blocks merges versus what only warns.

**Recommended:** Option A: matches the issue's "high or worse" wording.

| Option | Description |
| --- | --- |
| A | Fail on high and critical only |
| B | Fail on moderate and above |
| Short | Provide a different short answer (<=5 words) |

## Q2: Generated PowerShell scripts

**Question:** How should PSScriptAnalyzer treat the generated `.specify/` PowerShell scripts? (FR-006, FR-010)

Why it matters: those copies are overwritten by the Spec Kit sync, so edits there are lost.

**Recommended:** Option A: lint only repository-owned scripts (`tooling/`, agentic extension sources), and exclude upstream-generated copies.

| Option | Description |
| --- | --- |
| A | Exclude generated upstream scripts under `.specify/`; lint the rest |
| B | Lint everything and suppress known rules via a settings file |
| C | Lint everything and fix findings in upstream sources via sync |
| Short | Provide a different short answer (<=5 words) |

## Q3: PSScriptAnalyzer severity

**Question:** Which PSScriptAnalyzer severities should fail CI? (FR-005)

Why it matters: warnings are common and could make CI noisy.

**Recommended:** Option A: the issue says "errors fail CI".

| Option | Description |
| --- | --- |
| A | Errors fail CI; warnings are reported only |
| B | Errors and warnings fail CI |
| Short | Provide a different short answer (<=5 words) |

## Q4: Merge-queue behavior

**Question:** What should "Dependency review" do on `merge_group` events, where the action does not support a pull request comparison? (FR-003)

Why it matters: the required check must report a result or the queue stalls.

**Recommended:** Option A: the job runs on `merge_group` and passes immediately since the pull request was already reviewed, keeping the same check name.

| Option | Description |
| --- | --- |
| A | Same job, skip the review step on `merge_group` and report success |
| B | Run the review on the queued commit's base-to-head comparison |
| Short | Provide a different short answer (<=5 words) |
