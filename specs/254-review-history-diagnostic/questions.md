---
feature: 254-review-history-diagnostic
gate: analyze
round: 3
status: answered
presentation_id: P254f
---

# Open questions: analyze round 3

**Presentation ID: `P254f`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254f Q22: A, Q23: A, Q24: A, ..., Q38: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q23: yes`
or `Q23: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q33: <reason>` (likewise Q34–Q38) to accept that
MEDIUM or LOW finding as a known risk. Q22 is a constitution conflict and
can't be accepted.

Revision: spec, plan and tasks at commit `b3ac773`, after applying the
`P254e` answers. Pass 3 (an independent read-only review) found 18
findings in 17 decisions, all ready; none is blocked. None reappeared
after a remediation; K1, I1, I6, I7, U1, U2, U3, C1, C2, I5, I8, C3, C4,
T1 and C5 were present before and missed by passes 1 and 2, and I2, I3
and I4 come from applying Q16, Q21 and Q17. The review size is within
limits (15 tasks, 4 story phases, largest phase 4), so there's no `SIZE`
item. Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "b3ac773", "pass": 3, "finding_ids": ["K1", "I1", "I2", "I3", "I4", "I6", "I7", "U1", "U2", "U3", "C1", "C2", "I5", "I8", "C3", "C4", "T1", "C5"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| K1 | Constitution | CRITICAL | constitution.md:87-89,104-106; plan.md:51-55,137-142 | plan.md omits actionlint and most rejected alternatives |
| I1 | Inconsistency | HIGH | spec.md:369-385; contracts/dispatch-and-approval.md:47-55 | An edit between runs can rebind one approval to a later run |
| I2 | Inconsistency | HIGH | spec.md:79,307-312; research.md:27-37,106-109 | "One" actor query vs batches of 100; enrichment vs reader-only endpoints |
| I3 | Inconsistency | HIGH | spec.md:283-285,311-313; research.md:31-37; tasks.md:113; contracts/dispatch-and-approval.md:47-49 | Same fault, different outcome by query; unreadable run values refuse vs stop |
| I4 | Inconsistency | HIGH | spec.md:73,80,333-344,442 | FR-005 "it" reads as the non-agreeing outcome; Q13 text says "isn't compared" |
| I6 | Verifiability | HIGH | spec.md:473-476; research.md:204-209; tasks.md:56-57 | Caps checked only before sending can be overrun in flight |
| I7 | Output contract | HIGH | tasks.md:96,113; contracts/outcome-log.md:8-29; contracts/dispatch-and-approval.md:43-46 | No line shape for refused or stopped runs |
| U1 | Underspecification | HIGH | data-model.md:46-55; research.md:45-54,76-85; tooling/ci/triage_sweep.py:1098-1121; .github/workflows/sdd-review-triage.md:284-307 | Readers don't return the boundaries they chose; `Start.eligible` undefined |
| U2 | Underspecification | HIGH | research.md:100-112; tasks.md:113 | No admissible evidence named for identity or equal visibility |
| U3 | Underspecification | HIGH | tasks.md:98; contracts/dispatch-and-approval.md:38-40; .github/workflows/sdd-gates.yml:102-106,196-201; contracts/transport.md:7-12 | Trust variables unwired; no read proves gates' harness selection |
| C1 | Ordering | HIGH | tasks.md:98,113,141-144 | Workflow lands before identity, access and Level 2 safeguards |
| C2 | Coverage | HIGH | data-model.md:10-13,36-42,63-75; tasks.md:54,58,96,113 | Constrained fields lack exact task citations |
| I5 | Inconsistency | MEDIUM | spec.md:286-289,455-459; specs/215-fix-review-history/contracts/review-history.md:11-14 | "Read in full" vs skipped sources |
| I8 | Inconsistency | MEDIUM | data-model.md:39; tooling/ci/triage_sweep.py:1019-1032 | Terminal page without end cursor treated as a fault |
| C3 | Coverage | MEDIUM | research.md:161-171; tasks.md:76,80 | Eligibility guards untested in the same view |
| C4 | Coverage | MEDIUM | spec.md:469-470; tasks.md:60,96 | Leak scanner not run on captured integration output |
| T1 | Terminology | MEDIUM | spec.md:328-331; contracts/outcome-log.md:15-18,31-44 | Spaced vs hyphenated outcomes; no reason for input change |
| C5 | Coverage | LOW | spec.md:416-420; tasks.md:125-126,172-174 | FR-014 has no task mapping |

Checked and not raised: the Q16, Q18, Q19, Q20 and Q21 remediations are
reflected in the spec, design and tasks (I2 and I3 concern their wording
and fault classes); every task has a `Check:`; no evidence is directed
into `tasks.md`; tests come first within each task.

## Ready

None. All 17 decisions were answered in one live reply (below) and
applied; the presented options are preserved at
[f9aed45](https://github.com/PerfectThymeTech/agentic-engineering/blob/f9aed45e094d7f052478d3ed587b90363c117469/specs/254-review-history-diagnostic/questions.md).
## Blocked

None.

## Live reply to P254f

@marvinbuss answered presentation `P254f` in a live agent session (the
GitHub Copilot app Project conversation that coordinates this PR's local
follow-up session) on 2026-12-21: "A for all 17, with the Q28 and Q29
qualifiers (recommended)". The answer line, verbatim:

```text
P254f Q22: A, Q23: A, Q24: A, Q25: A, Q26: A, Q27: A, Q28: A; pre-check cross-check uses needs_triage and its report counts, Q29: A but header check REST only; GraphQL needs error-free success, Q30: A, Q31: A, Q32: A, Q33: A, Q34: A, Q35: A, Q36: A, Q37: A, Q38: A
```

## Settled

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
