---
feature: 271-checkpoint-code-review
gate: analyze
round: 2
status: answered
presentation_id: P271-a2
---

# Open questions: analyze round 2

**Presentation ID: `P271-a2`** (design revision `c4da8e3`)

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P271-a2 Q9: A, Q10: A`.
- **In a live agent session**, answer in chat with the same form, including
  `P271-a2`.

Name either or both in one reply. Omitted items stay open. `Q9: yes` or
`Q9: recommended` accepts that recommendation. Short answers allow ten words.
Write `accept Qn: <reason>` to accept a finding as a known risk.

These answers don't approve implementation. Approval is a separate question
after a clean rescan.

Frozen presentation:

```json
{"gate": "analyze", "revision": "c4da8e3", "presentation_id": "P271-a2", "ready_ids": ["Q9", "Q10"], "prior_ids": ["P271-c1", "P271-a1"]}
```

### Analysis scan

```json
{"revision": "c4da8e3", "pass": 2, "finding_ids": ["C3", "G1"]}
```

## Ready

## Q9: Several failed gates runs

**Question:** What should the sweep do when a head has more than one failed or cancelled SDD gates run? (C3, MEDIUM)

Why it matters: Rerunning only the oldest run, as Q7 A's wording implies, can leave the merge box blocked after a clean review until a person reruns the rest.

**Recommended:** Option A: It replaces a rule with a simpler one, and each run is rerun at most once per review, because a rerun updates its start time.

| Option | Description |
| --- | --- |
| A | Each sweep reruns the oldest failed or cancelled pull request run that started before the latest completed Copilot review, until none is left. This replaces the "no gates run that passed or failed started after the review" rule. Update T007, research R6 and design item 6 |
| B | One sweep reruns all of them, one at a time, and waits for each, as triage's finish job does. Clears sooner, but needs more code and holds the sweep job for minutes |
| C | Accept as a known risk (reply `accept Q9: <reason>`): a person reruns the remaining runs |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements), [US3](spec.md#user-story-3---the-final-material-revision-is-always-reviewed-priority-p1); [C3](research.md#r6-refresh-after-a-clean-review) (MEDIUM).
Finding: The refresh reruns only the oldest failed or cancelled run. Once it passes, the rule about newer runs stops any further rerun, so other failed runs stay. Location: tasks.md:86-95 (T007); research.md:63-71 (R6); plan.md:80-82 (design item 6).
Scope: The sweep's refresh of SDD gates after a completed Copilot review. Premises: The merge box counts every failed or cancelled SDD gates run from pull request events, as docs/process.md (troubleshooting) documents; On PR 45, three failed runs had to be rerun by hand before it could merge; 29 of the 501 heads in the latest 1,000 SDD gates runs have more than one failed pull request run. Consequences: In A each further run waits for the next sweep, normally up to about 15 minutes. A pull request that isn't SDD can get one harmless rerun per such run and review, not one per review as Q7 stated.
Escalation: Q7 A's approved wording misses this case.

## Q10: Changelog entry

**Question:** Where should the required changelog entry be added? (G1, LOW)

Why it matters: Harness changes need a line under Unreleased in `CHANGELOG.md`, and no task or file list names it, so the upgrade notice could be missed.

**Recommended:** Option A: T009 already writes the upgrade note, so both can say the same thing in one commit.

| Option | Description |
| --- | --- |
| A | Add an Unreleased entry in `CHANGELOG.md` to T009, and list the file in the plan's project structure |
| B | Add it to T006, with the blocking check itself |
| C | Accept as a known risk (reply `accept Q10: <reason>`) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-011](spec.md#functional-requirements); [G1](tasks.md#phase-6-documentation-and-final-check) (LOW).
Finding: No task or file list includes the changelog entry that CONTRIBUTING.md:49 and docs/versioning.md:24 require. Location: tasks.md:113-119 (T009); plan.md:109-120 (project structure).
Scope: The documentation this feature ships. Premises: This feature changes the harness. Consequences: Every option leaves the behavior unchanged.

## Blocked

None.

## Settled

Q1–Q5 from clarify and Q6–Q8 from analyze round 1; see [Answers](#answers).
Q9 reopens only the run selection in Q7 A.

## Answers

### Clarify round 1

The questions and options are in this file at commit `238b202`.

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

### Analyze round 1

Reply to `P271-a1` (design revision `a57918d`): **Q6: A, Q7: A, Q8: A**. The
questions and options are in this file at commit `c902102`.

- Author: @marvinbuss, who selected the options in the Project analysis form
  on 2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled all three with no reply issues.
- These answers direct design fixes. They don't approve implementation,
  publication or rollout.

### Analyze round 2

Reply to `P271-a2` (design revision `c4da8e3`): **Q9: A, Q10: A**. The
questions and options are in this file at commit `4c75fb5`.

- Author: @marvinbuss, who selected the options in the Project form on
  2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled both with no reply issues.
- Added direction for Q9: count attempts so that a rerun after a review can't
  recur for the same review ([research R6](research.md#r6-refresh-after-a-clean-review)).
- These answers direct design fixes. They don't approve implementation,
  publication or rollout.
