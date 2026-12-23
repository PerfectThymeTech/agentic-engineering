---
feature: 278-timeline-omission-check
gate: analyze
round: 6
status: answered
presentation_id: P278f
---

# Open questions: analyze round 6

**P278f** covers design revision 2 at
[`799b3ae`](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md) (spec and plan unchanged since `c150dc5`; `tasks.md`
and `contracts/authorization.md` remediated with the P278e answers).
Analyze pass 4 found one advisory finding and nothing else: no constitution
conflict, every FR and buildable SC has a task, the FR-010 block is stated
wherever a hosted run is described, and no task records evidence in
`tasks.md`.

**Correction:** the Q14 recommendation said the split would let the size
check pass. It doesn't: `size.py measure` now parses `tasks.md`, but counts
five story phases against a limit of four. Q14 Option B (one shared phase)
would have counted three. Q14 stays applied as answered; this question asks
how to deliver with the measured size. If you'd rather reopen Q14 instead,
say so in your reply.

The agent paused because this decision needs a human. Answer it from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278f Q16: B`. Copy the presentation ID P278f.
- **In a live agent session**, answer in chat when the agent asks.

`Q16: yes` or `Q16: recommended` accepts the recommendation. This advisory
has no risk-acceptance or short-answer option.

Nothing here authorizes implementation, a workflow change, a dispatch, a
hosted read, a policy or permission change, or a release of the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "799b3ae", "pass": 4, "finding_ids": ["SIZE"]}
```

## Ready

None.

## Blocked

None.

## Settled

- Q16 (delivery size): **B**, keep one PR with #176 checkpoints: bounded
  sessions, one `tasks.md` phase per implement session and one commit and push
  per task. Answered by @marvinbuss
  ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7996228544))
  to P278f at `799b3ae`. Covers: finding SIZE (MEDIUM, pass 4). The
  presented question and split proposal are frozen at
  [`64d1e67`](https://github.com/PerfectThymeTech/agentic-engineering/blob/64d1e674a5e8ddf1cb4789f9bab4fec4db2f2f89/specs/278-timeline-omission-check/questions.md).
  Not a size reduction, a risk acceptance or implementation approval.

- P278e (analyze round 5) is frozen at
  [`b255e40`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b255e40b4ddbb74b2b8f95b02a39be9d3972be55/specs/278-timeline-omission-check/questions.md),
  scan `{"revision": "c150dc5", "pass": 3, "finding_ids": ["T1", "I1"]}`.
- Q14 (Phase 6 structure): **A**, split into *Phase 6: User Story 2*
  (T015–T017), *Phase 7: User Story 3* (T018–T019) and *Phase 8: Polish*
  (T020); task IDs, wording and dependencies unchanged. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7995586218)) to P278e at `c150dc5`. Covers: finding T1
  (MEDIUM, pass 3). Applied in `799b3ae`; its size premise was wrong (see the
  correction above).
- Q15 (hosted-run wording after the FR-010 blocker): **A**, the Phase 6 and
  Phase 7 goals record the blocker instead of the trusted entry point, the
  Implementation Strategy says the hosted run is blocked and names Phases
  6–8, and `contracts/authorization.md` opens with the block. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7995586218)) to P278e at `c150dc5`. Covers: finding I1
  (MEDIUM, pass 3). Applied in `799b3ae`.

- P278d (clarify round 4) is frozen at
  [`7b11ffe`](https://github.com/PerfectThymeTech/agentic-engineering/blob/7b11ffe7907881935b0835248fca7a245859c129/specs/278-timeline-omission-check/questions.md).

- Q12 (head sample placement): **A**, around every read: REST samples
  before the first read and after each of the four reads (head₀–head₄), 21
  of 40 history requests at the earlier sizes. Answered by @marvinbuss
  ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693))
  to P278d at `e6a4d41`. Covers: FR-007, US2 scenario 3, SC-002, findings
  E5032479844 and E5032646269.
- Q13 (trusted entry point): **B**, block the feature: no further workflow
  change or dispatch, and the ledger records the blocker. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693))
  to P278d at `e6a4d41`. Covers: FR-010, FR-011, FR-016, FR-017, US2
  scenario 8, finding E5032810579.
- Q1–Q5 (clarify round 1,
  [P278a](https://github.com/PerfectThymeTech/agentic-engineering/blob/5d57bc04c4eb5bf10ee8084b69e62e355230e770/specs/278-timeline-omission-check/questions.md)),
  Q6–Q10 (analyze round 2,
  [P278b](https://github.com/PerfectThymeTech/agentic-engineering/blob/0a034d8c0feca352937b419454f7d109d8016d4c/specs/278-timeline-omission-check/questions.md))
  and Q11 (approval round 3,
  [P278c](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d2b417ea33542287f8b5558dc8209bccc95a4d6/specs/278-timeline-omission-check/questions.md)),
  all answered by @marvinbuss and recorded in the spec and the
  [ledger](gates.md). Q11's approval covered design `0a034d8` and doesn't
  carry over to this revision.
- The four review decisions (sampled head stability, repeated page content,
  reserve checks before and after every request, trusted entry point or
  block) are @marvinbuss's inline triage decisions on this pull request,
  recorded in spec *Clarifications → Design revision 2*. Q12 and Q13 only ask
  how to apply them.
