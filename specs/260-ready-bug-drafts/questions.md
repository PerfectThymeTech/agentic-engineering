---
feature: 260-ready-bug-drafts
gate: analyze
round: 5
status: open
presentation_id: P260-a5
---

# Open questions: analyze round 5

**Presentation ID: `P260-a5`**

The agent paused because this decision needs a human. Answer it from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P260-a5 Q15: B`. Include the presentation ID
  `P260-a5`.
- **In a live agent session**, answer in chat when the agent asks.

`Q15: yes` or `Q15: recommended` accepts the recommendation. A short answer
can have up to ten words. Implementation approval is asked separately after
a clean pass.

Your round 4 answers ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493)) are applied: there's no automatic
cleanup write (Q8 B). When a draft turns ready during the `issue` write,
the sweep prints the race line and makes no second write. It doesn't
restore the old body or send an old tracking notice. When the result can't
be determined, the sweep prints the neutral line and makes no further
writes. Q9–Q14 A apply where they fit B. The cleanup-only parts are
inapplicable. T005 tests that there are zero cleanup, tracking-label and
tracking-comment writes. The notice can stay on a ready pull request until
a maintainer removes it or a later status refresh rebuilds the block. The
[plan](plan.md#publication-race-design), research R7 and the
[contract](contracts/readiness-eligibility.md#publication-race-report)
document this.

Analysis passes 5–7 used an independent reviewer and read the
[spec](spec.md), [plan](plan.md), [tasks](tasks.md),
[data model](data-model.md), [research](research.md) and
[contract](contracts/readiness-eligibility.md):

- **Passes 5 and 6** found findings that your round 4 answers already
  settled, and the agent fixed them (I2–I6, U1, C1).
- **Pass 7**, at revision `90840ee`, found no new gaps. Size is within
  limits: 5 tasks, 3 story phases, largest phase 1 task. No constitution
  conflicts were found.
- **One finding needs you:** SC-002 conflicts with the no-second-write
  rule when the write fails.

### Analysis scan

```json
{"revision": "90840eee1501a6b1c17c42900721a97ea234a205", "pass": 7, "finding_ids": ["I1"]}
```

Frozen presentation record (the agent reloads it to apply replies):

```json
{"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "presentation_id": "P260-a5", "ready_ids": ["Q15"], "prior_ids": ["P260-c1", "P260-a1", "P260-a4"]}
```

| ID | Decision | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| I1 | sc002-unconfirmed-write | MEDIUM | spec.md:130-136,174-176; contracts/readiness-eligibility.md:29,44-54 | SC-002 requires the reason in both the summary and the PR status, but a failed or unconfirmed write on a draft leaves only the neutral summary line |

## Ready

## Q15: Unconfirmed notice write

**Question:** May SC-002 exclude a notice write that fails or can't be confirmed while the PR stays a draft? (I1, MEDIUM)

Why it matters: SC-002 promises the reason in both the summary and the
pull request status. When the `issue` PATCH fails, or the sweep can't read
the pull request afterwards, there may be no notice in the status. Under
Q8 B and Q9 A, the summary then has only the neutral line, which isn't the
reason.

**Recommended:** Option B: The failed-write gap predates this revision, the
approved design had it and the next sweep republishes.

| Option | Description |
| --- | --- |
| A | Scope SC-002 and FR-004 to confirmed publications in spec.md; reopens clarify and every later gate |
| B | Accept as a known risk: keep spec.md, document the gap in R7 and the contract; the next sweep republishes |
| Short | Your own resolution |

Depends on: none. Covers: I1 (MEDIUM), Q8 B allows no second write, Q9 A
prints only the neutral line when the PATCH raises or the post-write read
fails, a draft whose write failed then lacks the notice in its PR status
until a later sweep.

Scope, premises and consequences:
- This question doesn't reopen the no-cleanup behavior.
- The independent reviewer rated this finding CRITICAL. The agent rates it
  MEDIUM because the gap is limited to failed or unconfirmed writes, which
  later sweeps retry.
- The premise differs from Q14 B, which you declined: that was about the
  race, and this is about a failed write.
- Option A changes `spec.md`. Option B changes R7 and the contract only.

## Blocked

None.

## Settled

- Clarify Q1–Q3 (`P260-c1`) are settled in the [spec](spec.md#clarifications).
- Analyze Q4 and Q5 (`P260-a1`): A and A by
  [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7919996690).
- Analyze Q8–Q14 (`P260-a4`, revision `c9dcedd`): Q8 B, Q9–Q14 A, by
  [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493). These answers are applied at `90840ee`. Q8 B
  controls, and the cleanup-only parts of Q9–Q14 are inapplicable. The
  round 4 record is preserved in commit `391ddd3`.
- The agent fixed the pass 5 and pass 6 findings as Q9, Q12 and Q14 A and
  the residual-guidance instruction direct (ledger history).
- Q6 (approval for `7e3bcdd`) and Q7 (approval for `ebe52b0`) are
  superseded by this design change; neither carries forward.

<details>
<summary>Decision record (data for the agent)</summary>

```json
[{"feature": "260-ready-bug-drafts", "id": "Q15", "question": "May SC-002 exclude a notice write that fails or can't be confirmed while the PR stays a draft?", "decision": "sc002-unconfirmed-write", "scope": "SC-002 and FR-004 coverage of an unconfirmed issue write", "premises": ["Q8 B allows no second write", "Q9 A prints only the neutral line when the PATCH raises or the post-write read fails", "a draft whose write failed then lacks the notice in its PR status until a later sweep"], "consequences": "Either narrow SC-002 and FR-004 in spec.md or accept the gap as a known risk", "prerequisites": [], "options": {"A": "Scope SC-002 and FR-004 to confirmed publications in spec.md; reopens clarify and every later gate", "B": "Accept as a known risk: keep spec.md, document the gap in R7 and the contract; the next sweep republishes", "Short": "Your own resolution"}, "recommendation": "B", "rationale": "The failed-write gap predates this revision, the approved design had it and the next sweep republishes", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/90840eee1501a6b1c17c42900721a97ea234a205/specs/260-ready-bug-drafts/spec.md#measurable-outcomes", "https://github.com/PerfectThymeTech/agentic-engineering/blob/90840eee1501a6b1c17c42900721a97ea234a205/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md#publication-race-report"], "findings": [{"revision": "90840eee1501a6b1c17c42900721a97ea234a205", "pass": 7, "id": "I1", "severity": "MEDIUM", "location": "spec.md:130-136,174-176; contracts/readiness-eligibility.md:29,44-54", "summary": "SC-002 requires the reason in both the summary and the PR status, but a failed or unconfirmed write on a draft leaves only the neutral summary line", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/90840eee1501a6b1c17c42900721a97ea234a205/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"}], "evidence": []}, {"feature": "260-ready-bug-drafts", "id": "Q8", "question": "How strong must the cleanup's no-overwrite guarantee be without a conditional write?", "decision": "race-no-clobber-guarantee", "scope": "T005 publication race cleanup", "premises": ["GitHub PR PATCH ignores If-Match", "every PATCH sends the whole body", "an edit between the last read and a PATCH cannot be detected"], "consequences": "Choose best-effort cleanup with honest wording, or no automatic cleanup", "prerequisites": [], "options": {"A": "Best effort: preserve edits seen in the pre-cleanup read, abort on observed movement, document the undetectable window", "B": "No automatic cleanup: leave the body and print only the race line", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Same bounded window every existing status write accepts; B keeps stale advice on every race", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/research.md#r7-publication-race-a-draft-made-ready-during-the-issue-write"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D1", "severity": "HIGH", "location": "plan.md:106-113; research.md:124-134", "summary": "R7 claims the final read detects a lost edit, but an edit in the GET-to-PATCH window can be overwritten undetected", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/research.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "No automatic cleanup: leave the body and print only the race line", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["GitHub PR PATCH ignores If-Match", "every PATCH sends the whole body", "an edit between the last read and a PATCH cannot be detected"], "rationale": "Explicit reply to Q8 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q9", "question": "What should the sweep report when the issue PATCH was sent but the next read fails?", "decision": "race-unknown-state", "scope": "T005 publication race cleanup", "premises": ["live keeps the pre-write draft snapshot when the post-write read raises", "the existing fallback then prints draft-only issue advice"], "consequences": "The summary may advise Ready for review on a PR that is already ready", "prerequisites": [], "options": {"A": "Neutral summary line to check the PR status; no further PATCH or tracking; test failed read and applied-then-raised PATCH", "B": "Keep the existing draft fallback (issue text)", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "The state is unknown, so neither draft nor race advice is accurate", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "U1", "severity": "HIGH", "location": "plan.md:107-119; contracts/readiness-eligibility.md:38-58", "summary": "No defined outcome when the post-write read fails after the issue PATCH", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "Neutral summary line to check the PR status; no further PATCH or tracking; test failed read and applied-then-raised PATCH", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["live keeps the pre-write draft snapshot when the post-write read raises", "the existing fallback then prints draft-only issue advice"], "rationale": "Explicit reply to Q9 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q10", "question": "Which PR changes besides the ready transition must block the cleanup write?", "decision": "race-trust-snapshot", "scope": "T005 publication race cleanup", "premises": ["ownership checks name head, repository and closing issue only", "labels such as sdd:exempt and the base can change in the same window"], "consequences": "A retargeted or newly exempt PR could still be written", "prerequisites": [], "options": {"A": "Require the pre-write revision except draft, body and updated_at; verify only body and updated_at changed; add retarget and exemption tests", "B": "Add only explicit sdd:exempt and base checks", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Reuses the existing revision() snapshot and keeps every trust condition", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D2", "severity": "HIGH", "location": "plan.md:39-41,106-113; contracts/readiness-eligibility.md:42-48", "summary": "The cleanup guard doesn't bind labels or base, so exemption or retargeting is not rechecked", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "Require the pre-write revision except draft, body and updated_at; verify only body and updated_at changed; add retarget and exemption tests", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["ownership checks name head, repository and closing issue only", "labels such as sdd:exempt and the base can change in the same window"], "rationale": "Explicit reply to Q10 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q11", "question": "How is the exact handoff region located and compared?", "decision": "race-region-parser", "scope": "T005 publication race cleanup", "premises": ["with_handoff validates placement but exposes no span", "hold and return renderings differ from the issue text"], "consequences": "A second ad hoc search could accept a moved block or leave separators behind", "prerequisites": [], "options": {"A": "One shared helper returns the exact slice with separators; compare slices of the rendered updated and live bodies; test CRLF, hold, return and a moved block", "B": "Compare re-rendered notice text only", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "One parser keeps writing and cleanup consistent", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/plan.md#publication-race-design"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "U2", "severity": "MEDIUM", "location": "plan.md:107-113; tasks.md:52-65", "summary": "Exact handoff region has no shared definition", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "One shared helper returns the exact slice with separators; compare slices of the rendered updated and live bodies; test CRLF, hold, return and a moved block", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["with_handoff validates placement but exposes no span", "hold and return renderings differ from the issue text"], "rationale": "Explicit reply to Q11 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q12", "question": "What should happen when the PR returns to draft during the race?", "decision": "race-return-to-draft", "scope": "T005 publication race cleanup", "premises": ["the existing fallback prints the text rendered for the old round", "current_handoff rejects a changed round"], "consequences": "The contract says the issue text prints, which isn't guaranteed", "prerequisites": [], "options": {"A": "Keep the existing draft path unchanged; correct the contract wording; T005 asserts no tracking notice for the old round", "B": "Render fresh return or hold summary guidance from re-verified state, else a neutral line", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Same behavior as every manual kind today; keeps this fix narrow", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "I1", "severity": "MEDIUM", "location": "contracts/readiness-eligibility.md:51-53; tasks.md:54-56", "summary": "Return-to-draft fallback is described as the issue text but renders the old round", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "Keep the existing draft path unchanged; correct the contract wording; T005 asserts no tracking notice for the old round", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["the existing fallback prints the text rendered for the old round", "current_handoff rejects a changed round"], "rationale": "Explicit reply to Q12 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q13", "question": "Should the cleanup restore the pre-write handoff or remove the written one?", "decision": "race-restore-or-remove", "scope": "T005 publication race cleanup", "premises": ["the pre-write region can be an earlier draft-only issue handoff", "ready ineligible sweeps return before publication"], "consequences": "Restoring can silently put stale issue advice back on a ready PR", "prerequisites": [], "options": {"A": "Remove the exact written region and leave no handoff", "B": "Restore the prior region, with the race line when it is draft-only", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "Any pre-write handoff was draft-era advice that no longer applies", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/data-model.md"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "D3", "severity": "MEDIUM", "location": "contracts/readiness-eligibility.md:28-29,42-49; data-model.md:26-38", "summary": "Restoring the prior region can restore stale draft-only advice on a ready PR", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/contracts/readiness-eligibility.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "Remove the exact written region and leave no handoff", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["the pre-write region can be an earlier draft-only issue handoff", "ready ineligible sweeps return before publication"], "rationale": "Explicit reply to Q13 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}, {"feature": "260-ready-bug-drafts", "id": "Q14", "question": "How should acceptance of the race fix be pinned down?", "decision": "race-acceptance", "scope": "T005 publication race cleanup", "premises": ["the fixture's writes don't count body PATCHes", "spec US2 and SC-002 don't mention a PR made ready mid-sweep"], "consequences": "Tests can't prove a skipped cleanup or an unchanged tracking record", "prerequisites": [], "options": {"A": "Tasks only: T005 logs body PATCHes, asserts one publication plus at most one cleanup and no new tracking write on new and tracked PRs", "B": "A plus a spec race scenario and SC-002 scoped to drafts (reopens clarify)", "C": "Accept as a known risk", "Short": "Your own resolution"}, "recommendation": "A", "rationale": "The contract's ready row already states the outcome; no spec change needed", "requirements": ["https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md", "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/spec.md#user-story-2---explain-a-skipped-converged-draft-priority-p1"], "findings": [{"revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "pass": 4, "id": "C1", "severity": "MEDIUM", "location": "tasks.md:52-59; spec.md:82-86,174-176", "summary": "T005 checks can't distinguish a skipped cleanup and tracking state is unasserted", "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/c9dceddd9cf194b56b7cfec2e4825415fafae4ed/specs/260-ready-bug-drafts/tasks.md"}], "evidence": [{"feature": "260-ready-bug-drafts", "authority": "human", "author": "marvinbuss", "answer": "Tasks only: T005 logs body PATCHes, asserts one publication plus at most one cleanup and no new tracking write on new and tracked PRs", "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7942831493", "revision": "c9dceddd9cf194b56b7cfec2e4825415fafae4ed", "scope": "T005 publication race cleanup", "premises": ["the fixture's writes don't count body PATCHes", "spec US2 and SC-002 don't mention a PR made ready mid-sweep"], "rationale": "Explicit reply to Q14 in analyze"}], "presented": {"gate": "analyze", "revision": "90840eee1501a6b1c17c42900721a97ea234a205", "status": "superseded"}}]
```

</details>
