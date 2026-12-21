---
feature: 254-review-history-diagnostic
gate: analyze
round: 3
status: open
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

### Group 1 of 2 (Q22–Q31)

## Q22: Constitution: linter and rejected alternatives in plan.md

**Question:** How should plan.md meet constitution VII and the Technology Constraints? (K1, CRITICAL)

Why it matters: the constitution requires each rejected alternative in `plan.md` with its reason, and the linter and the commands CI runs. The plan omits actionlint (`ci.yml` "Lint workflows") and records only two trade-offs; the rest are in research.md. A constitution conflict can't be accepted as a risk.

**Recommended:** Option A: it keeps the reasons where the constitution asks for them, without duplicating research.md's detail.

| Option | Description |
| --- | --- |
| A | Add to plan.md the actionlint step of the Harness checks job (`go run github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}` over non-lock workflows) and a "Rejected alternatives" table with one row per alternative in research.md R1–R10 and its reason. |
| B | Add actionlint to plan.md and move every research.md "Alternatives considered" paragraph into plan.md verbatim. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [plan.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/plan.md); K1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q23: Approval edits between runs

**Question:** How should single use hold when an approval is edited between two runs? (I1, HIGH)

Why it matters: check 6 compares the comment's `updated_at` only with the current run. An edit made after one run and before the next can rebind the same approval to a later run number, and the listing can't disprove the earlier use.

**Recommended:** Option A: it proves the binding never changed with one read the run already makes.

| Option | Description |
| --- | --- |
| A | Refuse any approval that was ever edited (`updated_at` ≠ `created_at`, reason `approval edited`). Add the between-runs edit and lagging-listing cases to T010 and SC-008. |
| B | Read the comment's edit history (GraphQL `userContentEdits`, counted in the caps) and refuse if any earlier version named another run number or the history is unreadable. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-008](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [SC-008](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); I1.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q24: Request-purpose fault matrix and actor-query batching

**Question:** How should faults be classified by request purpose, and how is the actor query batched? (I2, I3, HIGH)

Why it matters: the spec says "one" actor query while research batches at most 100 IDs, and the effective-access rule says the diagnostic requests only the reader's endpoints. A `null` node is `access differs` on a reader read but `invalid record` on the actor query, both on `/graphql`. Unreadable run values are a refusal in the contract but `stopped` in T013.

**Recommended:** Option A: one table keyed by purpose gives each fault one outcome.

| Option | Description |
| --- | --- |
| A | Define three purposes. Reader read: 403/404, hidden or `ghost` actor, `null` node → `access differs`. Actor enrichment (one reviewed query document, one request per batch of ≤100 IDs, outside reader-equivalence evidence): 403/404 → `access differs`; missing node or actor → `graphql inconsistent` (`invalid record`). Diagnostic reads: unreadable at authorization → run `refused` with its fixed reason; during a stage (head re-read, rate-limit headers) → `stopped` (`visibility uncertain`). Test 101 IDs, cap accounting and unchanged reader traffic (T006, T008, T010, T013). |
| B | As A, but any actor-enrichment fault, including 403/404, is `graphql inconsistent` (`invalid record`). |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002, FR-004, FR-006](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements); I2, I3.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q25: Wording of FR-005 and the superseded Q13 clarification

**Question:** How should FR-005 name the qualifying outcome and the Q13 clarification be reconciled with Q17? (I4, HIGH)

Why it matters: in FR-005 "it is that one stage's read-only diagnostic evidence" follows the `eligibility at later head` sentence, so it reads as that non-agreeing outcome qualifying. The Q13 clarification still says the incident head "isn't compared", which Q17 refined; the key entities still say "as metadata".

**Recommended:** Option A: it removes both readings without changing any rule.

