---
feature: 254-review-history-diagnostic
gate: analyze
round: 11
status: open
presentation_id: P254m
---

# Open questions: analyze round 11

**Presentation ID: `P254m`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254m Q63: A, Q64: A, Q65: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open.
`Q63: yes` or `Q63: recommended` accepts that recommendation. A short
answer allows ten words. Write `accept Qn: <reason>` to accept a MEDIUM or
LOW finding as a known risk.

Revision: design at commit `2759580`, which applies the `P254l` answers
(Q58–Q62, all A;
[PR #257 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7951538281))
to research.md R4, R5, R7 and R8, the contracts, data-model.md,
quickstart.md, plan.md and tasks T017 and T019–T021. The spec didn't
change. Pass 14 (an independent read-only rescan, checked against the
reader code and tests by the agent) found 6 findings in 3 decisions, all
ready; none is CRITICAL or blocked. Implementation approval is asked
separately after a clean pass.

### Analysis scan

```json
{"revision": "2759580", "pass": 14, "finding_ids": ["J1", "J2", "J3", "J4", "J5", "J6"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| J1 | Inconsistency | HIGH | research.md R5 *Auxiliary shape and acceptance*; quickstart.md rows 61–62; tasks.md T019 | The named shape-fault points don't match where the readers fail: the pre-check's `.exec(c.body)` coerces a non-string body and doesn't throw, while `c.user.login.toLowerCase()` and `stamp(c.created_at)` can; Python's `node["body"] == source["body"]` rejects a numeric body without throwing, and a missing timeline `source["node_id"]` raises before any node request |
| J2 | Inconsistency | HIGH | research.md R5; tasks.md T019 | Replaying the pre-check through a `groupSource` prefilter and then `with_group_history` re-applies Python's exact `author` match and re-rejects sources the pre-check accepts; and `groupCompleted` suppresses an escalation (sdd-review-triage.md:288), it doesn't create a completion boundary |
| J3 | Inconsistency | HIGH | tasks.md T019 `Check:`; tooling/tests/test_review_history_diagnostic.py:692, 1281, 1312, 1732 | Four feature-owned tests set a node `body` to `123` and expect `graphql inconsistent`, but both readers reject that value (source uncredited), so under R5 it isn't a fault |
| J4 | Inconsistency | HIGH | spec.md FR-006; research.md R8; contracts/transport.md Caps | FR-006 gives each request "the remaining stage or run budget minus the exit reserve", which would shorten a 3-minute stage to 1; R8 (Q62 A) deducts the reserve once, in the run deadline only |
| J5 | Underspecification | MEDIUM | research.md R7; contracts/transport.md Pagination; contracts/dispatch-and-approval.md check 7; tasks.md T020 | The last runs page is unconstrained: with `per_page=100`, a last page over 100 entries, or an empty page linked after a full one, still satisfies the count rules |
| J6 | Coverage gap | MEDIUM | tasks.md T020; tooling/tests/test_review_history_diagnostic.py:2029-2037 | `test_a_listing_showing_prior_use_refuses` lists only the earlier run, so under complete-or-refuse it refuses for the missing own ID, not for reuse |

Checked and not raised: H1, H4 and H7–H10 are resolved; H2, H3, H5 and
H6 are resolved except as J1–J4 say. The joint budget is right
(200 − 20 listing pages − 6 other authorization reads = 174). Every FR and
SC still maps to tasks, T016 and T019–T021 stay test-first with a
`Check:`, T018 stays last, and no constitution principle conflicts.
Review thread E5017341800 (round 6: keep the workflow non-dispatchable
until T016 passes) waits for your `triage:` decision in that thread; it
isn't an analyze finding and isn't raised here.

## Ready

### Q63: How precise should reader parity be? (J1, J2, J3)

**Findings J1, J2, J3 (HIGH).** The settled Q58 A rule (each stage uses
its own reader's acceptance, in its own order) is right, but R5 and T019
name failure points the readers don't have, replay the pre-check through
Python's stricter `author` check, and keep four tests that call a
reader-rejected value a fault.

| Option | Description |
| --- | --- |
| A | **Recommended.** Name the actual failure point per input and reader in R5 (timeline item, REST comment, GraphQL node), separating a rejection (source uncredited), a local throw (shape fault) and an API error, with the existing access precedence. The pre-check derivation consumes the JS acceptance result as is, without Python revalidation, and treats an accepted `groupCompleted` as suppressing that escalation. T019 turns the numeric-body fixtures at lines 692, 1281, 1312 and 1732 into rejection tests, uses a genuine reached failure (for example a missing timeline `node_id`, or a non-string `login` or `created_at` for the pre-check) for fault and precedence tests, and asserts exact boundary identities on an isolated thread so the REST-read flip is observable. |
| B | Fix only the J1 and J2 wording; keep the numeric-body tests by labeling a wrong field type a diagnostic-only fault, stricter than both readers (Q58 A allows stricter checks only when labeled). |

Covers: [FR-002](spec.md#functional-requirements), [research.md R5](research.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).

### Q64: Align FR-006 with the request deadline? (J4)

**Finding J4 (HIGH).** FR-006 reads "a timeout equal to the remaining
stage or run budget minus the exit reserve". R8 and transport.md (Q62 A)
use the earlier of stage start + 3 minutes and `created_at` + 10 minutes,
because the 2-minute exit reserve is already the gap between the
10-minute run cap and the job's `timeout-minutes: 12`.

| Option | Description |
| --- | --- |
| A | **Recommended.** Reword FR-006 to say each request, and the Node child, ends at the earlier of its stage deadline and the run deadline, the run deadline being `created_at` + 10 minutes, which leaves the 2-minute exit reserve inside the 12-minute job. This is a spec change: clarify and every later gate reopen; the plan and tasks need no other change. |
| B | Keep FR-006 as written and record in R8 how it's read (the "run budget" is the 12-minute job, so the reserve is deducted once; stage deadlines aren't shortened). No gate reopens, but the spec text still reads as deducting the reserve from each stage. |

Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes), [research.md R8](research.md), [contracts/transport.md](contracts/transport.md).

### Q65: Constrain the last runs page and fix the reuse fixtures? (J5, J6)

**Findings J5, J6 (MEDIUM).**

| Option | Description |
| --- | --- |
| A | **Recommended.** In R7, transport.md and check 7, require the last page to hold 1–100 runs (otherwise refuse with `approval reused`). T020 adds refusal tests for an oversized and an empty last page, and builds the prior-use tests as paired listings that both contain this run and differ only in the earlier run's approval ID. |
| B | Fix only the J6 fixtures and accept J5 as a known risk (`accept Q65: <reason>`). |

Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes), [research.md R7](research.md), [tasks.md T020](tasks.md).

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

Q58–Q62 were answered (all A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7951538281)
to presentation `P254l` at design revision `e3e7b62`. `decisions.py`
verified the presentation and settled all five (10/10 findings
dispositioned, no reply issues). The pass-13 scan (H1–H10) is preserved
at [`f5ce968`](https://github.com/PerfectThymeTech/agentic-engineering/blob/f5ce9683067b05e1fb0df3a0418485d98d59c044/specs/254-review-history-diagnostic/questions.md#analysis-scan).
Applied to the design and the existing tasks (T017, T019–T021) in one
revision; the spec didn't change, and analyze reruns on the updated
artifacts.

- Q58 (auxiliary reader parity, H2, H3): A. Each stage applies its own reader's rule in that reader's order; a shape fault is only a field the reader dereferences, where it dereferences it; stricter checks are diagnostic-only; T019 asserts boundaries, not only the aggregate cross-check. Covers: [research.md R5](research.md), [contracts/transport.md](contracts/transport.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).
- Q59 (listing lag, H4, H5): A. Complete or refuse stays, including this run's own ID; lag consumes the approval and the operator requests a new one; the run listing is read envelope-aware, and T020 updates the two empty-listing tests. Covers: [research.md R7](research.md), [contracts/dispatch-and-approval.md](contracts/dispatch-and-approval.md), [contracts/transport.md](contracts/transport.md), [quickstart.md §3](quickstart.md), [tasks.md T017, T020](tasks.md).
- Q60 (revision binding claim, H1): A. The diagnostic runs the default-branch readers at its own checkout (`GITHUB_SHA`) and claims nothing about a past hosted run's bytes; T021 sets `GITHUB_SHA` in the shared CLI fixture. Covers: [research.md R4](research.md), [plan.md](plan.md), [tasks.md T021](tasks.md).
- Q61 (combined request budget, H7): A. The run caps bound the listing, authorization and stages together; T020 tests stage traffic reaching `run request cap` after a complete 20-page listing. Covers: [research.md R7, R8](research.md), [plan.md](plan.md), [contracts/transport.md](contracts/transport.md), [tasks.md T020](tasks.md).
- Q62 (editorial, H6, H8, H9, H10): A. Each request's deadline is the earlier of stage start + 3 minutes and `created_at` + 10 minutes with no further deduction; Phase 8 has a shared title; T017 has a manual `Check:`; the research introduction points here. Covers: [research.md](research.md), [contracts/transport.md](contracts/transport.md), [tasks.md](tasks.md).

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
