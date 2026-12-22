---
feature: 258-locked-stage-verification
gate: analyze
round: 4
status: answered
presentation_id: P258g
---

# Questions: analyze round 4 (presentation P258g)

Design only. Approving this design authorizes no run, lock, dispatch,
retry, private read, change to #185 or its linked issue, setting change,
readiness or merge. The procedure stays **unverified**, and every run
refuses at V1 (`overlap coverage uncertain`) until the independent review
accepts an overlap method (FR-017). Implementation here means only this
feature's documentation tasks (T001-T006), not workflow code.

Analyze pass 4 ran read-only on the spec, plan and tasks at `34983c8`,
after P258f Q24 was integrated. It found no unresolved findings. Answer
from any device:

- **On the pull request**, one comment that starts with `@copilot`, for
  example: `@copilot P258g Q25: A` or `@copilot approve`.
- **In a live agent session**, answer in chat with the presentation ID
  `P258g`.

### Analysis scan

```json
{"revision": "34983c8", "pass": 4, "finding_ids": []}
```

Size: 6 tasks, 3 phases, largest phase 3 tasks; no limit exceeded. B5
(pass 3) is resolved by Q24 A and didn't recur. Checklists: 0 unchecked
items.

## Ready

None. Q25 was answered (see Settled); its presented text follows as
the record.

### Q25: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: implementation starts automatically once you approve.
Here it covers only T001-T006: documenting the blockers, review packet,
fixture catalog and non-claims. It runs, locks and changes nothing on
#185, and every later approval in FR-017 stays separate.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them) |

## Record: analyze round 3 (presentation P258f, answered)

Design only. Answering this question authorizes no run, lock, dispatch,
retry, private read, change to #185 or its linked issue, setting change,
readiness or merge. The procedure stays **unverified**.

Analyze pass 3 ran read-only on the spec, plan and tasks at `c5ddf63`,
after P258e (Q20-Q23) was integrated. It found one finding that needs a
human. Answer from any device:

- **On the pull request**, one comment that starts with `@copilot`, for
  example: `@copilot P258f Q24: A`.
- **In a live agent session**, answer in chat with the presentation ID
  `P258f`.

`Q24: yes` or `Q24: recommended` accepts the recommendation. A short
answer allows ten words. B5 is HIGH, so it can't be accepted as a known
risk. Implementation approval is asked separately, only after a clean
pass.

### Round 3 analysis scan

```json
{"revision": "c5ddf63", "pass": 3, "finding_ids": ["B5"]}
```

| Finding | Severity | Location | Summary | Choice |
| --- | --- | --- | --- | --- |
| <a id="b5"></a>B5 | HIGH | spec.md FR-004, FR-009a Overlap coverage, Edge Cases, FR-017; research.md D9; data-model.md `Overlap coverage.state`; contracts/fixtures.md F41 | Uncertain V1 coverage both refuses at V1 and makes changes unexpected writes | Q24 |

Size: 6 tasks, 3 phases, largest phase 3 tasks; no limit exceeded, so no
`SIZE` finding. B1-B4 (pass 2) are resolved by the integrated P258e
answers and didn't recur.

### Round 3 Ready (record)

None. Q24 was answered (see Settled); its presented text follows as the
record.

### Q24: Outcome of uncertain overlap coverage at V1

**Question:** When V1's overlap coverage is uncertain, does the run refuse
before the lock, or take the lock and treat every change that needs
attribution as an `unexpected write`? (B5, HIGH)

Why it matters: the artifacts say both. Q22 A states that uncertain
coverage makes changes `unexpected write`. When I integrated it, FR-004
also gained a V1 precondition, "coverage of those lists not uncertain",
and FR-017 now says coverage counts as uncertain until the independent
review accepts a method that rules out runs missing every list. Together
they mean every run refuses at V1 until then. The edge case, FR-009a,
research D9, `Overlap coverage.state` and F41 still describe only the
`unexpected write` path. That FR-004 wording is my inference, not your
choice, so I need your decision before analysis can pass.

**Recommended:** Option A: refusing before the lock spends no
single-use lock or authorization on a run whose gates-run effects can't
be attributed. The lock-step gates run normally changes a phase label or
the status block, so under B such a run would almost always take the lock
and then stop.