| Option | Description |
| --- | --- |
| A | FR-005: "Only `agree`, from an authorized run after the independent review, is that stage's read-only diagnostic evidence under #241 FR-007." Add "(refined by Q17: compared only to classify an eligibility-only difference)" after the Q13 clarification, and drop "as metadata" from the reviewed digest set entity. |
| B | Reorder FR-005 so the evidence sentence precedes the eligibility rule, and leave the clarification log as recorded. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [Clarifications](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#clarifications); I4.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q26: Verifiable time and rate-limit caps

**Question:** How should the caps be guaranteed when a request in flight can cross them? (I6, HIGH)

Why it matters: caps are checked before each request, so a request started just before a deadline can overrun it, and a response can show the reserve was already crossed. Shared API usage by other workflows can't be bounded by the diagnostic.

**Recommended:** Option A: per-request timeouts make the time caps hold, and the rate-limit guarantee is stated as the diagnostic can prove it.

| Option | Description |
| --- | --- |
| A | Each request and the Node child get a timeout equal to the remaining stage or run budget minus the exit reserve; the run budget starts at the run's `created_at`. Before each send, require last observed headroom minus one request's cost ≥ 50%. State the rate-limit guarantee as "never sends when its last observation would fall below the reserve". Tests in T003 for a slow request and a response crossing the reserve. |
| B | Keep the check-before-send rule and restate SC-005 as "never starts a request past a cap", without timeouts. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-006](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [SC-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); I6.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q27: Output shape for refused and stopped runs

**Question:** Which lines does the run print when it is refused, stopped mid-run or a stage stops? (I7, HIGH)

Why it matters: T011 requires exactly five stage lines and T013 requires Level 2 lines on refused runs, but the contract promises five lines only for completed runs, requires an observation interval on each line and says a refused run runs no stage.

**Recommended:** Option A: every run prints the same six lines, so the log is always parseable.

| Option | Description |
| --- | --- |
| A | Always five stage lines plus the run line. Refused run: Level 1 lines `outcome=stopped reason=<refusal reason>`, counts `-`, `observed=-`. Run-level stop mid-run: finished stages keep their outcome; the rest print `stopped` with the run reason. A stage-local stop (stage cap) still allows `run=complete`; only a run cap, refusal or rejected reference sets `run=stopped`/`refused` and a non-zero exit. Assert each shape in T011/T013 and the quickstart. |
| B | A refused run prints only the run line; a stopped run prints lines only for stages that started, plus the Level 2 lines. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-007](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [outcome-log.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/contracts/outcome-log.md); I7.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q28: Where boundary and start records come from

**Question:** How should the diagnostic obtain each reader's start and boundary records, which neither reader returns? (U1, HIGH)

Why it matters: the sweep reader returns a set of reply times and the pre-check returns `needs_triage`; neither returns the thread, instruction or reply it chose. A separate selector could build different boundaries while appearing to replay the same reader. `Start.eligible` isn't defined apart from `Boundary.eligible`.

**Recommended:** Option A: it keeps the reader unchanged and checks the derivation against the reader's own decision.

| Option | Description |
| --- | --- |
| A | Derive records from the transport-recorded pages with one reviewed derivation of #215's and #241's rules, then cross-check it against the reader's actual output (reply-time set for gates and sweep; `needs_triage` and the times it read for the pre-check). Any disagreement → `equivalence not established` (new reason `reader decision differs`). Define `Start.eligible` as "the reader's start rule accepts the event". Tests for equal-time boundaries and escalation-specific replies. |
| B | Compare only what the reader returns (start records and its decision); boundary digests are compared from the derivation without a cross-check and reported as derived. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-003, FR-004](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/data-model.md#canonical-records-r5); U1.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q29: Admissible identity and visibility evidence

**Question:** What evidence demonstrates a stage's identity and equal read visibility? (U2, HIGH)

Why it matters: R4 asks for "a read that only that installation token can perform" and "the same visibility" but names neither. A successful response without an explicit error doesn't prove equal visibility, and the issue forbids inferring it from job names or permission declarations.

**Recommended:** Option A: both checks rest on reads with observable results, not declarations.

| Option | Description |
| --- | --- |
| A | Identity: `GET /installation/repositories` succeeds and lists this repository (installation tokens only). Visibility: every reader endpoint succeeds and its `x-accepted-github-permissions` header names only read permissions. Missing evidence → `equivalence not established` (`identity unknown` or `access differs`). Add a positive test and a success-but-unproven case that never yields `agree` (T013). |
| B | No admissible evidence exists with current permissions: every Level 1 stage reports `equivalence not established` until a separate change provides it. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [research.md R4](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/research.md); U2.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q30: Workflow trust inputs and gates' harness selection

**Question:** How should the workflow supply the maintainer inputs, and how is gates' PR-code selection proved? (U3, HIGH)

Why it matters: T012 specifies one step but no `SDD_MAINTAINERS` or `BLOCKED_USERS` wiring, so the hosted run could use different trust inputs from the tests. T006 reports `gates ran PR code` but the transport has no read that shows which files the PR changes.

**Recommended:** Option A: it mirrors `sdd-gates.yml` and proves the selection with one bounded read.

| Option | Description |
| --- | --- |
| A | Pass `SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}` and `BLOCKED_USERS: ${{ vars.GH_AW_GITHUB_BLOCKED_USERS }}` as in `sdd-gates.yml`; T012 inspects them; T010 tests a configured list and a blocked user. Add `GET /pulls/{n}/files` (paginated, in the caps) to the transport; any `tooling/ci/` path, or an unreadable or truncated list → gates `equivalence not established` (`gates ran PR code`). |
| B | As A for the variables, but treat gates as `equivalence not established` whenever the diagnostic can't run `git diff` on the trusted checkout. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002, FR-008](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [transport.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/contracts/transport.md); U3.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q31: Workflow task before its safeguards

**Question:** How should the tasks keep the workflow from landing before identity, access and Level 2 safeguards? (C1, HIGH)

Why it matters: T012 adds the dispatchable workflow before T013 implements the identity and access checks and the always-`unverified` Level 2 lines, so that push has an entry point whose binding isn't yet fail-closed.

**Recommended:** Option A: the smallest reorder, with task IDs unchanged.

| Option | Description |
| --- | --- |
| A | Make T012 depend on T013 and move it after T013 in the phase order; T012's check also asserts an unproven binding can't yield `agree`. |
| B | Move the identity, access and Level 2 work from T013 into T011. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [tasks.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/tasks.md); C1.
Scope, premises and consequences: tasks change only, so analyze reruns

### Group 2 of 2 (Q32–Q38)

## Q32: Exact data-model field citations

**Question:** Should implementing tasks cite every constrained data-model field exactly? (C2, HIGH)

Why it matters: tasks cite `View.source`, `View.pages`, `View.complete`, `View.faults`, three digest fields and `Stage.level`, but not `Stage.name`, `Stage.binding`, `Stage.outcome`, `View.read`, `View.starts`, `View.boundaries` or the remaining reviewed digest fields.

**Recommended:** Option A: it closes the citation gap without changing any task's scope.

| Option | Description |
| --- | --- |
| A | Add exact citations: T002 `View.read`, `View.starts`, `View.boundaries`; T004 `Reviewed digest set.repository`, `.pr`, `.reference_version`, `.algorithm`, `.cutoff`, `.start_digest`, `.boundary_digest`, `.starts`, `.boundaries`; T014 `.incident` (review-only, Q20); T006/T008 `Stage.name`, `Stage.binding`; T005/T011 `Stage.outcome`. |
| B | Cite each entity once per task and list its fields in data-model.md only. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [tasks.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/tasks.md), [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/data-model.md); C2.
Scope, premises and consequences: tasks change only, so analyze reruns

## Q33: FR-003 "in full" and skipped sources

**Question:** Should FR-003 require exhausting only the sources the reader requests? (I5, MEDIUM)

Why it matters: FR-003 says to read both timelines in full, but a stage whose reader skips a source must report `source skipped`; the #215 reader contract forbids fetching the other view otherwise. FR-003 can be read as requiring a fallback request.

**Recommended:** Option A: it matches the reader contract.

| Option | Description |
| --- | --- |
| A | FR-003: exhaust only the sources the unchanged reader requests; never fetch a skipped source to complete the comparison. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-003](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements); I5.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q34: Terminal page without an end cursor

