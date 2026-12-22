---
feature: 254-review-history-diagnostic
gate: analyze
round: 10
status: open
presentation_id: P254l
---

# Open questions: analyze round 10

**Presentation ID: `P254l`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254l Q58: A, Q59: A, Q60: A, Q61: A, Q62: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open.
`Q58: yes` or `Q58: recommended` accepts that recommendation. A short
answer allows ten words. Write `accept Qn: <reason>` to accept a MEDIUM or
LOW finding as a known risk.

Revision: design at commit `e3e7b62`, which settles Q57 (A) and applies
reviews E5016787240, E5016787356, E5016787449 and E5016787546
([PR #257 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7950979126))
as research.md R3–R5, R7 and R8 and tasks T019–T021. The spec didn't
change. Pass 13 (an independent read-only rescan, checked against the
reader code by the agent) found 10 findings in 5 decisions, all ready;
none is CRITICAL or blocked. Implementation approval is asked separately
after a clean pass.

### Analysis scan

```json
{"revision": "e3e7b62", "pass": 13, "finding_ids": ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9", "H10"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| H1 | Inconsistency | MEDIUM | research.md R4; plan.md R4 row | The hosted sweep job checks out the default branch by name (sdd-triage-sweep.yml:383), not `github.sha` as R4 says |
| H2 | Inconsistency | HIGH | research.md R5 *Auxiliary shape and acceptance*; quickstart.md; tasks.md T019 | The shared shape rule doesn't match the readers: `node_id` omitted; a different REST `id` is a pre-check rejection, not a shape fault; extra `author` fields pass the pre-check but fail Python's exact match |
| H3 | Coverage gap | HIGH | research.md R5; tasks.md T019 | An uncredited source doesn't mean "no boundary" (it can leave an escalation boundary in place); the aggregate cross-check can mask it, so it doesn't catch every residual difference |
| H4 | Underspecification | HIGH | research.md R7; contracts/dispatch-and-approval.md check 7 | Requiring this run's own ID in the listing makes ordinary listing lag refuse, and consume, an otherwise valid approval; the trade-off isn't stated |
| H5 | Inconsistency | HIGH | contracts/transport.md Pagination; tasks.md T020 | The generic REST paginator rejects non-list bodies, but a runs page is an object (`total_count`, `workflow_runs`); two existing tests authorize an empty listing, so T020 can't keep them unchanged |
| H6 | Ambiguity | LOW | research.md R8; contracts/transport.md Caps | "Remaining budget minus the exit reserve" can read as deducting the reserve twice from the already-net `created_at` + 10 minutes |
| H7 | Underspecification | MEDIUM | plan.md Performance Goals; dispatch-and-approval.md; tasks.md T020 | A 20-page listing plus six other authorization reads leaves 174 requests for stages; the maxima aren't jointly available, and no test covers stage traffic hitting the run cap after a full listing |
| H8 | Inconsistency | MEDIUM | tasks.md Phase 8 heading | `size.py measure` rejects Phase 8: `[USn]` tasks under an unrecognized heading (also true of the pass 12 heading) |
| H9 | Coverage gap | MEDIUM | tasks.md T017 | T017 has no `Check:` |
| H10 | Inconsistency | LOW | research.md introduction | The introduction cites analyze answers Q12–Q38 only; R8 now relies on Q57 |

Checked and not raised: every FR and SC still maps to tasks; T016 and
T019–T021 are test-first with a `Check:`; T018 stays last; the extracted
pre-check's `GITHUB_WORKFLOW_SHA` input and the grouped-triage Python
fetch's `GITHUB_SHA` agree with T021; no proxy, the token-free abandoned
lookup and the one-run-at-a-time precaution are aligned across R8,
transport.md, quickstart.md and T016/T017; the spec already requires
stopping whenever prior use can't be established (spec.md:281-286,
485-492), so "complete or refuse" needs no spec change. The rescan also
noted that the first two requests are bounded only by the job timeout;
that is the settled Q43 A decision and its premises didn't change, so it
isn't raised again.

## Ready

### Q58: How exactly should auxiliary reads mirror each reader? (H2, H3)

**Findings H2, H3 (HIGH).** The pre-check's `groupSource`
(sdd-review-triage.md:179-197) reads `c.node_id`, returns `null` for a
well-typed but different `id`, and accepts extra `author` fields, while
Python's `original_response` (triage_sweep.py:854-867) requires
`author == {"__typename": "User", "login": ...}` exactly. An uncredited
source can also leave an escalation boundary in place, which the
aggregate cross-check may not reveal.

| Option | Description |
| --- | --- |
| A | **Recommended.** Stage-specific rules in the reader's own order: each stage's acceptance is its reader's (pre-check: all `groupSource` conditions including `node_id` and the `id` match; gates and sweep: `parse` and `original_response` as is). A shape fault is only a missing or wrongly typed field the reader dereferences; anything stricter is labeled diagnostic-only. T019 asserts the affected boundary for an accepted and a rejected source, including a fixture where the REST-read decision flips; drop the claim that the cross-check catches every residual difference. |
| B | Keep one shared shape rule for all stages, labeled as stricter than the readers, and accept that it can report a fault where a reader would only skip the source. |

Covers: [FR-002](spec.md#functional-requirements), [research.md R5](research.md), [tasks.md T019](tasks.md).

### Q59: Should listing lag refuse a run? (H4, H5)

**Findings H4, H5 (HIGH).** Requiring this run's own ID to appear makes
an ordinary listing lag refuse a valid run, consuming its approval. A
runs page is an object, not a list, and two existing tests authorize an
empty listing.

| Option | Description |
| --- | --- |
| A | **Recommended.** Keep "complete or refuse" as the maintainer asked: a listing without this run's ID is incomplete and refuses (`approval reused`); document in R7, quickstart §3 and the operator guide that lag consumes the approval, so the operator waits and requests a new one. T020 specifies envelope-aware pagination (`total_count`, `workflow_runs`), updates the two empty-listing tests in the same test-first task, and its positive two-page fixture contains this run's ID and no other run carrying the approval ID. No spec change (FR-008 already stops when prior use can't be established). |
| B | Drop the own-ID requirement: completeness rests on `total_count`, page sizes and unique IDs only, so lag doesn't refuse; the same pagination and test fixes apply. |

Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes), [research.md R7](research.md), [tasks.md T020](tasks.md).

### Q60: What does the revision binding claim about hosted readers? (H1)

**Finding H1 (MEDIUM).** The hosted sweep job checks out the default
branch by name (sdd-triage-sweep.yml:378-389); only other jobs use
`github.sha`. Pinning the diagnostic's bytes to `GITHUB_SHA` is correct,
but it says nothing about the bytes a past hosted run used.

| Option | Description |
| --- | --- |
| A | **Recommended.** Correct R4 and the plan row: the diagnostic runs the default-branch readers at its own checkout (`GITHUB_SHA`) and claims nothing about a past hosted run's bytes, consistent with "a match describes the current observation". T021 also sets `GITHUB_SHA` in the shared CLI test fixture. |
| B | Also demonstrate the hosted readers' revision from past runs' head SHAs. This adds reads and a new claim beyond the spec. |

Covers: [FR-002](spec.md#functional-requirements), [research.md R4](research.md), [tasks.md T021](tasks.md).

### Q61: Document and test the combined request budget? (H7)

**Finding H7 (MEDIUM).** The listing, authorization and stage maxima
aren't jointly available within 200 requests and 10 minutes; the outer
run cap wins.

| Option | Description |
| --- | --- |
| A | **Recommended.** State in R7 and R8 that the run cap bounds them together, and add to T020 a test of a complete 20-page listing followed by stage traffic that reaches the run cap (`run request cap`), distinct from exhaustion during check 7 (refused). |
| B | Document it only, without the extra test. |

Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes), [tasks.md T020](tasks.md).

### Q62: Apply the editorial fixes? (H6, H8, H9, H10)

**Findings H6 (LOW), H8 (MEDIUM), H9 (MEDIUM), H10 (LOW).**

| Option | Description |
| --- | --- |
| A | **Recommended.** Say each request's deadline is the earlier of stage start + 3 minutes and `created_at` + 10 minutes, with no further deduction (H6); rename Phase 8 to a shared title so `size.py measure` passes (H8); give T017 a manual `Check:` that the guide says not to approve or dispatch while another diagnostic is queued or running and that the reserve is per run, with no global enforcement (H9); point the research introduction at questions.md for current answers (H10). |
| B | Apply H8 and H9 only; leave the wording of H6 and H10. |

Covers: [FR-006](spec.md#functional-requirements), [tasks.md](tasks.md), [research.md](research.md).

## Blocked

None.

## Earlier rounds


## Q56: Implementation approval (design `1bd0d58`, superseded by the Phase 8 design change)

**Question:** Do you approve the spec, plan, and tasks for implementation?

**Answer:** A. @marvinbuss approved implementation in a live agent session (the
GitHub Copilot app Project conversation's local follow-up session, through its
question form) on 2026-12-22 for design revision `1bd0d58`. Approval covers
local implementation only; it doesn't authorize a hosted diagnostic run, the
reviewed digest-file PR, a lock or change to #185, activation or merge.

Why it matters: implementation starts automatically once you approve.

Review revision [`1bd0d58`](https://github.com/PerfectThymeTech/agentic-engineering/tree/1bd0d58cfd7ff0ea067b347e67ffb557fdac3a82/specs/254-review-history-diagnostic):
[spec](spec.md), [plan](plan.md), [15 tasks](tasks.md) in 7 phases.
Analysis pass 11 (an independent read-only review) found no unresolved
findings and no accepted risks. Passes 8–10 found D1, D2, E1 and F1; each
was fixed as the settled answers direct (Q21, Q24, Q48, Q50, Q54, Q55;
see the [ledger](gates.md)). All 16 specification checklist items are
complete. Size: 15 tasks, 4 story phases, largest phase 4.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them) |

Answer in the live agent session (`Q56: A` or `approve`), or on
[PR #257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257)
with `@copilot approve` or `@copilot Q56: B` followed by the changes.
The `P254a`–`P254j` answers settled design questions only; they don't
approve implementation. Approval doesn't authorize a hosted run (FR-015),
the reviewed digest file (its own PR) or merging.
## Live reply to P254j

@marvinbuss answered presentation `P254j` (questions at `9918fd9`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q54 A, Q55 A. As an answer line:

```text
P254j Q54: A, Q55: A
```

The coordinator's integration guidance: give auxiliary reader reads
their specified outcomes without counting them as timeline pages; respect
the sweep's own precheck before history reads; reconcile related cases in
one pass. #258 is designed separately.

## Live reply to P254i

@marvinbuss answered presentation `P254i` (questions at `e7fa580`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q52 A, Q53 A. As an answer line:

```text
P254i Q52: A, Q53: A
```

The coordinator's integration guidance: keep the fault outcome when a
reader stops early and reserve `source skipped` for intentional
non-reads; remove categories raised only after the Level 1 read.

## Live reply to P254h

@marvinbuss answered presentation `P254h` (questions at `3e3f3d5`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q46 A, Q47 B, Q48 A, Q49 A, Q50 A, Q51 A. As an answer line:

```text
P254h Q46: A, Q47: B, Q48: A, Q49: A, Q50: A, Q51: A
```

The coordinator's integration guidance: keep the implicit `metadata:
read` distinct from any new permission grant; include offline permission
parity; keep access failures ahead of ordinary source errors and `source
skipped`.

## Live reply to P254g

@marvinbuss answered presentation `P254g` in a live agent session (the
GitHub Copilot app Project conversation that coordinates this PR's local
follow-up session) on 2026-12-21: "Q39 B, Q40 A, Q41 A, Q42 A, Q43 A, Q44
A, Q45 A (recommended)". The answer line, verbatim:

```text
P254g Q39: B, Q40: A, Q41: A, Q42: A, Q43: A, Q44: A, Q45: A
```

Q39 B replaces the Q28 pre-check qualifier: compare the per-view `pages`,
`events` and `locks` counts and whether REST was read (`not required`
means no derived boundaries); leave `needs_triage` uncompared.

## Live reply to P254f

@marvinbuss answered presentation `P254f` in a live agent session (the
GitHub Copilot app Project conversation that coordinates this PR's local
follow-up session) on 2026-12-21: "A for all 17, with the Q28 and Q29
qualifiers (recommended)". The answer line, verbatim:

```text
P254f Q22: A, Q23: A, Q24: A, Q25: A, Q26: A, Q27: A, Q28: A; pre-check cross-check uses needs_triage and its report counts, Q29: A but header check REST only; GraphQL needs error-free success, Q30: A, Q31: A, Q32: A, Q33: A, Q34: A, Q35: A, Q36: A, Q37: A, Q38: A
```

## Settled

Q57 was answered (A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7950979126)
to presentation `P254k` at design revision `4eb3747`. `decisions.py`
verified the presentation and settled it (1/1 findings dispositioned, no
reply issues). The same reply asked for reviews E5016787240,
E5016787356, E5016787449 and E5016787546 to be reconciled in this design
review; all are applied to the design and tasks (T019–T021) with Q57,
and analyze reruns on the updated artifacts.

- Q57 (late name lookup at the deadline, G1): A. The request ends at its deadline; only the token-free lookup is abandoned, a late result is ignored, and no connection or credential is sent after expiry. The per-run budget and the one-at-a-time operator precaution stay. Covers: [research.md R8](research.md), [contracts/transport.md](contracts/transport.md), [tasks.md T016](tasks.md).

Q54 and Q55 were answered by @marvinbuss in a live agent session (the
GitHub Copilot app Project conversation, relayed by its coordinator) to
presentation `P254j` at design revision `246a8a6`, recorded in
[Live reply to P254j](https://github.com/PerfectThymeTech/agentic-engineering/blob/5206644/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254j).
`decisions.py` verified the presentation and settled both (2/2 findings
dispositioned, no reply issues). Applied to the design (`b0d21ea`) and
tasks (`46b67d2`); analyze reruns on the updated artifacts.

- Q54 (reader reads outside both views, C1): A. Auxiliary reader reads have fixed outcomes and count only in the request caps. Covers: [research.md R5](research.md), [transport.md](contracts/transport.md), [data-model.md](data-model.md).
- Q55 (sweep's own skip, C2): A. The sweep stage evaluates the module's own `precheck(pr)` before reading history; gates has no entry-point skip. Covers: [research.md R1](research.md).
Q52 and Q53 were answered by @marvinbuss in a live agent session (the
GitHub Copilot app Project conversation, relayed by its coordinator) to
presentation `P254i` at design revision `86a9412`, recorded in
[Live reply to P254i](https://github.com/PerfectThymeTech/agentic-engineering/blob/042d67a/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254i).
`decisions.py` verified the presentation and settled both (2/2 findings
dispositioned, no reply issues). Applied to the design (`35bcff3`) and
tasks (`143c227`); analyze reruns on the updated artifacts.

- Q52 (`source skipped` after a reader fails closed, B1): A. `source skipped` only for intentional non-reads; a fail-closed unread view keeps the R5 fault outcome. Covers: [research.md R6](research.md), [data-model.md](data-model.md).
- Q53 (grouped-response categories, B2): A. Removed from R5; raised only after the Level 1 read. Covers: [research.md R5](research.md).
Q46–Q51 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation, relayed by its coordinator) to
presentation `P254h` at design revision `8acbf27`, recorded in
[Live reply to P254h](https://github.com/PerfectThymeTech/agentic-engineering/blob/59e06f4aa5cc8cb22f9a5394810861f4089e16a8/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254h).
`decisions.py` verified the presentation and settled all 6 (6/6 findings
dispositioned, no reply issues). Applied to the spec (`bf8b5ec`), design
(`d6130e2`) and tasks (`65d5fec`); analyze reruns on the updated artifacts.

- Q46 (permission fit and `metadata: read`, A1): A. Implicit `metadata: read` fits every stage; it is a token property, not a grant. Covers: [research.md R4](research.md), [transport.md](contracts/transport.md).
- Q47 (stage job permissions, A2): B. Reviewed constants, `write` covers `read`, offline parity test. Covers: [transport.md](contracts/transport.md).
- Q48 (R5 access-fault categories, A3): A. GraphQL `errors` and null authors are `access differs`, ahead of source faults and `source skipped`. Covers: [research.md R5](research.md).
- Q49 (outcome-class comparison, A4): A. Covers: [FR-004](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q50 (thread pages, A5): A. Covers: [data-model.md](data-model.md), [transport.md](contracts/transport.md).
- Q51 (eligible boundaries, A6): A. Covers: [FR-004](spec.md#functional-requirements).
Q39–Q45 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation) to presentation `P254g` at design
revision `4d69f68`, recorded verbatim in
[Live reply to P254g](https://github.com/PerfectThymeTech/agentic-engineering/blob/101615e59ba364faef541bda15831008e88eea8f/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254g).
`decisions.py` verified the presentation and settled all 7 (7/7 findings
dispositioned, no reply issues). Applied to the spec (`a6234c5`), design
(`d80002f`) and tasks; analyze reruns on the updated artifacts.

- Q39 (pre-check `needs_triage`, U1): B. Compare the per-view report counts and whether REST was read; `needs_triage` isn't compared. Replaces Q28's pre-check qualifier. Covers: [FR-004](spec.md#functional-requirements).
- Q40 (reader fails closed or returns early, U2): A. Fixed reader-category table (research.md R5); a repeated last-page cursor is `partial page`. Covers: [FR-004](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q41 (stage-job scopes, C1): A. An accepted permission set must fit the stage job's compiled permissions. Covers: [research.md R4](research.md), [transport.md](contracts/transport.md).
- Q42 (Q24 B rejection reason, I1): A. Covers: [plan.md](plan.md).
- Q43 (before the first observation, U3): A. `GET /rate_limit` first, the run record second. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q44 (`reference=` on refusal, F6): A. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q45 (`--jq .head.sha`, L2): A. Covers: [transport.md](contracts/transport.md).
Q22–Q38 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation) to presentation `P254f` at design
revision `b3ac773`, recorded verbatim in
[Live reply to P254f](https://github.com/PerfectThymeTech/agentic-engineering/blob/d4e44a3711486eee69c6ec51f78de999d0e5a168/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254f).
`decisions.py` verified the presentation and settled all 17 (18/18
findings dispositioned, no reply issues). Applied to the spec (`8e5671a`),
design (`4a77d56`) and tasks (`4a63e13`); analyze reruns on the updated
artifacts.

- Q22 (constitution: linter and rejected alternatives, K1): A. plan.md names actionlint and lists every research.md alternative with its reason. Covers: [plan.md](plan.md).
- Q23 (approval edits between runs, I1): A. Any edited approval is refused (`approval edited`). Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).
- Q24 (request-purpose faults and actor batching, I2, I3): A. Reader read, actor enrichment and diagnostic reads have one fault table; one actor query document per batch of ≤100 IDs; unreadable authorization values refuse. Covers: [FR-002, FR-004, FR-006](spec.md#functional-requirements).
- Q25 (FR-005 wording, Q13 text, I4): A. Only `agree` is the stage's evidence; Q13 marked as refined by Q17; "as metadata" dropped. Covers: [FR-005](spec.md#functional-requirements).
- Q26 (verifiable caps, I6): A. Per-request and Node-child timeouts; run budget from `created_at`; headroom-minus-cost rule. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q27 (refused and stopped log shapes, I7): A. Five stage lines and the run line in every run. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q28 (start and boundary records, U1): A with "pre-check cross-check uses needs_triage and its report counts". One reviewed derivation, cross-checked against the reader's decision (`reader decision differs`). Covers: [FR-003, FR-004](spec.md#functional-requirements).
- Q29 (identity and visibility evidence, U2): A with "header check REST only; GraphQL needs error-free success". Covers: [FR-002](spec.md#functional-requirements).
- Q30 (trust inputs and gates' code selection, U3): A. `SDD_MAINTAINERS` and `BLOCKED_USERS` from repository variables; `pulls/{pr}/files` decides `gates ran PR code`. Covers: [transport.md](contracts/transport.md), [dispatch-and-approval.md](contracts/dispatch-and-approval.md).
- Q31 (workflow before safeguards, C1): A. T012 depends on T013 and follows it. Covers: [tasks.md](tasks.md).
- Q32 (exact field citations, C2): A. Covers: [tasks.md](tasks.md).
- Q33 (FR-003 sources, I5): A. Exhaust only requested sources. Covers: [FR-003](spec.md#functional-requirements).
- Q34 (terminal page without a cursor, I8): A. Covers: [data-model.md](data-model.md).
- Q35 (eligibility guards, C3): A. Covers: [tasks.md](tasks.md).
- Q36 (leak scan over all output, C4): A. Covers: [SC-003](spec.md#measurable-outcomes).
- Q37 (outcome spellings, `input changed`, T1): A. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q38 (FR-014 task mapping, C5): A. Covers: [FR-014](spec.md#functional-requirements).
Q16–Q21 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7921094228)
to presentation `P254e` at design revision `47cd946` and applied to the
spec, design and tasks; analyze reruns on the updated artifacts.

- Q16 (GraphQL actor identity, U2): A. A separately reviewed, bounded read-only `nodes(ids:)` actor query after the reader finishes; it counts against the caps and fails closed (`graphql inconsistent`, `invalid record`). Covers: [FR-004](spec.md#functional-requirements), [research.md R1](research.md).
- Q17 (eligibility-at-later-head rule, I3, I4): A. `incident_head` is no scope gate and is compared only to classify; one predicate and precedence in FR-005, R6 and the state machine, with tests. Covers: [FR-002](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q18 (scope mismatch outcome, I5): A. A mismatch at authorization refuses the run (`approval mismatch`); a head that moves later is a stage's `scope mismatch`. Covers: [FR-002](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q19 (pre-check control tests, C2): A. Exact 19/7 counts in both views for every Level 1 stage, plus a skipped-REST pre-check case. Covers: [SC-001](spec.md#measurable-outcomes), [tasks.md T008, T009](tasks.md).
- Q20 (rejecting a different incident, U3): B. The run checks repository, PR and version; the digest file's independent review verifies the incident. Covers: [FR-004](spec.md#functional-requirements).
- Q21 (visibility faults, I6): A. Reader-endpoint 403/404, hidden or `ghost` actors and `null` nodes are `access differs`; only the diagnostic's own completeness and binding reads stop with `visibility uncertain`. Covers: [FR-002](spec.md#functional-requirements), [FR-006](spec.md#functional-requirements).

Q12–Q15 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7919997964)
to presentation `P254d` at design revision `cf365e3` and applied to the
spec, design and tasks; analyze reruns on the updated artifacts.

Q11 was answered (A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7913973897)
to presentation `P254c` at spec revision `190c9a0`. Q1–Q7 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
to presentation `P254a` at spec revision `790766f`. Q8–Q10 were answered
in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7910254088)
to presentation `P254b` at spec revision `ef78d1f`. All are integrated
under `## Clarifications` in [spec.md](spec.md).

- Q1 (#247 contract dependency): A. Clarify and plan continue; analyze and implementation approval wait until #247's revised contract is human-approved. Covers: [FR-014](spec.md#functional-requirements).
- Q2 (pre-check reader equivalence): A. Run the digest-checked, byte-for-byte extracted trusted script with a read-only client. Covers: [FR-002](spec.md#functional-requirements).
- Q3 (token scopes): A. `GITHUB_TOKEN` with read scopes only; matching effective access needs demonstrated equal read visibility. Covers: [FR-002](spec.md#functional-requirements).
- Q4 (private identity reference): short answer "Compare independently reviewed aggregate digests". The reference stays out of hosted runs; runs compare reviewed aggregate digests. Covers: [FR-004](spec.md#functional-requirements). Q8 and Q9 follow from it.
- Q5 (run approval): B. A dispatch input links the written approval, verified before any read. Covers: [FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements). Q10 follows from it.
- Q6 (caps): A. 20 pages per view; 60 requests and 3 minutes per stage; 200 requests and 10 minutes per run; 50% rate-limit reserve; 2-minute exit reserve. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q7 (outcome location and conclusion): A. Run log only; the conclusion reflects only whether the diagnostic ran safely. Covers: [FR-007](spec.md#functional-requirements).
- Q8 (digest granularity): A. Per view, reviewed start-sequence and boundary-set digests, start and boundary counts and a cut-off; events after the cut-off are drift. Only these, never the private source. Covers: [FR-004](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q9 (digest location): A. A versioned default-branch file from its own independently reviewed PR, read only from the trusted checkout. Covers: [FR-004](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements).
- Q10 (approval acceptance): A. A maintainer's comment under the existing rule, naming repository, PR, head SHA and reference version; the approval ID is in the run name and each approval allows one run. The reply adds: prove single use under concurrent attempts, reruns and delayed run visibility, or stop before the diagnostic. Covers: [FR-008](spec.md#functional-requirements), [FR-010](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes). Q11 follows from it.
- Q11 (proof of single use): A. The approval also names the diagnostic workflow file and run number; the job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match and `GITHUB_RUN_ATTEMPT` is 1. The listing check is an extra refusal, never proof. Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).

- Q12 (boundary eligibility, I1): A. `Boundary.eligible` (per #215's rule) joins the canonical Boundary record and the boundary digest; T004 tests that one flipped eligibility changes it. Covers: [FR-004](spec.md#functional-requirements), [data-model.md](data-model.md#canonical-records-r5).
- Q13 (scope order and head binding, I2): B. Scope first; the live head equals the approval's head only, and `incident_head` is metadata. The reply adds: #185's head moved from `e4da6d6` to `c12efc1`; a boundary-eligibility mismatch at a later head yields `equivalence not established`, never `agree`. Covers: [FR-002](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q14 (what the reviewed digests encode, U1): A. The complete verified incident set (19 starts, 7 boundaries) in each view's own IDs. Covers: [FR-004](spec.md#functional-requirements).
- Q15 (tests for the reconciled digest fields, C1): A. T004 cites `Reviewed digest set.incident_head` and `.report` and rejects a missing or non-hex head and a missing or empty report. Covers: [tasks.md T004](tasks.md#phase-2-foundational-blocking-prerequisites).