| Option | Description |
| --- | --- |
| A | Keep the FR-004 condition: uncertain V1 coverage (a second page, a run in two lists or with conflicting statuses, or no accepted method) refuses at V1, before any write. `unexpected write` applies only to uncertainty found after V1 (V3, V4 and the post-run check's run list). Align the edge case, FR-009a, D9, `Overlap coverage.state` and F41 (`refused`). |
| B | Remove the FR-004 coverage condition (a listed #185 run still refuses). Uncertain coverage only makes changes that need attribution `unexpected write`, as Q22 A states; remove the FR-017 sentence added in `c5ddf63`. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [B5](#b5) (HIGH), [FR-004 and FR-009a](spec.md#functional-requirements).
Scope, premises and consequences: outcome of uncertain overlap coverage
found at V1. Premises: Q22 A states uncertain coverage makes changes
`unexpected write`; the integrated FR-004 refuses at V1 on uncertain
coverage; coverage counts as uncertain until the review accepts a method;
the lock-step gates run normally writes. Consequence: changes FR-004 or
FR-009a, the edge cases, FR-017, research D9, data-model
`Overlap coverage.state`, F41 and the quickstart fixture list.

## Blocked

None.

## Settled

- Q25: A (P258g), by @marvinbuss in a live session on 2026-12-22,
  design revision 34983c8: approved for implementation of the
  documentation tasks T001-T006 only. Grants no run, lock, dispatch,
  private read, change to #185 or its issue, settings change, readiness,
  report approval or merge.
- Q24: A (P258f), by @marvinbuss: uncertain V1 overlap coverage refuses
  at V1, before any write (`overlap coverage uncertain`); `unexpected
  write` applies only to uncertainty found after V1. Integrated in
  [spec.md](spec.md#clarifications) (FR-004, FR-009a, FR-015, FR-017,
  Edge Cases); resolves [B5](#b5).
- Q20-Q23 (P258e, analyze round 2): answered A with safeguards by
  @marvinbuss and integrated; see the round 2 record below. Their
  findings B1-B4 didn't recur in pass 3.

### Live reply to P258f

On 2026-12-22 the Project conversation relayed @marvinbuss's choice for
#268 at `cc40830`:

```text
P258f Q24: A
```

Before applying it I checked that the live pull request head was still
`cc40830`, the pull request was an open draft with no assignees or
reviews, every branch commit was mine, and only bot label and notify
events followed the posting. `decisions.py` settled Q24 with no reply
issues. The maintainer added: until the independent review accepts a
method, the feasibility blocker stays open, and the pre-lock refusal
stays distinct from `unexpected write` found later.

This answer authorizes no implementation, run, lock, dispatch, change to
#185 or its linked issue, readiness or merge.

## Analyze record (round 2, presentation P258e, answered)

Design only. Answering these questions authorizes no run, lock, dispatch,
retry, private read, change to #185 or its hold, setting change, readiness
or merge. The procedure stays **unverified**.

Analyze pass 2 ran read-only on the spec, plan and tasks at `f3c2d54`,
after P258d (Q19) was integrated. It found four findings that need a
human. Answer from any device:

- **On the pull request**, one comment that starts with `@copilot`, for
  example: `@copilot P258e Q20: A, Q21: A, Q22: A, Q23: A`.
- **In a live agent session**, answer in chat with the presentation ID
  `P258e`.

`Qn: yes` or `Qn: recommended` accepts the recommendation. A short answer
allows ten words. Only Q23 (MEDIUM) can be accepted as a known risk, with
a reason (`accept Q23: <reason>`). Implementation approval is asked
separately, only after a clean pass.

#### Analysis scan

```json
{"revision": "f3c2d54", "pass": 2, "finding_ids": ["B1", "B2", "B3", "B4"]}
```

| Finding | Severity | Location | Summary | Choice |
| --- | --- | --- | --- | --- |
| <a id="b1"></a>B1 | HIGH | spec.md FR-009, FR-009a, FR-016; contracts/procedure.md step 10; data-model.md `Gates-run effect.unobserved` | Gates-run writes after V4 are neither observed nor bounded | Q20 |
| <a id="b2"></a>B2 | HIGH | spec.md Cap accounting S1 row and Lock job deadlines, Edge Cases; contracts/procedure.md steps 4-5 | Unverified opening step leaves S1 and S2 outcomes undefined | Q21 |
| <a id="b3"></a>B3 | HIGH | spec.md FR-009a (c), Cap accounting V1, V3, V4; research.md D9; contracts/fixtures.md F33 | Overlap reads miss runs started before the window, so attribution can fail open | Q22 |
| <a id="b4"></a>B4 | MEDIUM | spec.md FR-009, FR-016; contracts/authorization.md effects line; research.md D9 | Linked-issue label sync permitted by the agent's reading, not a human choice | Q23 |

Size: 6 tasks, 3 phases, largest phase 3 tasks; no limit exceeded, so no
`SIZE` finding.

### Ready

None. P258e was answered; see [Settled](#settled).

### Q20: Gates-run writes after the window

**Question:** How should we observe and bound the gates-run writes on #185 that happen after V4? (B1, HIGH)

Why it matters: FR-009 permits only the label sync and status-block
refresh and says any comment or review request stops the run. Two gates
runs can still write after V4, when nothing reads #185: the release's
SDD gates rerun or dispatch (step 10), and the lock step's gates run if
it is still running when the unchanged opening step stops waiting after
240 s. Their *Notify* step can post a comment or request reviews on the
held pull request. As written that would go unseen, and the run's
bounded-effects claim couldn't be checked.

**Recommended:** Option A: it keeps the unchanged release step, adds no
write and makes every effect on the held pull request observed.

| Option | Description |
| --- | --- |
| A | After the release job and every FR-009 gates run have completed, the authorizing maintainer makes a read-only post-run check of at most 5 reads: #185's comments and timeline since the window start (review requests, labels), its description edit history, its head, and the linked issue's labels. Any effect other than the permitted sync and refresh goes in the run report as `unexpected write (after window)` and blocks approval of that report. FR-009, FR-012, FR-016, procedure.md, a fixture and the manual cleanup accounting change; `not observed` becomes "checked after the run". |
| B | Verification mode skips the release's SDD gates rerun or dispatch, as it already skips CI dispatch, so only the lock step's gates run writes (see Q21 for when it hasn't completed). #185's SDD gates check then stays at the result from the locked state until a separate maintainer decision. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [B1](#b1) (HIGH), [FR-009](spec.md#functional-requirements), [FR-016](spec.md#functional-requirements), [Cap accounting](spec.md#cap-accounting-q6).
Scope, premises and consequences: effects on #185 after the run window.
Premises: FR-009 permits only the label sync and status-block refresh;
the release's gates run acts after V4 and is reported `not observed`; the
opening wait ends after 240 s. Consequence: changes FR-009, FR-012, FR-016,
procedure.md, the fixtures and the manual cleanup accounting.

### Q21: Unverified opening step

**Question:** What should the run do when the unchanged opening step can't verify its gates run? (B2, HIGH)

Why it matters: the unchanged snapshot step runs only when the opening
step verified the gates run's completion. If that run is still queued or
running after 240 s, is cancelled, or can't be verified, S1 is skipped,
and the unchanged workflow also skips the agent and so publication. The
design names no outcome, stop reason or fixture for this path, so S1 and
S2 have no defined result.

**Recommended:** Option A: it matches the unchanged workflow, where
publication doesn't happen without a verified opening, so S2 wouldn't
observe the real stage either (R4).

| Option | Description |
| --- | --- |
| A | Run stop: S1 and S2 don't run; both stages report `stopped` with a new fixed reason `opening unverified`; the release runs and V3 and V4 still attribute every bot change. Adds the reason to FR-008 and FR-011, an edge case and fixture F39. |
| B | S1 reports `stopped` (`opening unverified`); the publication-reader job still runs S2. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [B2](#b2) (HIGH), [FR-011](spec.md#functional-requirements), [Cap accounting](spec.md#cap-accounting-q6).
Scope, premises and consequences: stage outcomes when the opening step
doesn't verify. Premises: the snapshot step runs only after a verified
opening; the opening wait ends after 240 s; an unverified opening skips
the agent. Consequence: adds an FR-011 stop reason, an edge case and
fixture F39.

### Q22: Overlap reads for attribution

**Question:** Which reads establish that no other bot-writing run overlapped a gates run (FR-009a condition c)? (B3, HIGH)

Why it matters: V3 and V4 list runs created since the window start and
runs in progress or queued at the time of the read. A bot-writing run
created before the window (for example an SDD gates run for another pull
request) that runs during the gates run's interval and finishes before V3
appears in neither list. Its label or description write would then be
attributed to the gates run: the check fails open, which FR-009a forbids.

**Recommended:** Option A: every run that could overlap was either not
completed at V1 or created after it, so the two lists together are
complete, with the fewest refusals.

| Option | Description |
| --- | --- |
| A | V1 replaces its three per-workflow competing-run reads with repository-wide lists of runs that aren't completed (one per status: queued, in progress, waiting, pending, requested; the #185 check is applied locally). V3 and V4 list runs created since that V1 read. Any listed bot-writing run whose interval overlaps makes the change `unexpected write`; a list that needs a second page is undecidable and also `unexpected write`. V1 becomes 9 (8 + 1 spare), fixed phases 40, stages share 80, S2 at most 20; F22, quickstart section 4 and D9 change. |
| B | As A, but V1 refuses if any bot-writing run isn't completed (a quiet repository), so V3 and V4 only check runs created since V1. Same caps, simpler attribution, more refusals. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [B3](#b3) (HIGH), [FR-009a](spec.md#functional-requirements), [Cap accounting](spec.md#cap-accounting-q6).
Scope, premises and consequences: reads behind FR-009a condition (c).
Premises: V3 and V4 list runs created since the window start and runs in
progress or queued at the read; a run created earlier can overlap and
finish before V3; the bot identity alone never attributes. Consequence:
changes V1, the cap accounting, F22, quickstart section 4 and research D9.

### Q23: Linked-issue label sync

**Question:** Is the gates runs' label sync on the issue #185's ledger names a permitted effect? (B4, MEDIUM)

Why it matters: Q19 A named the label sync and status-block refresh on
#185. The unchanged sync step also syncs the phase and `sdd:needs-input`
labels on the issue the ledger names, in the same step. The design lists
that as permitted and `not observed`, but that is the implementing
agent's reading of Q19, not a human choice.

**Recommended:** Option A: the unchanged step makes both syncs together,
and the issue's labels only mirror #185's ledger, which the run doesn't
change.

| Option | Description |
| --- | --- |
| A | Confirm: the linked issue's label sync is part of the permitted Q19 sync, reported `not observed` (as written). |
| B | Not permitted: V1 refuses unless the linked issue's phase and `sdd:needs-input` labels already match #185's ledger, so the sync writes nothing (1 more V1 read; the caps shift by one). |
| C | Accept as a known risk, with a reason. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [B4](#b4) (MEDIUM), [FR-009](spec.md#functional-requirements), [FR-016](spec.md#functional-requirements).
Scope, premises and consequences: permitted effects outside #185.
Premises: Q19 A named the sync and refresh on #185; the unchanged sync
step also syncs the linked issue; the design added it as the agent's
reading. Consequence: confirms or changes FR-009, FR-016, the
authorization's effects line and research D9.

### Blocked

None.

### Settled

- Q20: A (P258e), with safeguards. Integrated as a post-run read-only
  check in [FR-009, FR-012, FR-016 and FR-017](spec.md#functional-requirements)
  and the [manual accounting](spec.md#cap-accounting-q6).
- Q21: A (P258e). Integrated as the `opening unverified` reason in
  [FR-008 and FR-011](spec.md#functional-requirements) and an edge case.
- Q22: A (P258e), with safeguards. Integrated in
  [FR-009a](spec.md#functional-requirements), the
  [cap accounting](spec.md#cap-accounting-q6) and FR-017's attribution
  blocker.
- Q23: A (P258e), with safeguards. Integrated in
  [FR-009 and FR-016](spec.md#functional-requirements).

#### Live reply to P258e

Verified on 2026-12-21: the pull request head was still `f1e78c0`, it was
open and draft with no assignee and no review, every commit on the branch
is the implementing agent's, and since P258e was posted the only events on
#268 were labels and waiting notices by github-actions[bot]; no reply
comment conflicts. The same Project conversation relayed the maintainer's
choice, checked with `decisions.py` against the scan at `f3c2d54` (pass 2,
B1-B4; four settled, no reply issues):

```text
P258e Q20: A, Q21: A, Q22: A, Q23: A
```

Safeguards relayed with it, recorded as design scope:

- Q20: the post-run check runs only after the release and all related
  gates runs have finished, with at most five read-only maintainer reads;
  incomplete evidence or any unexpected effect blocks approval of the run
  report.
- Q21: an unverified opening stops both stages; the release and the
  attribution reads still run.
- Q22: pre-existing active runs are included; separate status listings
  are never treated as an atomic snapshot; uncertain overlap coverage,
  including a run that changes status between reads, is blocking.
- Q23: only the linked issue's routine phase and `sdd:needs-input` sync is
  permitted, and it is checked after the run under Q20, not merely
  reported as not observed.

This answer authorizes no implementation, run, lock, dispatch, change to
#185 or its linked issue, activation or merge.

Clarify round 3 (P258d, Q19), analyze round 1 (P258c, Q10-Q18) and clarify
rounds 1-2 (P258a Q1-Q5, P258b Q6, Q7, Q9) are settled below. Q8 is
withdrawn.



## Clarify record (round 3, presentation P258d, answered)

Design only. Answering this question authorizes no run, lock, dispatch,
retry, private read, change to #185 or its hold, setting change, readiness
or merge. The procedure stays **unverified**.

@marvinbuss answered Q19 (A); nothing in this round is open. See
[Live reply to P258d](#live-reply-to-p258d). The list below is kept as
presented at `154ae6e` (scan at `c4f4dc3`).

The P258c answers changed the specification (Q10, Q11, Q15, Q16), so
clarify reopened. A fresh scan of the updated specification at `c4f4dc3`
found one decision that needs a human. It was presented for answers from
any device:

- **On the pull request**, one comment that starts with `@copilot`, for
  example: `@copilot P258d Q19: A`.
- **In a live agent session**, answer in chat with the presentation ID
  `P258d`.

`Q19: yes` or `Q19: recommended` accepts the recommendation. A short
answer allows five words. Implementation approval is asked separately,
only after a clean analysis.

### Ready

None. As presented, one group (Q19), now settled.

### Q19: SDD gates writes during the run

**Question:** May the SDD gates runs that the run starts change #185's labels, description or comments without stopping the run? ([FR-009](spec.md#functional-requirements))

Why it matters: the unchanged lock step dispatches SDD gates on #185 inside
the run window. That workflow syncs the phase and `sdd:needs-input`
labels, rewrites the description's status block when the observed check
runs change (the new gates run is such a change), and can post a
notification comment. It writes with the same bot token as the lock step.
Under the Q10 precedence each of these writes is an `unexpected write`, so
as written almost every run would stop before it produces evidence. The
answer decides which effects a run authorization lists and which stop
conditions the fixtures test.

**Recommended:** Option A: it keeps the unchanged lock step (FR-001) able
to finish a run. It permits only the gates run's routine updates, which
publish nothing new. A new comment on the held pull request still stops
the run.

| Option | Description |
| --- | --- |
| A | FR-009 adds the SDD gates runs' label sync (phase labels and `sdd:needs-input`) and status-block refresh on #185, made by the unchanged `sdd-gates.yml`; reported as a separate count, never in P, H or R; any comment, including a notification, is `unexpected write` |
| B | As A, and also the notification comments `notify.py` posts with its marker |
| C | Keep FR-009 strict: any such write is `unexpected write` and stops the run; the verification-round feature measures how often that happens and owns it as a feasibility blocker |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-009](spec.md#functional-requirements), [FR-011](spec.md#functional-requirements), [US1 AC1](spec.md#user-story-1---assess-a-future-controlled-run-before-deciding-on-the-hold-priority-p1).
Scope, premises and consequences: permitted effects of the SDD gates runs
that a run starts. Premises: Q4 A allowed one SDD gates dispatch from the
lock step and at most one SDD gates rerun or dispatch at release but
didn't list that workflow's own writes; Q10 A classifies a bot change
outside FR-009 as `unexpected write`; the lock step and SDD gates both
write with `github.token`. Consequence: sets FR-009, the authorization's
effects line, the fixture catalog and review criterion R5.

### Blocked

None.

### Settled

- Q19: A (P258d). Integrated as [FR-009, FR-009a, FR-011, FR-016 and
  FR-017](spec.md#functional-requirements) and the
  [cap accounting](spec.md#cap-accounting-q6).

#### Live reply to P258d

Verified on 2026-12-21: the pull request head was still `154ae6e`, every
commit on the branch is the implementing agent's, and since P258d was
posted the only events on #268 were labels and a waiting notice by
github-actions[bot]. The same Project conversation relayed the
maintainer's choice:

```text
P258d Q19: A
```

Guidance relayed with it, recorded as design scope: permit only the gates
runs' expected phase and `sdd:needs-input` label sync and generated
status-block refresh, separately accounted for; any comment stops the run;
keep the stop for unrelated writes and for uncertain attribution, because
the shared bot identity alone doesn't prove which run wrote a change; if
attribution is infeasible, document the blocker. This answer authorizes no
run, lock, change to #185, activation or merge.

Analyze round 1 (P258c, Q10-Q18) and clarify rounds 1-2 (P258a Q1-Q5,
P258b Q6, Q7, Q9) are settled below. Q8 is withdrawn.

## Analyze record (round 1, presentation P258c, answered)

Design only. These answers authorize no run, lock, dispatch, retry,
private read, change to #185 or its hold, setting change, readiness or
merge. The procedure stays **unverified**.

@marvinbuss answered every ready question (Q10-Q18: all A); nothing in
this round is open. See [Live reply to P258c](#live-reply-to-p258c). The
frozen list below is kept as presented at `407fb39` (scan at `7eda4dc`).

#### Analysis scan

```json
{"revision": "7eda4dc", "pass": 1, "finding_ids": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9"]}
```

| Finding | Severity | Location | Summary | Choice |
| --- | --- | --- | --- | --- |
| <a id="a1"></a>A1 | HIGH | spec.md US2 AC3; FR-009; US4 AC2; contracts/fixtures.md F13 | Conflicting outcomes for a foreign event on #185 | Q10 |
| <a id="a2"></a>A2 | HIGH | spec.md FR-013; contracts/authorization.md | Authorization location and run binding exist only in the contract | Q11 |
| <a id="a3"></a>A3 | HIGH | data-model.md; tasks.md T001-T006 | Runtime data-model fields cited by no implementing task | Q12 |
| <a id="a4"></a>A4 | HIGH | tasks.md T002, T004, T005; spec.md FR-014 | T004 edits a reviewed file, making the report stale | Q13 |
| <a id="a5"></a>A5 | MEDIUM | contracts/fixtures.md; spec.md FR-015, US4 | Four FR-015 cases have no fixture | Q14 |
| <a id="a6"></a>A6 | MEDIUM | spec.md Clarifications consequence, SC-002, US2/US4 Independent Test; tasks.md T006 | Fixture execution deferred without human confirmation; no completeness check | Q15 |
| <a id="a7"></a>A7 | MEDIUM | spec.md Cap accounting; research.md R4; tasks.md T001 | Pre-funding may rarely be satisfiable; not a named blocker | Q16 |
| <a id="a8"></a>A8 | MEDIUM | research.md headings; plan.md Summary and Rejected alternatives | R1-R8 research labels collide with R1-R9 review criteria and set R | Q17 |
| <a id="a9"></a>A9 | LOW | research.md R2 V1; spec.md Cap accounting V1 | V1 derivation sums to 6, allowance 7 | Q18 |

### Ready

None. As presented, one group (Q10-Q18), now settled.

### Q10: Foreign event outcome

**Question:** Which outcome applies to an event on #185 that is not one of the run's own two events? (A1, HIGH)

Why it matters: One fixture or run can't expect two different stop reasons, so offline tests and the run report would disagree.

**Recommended:** Option A: it keeps the three cases distinct, matches FR-011's stop list and gives each fixture one expected reason.

| Option | Description |
| --- | --- |
| A | Precedence: bot change outside FR-009 = unexpected write; other actor in window = competing actor; unnamed pre-window event = refuse; observation changed only for a P difference |
| B | Any foreign event = unexpected write; competing actor only for competing runs |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#functional-requirements, spec.md#user-story-2---keep-the-incident-history-and-the-runs-own-events-apart-priority-p1; [A1](#a1) (HIGH).
Scope, premises and consequences: stop reasons for foreign events; US2 AC3, FR-009 and US4 AC2 name different outcomes; Changes US2 AC3, FR-009, FR-011 and fixture F13; reopens clarify.

### Q11: Authorization location and binding

**Question:** Where does the run authorization live and how is it bound to one run? (A2, HIGH)

Why it matters: Without a fixed location and binding, the run can't validate its authorization before any write.

**Recommended:** Option A: run numbers are unique, so single use needs no extra reads; a comment on #185 would itself be an unexpected write.

| Option | Description |
| --- | --- |
| A | Comment on a tracking issue named in the dispatch input, never #185; bound to the workflow's next run_number; mismatch refuses |
| B | As A, but bound to a one-time nonce in the dispatch input; single use checked by listing earlier runs |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#functional-requirements; [A2](#a2) (HIGH).
Scope, premises and consequences: FR-013 location and binding; FR-013 names neither location nor how a run number is known before dispatch; Changes FR-013; reopens clarify.

### Q12: Runtime field coverage

**Question:** How should the runtime entities in data-model.md be covered when no task here implements them? (A3, HIGH)

Why it matters: The constrained-field rule requires each field to have an implementing citation, or analysis can't pass.

**Recommended:** Option A: the fields stay in one canonical place and the review checks them; implementation stays in the verification-round feature (Q1).

| Option | Description |
| --- | --- |
| A | Mark runtime entities as implemented by the verification-round feature; T002 cites each field as review scope |
| B | Move runtime entities into contracts/procedure.md; keep only Review report in data-model.md |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: data-model.md, tasks.md; [A3](#a3) (HIGH).
Scope, premises and consequences: constrained-field coverage; Own start, Own release, Stage observation, Run authorization and Request ledger fields have no implementing task; Changes data-model.md and T002.

### Q13: Blockers after review

**Question:** How should blockers.md be handled after the reviewed commit? (A4, HIGH)

Why it matters: FR-014 makes the report stale after any design change, so T005's approval could never hold.

**Recommended:** Option A: the reviewed files stay fixed, so the approved report can't go stale through its own follow-up.

| Option | Description |
| --- | --- |
| A | T004 leaves blockers.md unchanged; the report's blocker list is authoritative; status goes to ledger or PR |
| B | Exclude blockers.md from the reviewed files as a status record |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#functional-requirements, tasks.md; [A4](#a4) (HIGH).
Scope, premises and consequences: report staleness; FR-014 makes any later design change stale; T004 edits blockers.md after the review; Changes T004 and T005.

### Q14: Fixture catalog gaps

**Question:** Should the fixture catalog cover the four FR-015 cases it lacks? (A5, MEDIUM)

Why it matters: Four refusal paths would reach the review and the verification-round feature untested.

**Recommended:** Option A: US4's independent test needs one fixture per FR-015 case; reading alone can't show refusal.

| Option | Description |
| --- | --- |
| A | Add F26-F29: workflows off; #185 closed, draft, cross-repository or unauthorized head; substituted evidence; other incident |
| B | Leave them to review criterion R3 by reading only |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#functional-requirements, contracts/fixtures.md; [A5](#a5) (MEDIUM).
Scope, premises and consequences: fixture coverage; US4 needs a fixture per FR-015 case; Changes contracts/fixtures.md.

### Q15: Fixture execution ownership

**Question:** Do you confirm that the fixtures run only in the verification-round feature? (A6, MEDIUM)

Why it matters: SC-002's 100 % result and US2/US4's independent tests can't be met inside this feature.

**Recommended:** Option A: this pull request is design only and Q1 separates production code; a completeness check is the strongest test available here.

| Option | Description |
| --- | --- |
| A | Confirm; T006 checks catalog completeness against SC-002, US2, US4 and FR-015; blockers.md assigns execution to the verification-round feature |
| B | Add an offline harness through a separate shared-asset pull request before this feature completes |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#success-criteria-mandatory, spec.md#clarifications; [A6](#a6) (MEDIUM).
Scope, premises and consequences: acceptance ownership; Q1 puts production code in a separate feature; design only; Changes T001 and T006.

### Q16: Rate-limit feasibility

**Question:** How should the possibly infeasible rate-limit pre-funding be handled? (A7, MEDIUM)

Why it matters: At a 1,000-request hourly limit the run refuses unless 870 remain, which may rarely happen.

**Recommended:** Option A: Q6 kept the 50 % reserve; a refusal is safe, and measurement belongs with the step code.

| Option | Description |
| --- | --- |
| A | Keep the rule; T001 adds a rate-limit feasibility blocker owned by the verification-round feature |
| B | Lower the REST pre-funding reserve to 30 %; reopens Q6 |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: spec.md#cap-accounting-q6; [A7](#a7) (MEDIUM).
Scope, premises and consequences: rate-limit precondition; At 1,000 per hour the run needs 870 remaining; repository use unmeasured; Changes T001 or the spec.

### Q17: R label overload

**Question:** How should the overloaded R labels be disambiguated? (A8, MEDIUM)

Why it matters: Reviewers could cite the wrong R item, weakening the R1-R9 verdicts.

**Recommended:** Option A: it changes only plan-level documents and leaves spec criteria R1-R9 intact.

| Option | Description |
| --- | --- |
| A | Rename research decisions to D1-D8 and update plan citations |
| B | Rename review criteria to C1-C9; reopens clarify |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: research.md, plan.md; [A8](#a8) (MEDIUM).
Scope, premises and consequences: terminology; R is the own-events set, R1-R9 the review criteria and R1-R8 the research decisions; Changes research.md and plan.md.

### Q18: V1 allowance

**Question:** How should the V1 allowance mismatch be resolved? (A9, LOW)

Why it matters: Reviewers checking R6 find a sum that doesn't match its allowance.

**Recommended:** Option A: one spare read matches V4 and keeps the settled Q6 totals.

| Option | Description |
| --- | --- |
| A | research.md: V1 has six reads and one spare, like V4 |
| B | Lower V1 to 6 and the fixed reserve to 26; reopens Q6 |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: research.md, spec.md#cap-accounting-q6; [A9](#a9) (LOW).
Scope, premises and consequences: cap arithmetic; Listed V1 reads sum to six; allowance is seven; Changes research.md or spec.

### Blocked

None.

### Settled

All by @marvinbuss, [live reply to P258c](#live-reply-to-p258c);
`decisions.py` settled each with no reply issues and one disposition per
finding (A1-A9).

- Q10: A, foreign-event precedence. Covers: [A1](#a1); FR-009, FR-011,
  US2 AC3, fixture F13.
- Q11: A, tracking-issue comment bound to the workflow's next `run_number`.
  Covers: [A2](#a2); FR-013, contracts/authorization.md.
- Q12: A, runtime entities implemented by the verification-round feature;
  T002 cites each field as review scope. Covers: [A3](#a3).
- Q13: A, T004 leaves blockers.md unchanged; the report's blocker list is
  authoritative. Covers: [A4](#a4).
- Q14: A, fixtures F26-F29. Covers: [A5](#a5).
- Q15: A, deferral confirmed; T006 checks catalog completeness. Covers:
  [A6](#a6).
- Q16: A, rule kept; feasibility blocker owned by the verification-round
  feature. Covers: [A7](#a7).
- Q17: A, research decisions renamed D1-D8. Covers: [A8](#a8).
- Q18: A, V1 has six reads and one spare. Covers: [A9](#a9).

Clarify decisions Q1-Q7 and Q9 are settled below; Q8 is withdrawn.

#### Live reply to P258c

@marvinbuss answered presentation `P258c` on 2026-12-21 for #268, relayed
live by the GitHub Copilot app Project conversation that coordinates this
session. Before applying it the agent confirmed that `P258c` was the open
presentation, that the pull request head was still `407fb39`, that no reply
comment, review, assignee, agent run or other commit existed since it was
posted (only the `SDD gates` bot's labels and notice), and that
`decisions.py` settled Q10-Q18 with no reply issues. As an answer line:

```text
P258c Q10: A, Q11: A, Q12: A, Q13: A, Q14: A, Q15: A, Q16: A, Q17: A, Q18: A
```

The coordinator's integration guidance: keep rate-limit feasibility
explicit and keep the run binding consistent with the earlier single-use
constraints. These are design choices only, not execution permission.


## Clarify record (rounds 1-2, answered)

**Presentation `P258b`** · specification at `950f85d` plus the round 2
markers at `39b3bec`. @marvinbuss answered every ready question; nothing
is open. The answers are design choices and authorize no run, lock,
dispatch, retry, publication or release of the #185 hold.

### Ready

None.

### Blocked

None.

### Settled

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

### Live reply to P258b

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

### Live reply to P258a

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

### P258a (round 1, answered)

Presented in the pre-feature design draft on 2026-12-21, before this
directory existed (revision label `design-draft-2026-12-21`). Frozen list:

#### Q1 — How should the procedure reach the locked snapshot and publication stages?

| Option | Description |
| --- | --- |
| **A (recommended)** | Verification round: a separate feature adds a dispatch-only, fail-closed mode to trusted triage that takes the real lock on #185 with the unchanged step, runs both unchanged readers under it with #257's recording comparison, never starts the agent or publishes, and releases. The independent review decides whether its publication reader is equivalent; if not, publication stays unverified. |
| B | Real round: a genuine maintainer decision drives the unmodified round; requires an explicit decision allowing publication to #185 if the check passes, plus instrumentation. |
| C | Declare the publication stage infeasible under current constraints; design the snapshot-only procedure; #185 can't meet FR-007 of #241 until the maintainer revisits it. |

#### Q2 — What is the comparison target for identity-level proof?

| Option | Description |
| --- | --- |
| **A (recommended)** | Reuse #257's independently reviewed per-view aggregate digests for `185-replay-v1` unchanged, plus the run-time bound own start as a separate, explicitly typed allowance. No private reference enters the run. |
| B | A separate Level 2 digest file, reviewed in its own PR, that also encodes the own-lock rule. |

#### Q3 — How are the own lock and release bound, and how does the run order against Level 1?

| Option | Description |
| --- | --- |
| **A (recommended)** | Lock absent before; exactly one new start by the workflow bot's stable actor ID inside the lock step's interval, identical in both views; exactly one release confirmed read-only afterwards. Level 1 runs come first; afterwards every Level 1 run reports `observation changed` until a new reviewed digest version accounts for the own events. |
| B | Same binding, but Level 1 digests also carry the own-lock allowance so Level 1 can run after Level 2 (changes #257's contract). |

#### Q4 — Which externally visible effects may the run's authorization permit?

| Option | Description |
| --- | --- |
| **A (recommended)** | Own lock add and remove, the lock step's SDD gates dispatch, at most one SDD gates rerun or dispatch at release; verification mode skips held-run approval, CI dispatch, spec-conformance restart and the failure comment. |
| B | Keep the release job unchanged and list all its possible effects in the authorization. |

#### Q5 — Who owns abort and stranded-lock recovery?

| Option | Description |
| --- | --- |
| **A (recommended)** | The authorizing maintainer: cancels on any stop; if the release is unconfirmed, removes `sdd:review-triage` by hand (pre-authorized for exactly that write) and confirms by read; no retry, a new run needs new authorization. |
| B | A second named maintainer stands by during the run window as recovery owner. |

### P258b (round 2, answered)

Frozen list as presented at `39b3bec`:

#### Q6: Run caps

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

#### Q7: Independent reviewer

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

#### Q9: Review timing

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
