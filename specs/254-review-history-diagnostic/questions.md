---
feature: 254-review-history-diagnostic
gate: analyze
round: 20
status: open
presentation_id: P254q
---

# Open questions: analyze round 20

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P254q Q76: A, Q77: A`. Copy the presentation ID
  `P254q`.
- **In a live agent session**, answer in chat when the agent asks.

Name any or all ready IDs in one reply. Omitted items stay open.
`Q76: yes` or `Q76: recommended` accepts that recommendation. Short answers
allow ten words. Write `accept Qn: <reason>` to accept one of these MEDIUM
findings as a known risk instead.

**Presentation `P254q`** · design revision `aa36d3e` · gate analyze ·
ready Q76, Q77 · prior presentations `P254a`–`P254p`.

This pass reviews the design change that follows your decision on review
E5034153418
([discussion_r5034728711](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034728711),
on the evidence in
[discussion_r5034580164](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034580164)):
when a reader fails closed with an error that names no view and no
recorded transport fault, and the stage's records leave a possible throw
site in both views, the stage reports `equivalence not established`
(`fault source unknown`); a possible throw site in only one view keeps
that view's outcome. Changed: [spec](spec.md) FR-004, FR-005, an edge
case and a clarification entry; [research](research.md) R5 *Unproven
fault source* and R6; [data model](data-model.md) state machine;
[outcome log contract](contracts/outcome-log.md) (one new fixed reason);
[quickstart](quickstart.md) one row; [plan](plan.md) summary and
rejected alternatives; [tasks](tasks.md) Phase 10 (T027, T028). No new
reader, no copy of `groupSource`, no host signal, no transport change.
Implementation approval is asked separately once these are settled.

### Analysis scan

```json
{"revision": "aa36d3e", "pass": 20, "finding_ids": ["F1", "F2"]}
```

## Ready

## Q76: Position of `fault source unknown`

**Question:** Where should `equivalence not established` (`fault source unknown`) rank in the R6 outcome precedence? (F1 MEDIUM)

Why it matters: it decides whether a proven head change, drift, input change or access fault still prints when the fault's view is unknown.

**Recommended:** Option A: it replaces only the guess between the two view-fault outcomes, so every proven outcome that already outranks them keeps winning ("preserve precise attribution when proven").

| Option | Description |
| --- | --- |
| A | In place of `rest incomplete` and `graphql inconsistent`: after `source skipped` and `eligibility at later head`, before `rest incomplete` (as drafted in `aa36d3e`) |
| B | With the binding reasons: after `reader decision differs`, before `observation changed` |
| Short | Provide a different short answer (10 words) |

Depends on: none. Covers: [spec FR-005](spec.md#functional-requirements); F1 MEDIUM at `aa36d3e`, research.md R6, data-model.md Outcome state machine; no attributable human answer for the position ([discussion_r5034728711](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034728711) sets the outcome, not its rank).
Scope, premises and consequences: Level 1 stages only. Neither option can reach `agree`. With B, a stage whose head changed during the run and whose fault source is unknown prints `fault source unknown` instead of `head changed`.

## Q77: A matched node followed by a later thread throw

**Question:** Should a pre-check run whose last read is an object node for a source whose `created_at` `stamp()` rejects, followed by a later thread value the script throws on, report `fault source unknown`? (F2 MEDIUM)

Why it matters: when the node actually matched, the script really threw on the REST source, but only the node comparisons in `groupSource` show that.

**Recommended:** Option A: elimination over the records is the only rule that needs no Python copy of `groupSource`'s node comparisons, which your decision rules out.

| Option | Description |
| --- | --- |
| A | Yes: both views hold a possible throw site, so `fault source unknown`; the existing object-node subtest with the later thread moves (T027) |
| B | No: a node whose compared fields equal the REST source proves `stamp()` was reached, so `rest incomplete` (evaluates part of `groupSource` in Python) |
| Short | Provide a different short answer (10 words) |

Depends on: none. Covers: [research R5 *Unproven fault source*](research.md), [T027](tasks.md#phase-10-cross-cutting-unproven-fault-source-review-e5034153418); F2 MEDIUM at `aa36d3e`; evidence [discussion_r5034580164](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034580164).
Scope, premises and consequences: pre-check only (gates and sweep per T027's matrix). Without the later thread value, the same records keep `rest incomplete`. B conflicts with "do not duplicate groupSource" in discussion_r5034728711.

## Blocked

None.

## Earlier approval (design `f1f7fb2`, superseded by the E5034153418 design change)

### Q75: Implementation approval (answered A at `f1f7fb2`; doesn't cover the Phase 10 design)

**Question:** Do you approve the spec, plan, and tasks for implementation?

**Answer:** A. @marvinbuss approved the spec, plan and Phase 9 tasks T026,
T022, T023 and T024 at `f1f7fb22916c4306e3f66c98837eadd7d19e1fc8` in the
GitHub Copilot app Project form, relayed in
[PR #257 comment 7960589455](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7960589455)
on 2026-12-22, for offline implementation only: the restricted context for
the unchanged pinned reader, Node 24 through the SHA-pinned
`actions/setup-node` step in the two approved jobs, the fail-closed
capability check and the guarded workflow comparison test. It doesn't
authorize a hosted diagnostic, dispatch, lock, digest update, change to
#185, settings or permission changes, thread closure, ready-for-review or
merge.

Why it matters: implementation of the open Phase 9 tasks (T026, T022,
T023 and T024) starts automatically once you approve.

Review revision [`f1f7fb2`](https://github.com/PerfectThymeTech/agentic-engineering/tree/f1f7fb22916c4306e3f66c98837eadd7d19e1fc8/specs/254-review-history-diagnostic):
[spec](spec.md), [plan](plan.md), [25 tasks](tasks.md) in 9 phases
(21 done under the earlier approvals, 4 open in Phase 9). It includes
the Q72 A restricted `node:vm` context (`fc7513c`, `856f4d2`), the Q73 B
Node 24 selection through `actions/setup-node` pinned to the v7.2.0
commit SHA in the diagnostic job and `ci.yml`'s `Harness checks` job,
with the fail-closed `vm.constants.DONT_CONTEXTIFY` check kept
(`5a089fd`, `f796929`), and the Q74 A guard on the merge-base workflow
diff test (`f1f7fb2`). The `ci.yml` step is the only change to an
existing workflow; you chose it in Q73 B, and it's recorded as a
Constitution IV note in [plan.md](plan.md). Analysis pass 19 (an
independent read-only rescan of every artifact) found no unresolved
findings and no accepted risks. All 16 specification checklist items
are complete. Size: 25 tasks, 4 story phases, largest phase 6.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them) |

Answer on
[PR #257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257)
with `@copilot approve` (or `@copilot Q75: A`), or `@copilot Q75: B`
followed by the changes, or in a live agent session. The `P254a`–`P254p`
answers settled design questions only; they don't approve
implementation. Approval doesn't authorize a hosted diagnostic run or
dispatch (FR-015), a lock or change to #185, the reviewed digest file
(its own PR), settings or permission changes, thread closures,
ready-for-review or merging. The isolation thread E5018654019 and the
other escalated review threads still wait for your decisions in those
threads; they aren't analyze findings.

## Settled

- Q74 (analyze gate, round 18, presentation `P254p`, lifetime of the
  merge-base workflow diff test, F1 MEDIUM at `f796929`): **A.**
  @marvinbuss selected Q74: A in the GitHub Copilot app Project form for
  design `f796929`, relayed in
  [PR #257 comment 7959990964](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7959990964)
  on 2026-12-22; `decisions.py` matched it to `P254p` with no reply
  issues. Applied in `f1f7fb2`: T026 now runs
  `test_no_existing_workflow_file_changed` only while the diff from the
  merge base adds the diagnostic workflow, skips with a reason otherwise,
  keeps its assertions while it runs and adds a guard-skip test;
  research.md R9 says the same. The Q73 B Node 24 decision is unchanged.
  The question as asked is preserved at
  [`fd4cf85`](https://github.com/PerfectThymeTech/agentic-engineering/blob/fd4cf85d58faf36a02ecd8bdd7e7d4f961633002/specs/254-review-history-diagnostic/questions.md).

- Q73 (analyze gate, round 17, presentation `P254o`, minimum Node for the
  pre-check `vm` context, F1 HIGH at `856f4d2`): **B.** @marvinbuss
  selected Q73: B in the GitHub Copilot app Project form for design
  `856f4d2`, relayed in
  [PR #257 comment 7958318914](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7958318914)
  on 2026-12-22; `decisions.py` matched it to `P254o` with no reply
  issues. Applied in `5a089fd` and `f796929`: Node 24 through
  `actions/setup-node` pinned to the v7.2.0 commit SHA, with
  `node-version: 24`, `package-manager-cache: false` and `token: ''`, in
  the diagnostic job and in `ci.yml`'s `Harness checks` job (research.md
  R3 *Node runtime*, R9; plan.md Technical Context, Primary Dependencies,
  Constitution Check IV and VI, rejected alternatives;
  contracts/transport.md; quickstart.md; new task T026). Q73 A's
  fail-closed `vm.constants.DONT_CONTEXTIFY` check and its
  missing-capability test stay in T022. The plan and task change reopened
  tasks, analyze, approval, implement and converge. It doesn't authorize
  implementation, a workflow edit before approval, a hosted run, dispatch,
  a digest update, a change to #185, thread closure, settings or
  permission changes, ready-for-review or merge. The question as asked is
  preserved at
  [`e3eb864`](https://github.com/PerfectThymeTech/agentic-engineering/blob/e3eb8648731d0ee45aee621f100ea28527b824da/specs/254-review-history-diagnostic/questions.md).

- Q72 (converge gate, round 2, pre-check isolation, E5018654019): **A.**
  @marvinbuss selected Q72: A at `d9a8707` in the GitHub Copilot app
  Project form, relayed in
  [PR #257 comment 7957527543](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7957527543)
  on 2026-12-22. The offline design changed to run the unchanged,
  digest-pinned script in a restricted `node:vm` context, documented as
  detection of unexpected use by the reviewed script and not as a security
  boundary for untrusted code: research.md R3 *Execution context* and
  *Limitations*, plan.md, contracts/transport.md, quickstart.md and Phase 9
  (T022–T024) in `fc7513c` and `856f4d2`. The plan change reopened tasks,
  analyze, approval, implement and converge. It doesn't authorize
  implementation, a hosted diagnostic, dispatch, a digest update, a change
  to #185, thread closure, settings or permission changes, ready-for-review
  or merge. The question as asked, with options A and B, is preserved at
  [`d9a8707`](https://github.com/PerfectThymeTech/agentic-engineering/blob/d9a87074d7cd5e75f82562ba1fbb37297b550b55/specs/254-review-history-diagnostic/questions.md).

- Q71 (analyze gate, implementation approval): **Question:** Do you approve the spec, plan, and tasks for implementation?

**Answer:** A. @marvinbuss approved the spec, plan and Phase 8 T016–T021 at
`8aa6a584e3a9b1d784e9f5a4bfaa6125c47b3fac` in the GitHub Copilot app Project
form, relayed in [PR #257 comment 7955624229](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7955624229)
on 2026-12-22, for offline implementation on this pull request only. The
round 10 concurrent-dispatch fixture finding E5018873991 is in T020's scope.
The pre-check isolation finding E5018654019 stays open as a separate blocker
before merge or any live use; this approval doesn't accept that risk or
authorize a new isolation mechanism. It doesn't authorize a hosted run,
dispatch, digest pull request, lock, change to #185, thread closure, setting
change, ready-for-review or merge.

Why it matters: implementation of the open Phase 8 tasks (T016–T021)
starts automatically once you approve.

Review revision [`8aa6a58`](https://github.com/PerfectThymeTech/agentic-engineering/tree/8aa6a584e3a9b1d784e9f5a4bfaa6125c47b3fac/specs/254-review-history-diagnostic):
[spec](spec.md), [plan](plan.md), [21 tasks](tasks.md) in 8 phases
(15 done under the earlier approval, 6 open in Phase 8). It applies the
`P254n` answers (Q66 A, Q67 B, Q68 A, Q69 A, Q70 B) in one design
revision (`7cadb34`, `8aa6a58`). The FR-006 and SC-005 change reopened
clarify and every later gate; a fresh clarify scan found no new
questions. Analysis pass 16 (an independent read-only rescan of every
artifact against the readers merged from main through #266) found no
unresolved findings and no accepted risks. Two wording alignments within
settled answers (plan.md and the transport.md auxiliary row, Q67 and
Q70) were applied in `8aa6a58` and logged in the [ledger](gates.md).
#266's only Level 1 effect, `original_response`'s strict
`lastEditedAt is None` and `isMinimized is False`, is recorded in
research.md R5 as a binding fact. All 16 specification checklist items
are complete. Size: 21 tasks, 4 story phases, largest phase 6.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them) |

Answer on
[PR #257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257)
with `@copilot approve` (or `@copilot Q71: A`), or `@copilot Q71: B`
followed by the changes, or in a live agent session. The `P254a`–`P254n`
answers settled design questions only; they don't approve
implementation. Approval doesn't authorize a hosted diagnostic run or
dispatch (FR-015), a lock or change to #185, the reviewed digest file
(its own PR), settings changes, thread closures or merging. The
escalated review threads still wait for your `triage:` decisions in
those threads; they aren't analyze findings.

## Superseded and earlier rounds


### Q56: Implementation approval (design `1bd0d58`, superseded by the Phase 8 design change)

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

Q66–Q70 were answered (Q66 A, Q67 B, Q68 A, Q69 A, Q70 B) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7953849400)
to presentation `P254n` at design revision `6da9441`. `decisions.py`
verified the presentation and settled all five (5/5 findings
dispositioned, no reply issues). The pass-15 scan (K1–K5) is preserved
at [`1168507`](https://github.com/PerfectThymeTech/agentic-engineering/blob/1168507/specs/254-review-history-diagnostic/questions.md#analysis-scan).
Its reader-drift note named #253; the merged change is #266 (`45fb216`,
which closes #253). Applied in one revision to the spec (FR-006, SC-005),
the design and the existing tasks (T019, T020; none added); the spec
change reopened clarify and every later gate.

- Q66 (observable pre-check mismatch, K1): A. `reader decision differs` only when the difference changes a compared value (REST read or `not required`, per-view counts, outcome class); a difference the report can't show isn't detected; T019 keeps the extra-author-field case on an isolated thread and asserts the JS verdict separately. Covers: [research.md R5](research.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).
- Q67 (per-reader table, K2): B. R5's table is illustrative; T019's matrix against the unchanged readers is authoritative and the readers' observed behavior wins. Covers: [research.md R5](research.md), [contracts/transport.md](contracts/transport.md), [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).
- Q68 (pre-check fault fixtures, K3): A. Fixtures changing only `created_at` become rejection tests whose later valid completion is credited; fault expectations move to genuine reached throws, which end the script before later sources and the REST timeline. Covers: [quickstart.md](quickstart.md), [tasks.md T019](tasks.md).
- Q69 (concurrent-dispatch test, K4): A. T020 updates `test_two_concurrent_dispatches_naming_one_approval`: this run alone authorizes; this run plus another run naming the approval refuses. Covers: [quickstart.md](quickstart.md), [tasks.md T020](tasks.md).
- Q70 (bootstrap deadline, K5): B. FR-006 uses the earliest applicable deadline and FR-006, SC-005 and transport.md reference R8's one *Bootstrap rule*. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes), [research.md R8](research.md), [contracts/transport.md](contracts/transport.md).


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