**Question:** How should a terminal GraphQL page without an end cursor count? (I8, MEDIUM)

Why it matters: `View.complete` requires `hasNextPage=false` "with a valid end cursor", but both readers accept a terminal page without one, so an empty single page would be a pagination fault instead of a count mismatch.

**Recommended:** Option A: it matches both readers.

| Option | Description |
| --- | --- |
| A | `View.complete`: `hasNextPage=false` is complete whatever the cursor; a cursor is required only when another page exists. Test an empty single page in T002. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/data-model.md); I8.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q35: Guards of the eligibility rule

**Question:** Should the precedence tests isolate the boundary-identity and completeness guards? (C3, MEDIUM)

Why it matters: the eligibility rule needs a matching boundary identity digest and a complete, fault-free view, but T007/T009 test only start or count mismatches, drift and head change. An implementation could drop either guard and pass.

**Recommended:** Option A: two more cases per stage.

| Option | Description |
| --- | --- |
| A | Add to T007 and T009: an equal-count boundary identity substitution, and an incomplete or faulted view whose digests otherwise satisfy the rule; neither yields `eligibility at later head`. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [tasks.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/tasks.md); C3.
Scope, premises and consequences: tasks change only, so analyze reruns

## Q36: Leak scan over all captured output

**Question:** Should the SC-003 scanner run over every integration test's captured output? (C4, MEDIUM)

Why it matters: SC-003 scans all test outputs, but T005 tests the scanner on planted values only. An exception or Node child could leak outside the renderer and still pass.

**Recommended:** Option A: it applies the scan where leaks could happen.

| Option | Description |
| --- | --- |
| A | T011 runs the scanner on captured stdout and stderr of every end-to-end case, including refused and stopped runs and Node failures. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [SC-003](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); C4.
Scope, premises and consequences: tasks change only, so analyze reruns

## Q37: Outcome spellings and the input-change reason

**Question:** How should the spec's outcome names map to log tokens, and which reason covers a changed reference or input? (T1, MEDIUM)

Why it matters: the spec, research and tasks write `rest incomplete`, while the log contract allows only `rest-incomplete`. R6's "reference or input changed during the stage" has no fixed reason.

**Recommended:** Option A: one mapping and one new reason.

| Option | Description |
| --- | --- |
| A | outcome-log.md states that each log token is the spec name with spaces replaced by hyphens, and adds the reason `input changed`; T005 asserts both. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements), [outcome-log.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/contracts/outcome-log.md); T1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q38: FR-014 task mapping

**Question:** Should T014 verify the #247 reconciliation? (C5, LOW)

Why it matters: FR-014 is done, but no task maps to it, so the operator walkthrough doesn't confirm the merged #247 contract and the #258 split.

**Recommended:** Option A: it restores traceability with one line.

| Option | Description |
| --- | --- |
| A | T014's walkthrough checks the merged #247 contract and #258's ownership of Level 2, citing FR-014. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-014](https://github.com/PerfectThymeTech/agentic-engineering/blob/b3ac773/specs/254-review-history-diagnostic/spec.md#functional-requirements); C5.
Scope, premises and consequences: tasks change only, so analyze reruns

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
