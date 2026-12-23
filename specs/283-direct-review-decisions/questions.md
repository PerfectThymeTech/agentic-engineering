---
feature: 283-direct-review-decisions
gate: clarify
round: 1
status: answered
presentation_id: P283a
---

# Clarify round 1 (answered)

**P283a**: [@marvinbuss answered Q1: C, Q2: A, Q3: C, Q4: A, Q5: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788)
on 2026-12-23. All five are integrated in the
[specification](spec.md#session-2026-12-23). None of them approves
implementation, authorizes a live run or lifts the #185 hold.

**P283a**: five questions on
[specification `83a8503`](https://github.com/PerfectThymeTech/agentic-engineering/blob/83a8503f186044e0bfb9b3c9c9d7ca8977dc8781/specs/283-direct-review-decisions/spec.md).

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI or the Copilot app)
with **one pull request comment** that starts with `@copilot` and names the
presentation ID, for example:

```text
@copilot P283a Q1: C, Q2: A, Q3: C, Q4: A, Q5: A
```

Answer any or all of them. Items you leave out stay open. `Q2: yes` or
`Q2: recommended` accepts the recommendation. A short answer can be up to
five words. `defer Qn: <reason>` defers a question, but only low-impact
questions can be deferred, and none of these five is low impact.

None of these answers approves implementation, authorizes a live
diagnostic, a lock or a triage run on #185, or lifts the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Implementation approval is asked separately after analysis.

## Ready

## Q1: Grouped claim lock checks

**Question:** Should a grouped decision's selection use only the live lock label, while the locked round keeps its #253 lock-sequence checks? (FR-010)

Why it matters: the #253 checks compare the same two label histories that
disagree on #185 and #251. If selection keeps the comparison, a grouped
answer can still be blocked by `lock_disagrees`, and 1,000 lock events can
change the result (SC-002).

**Recommended:** Option C. Selection decides a finding's state, so it must
not read lock history. The locked round's own preparation and publication
checks are mutual exclusion, and recovery belongs to #267.

| Option | Description |
| --- | --- |
| A | Keep every #253 [lock-sequence check](../253-recover-grouped-claims/contracts/lock-sequence.md) unchanged, including selection. |
| B | Remove every #253 lock-sequence check. Claims rely on the live lock only. |
| C | Selection reads only the live `sdd:review-triage` label. Preparation, publication and recovery keep their #253 checks. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-010](spec.md#functional-requirements),
[SC-002](spec.md#measurable-outcomes).

- **Scope:** grouped claims only.
- **Premise:** the lock-sequence checks compare two label histories.
- **Consequences:**
  - A keeps a history-based stop in a finding's state.
  - B redesigns recovery, which is #267's scope.
  - C keeps grouped status codes and manual reset.

**Answer:** [C](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788).

## Q2: Legacy direct-link evidence

**Question:** Besides grouped audit lines, inline recheck lines and handoff receipts, may any other legacy evidence tie a decision to its outcome? (FR-008)

Why it matters: this decides how many old findings ask a maintainer to
answer again. Any rule beyond an explicit link is a guess.

**Recommended:** Option A. B is inference, which the issue rules out, and A
asks only once per ambiguous finding, with a direct link to it.

| Option | Description |
| --- | --- |
| A | No. Only the three existing link lines count. Every other legacy decision that a later trusted reply doesn't link stays blocking until it gets a fresh answer. |
| B | Also infer a link when the next trusted reply in the thread matches the decision's action (for example, a fix reply after `triage: apply`). |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-008](spec.md#functional-requirements),
[SC-004](spec.md#measurable-outcomes).

- **Scope:** findings on PRs reviewed before this change.
- **Premise:** legacy replies predate the direct link.
- **Consequences:**
  - A may ask maintainers to answer some legacy findings again.
  - B can attribute an outcome to the wrong decision.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788).

## Q3: Decision edited after its outcome

**Question:** How should a decision that is edited after a trusted reply already linked it be treated? (FR-007)

Why it matters: an edit changes the instruction without a new reply. One
choice could replay work, another could silently drop the new wording.

**Recommended:** Option C. An edit can't be safely attributed or replayed,
and asking for a fresh decision is explicit and visible.

| Option | Description |
| --- | --- |
| A | Treat it as a new pending instruction for triage to carry out. |
| B | Ignore it: the linked outcome stands. |
| C | The finding needs a human and blocks until a fresh, explicit decision. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-007](spec.md#functional-requirements).

- **Scope:** edits made after a linked outcome. An edit before any linked
  reply keeps today's rule.
- **Premise:** GitHub records an edit, not a new reply.
- **Consequence:** C blocks the merge until the maintainer answers again.

**Answer:** [C](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788).

## Q4: Replacement trust rule

**Question:** Do you accept replacing the #215/#241 round-start rule with the direct-link rule of FR-003 and FR-004? (FR-003, FR-004)

Why it matters: the issue requires an explicit human decision on this
trust change before implementation. It decides when a decision counts as
handled, and what happens to a reply that triage posted without linking a
newer decision (for example, one posted during a round).

**Recommended:** Option A. It never drops a decision posted during a round,
and asks a person only when the evidence is ambiguous. #181's retry budgets
already bound repeated dispatch.

| Option | Description |
| --- | --- |
| A | Yes. A decision is handled only when a later trusted reply links it and carries outcome evidence. A new-format reply that doesn't link it leaves it pending for triage. |
| B | Yes, but a new-format trusted reply after an unlinked decision makes the finding need a human instead. |
| C | No. Keep the round-start rule and narrow this feature. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-003, FR-004](spec.md#functional-requirements),
[User Story 2](spec.md#user-story-2---unrelated-activity-cannot-invalidate-a-decision-priority-p1).

- **Scope:** the decision-attribution rule for gates, sweep, triage
  pre-check, the locked snapshot and publication.
- **Consequences:**
  - A may dispatch triage again for an unlinked decision.
  - B asks people more often.
  - C leaves #185, #224, #237, #250, #251 and #257 blocked by the
    disagreeing histories.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788).

## Q5: One implementation of the rule

**Question:** Should the triage pre-check run the shared Python rule from the trusted harness instead of its own JavaScript copy? (FR-004)

Why it matters: the issue asks for one shared rule. Today the pre-check
re-implements it in JavaScript inside
[`sdd-review-triage.md`](../../.github/workflows/sdd-review-triage.md), and
two copies can drift.

**Recommended:** Option A. One implementation can't drift, and the locked
snapshot and publication already load the trusted harness.

| Option | Description |
| --- | --- |
| A | Yes. All five readers call one Python rule. The pre-check gains a step that loads the trusted default-branch harness, and its JavaScript copy is removed. |
| B | No. Keep the JavaScript copy and prove parity with the same synthetic fixtures. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-004](spec.md#functional-requirements),
[SC-001](spec.md#measurable-outcomes).

- **Scope:** how the pre-check is implemented.
- **Premise:** the pre-check runs in `github-script` before activation.
- **Consequences:**
  - A adds a harness step to the pre-check and changes the compiled
    `.lock.yml`.
  - B keeps two copies to maintain.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788).

## Blocked

None.

## Settled

- Q1–Q5: settled by the reply above; see each **Answer** line.

### Frozen presentation: P283a

```json
{
 "presentation": {
  "gate": "clarify",
  "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
  "presentation_id": "P283a",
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
   "id": "Q1",
   "decision": "Grouped claim lock checks",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q2",
   "decision": "Legacy direct-link evidence",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q3",
   "decision": "Decision edited after its outcome",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q4",
   "decision": "Replacement trust rule",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q5",
   "decision": "One implementation of the rule",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  }
 ]
}
```
