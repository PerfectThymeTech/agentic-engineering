---
feature: 271-checkpoint-code-review
gate: analyze
round: 1
status: answered
presentation_id: P271-a1
---

# Open questions: analyze round 1

**Presentation ID: `P271-a1`** (design revision `a57918d`)

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P271-a1 Q6: A, Q7: A, Q8: A`.
- **In a live agent session**, answer in chat with the same form, including
  `P271-a1`.

Name any or all of Q6–Q8 in one reply. Omitted items stay open. `Q6: yes` or
`Q6: recommended` accepts that recommendation. Short answers allow ten words.
Write `accept Qn: <reason>` to accept a finding as a known risk.

These answers don't approve implementation. Approval is a separate question
after a clean rescan.

Frozen presentation:

```json
{"gate": "analyze", "revision": "a57918d", "presentation_id": "P271-a1", "ready_ids": ["Q6", "Q7", "Q8"], "prior_ids": ["P271-c1"]}
```

### Analysis scan

```json
{"revision": "a57918d", "pass": 1, "finding_ids": ["C1", "C2", "F1"]}
```

## Ready

## Q6: Pending review message

**Question:** How should SDD gates word its failure while a Copilot review is still running? (C1, MEDIUM)

Why it matters: T006 requires a message that needs data its own design doesn't supply, so the implementer would have to invent it.

**Recommended:** Option A: One message is correct in both cases, needs no extra API read, and the result is the same: the check stays red until a review covers the head.

| Option | Description |
| --- | --- |
| A | Use one message: "Re-request a review from Copilot unless one is already running; this check refreshes when it finishes." Drop the separate pending message from the contract and T006, and list `SDD_MAINTAINERS` as an input of the request command, because the budget notice mentions the maintainers |
| B | Also load the pull request timeline in SDD gates and keep both messages (one more API read and input). List `SDD_MAINTAINERS` as in A |
| C | Accept as a known risk (reply `accept Q6: <reason>`) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements); [C1](contracts/code-review.md#messages) (MEDIUM).
Finding: SDD gates must show a pending-request message but receives no request data; the request command's inputs omit the maintainers its notice mentions. Location: contracts/code-review.md:13-14, 27-29, 40-41, 43-45; tasks.md:81-82 (T006).
Scope: The failure text of SDD gates on ready SDD pull requests, and the documented inputs of the request command. Premises: COPILOT_REVIEWS contains reviews only, not review requests. Consequences: The check result is the same in every option. A person may see a request hint while a review is already running in A.

## Q7: Gates refresh condition

**Question:** When exactly should the sweep rerun SDD gates after a clean Copilot review? (C2, LOW)

Why it matters: T007 doesn't say that there must be a failed run to refresh, and the sweep has no direct way to tell an SDD pull request from another one.

**Recommended:** Option A: It uses only data the sweep already reads. On a pull request that isn't SDD, the worst case is one harmless rerun per review.

| Option | Description |
| --- | --- |
| A | Rerun when the pull request is ready, its head has a failed or cancelled gates run from a pull request event, and no gates run that passed or failed started after the latest completed Copilot review. Drop the "SDD" qualifier from T007, research R6 and design item 6 |
| B | A, but only for pull requests that carry an `sdd:` phase label |
| C | Accept as a known risk (reply `accept Q7: <reason>`) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements); [C2](research.md#r6-refresh-after-a-clean-review) (LOW).
Finding: The refresh condition omits the failed run it reruns and relies on an SDD qualifier the sweep can't determine directly. Location: tasks.md:85-91 (T007); research.md:59-60 (R6); plan.md:79-80 (design item 6).
Scope: The sweep's refresh of SDD gates after a completed Copilot review. Premises: The sweep's refresh_gates reruns failed or cancelled PR-event gates runs. Consequences: A can rerun gates once per review on a pull request without a feature directory. B depends on labels being current.

## Q8: Budget after a return to draft

**Question:** Should a person's first re-request count toward the budget after a pull request returned to draft and became ready again? (F1, LOW)

Why it matters: As designed it would count, although FR-006 says a person's request never does, so automation would stop one review early in that cycle.

**Recommended:** Option A: The native readiness request exists only the first time a pull request becomes ready (FR-001), so only that cycle needs the extra one. The spec stays unchanged.

| Option | Description |
| --- | --- |
| A | Don't count it: add the readiness request to the count only if the pull request was never converted back to draft. Update `RequestBudget.count`, research R3, T002 and T008 |
| B | Count it, and state this exception in the spec (reopens clarify, plan and tasks) |
| C | Accept as a known risk (reply `accept Q8: <reason>`) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-001, FR-006, FR-007](spec.md#functional-requirements), [US4](spec.md#user-story-4---a-bounded-number-of-automatic-cycles-priority-p2); [F1](data-model.md#requestbudget) (LOW).
Finding: The count adds the first request by another account in every ready cycle, so a person's own request is counted in later cycles, against FR-006. Location: data-model.md:47 (RequestBudget.count); research.md:30-31 (R3); tasks.md:103-104 (T008); spec.md:240-250.
Scope: Pull requests that return to draft and become ready again. Premises: GitHub makes the native readiness request only when a pull request first becomes ready; Native requests show a person's account. Consequences: A allows three automatic repair requests in a later cycle. B allows two if a person re-requested first.

## Blocked

None.

## Settled

Q1–Q5 from clarify; see [Answers](#answers).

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
