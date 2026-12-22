---
feature: 260-ready-bug-drafts
gate: analyze
round: 4
status: answered
presentation_id: P260-a4
---

# Open questions: analyze round 4

**Presentation ID: `P260-a4`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P260-a4 Q8: A, Q9: yes, Q13: B`. Include the
  presentation ID `P260-a4`.
- **In a live agent session**, answer in chat when the agent asks.

Name any or all of Q8–Q14 in one reply. Omitted items stay open. `Q9: yes`
or `Q9: recommended` accepts that recommendation. A short answer can have up
to ten words. Write `accept Q11: <reason>` to accept a MEDIUM finding as a
known risk. Implementation approval is asked separately after a clean pass.

The design changed at your request (PR #262 comment 7932420304): `plan.md`
now lists the rejected alternatives (E5009379860), and research R7, the
plan's publication race design, the contract, the data model, the
quickstart and the new task T005 specify one guarded cleanup for the race
in E5009379866 and E5009459585. GitHub ignores `If-Match` on a pull request
PATCH, so a conditional write isn't available. That reset tasks, analyze,
approval, implement and converge; the Q7 approval for `ebe52b0` is
superseded.

Analysis pass 4 read the [spec](spec.md), [plan](plan.md),
[tasks](tasks.md), [data model](data-model.md), [research](research.md) and
[contract](contracts/readiness-eligibility.md) at revision `c9dcedd`.
FR-001–FR-009 and SC-001–SC-004 each still map to a task; T005 adds FR-004,
FR-005 and FR-007 coverage. Review size is within limits (5 tasks, 3 story
phases, largest phase 1 task). No constitution conflicts were found:
Principle VII's rejected alternatives are now in `plan.md`. The pass found
seven gaps in the new cleanup design, all in T005's scope.

### Analysis scan

```json
{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "finding_ids": ["D1", "U1", "D2", "U2", "I1", "D3", "C1"]}
```

Frozen presentation record (the agent reloads it to apply replies):

```json
{"gate": "analyze", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "presentation_id": "P260-a4", "ready_ids": ["Q8", "Q9", "Q10", "Q11", "Q12", "Q13", "Q14"], "prior_ids": ["P260-c1", "P260-a1"]}
```

| ID | Decision | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| D1 | race-no-clobber-guarantee | HIGH | plan.md:106-113; research.md:124-134 | R7 claims the final read detects a lost edit, but an edit in the GET-to-PATCH window can be overwritten undetected |
| U1 | race-unknown-state | HIGH | plan.md:107-119; contracts/readiness-eligibility.md:38-58 | No defined outcome when the post-write read fails after the issue PATCH |
| D2 | race-trust-snapshot | HIGH | plan.md:39-41,106-113; contracts/readiness-eligibility.md:42-48 | The cleanup guard doesn't bind labels or base, so exemption or retargeting is not rechecked |
| U2 | race-region-parser | MEDIUM | plan.md:107-113; tasks.md:52-65 | Exact handoff region has no shared definition |
| I1 | race-return-to-draft | MEDIUM | contracts/readiness-eligibility.md:51-53; tasks.md:54-56 | Return-to-draft fallback is described as the issue text but renders the old round |
| D3 | race-restore-or-remove | MEDIUM | contracts/readiness-eligibility.md:28-29,42-49; data-model.md:26-38 | Restoring the prior region can restore stale draft-only advice on a ready PR |
| C1 | race-acceptance | MEDIUM | tasks.md:52-59; spec.md:82-86,174-176 | T005 checks can't distinguish a skipped cleanup and tracking state is unasserted |

## Ready

## Q8: No clobber guarantee

**Question:** How strong must the cleanup's no-overwrite guarantee be without a conditional write? (D1, HIGH)

Why it matters: The maintainer asked never to overwrite concurrent edits, but GitHub can't make the write conditional, so the design must state which edits it protects.

**Recommended:** Option A: Same bounded window every existing status write accepts; B keeps stale advice on every race.

| Option | Description |
| --- | --- |
| A | Best effort: preserve edits seen in the pre-cleanup read, abort on observed movement, document the undetectable window |
| B | No automatic cleanup: leave the body and print only the race line |
| Short | Your own resolution |

Depends on: none. Covers: D1 (HIGH), GitHub PR PATCH ignores If-Match, every PATCH sends the whole body, an edit between the last read and a PATCH cannot be detected.
Scope, premises and consequences: Choose best-effort cleanup with honest wording, or no automatic cleanup. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q9: Unknown state

**Question:** What should the sweep report when the issue PATCH was sent but the next read fails? (U1, HIGH)

Why it matters: If the sweep can't read the pull request after writing, any advice it prints may be wrong.

**Recommended:** Option A: The state is unknown, so neither draft nor race advice is accurate.

| Option | Description |
| --- | --- |
| A | Neutral summary line to check the PR status; no further PATCH or tracking; test failed read and applied-then-raised PATCH |
| B | Keep the existing draft fallback (issue text) |
| Short | Your own resolution |

Depends on: none. Covers: U1 (HIGH), live keeps the pre-write draft snapshot when the post-write read raises, the existing fallback then prints draft-only issue advice.
Scope, premises and consequences: The summary may advise Ready for review on a PR that is already ready. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q10: Trust snapshot

**Question:** Which PR changes besides the ready transition must block the cleanup write? (D2, HIGH)

Why it matters: The cleanup is a second automated write, so it must keep every trust condition the first write had.

**Recommended:** Option A: Reuses the existing revision() snapshot and keeps every trust condition.

| Option | Description |
| --- | --- |
| A | Require the pre-write revision except draft, body and updated_at; verify only body and updated_at changed; add retarget and exemption tests |
| B | Add only explicit sdd:exempt and base checks |
| Short | Your own resolution |

Depends on: none. Covers: D2 (HIGH), ownership checks name head, repository and closing issue only, labels such as sdd:exempt and the base can change in the same window.
Scope, premises and consequences: A retargeted or newly exempt PR could still be written. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q11: Region parser

**Question:** How is the exact handoff region located and compared? (U2, MEDIUM)

Why it matters: Writing and cleanup must agree on exactly which bytes the sweep owns.

**Recommended:** Option A: One parser keeps writing and cleanup consistent.

| Option | Description |
| --- | --- |
| A | One shared helper returns the exact slice with separators; compare slices of the rendered updated and live bodies; test CRLF, hold, return and a moved block |
| B | Compare re-rendered notice text only |
| C | Accept as a known risk |
| Short | Your own resolution |

Depends on: none. Covers: U2 (MEDIUM), with_handoff validates placement but exposes no span, hold and return renderings differ from the issue text.
Scope, premises and consequences: A second ad hoc search could accept a moved block or leave separators behind. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q12: Return to draft

**Question:** What should happen when the PR returns to draft during the race? (I1, MEDIUM)

Why it matters: The contract promises a summary text that the current draft path doesn't guarantee.

**Recommended:** Option A: Same behavior as every manual kind today; keeps this fix narrow.

| Option | Description |
| --- | --- |
| A | Keep the existing draft path unchanged; correct the contract wording; T005 asserts no tracking notice for the old round |
| B | Render fresh return or hold summary guidance from re-verified state, else a neutral line |
| C | Accept as a known risk |
| Short | Your own resolution |

Depends on: none. Covers: I1 (MEDIUM), the existing fallback prints the text rendered for the old round, current_handoff rejects a changed round.
Scope, premises and consequences: The contract says the issue text prints, which isn't guaranteed. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q13: Restore or remove

**Question:** Should the cleanup restore the pre-write handoff or remove the written one? (D3, MEDIUM)

Why it matters: Restoring an older draft-only notice would recreate the bug on a ready pull request.

**Recommended:** Option A: Any pre-write handoff was draft-era advice that no longer applies.

| Option | Description |
| --- | --- |
| A | Remove the exact written region and leave no handoff |
| B | Restore the prior region, with the race line when it is draft-only |
| C | Accept as a known risk |
| Short | Your own resolution |

Depends on: none. Covers: D3 (MEDIUM), the pre-write region can be an earlier draft-only issue handoff, ready ineligible sweeps return before publication.
Scope, premises and consequences: Restoring can silently put stale issue advice back on a ready PR. Changes plan.md, research.md, the contract and T005; the gates are already reset.

## Q14: Acceptance

**Question:** How should acceptance of the race fix be pinned down? (C1, MEDIUM)

Why it matters: Without counting writes and tracking changes, tests can't show the cleanup was skipped or done once.

**Recommended:** Option A: The contract's ready row already states the outcome; no spec change needed.

| Option | Description |
| --- | --- |
| A | Tasks only: T005 logs body PATCHes, asserts one publication plus at most one cleanup and no new tracking write on new and tracked PRs |
| B | A plus a spec race scenario and SC-002 scoped to drafts (reopens clarify) |
| C | Accept as a known risk |
| Short | Your own resolution |

Depends on: none. Covers: C1 (MEDIUM), the fixture's writes don't count body PATCHes, spec US2 and SC-002 don't mention a PR made ready mid-sweep.
Scope, premises and consequences: Tests can't prove a skipped cleanup or an unchanged tracking record. Changes tasks.md only; the gates are already reset.

## Blocked

None.

## Settled

- Clarify Q1–Q3 (`P260-c1`) are settled in the [spec](spec.md#clarifications).
- Analyze Q4 and Q5 (`P260-a1`): A and A by
  [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690).
- Q6 (approval for `7e3bcdd`, [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7921093463)) and Q7 (approval for `ebe52b0`, commit
  `c14f5b5`, [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7929025698))
  are superseded by this design change; neither carries forward.

<details>
<summary>Decision record (data for the agent)</summary>

```json
[{"feature": "260-ready-bug-drafts", "id": "Q8", "question": "How strong must the cleanup's no-overwrite guarantee be without a conditional write?", "decision": "race-no-clobber-guarantee", "scope": "T005 publication race cleanup", "premises": ["GitHub PR PATCH ignores If-Match", "every PATCH sends the whole body", "an edit between the last read and a PATCH cannot be detected"], "consequences": "Choose best-effort cleanup with honest wording, or no automatic cleanup", "prerequisites": [], "options": {"A": "Best effort: preserve edits seen in the pre-cleanup read, abort on observed movement, document the undetectable window", "B": "No automatic cleanup: leave the body and print only the race line", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Same bounded window every existing status write accepts; B keeps stale advice on every race", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/research.md#r7-publication-race-a-draft-made-ready-during-the-issue-write"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D1", "severity": "HIGH", "location": "plan.md:106-113; research.md:124-134", "summary": "R7 claims the final read detects a lost edit, but an edit in the GET-to-PATCH window can be overwritten undetected", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/research.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q9", "question": "What should the sweep report when the issue PATCH was sent but the next read fails?", "decision": "race-unknown-state", "scope": "T005 publication race cleanup", "premises": ["live keeps the pre-write draft snapshot when the post-write read raises", "the existing fallback then prints draft-only issue advice"], "consequences": "The summary may advise Ready for review on a PR that is already ready", "prerequisites": [], "options": {"A": "Neutral summary line to check the PR status; no further PATCH or tracking; test failed read and applied-then-raised PATCH", "B": "Keep the existing draft fallback (issue text)", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "The state is unknown, so neither draft nor race advice is accurate", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "U1", "severity": "HIGH", "location": "plan.md:107-119; contracts/readiness-eligibility.md:38-58", "summary": "No defined outcome when the post-write read fails after the issue PATCH", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q10", "question": "Which PR changes besides the ready transition must block the cleanup write?", "decision": "race-trust-snapshot", "scope": "T005 publication race cleanup", "premises": ["ownership checks name head, repository and closing issue only", "labels such as sdd:exempt and the base can change in the same window"], "consequences": "A retargeted or newly exempt PR could still be written", "prerequisites": [], "options": {"A": "Require the pre-write revision except draft, body and updated_at; verify only body and updated_at changed; add retarget and exemption tests", "B": "Add only explicit sdd:exempt and base checks", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Reuses the existing revision() snapshot and keeps every trust condition", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D2", "severity": "HIGH", "location": "plan.md:39-41,106-113; contracts/readiness-eligibility.md:42-48", "summary": "The cleanup guard doesn't bind labels or base, so exemption or retargeting is not rechecked", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q11", "question": "How is the exact handoff region located and compared?", "decision": "race-region-parser", "scope": "T005 publication race cleanup", "premises": ["with_handoff validates placement but exposes no span", "hold and return renderings differ from the issue text"], "consequences": "A second ad hoc search could accept a moved block or leave separators behind", "prerequisites": [], "options": {"A": "One shared helper returns the exact slice with separators; compare slices of the rendered updated and live bodies; test CRLF, hold, return and a moved block", "B": "Compare re-rendered notice text only", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "One parser keeps writing and cleanup consistent", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "U2", "severity": "MEDIUM", "location": "plan.md:107-113; tasks.md:52-65", "summary": "Exact handoff region has no shared definition", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q12", "question": "What should happen when the PR returns to draft during the race?", "decision": "race-return-to-draft", "scope": "T005 publication race cleanup", "premises": ["the existing fallback prints the text rendered for the old round", "current_handoff rejects a changed round"], "consequences": "The contract says the issue text prints, which isn't guaranteed", "prerequisites": [], "options": {"A": "Keep the existing draft path unchanged; correct the contract wording; T005 asserts no tracking notice for the old round", "B": "Render fresh return or hold summary guidance from re-verified state, else a neutral line", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Same behavior as every manual kind today; keeps this fix narrow", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "I1", "severity": "MEDIUM", "location": "contracts/readiness-eligibility.md:51-53; tasks.md:54-56", "summary": "Return-to-draft fallback is described as the issue text but renders the old round", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q13", "question": "Should the cleanup restore the pre-write handoff or remove the written one?", "decision": "race-restore-or-remove", "scope": "T005 publication race cleanup", "premises": ["the pre-write region can be an earlier draft-only issue handoff", "ready ineligible sweeps return before publication"], "consequences": "Restoring can silently put stale issue advice back on a ready PR", "prerequisites": [], "options": {"A": "Remove the exact written region and leave no handoff", "B": "Restore the prior region, with the race line when it is draft-only", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Any pre-write handoff was draft-era advice that no longer applies", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/data-model.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D3", "severity": "MEDIUM", "location": "contracts/readiness-eligibility.md:28-29,42-49; data-model.md:26-38", "summary": "Restoring the prior region can restore stale draft-only advice on a ready PR", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q14", "question": "How should acceptance of the race fix be pinned down?", "decision": "race-acceptance", "scope": "T005 publication race cleanup", "premises": ["the fixture's writes don't count body PATCHes", "spec US2 and SC-002 don't mention a PR made ready mid-sweep"], "consequences": "Tests can't prove a skipped cleanup or an unchanged tracking record", "prerequisites": [], "options": {"A": "Tasks only: T005 logs body PATCHes, asserts one publication plus at most one cleanup and no new tracking write on new and tracked PRs", "B": "A plus a spec race scenario and SC-002 scoped to drafts (reopens clarify)", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "The contract's ready row already states the outcome; no spec change needed", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/spec.md#user-story-2---explain-a-skipped-converged-draft-priority-p1"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "C1", "severity": "MEDIUM", "location": "tasks.md:52-59; spec.md:82-86,174-176", "summary": "T005 checks can't distinguish a skipped cleanup and tracking state is unasserted", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"}], "evidence": []}]
```

</details>
