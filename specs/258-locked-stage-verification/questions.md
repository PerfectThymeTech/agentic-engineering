---
feature: 258-locked-stage-verification
gate: clarify
round: 2
status: answered
presentation_id: P258b
---

# Questions: clarify round 2 (answered)

**Presentation `P258b`** · specification at `950f85d` plus the round 2
markers at `39b3bec`. @marvinbuss answered every ready question; nothing
is open. The answers are design choices and authorize no run, lock,
dispatch, retry, publication or release of the #185 hold.

## Ready

None.

## Blocked

None.

## Settled

- Q6: A, #257's per-stage caps; 120 verification requests per run; lock
  job 10 min; publication-reader job 8 min with a 2-minute exit reserve;
  release job 12 min, releasing first; 50 % rate-limit headroom.
  @marvinbuss, [live reply to P258b](#live-reply-to-p258b). Covers: FR-011,
  Edge Cases, [Cap accounting](spec.md#cap-accounting-q6).
- Q7: A, an independent agent from a different model family plus the
  spec-conformance reviewer; the maintainer approves the exact report.
  @marvinbuss, [live reply to P258b](#live-reply-to-p258b). Covers: FR-014,
  User Story 3.
- Q9: A, the review starts after #257 is approved and merged and checks the
  merged revision. @marvinbuss, [live reply to P258b](#live-reply-to-p258b).
  Covers: FR-014, Assumptions.
- Q1: A, verification round (dispatch-only, fail-closed, real lock, both
  unchanged readers, no agent or publication; review decides publication
  equivalence). @marvinbuss, [live reply to P258a](#live-reply-to-p258a).
  Covers: FR-001, FR-002, FR-011, SC-001.
- Q2: A, reuse #257's reviewed digests plus a separately typed own-lock
  allowance. @marvinbuss, [live reply to P258a](#live-reply-to-p258a).
  Covers: FR-005, FR-006.
- Q3: A, one bot start in the lock step's interval, identical in both
  views; read-confirmed release; Level 1 first. @marvinbuss,
  [live reply to P258a](#live-reply-to-p258a). Covers: FR-004, FR-005, FR-007.
- Q4: A, bounded effects only. @marvinbuss,
  [live reply to P258a](#live-reply-to-p258a). Covers: FR-009, FR-010.
- Q5: A, the authorizing maintainer owns abort and stranded-lock removal.
  @marvinbuss, [live reply to P258a](#live-reply-to-p258a). Covers: FR-012.
- Q8 (reserved, withdrawn): whether to move the design into this directory
  with a pull request. Never presented as a decision; the maintainer
  explicitly requested this draft pull request.

## Live reply to P258b

@marvinbuss answered presentation `P258b` on 2026-12-21 for #268, relayed
live by the GitHub Copilot app Project conversation that coordinates this
session. Before applying it the agent confirmed that `P258b` was the open
presentation, that no reply comment or other writer (assignee, agent run or
commit) existed on the branch, and that `decisions.py` settled Q6, Q7 and
Q9 with no reply issues. As an answer line:

```text
P258b Q6: A, Q7: A, Q9: A
```

The coordinator's integration guidance: document the full cap accounting
including binding reads and cleanup, and the future independent review
after #257 is approved and merged. These are design choices only, not
execution permission.

## Live reply to P258a

@marvinbuss answered presentation `P258a` in a live agent session on
2026-12-21: the GitHub Copilot app Project conversation that coordinates
this session relayed the choice Q1–Q5 all A, together with the request for
this design-only draft pull request. As an answer line:

```text
P258a Q1: A, Q2: A, Q3: A, Q4: A, Q5: A
```

The coordinator's integration guidance: incorporate the verification-only
route with no agent or publication, and require independent review to
establish whether it qualifies (otherwise unverified); reuse the reviewed
reference digests; account separately for exactly one additional lock and
release; Level 1 first; bounded gate effects; authorizing-maintainer
cleanup. These are design choices only, not execution permission.

## P258a (round 1, answered)

Presented in the pre-feature design draft on 2026-12-21, before this
directory existed (revision label `design-draft-2026-12-21`). Frozen list:

### Q1 — How should the procedure reach the locked snapshot and publication stages?

| Option | Description |
| --- | --- |
| **A (recommended)** | Verification round: a separate feature adds a dispatch-only, fail-closed mode to trusted triage that takes the real lock on #185 with the unchanged step, runs both unchanged readers under it with #257's recording comparison, never starts the agent or publishes, and releases. The independent review decides whether its publication reader is equivalent; if not, publication stays unverified. |
| B | Real round: a genuine maintainer decision drives the unmodified round; requires an explicit decision allowing publication to #185 if the check passes, plus instrumentation. |
| C | Declare the publication stage infeasible under current constraints; design the snapshot-only procedure; #185 can't meet FR-007 of #241 until the maintainer revisits it. |

### Q2 — What is the comparison target for identity-level proof?

| Option | Description |
| --- | --- |
| **A (recommended)** | Reuse #257's independently reviewed per-view aggregate digests for `185-replay-v1` unchanged, plus the run-time bound own start as a separate, explicitly typed allowance. No private reference enters the run. |
| B | A separate Level 2 digest file, reviewed in its own PR, that also encodes the own-lock rule. |

### Q3 — How are the own lock and release bound, and how does the run order against Level 1?

| Option | Description |
| --- | --- |
| **A (recommended)** | Lock absent before; exactly one new start by the workflow bot's stable actor ID inside the lock step's interval, identical in both views; exactly one release confirmed read-only afterwards. Level 1 runs come first; afterwards every Level 1 run reports `observation changed` until a new reviewed digest version accounts for the own events. |
| B | Same binding, but Level 1 digests also carry the own-lock allowance so Level 1 can run after Level 2 (changes #257's contract). |

### Q4 — Which externally visible effects may the run's authorization permit?

| Option | Description |
| --- | --- |
| **A (recommended)** | Own lock add and remove, the lock step's SDD gates dispatch, at most one SDD gates rerun or dispatch at release; verification mode skips held-run approval, CI dispatch, spec-conformance restart and the failure comment. |
| B | Keep the release job unchanged and list all its possible effects in the authorization. |

### Q5 — Who owns abort and stranded-lock recovery?

| Option | Description |
| --- | --- |
| **A (recommended)** | The authorizing maintainer: cancels on any stop; if the release is unconfirmed, removes `sdd:review-triage` by hand (pre-authorized for exactly that write) and confirms by read; no retry, a new run needs new authorization. |
| B | A second named maintainer stands by during the run window as recovery owner. |

## P258b (round 2, answered)

Frozen list as presented at `39b3bec`:

### Q6: Run caps

**Question:** Which request, time and rate-limit caps should bound one verification run? ([FR-011](spec.md#functional-requirements))

Why it matters: the caps decide when a run must stop, and they must leave
enough time for the lock to be released before any job times out.

**Recommended:** Option A: it fits two stage reads plus the binding reads
with margin, and stays inside the existing triage job timeouts.

| Option | Description |
| --- | --- |
| A | Reuse #257's reader caps per stage (20 pages per view, 60 requests and 3 minutes per stage); at most 120 verification requests per run; lock job keeps 10 minutes; publication-reader job 8 minutes with a 2-minute exit reserve; release job keeps 12 minutes and releases first; never below 50 % rate-limit headroom |
| B | Tighter: #257's per-stage caps; at most 60 requests per run; publication-reader job 5 minutes; other values as A |
| C | Reuse #257's per-run caps unchanged (200 requests, 10 minutes per run); job timeouts as A |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-011](spec.md#functional-requirements), [Edge Cases](spec.md#edge-cases).
Scope, premises and consequences: run caps and reserves; #257's Level 1
caps exist and release must always run. Sets stop reasons and the offline
cap tests the independent review checks (R6).

### Q7: Independent reviewer

**Question:** Who must perform the independent review of the procedure? ([FR-014](spec.md#functional-requirements))

Why it matters: #258 needs an independent review, and the reviewer also
decides whether the verification round's publication reader counts as the
real publication stage.

**Recommended:** Option A: it is independent of the authoring agent and can
be repeated on every design revision; the maintainer still approves the
exact report.

| Option | Description |
| --- | --- |
| A | An agent independent of the author, from a different model family, plus the spec-conformance reviewer; the maintainer approves the exact report |
| B | As A, plus a named human second reviewer who signs the report |
| C | A named human reviewer only; the maintainer approves the report |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-014](spec.md#functional-requirements), [User Story 3](spec.md#user-story-3---independent-review-of-the-procedure-priority-p2).
Scope, premises and consequences: review composition; the author is a
Copilot agent and Constitution V requires separation of duties. Sets who
reviews and who approves the report.

### Q9: Review timing

**Question:** When should the independent review check the parts reused from #257? ([FR-014](spec.md#functional-requirements))

Why it matters: #257 is still open and its digests, transport and outcomes
may change, so a review now could need repeating.

**Recommended:** Option A: it avoids reviewing a moving contract twice, at
the cost of waiting for #257.

| Option | Description |
| --- | --- |
| A | After #257 is approved and merged; the review checks the merged revision |
| B | Now, against #257 head `9918fd9`; re-review whenever a reused part changes |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-014](spec.md#functional-requirements), [Assumptions](spec.md#assumptions).
Scope, premises and consequences: review timing; #257 is open at
`9918fd9` and not approved. Decides whether the review waits for #257.
