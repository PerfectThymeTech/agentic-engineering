---
feature: 254-review-history-diagnostic
gate: analyze
round: 12
status: open
presentation_id: P254n
---

# Open questions: analyze round 12

**Presentation ID: `P254n`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254n Q66: A, Q67: A, Q68: A, Q69: A, Q70: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open.
`Q66: yes` or `Q66: recommended` accepts that recommendation. A short
answer allows ten words. Write `accept Qn: <reason>` to accept a MEDIUM or
LOW finding as a known risk.

Revision: design at commit `6da9441`, which applies the `P254m` answers
(Q63–Q65, all A;
[PR #257 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7953237054))
to spec.md FR-006, research.md R5, R7 and R8, the contracts,
data-model.md, quickstart.md, plan.md and tasks T019 and T020 (reworded,
no tasks added). Pass 15 is an independent read-only rescan. The agent
checked each finding against the reader code and tests, and found 5
findings in 5 decisions. All 5 are ready, none is CRITICAL and none is
blocked. Implementation approval is asked separately after a clean pass.

Reader drift after the scan: merging main at `027bdc2` brought in #253's
grouped-claim recovery. That merge changed `tooling/ci/triage_sweep.py`
(`_choose_group`, the `original_response` call sites, `validate_group`,
`_review_nodes`) and `tooling/ci/triage_decisions.py` (selection
refusals). The 142 feature tests pass on the merge, but pass 15 didn't
analyze these paths, and the line numbers cited above refer to the readers
before the merge. The next analyze pass rescans the merged readers before
any approval request. No answer is needed for this.

### Analysis scan

```json
{"revision": "6da9441", "pass": 15, "finding_ids": ["K1", "K2", "K3", "K4", "K5"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| K1 | Inconsistency | HIGH | research.md R5 *Auxiliary shape and acceptance*; tasks.md T019; tooling/ci/review_history_diagnostic.py:1579-1590 | R5 says a script-accepts/derivation-rejects difference is `reader decision differs`, but the pre-check report exposes only coverage, the label and timeline reads and `not required`, not acceptance for each source. If another boundary already needs REST, the difference changes no compared value |
| K2 | Factual error | HIGH | research.md R5 table; quickstart.md rows 58–62 | Some envelope and field cases are misclassified for one reader. With GraphQL `data: {}`, the pre-check gets an undefined `node` and rejects at `!node`, while gates and sweep raise `KeyError` at `data["node"]`. `data: null` throws in Python too, and an explicit `node: null` stays on the access path. A truthy non-string login also throws at Python's `login.lower()`. JS `.exec(c.body)` coerces a one-element array that holds a valid command, so only a numeric body is a clean rejection example |
| K3 | Inconsistency | HIGH | quickstart.md rows 60–62; tasks.md T019; tooling/tests/test_review_history_diagnostic.py:1719, 1788–1803 | A reached pre-check throw exits `check()` before any later source is read and before `timeline` can become `not required`. The existing fixtures change only `created_at`, so the earlier `c.updated_at !== c.created_at` guard rejects the source before `stamp()` runs. Their fault expectations can't hold under Q63 |
| K4 | Coverage gap | HIGH | tasks.md T020; tooling/tests/test_review_history_diagnostic.py:2004–2014 | `test_two_concurrent_dispatches_naming_one_approval` expects authorization with `runs=[]`. Under complete-or-refuse (Q59, Q65), an empty listing refuses. T020 doesn't name this test and requires the remaining authorization tests to pass unchanged |
| K5 | Inconsistency | MEDIUM | spec.md FR-006, SC-005; research.md R8; contracts/transport.md Caps | FR-006 says *each* request ends at the earlier deadline. R8 bounds the first two requests (the run and its `created_at`) only by the job timeout, because the run deadline isn't known until the second response |

Checked and not raised: J1–J6 are resolved except as K1–K3 say. The
last-page 1–100 rule agrees across R7, check 7, transport.md, data-model.md
and quickstart.md. The once-only exit reserve and the deadline arithmetic
agree across FR-006, SC-005, R8 and transport.md. T019 and T020 stay
test-first with a `Check:`, and no constitution principle conflicts. The
escalated review threads (E5017077029, E5017077125, E5017341800 and the
round-7 escalations) wait for your `triage:` decisions in those threads.
They aren't analyze findings and aren't raised here.

## Ready

### Q66: How should the pre-check cross-check detect an acceptance difference? (K1)

**Finding K1 (HIGH).**

| Option | Description |
| --- | --- |
| A | **Recommended.** R5 makes `reader decision differs` conditional on a difference the cross-check can observe in the report, such as REST read or `not required`, a decisive-boundary count or the stage outcome. It says that a difference the report can't show isn't detected. T019 keeps the extra-author-field case on an isolated thread, where that difference alone flips REST use, and separates the unchanged JS verdict from the independent derivation. |
| B | Remove the per-source mismatch rule from R5. The FR-004 aggregate comparison is the only production rule, and the mismatch example lives only in the explicitly scoped T019 fixture. |

Covers: [FR-004](spec.md#functional-requirements), [research.md R5](research.md), [tasks.md T019](tasks.md).

### Q67: Correct the per-reader failure table? (K2)

**Finding K2 (HIGH).**

| Option | Description |
| --- | --- |
| A | **Recommended.** Split the GraphQL envelope rows by reader in R5 and quickstart.md. For `data: {}`, the pre-check rejects and gates and sweep have a shape fault. For `data: null`, both readers have a shape fault. An explicit `node: null` and GraphQL `errors` stay `access differs` with their precedence. Name the Python `login.lower()` throw for a truthy non-string login, and narrow the REST-body rejection example to a numeric body. T019 asserts each pair. |
| B | Mark the R5 table as illustrative. The T019 test matrix, run against the unchanged readers, decides these cases, and quickstart.md points to it. |

Covers: [FR-002](spec.md#functional-requirements), [research.md R5](research.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).

### Q68: How should the pre-check fault fixtures be split? (K3)

**Finding K3 (HIGH).**

| Option | Description |
| --- | --- |
| A | **Recommended.** Split the fixtures. A rejection reaches the later valid completion with no auxiliary fault. A genuine reached throw, such as a truthy non-string `user.login` or an invalid `created_at` with `updated_at` equal to it, yields `rest incomplete` with REST unread and no later source read. T019 names both existing fixtures (test lines 1719 and 1788–1803), and quickstart.md rows 60–62 say the same. |
| B | Keep the two-source fixture only as a rejection control, and test fault precedence separately with one reached throw and no later source. |

Covers: [FR-002](spec.md#functional-requirements), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).

### Q69: Fix the concurrent-dispatch authorization test? (K4)

**Finding K4 (HIGH).**

| Option | Description |
| --- | --- |
| A | **Recommended.** Add `test_two_concurrent_dispatches_naming_one_approval` to T020. `[this run]` authorizes, `[this run, other run naming the approval]` refuses with `approval reused`, and the wrong-run-number assertion stays. |
| B | Keep the empty listing in that test as an explicit `approval reused` case, and add a separate positive control that lists only this run. |

Covers: [FR-008](spec.md#functional-requirements), [tasks.md T020](tasks.md).

### Q70: State the bootstrap exception in FR-006? (K5)

**Finding K5 (MEDIUM).**

| Option | Description |
| --- | --- |
| A | **Recommended.** State R8's two-request bootstrap in FR-006, SC-005 and transport.md. The run read and the `created_at` read are bounded only by the job timeout. After that, authorization requests use the run deadline, and stage requests and the Node child use the earlier of the stage and run deadlines. This is a spec change, so clarify and every later gate reopen. |
| B | Define the bound as the earliest *applicable* deadline, and cross-reference R8's bootstrap rule from FR-006, SC-005 and transport.md. This is also a spec change. Or accept it as a known risk (`accept Q70: <reason>`). |

Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes), [research.md R8](research.md), [contracts/transport.md](contracts/transport.md).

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

Q63–Q65 were answered (all A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7953237054)
to presentation `P254m` at design revision `2759580`. `decisions.py`
verified the presentation and settled all three (6/6 findings
dispositioned, no reply issues). The pass-14 scan (J1–J6) is preserved
at [`cda7330`](https://github.com/PerfectThymeTech/agentic-engineering/blob/cda7330b51b21ff64fed13c5be4071ea4b2e8866/specs/254-review-history-diagnostic/questions.md#analysis-scan).
Applied in one revision to the spec (FR-006), the design and the
existing tasks (T019, T020); the spec change reopened clarify and every
later gate, and analyze reruns on the updated artifacts. Open review
threads on the same points (the last runs page, the numeric-body
fixture) are covered by these answers, not reopened.

- Q63 (reader parity precision, J1, J2, J3): A. R5 names the actual failure point per input and reader, separating a rejection, a local throw (shape fault) and an API error with the existing access precedence; the pre-check's acceptance is the unchanged script's own, consumed as is through its verdict, with no Python revalidation, and an accepted `groupCompleted` only suppresses that escalation; T019 turns the numeric-body fixtures into rejection tests, uses genuine reached faults and asserts exact boundary identities on an isolated thread. Covers: [research.md R5](research.md), [contracts/transport.md](contracts/transport.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).
- Q64 (FR-006 request deadline, J4): A. Each request, and the Node child, ends at the earlier of its stage deadline and the run deadline (`created_at` + 10 minutes); the 2-minute exit reserve is deducted once, inside the 12-minute job. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes), [research.md R8](research.md).
- Q65 (last runs page and reuse fixtures, J5, J6): A. The last page must hold 1–100 runs, otherwise `approval reused`; T020 adds oversized and empty last-page refusals and builds the prior-use tests as paired listings that both contain this run and differ only in the earlier run's approval ID. Covers: [research.md R7](research.md), [contracts/transport.md](contracts/transport.md), [contracts/dispatch-and-approval.md](contracts/dispatch-and-approval.md), [data-model.md](data-model.md), [quickstart.md](quickstart.md), [tasks.md T020](tasks.md).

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
