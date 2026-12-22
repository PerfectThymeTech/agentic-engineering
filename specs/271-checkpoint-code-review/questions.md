---
feature: 271-checkpoint-code-review
gate: clarify
round: 1
status: answered
presentation_id: P271-c1
---

# Open questions: clarify round 1

**Presentation ID: `P271-c1`** (spec revision `4affed8`)

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P271-c1 Q1: A, Q2: yes, Q3: A, Q4: recommended, Q5: A`.
- **In a live agent session**, answer in chat with the same form, including
  `P271-c1`.

Name any or all of Q1–Q5 in one reply. Omitted items stay open. `Q2: yes` or
`Q2: recommended` accepts that recommendation. Short answers allow five
words. Write `defer Qn: <reason>` to defer a low-impact question.

Frozen presentation:

```json
{"gate": "clarify", "revision": "4affed8", "presentation_id": "P271-c1", "ready_ids": ["Q1", "Q2", "Q3", "Q4", "Q5"], "prior_ids": []}
```

## Ready

## Q1: Final coverage enforcement

**Question:** How should the repository enforce that the final material revision has a completed independent Copilot review? ([FR-005](spec.md#functional-requirements), US3)

Why it matters: Once reviews stop running on every push, nothing in the repository requires a review of the final code today; this choice decides whether that gap blocks merge.

**Recommended:** Option A: the issue says the final material revision must be reviewed, and SDD gates is already the required check. The triage sweep's existing gates refresh can rerun it after the review arrives, so no new infrastructure is needed.

| Option | Description |
| --- | --- |
| A | Blocking: SDD gates fails on a ready PR until a completed Copilot review covers the final material revision |
| B | Advisory: the status block and a notice report it; the human merge decision enforces it |
| C | Keep per-push review and rely only on #180 removing bookkeeping commits (no change here) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements), [US3](spec.md#user-story-3---the-final-material-revision-is-always-reviewed-priority-p1).
Scope, premises and consequences: Applies to ready (non-draft) SDD PRs only. Premise: `review_on_push` will eventually be off, so the implicit per-push request disappears. A adds a wait for the review before merge; B accepts that a human may merge an unreviewed final edit.

## Q2: Bookkeeping-only definition

**Question:** Which differences between the reviewed revision and the head count as bookkeeping that needs no fresh review? ([FR-004](spec.md#functional-requirements))

Why it matters: Too narrow and ledger commits keep retriggering review; too broad (by filename) and a real change can slip past review, which the issue rules out.

**Recommended:** Option B: it covers the triage ledger commits named in the issue, checks content line by line instead of by filename, and becomes redundant (not wrong) once #180 stops ledger-only commits.

| Option | Description |
| --- | --- |
| A | Only an identical net PR diff (for example a clean merge of main or an empty commit) |
| B | A, plus differences confined to counter fields and appended History lines of the owning `gates.md`, checked line by line |
| C | Any change under the owning `specs/<feature>/` directory (filename-based) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements), [US3](spec.md#user-story-3---the-final-material-revision-is-always-reviewed-priority-p1).
Scope, premises and consequences: Net diff means merge-base to commit for the reviewed commit and the head. An unreachable reviewed commit counts as material. With A, triage ledger commits re-require review until #180 lands.

## Q3: Re-request after a consolidated repair

**Question:** Which automation, if any, should request a fresh Copilot review after a consolidated repair? ([FR-003](spec.md#functional-requirements), US2)

Why it matters: Without an automatic re-request, a person has to click "re-request review" after every triage round that pushed fixes.

**Recommended:** Option A: triage's existing deterministic finish step already knows whether the round pushed fixes, and CI recovery already requests once per verified repair, so no new trigger is needed. Other material edits are still caught by Q1's coverage check.

| Option | Description |
| --- | --- |
| A | Triage's finish step requests once per round that pushed material fixes; CI recovery keeps its existing request |
| B | No automatic re-request; the coverage check tells a person to re-request |
| C | A, plus the developer agent requests after material follow-up sessions |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-003](spec.md#functional-requirements), [US2](spec.md#user-story-2---one-recheck-after-a-consolidated-repair-priority-p1).
Scope, premises and consequences: Each request is skipped when a Copilot request is already pending or a Copilot review already covers the head. Premise: triage pushes all of a round's fixes together. Separate from #181 (per-finding retries) and #184 (spec review).

## Q4: Automatic request budget

**Question:** What should the three-request automatic budget count, and what resets it? ([FR-006](spec.md#functional-requirements), US4)

Why it matters: The budget stops endless review loops, but a reset rule that is too strict blocks legitimate rework after a redesign.

**Recommended:** Option A: it uses only native timeline events (who requested, when the PR became ready), needs no new state, and a deliberate draft-and-ready cycle starts a new increment.

| Option | Description |
| --- | --- |
| A | Automation-made Copilot requests since the PR last became ready for review; human requests are not counted |
| B | Automation-made Copilot requests over the whole PR lifetime |
| C | Automation-made Copilot requests since the last reopened design gate in `gates.md` |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-006](spec.md#functional-requirements), [US4](spec.md#user-story-4---a-bounded-number-of-automatic-cycles-priority-p2).
Scope, premises and consequences: At the limit, automation posts one decision request and never treats the limit as acceptance. Premise: timeline `review_requested` events name the requester. B never resets after a redesign.

## Q5: Ruleset rollout

**Question:** Should this feature change the shipped ruleset template from review on every push to a single review? ([FR-010](spec.md#functional-requirements))

Why it matters: The ruleset's `review_on_push: true` is what causes a review on every push, but changing the template affects every install that reruns setup.

**Recommended:** Option A: the new logic works under both settings, so the template stays as it is until the switch is proven and separately authorized, as the issue's rollout criterion requires.

| Option | Description |
| --- | --- |
| A | Keep `tooling/repo/rulesets/main.json` at `review_on_push: true`; document the one-line switch, its proof and its revert for a separate authorized change |
| B | Set `review_on_push: false` in `main.json` in this feature; live rulesets change only when `setup-repo.sh` runs |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-010](spec.md#functional-requirements).
Scope, premises and consequences: No live ruleset or setting changes in either option. Premise: `setup-repo.sh` applies `main.json`. With B the change reaches new installs before it is proven; a PR author's personal auto-review setting can still request reviews on push in both options.

## Blocked

None.

## Settled

All five; see [Answers](#answers).

## Answers

Reply to `P271-c1` (revision `4affed8`): **Q1: A, Q2: B, Q3: A, Q4: A, Q5: A**.

- Author: @marvinbuss, who selected the options in the Project clarification
  form on 2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled all five with no reply issues.
- These are clarification choices, not implementation or rollout approval.
- Correction to Q4's premise: timeline events name the requesting account, but
  native ruleset requests show a person's account. Option A still holds
  because automation requests with the workflow token, and the readiness
  request counts as one by position ([FR-007](spec.md#functional-requirements)).
