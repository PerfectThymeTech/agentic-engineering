---
feature: 179-validation-tiers
gate: analyze
round: 9
status: open
revision: 8fe1bb20f4e439e425db68bce54299698d57a626
presentation_id: P179f
---

# Analysis round 9 · P179f

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `@copilot P179f Q25: A, Q24: A, Q26: A, Q27: A`, or answer any ready
items in chat. `yes` accepts that item's recommendation; omitted items stay
open. Give a reason when accepting a LOW or MEDIUM finding as a known risk.
These decisions do not approve implementation.

## Analysis scan

```json
{"revision":"8fe1bb20f4e439e425db68bce54299698d57a626","pass":9,"finding_ids":["I1","C1","U1","SIZE"]}
```

## Findings

| ID | Category | Severity | Location(s) | Summary |
| --- | --- | --- | --- | --- |
| C1 | Coverage | HIGH | [tasks.md:157,183](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L157-L183); [data-model.md:8-46](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/data-model.md#L8-L46) | T027 and T029 do not cite the applicable data-model fields; T029 also omits the model's sample collection timestamp and per-candidate included/excluded reason. |
| I1 | Inconsistency | MEDIUM | [spec.md:27-30](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/spec.md#L27-L30); [plan.md:54-58](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/plan.md#L54-L58); [validation.md:37-39](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/contracts/validation.md#L37-L39) | The spec and plan call a mapped-path change isolated, while the contract explicitly says the mapping does not establish dependency isolation. |
| U1 | Underspecification | MEDIUM | [tasks.md:193](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L193); [quickstart.md:55-57](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/quickstart.md#L55-L57); [constitution.md:37-43](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/.specify/memory/constitution.md#L37-L43) | T031 lists local tests but does not state that the required Harness and Project checks must pass on the final head. |
| SIZE | Delivery size | MEDIUM advisory | [tasks.md:139-193](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L139-L193); largest phase at [line 45](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L45) | 27 tasks (limit 40), 7 story phases (limit 4; exceeded), largest phase 5 (limit 15). Only the story-phase limit is exceeded. |

### Coverage summary

| Requirement | Has task? | Task IDs | Notes |
| --- | --- | --- | --- |
| A-FR-001 | Yes | T026, T027, T029 | Restore the baseline, classify complete changes and measure actual eligibility. |
| A-FR-002 | Yes | T028, T030 | Render advice separately without changing evidence or required work. |
| A-FR-003 | Yes | T026, T028, T030, T031 | Preserve mandatory validation, readiness, review and queue behavior. |
| A-FR-004 | Yes | T029 | Account for a bounded retrospective population and missing observations. |
| A-FR-005 | Yes | T029 | Keep elapsed, queue and runner timing distinct; no unsupported speedup. |
| A-FR-006 | Yes | T026, T030, T031 | Remove experimental execution from the deliverable and document its deferred gates. |
| Acceptance criterion 1 | Yes | T026, T027, T028, T031 | Correct classification fixtures with required checks unchanged. |
| Acceptance criterion 2 | Yes | T026, T028, T030, T031 | Advice cannot confer a pass or bypass readiness and queue obligations. |
| Acceptance criterion 3 | Yes | T029, T031 | Report actual eligibility and observed timing, including zero and unavailable data. |
| Acceptance criterion 4 | Yes | T026, T030, T031 | No execution or activation; separation plan preserves the existing baseline. |

### Constrained-field coverage

| Canonical fields and location | Implementing task(s) | Coverage / consistency |
| --- | --- | --- |
| `Draft classification.Repository`, `.Pull request`, `.Draft state`, `.Base and head`, `.Changed paths`, `.Mapping revision`, `.Advice`, `.Reason` — [data-model.md:8-23](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/data-model.md#L8-L23) | T027; T028 renders advice | Neither task cites exact `data-model.md` fields; verify that every classification constraint is represented. |
| `Retrospective sample.Sample window`, `.Candidate PRs`, `.Eligibility`, `.Included/excluded reason`, `.Observation completeness`, `.Outcome` — [data-model.md:27-34](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/data-model.md#L27-L34) | T029 | No exact field citations; T029 omits the collection timestamp and each candidate's inclusion/exclusion reason. |
| `Attempt timing observation.PR and target`, `.Run and attempt`, `.Queue delay`, `.Elapsed execution time`, `.Job runner time`, `.Outcome`, `.Comparable pair` — [data-model.md:38-46](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/data-model.md#L38-L46) | T029 | No exact field citations; task prose covers many values but does not trace them to their canonical definitions. |

### Other analysis

- Constitution alignment issues: none found.
- Unmapped active tasks: none. T001-T021 are completed history; T022-T025 are explicitly superseded, not active.
- Metrics: 10 requirements/acceptance criteria; 27 counted tasks; 100% task coverage; 0 ambiguity findings; 0 duplication findings; 0 critical findings; 0 accepted risks.

## Ready

## Q25: Task-to-model field coverage

**Question:** How should implementing tasks trace the constraints in the data model? (C1, HIGH)

Why it matters: Without canonical field citations and required sample fields,
an implementer may omit identity, completeness, reason and timing rules.

**Recommended:** Option A: Cite each applicable field from `data-model.md` in
T027 and T029, and capture the model-required sample timestamp and reasons.

| Option | Description |
| --- | --- |
| A | Add exact `Draft classification.<field>` citations in T027 and `Retrospective sample.<field>` / `Attempt timing observation.<field>` citations in T029; record the collection timestamp and each candidate's inclusion or exclusion reason. |
| B | Define separate bounded tasks, each naming its canonical `Entity.field` references and verification outcome. |
| Short | Provide a different short answer (up to ten words). |

Depends on: Q22 and Q23. Covers: [data-model.md:8-46](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/data-model.md#L8-L46), [T027](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L157), and [T029](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L183).

Scope: Trace classification, retrospective-sample and attempt-timing constraints in implementing tasks. Premises: T027 implements classification; T029 records the cohort and timing. Consequence: make the model's invariants and required observations auditable at implementation.

## Q24: Classification terminology

**Question:** How should the wording about an isolated mapped change be reconciled with the advisory-only design? (I1, MEDIUM)

Why it matters: The contract says the path mapping does not establish runtime
dependency isolation, so the wording must not imply that advice proves it.

**Recommended:** Option A: Describe the mapped-path condition directly and
state that it is not isolation evidence.

| Option | Description |
| --- | --- |
| A | Describe a complete change limited to the mapped path and state that it is not isolation evidence. |
| B | Retain “isolated” but define it solely as a path-set label and repeat the no-isolation-proof limitation. |
| C | Accept the wording as a known risk with a reason. |
| Short | Provide a different short answer (up to ten words). |

Depends on: none. Covers: [spec.md:27-30](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/spec.md#L27-L30), [plan.md:54-58](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/plan.md#L54-L58), and [validation.md:37-39](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/contracts/validation.md#L37-L39).

Scope: Wording of the focused-suggestion condition. Premises: a path match does not prove runtime isolation; advice cannot claim execution or authorize readiness. Consequence: prevent the classification label from being mistaken for isolation evidence.

## Q26: Final CI verification

**Question:** How should T031 verify required CI on the completed head? (U1, MEDIUM)

Why it matters: Local commands do not show whether required workflow checks
passed on the final revision.

**Recommended:** Option A: Make the required Harness and Project check outcomes
explicit on the final head.

| Option | Description |
| --- | --- |
| A | Require the existing CI workflow's Harness checks and Project checks to pass on the final head in addition to the local commands. |
| B | Keep the listed local checks and explicitly rely on the SDD merge gate to verify remote required-check status on the final head. |
| C | Accept the omission as a known risk with a reason. |
| Short | Provide a different short answer (up to ten words). |

Depends on: none. Covers: [T031](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L193), [quickstart.md:55-57](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/quickstart.md#L55-L57), and [constitution.md:37-43](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/.specify/memory/constitution.md#L37-L43).

Scope: Final-task verification after the baseline is restored. Premises: the constitution requires green CI before completion; the quickstart calls for existing Harness and CI checks. Consequence: make the final remote validation result observable.

## Q27: Delivery size

**Question:** How should the advisory feature be delivered given the task-size limits? (SIZE, MEDIUM advisory)

Measured size: 27 tasks (limit 40, not exceeded); 7 story phases (limit 4,
exceeded by 3); largest phase 5 tasks (limit 15, not exceeded), Phase 4 at
`tasks.md:45`. Only `story_phases` exceeds its limit.

**Recommended:** Option A: Split the advisory classification/status work from
retrospective measurement. The checked proposal gives both slices independent
value, complete criterion coverage and no dependencies or shared files.

Parent: [issue #179](https://github.com/PerfectThymeTech/agentic-engineering/issues/179), [spec pinned to the analyzed revision](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/spec.md). Requirements: A-FR-001 through A-FR-006. Shared decisions: [Q22, initial single-path mapping](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513) and [Q23, bounded retrospective population](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513). The proposal uses stable labels for the four unnumbered acceptance criteria: `AC-classify`, `AC-readiness`, `AC-measure`, and `AC-boundary`, in spec order.

| Parallel group | Proposed issue ID/title and scope | Requirements | Owned criteria and expected results | Dependencies | Integration checks |
| --- | --- | --- | --- | --- | --- |
| 1 | `advisory-classification` — **Advisory classification and status**: restore branch-only execution wiring to the merged baseline, then classify complete draft changes and render non-authoritative advice without changing required CI or readiness. | A-FR-001, A-FR-002, A-FR-003, A-FR-006 | `AC-classify`: only complete sole-mapped-path changes receive focused advice; unknown, mixed, shared, policy-changing or incomplete inputs remain full coverage/unavailable. `AC-readiness`: advice cannot alter required checks, evidence, readiness, review or queue behavior. `AC-boundary`: no independent execution, installation or activation remains. | None | Classifier/status regressions and Harness pass; workflow/readiness files match the merged baseline; no experimental execution path remains. Covers AC-classify, AC-readiness and AC-boundary. |
| 1 | `retrospective-measurement` — **Retrospective draft eligibility and timing**: audit the bounded real-draft cohort and report eligibility plus observed queue, elapsed and runner timing, with missing data explicit. | A-FR-001, A-FR-004, A-FR-005 | `AC-measure`: every cohort candidate is accounted for once; actual eligibility and separate timings are reported, zero/unavailable outcomes are explicit, and no unsupported speedup is claimed. | None | Reconcile every cohort ID against PR history and recompute each duration from actual workflow/job timestamps; missing values remain unavailable. Covers AC-measure. |

The checker found both proposals in one dependency-free parallel group. They
use separate deliverables and can merge in either order. A split is a handoff
only; it does not approve implementation. If choosing C, name the specific
outcomes and criteria to remove; scope will not be inferred.

| Option | Description |
| --- | --- |
| A | Split |
| B | Keep one PR with #176 checkpoints |
| C | Trim scope |

Depends on: settled Q22 and Q23. Covers: [all four acceptance criteria](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/spec.md#L77-L91) and A-FR-001 through A-FR-006. No choice approves implementation.

## Blocked

None.

## Settled

- **Q22 — A:** Retain only the existing latency path and report zero eligible drafts when applicable. Answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513) for [P179e](https://github.com/PerfectThymeTech/agentic-engineering/blob/09cfa419ce6a5262f3c59e6764237e890bcacda5/specs/179-validation-tiers/questions.md); verified against the current spec and constitution. This settles mapping scope, not implementation approval.
- **Q23 — A:** Use a bounded retrospective sample of real repository drafts and report zero or missing data honestly. Answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513) for P179e; verified against the current spec and constitution. This settles the measurement population, not implementation approval.

## Historical context

- Q3: [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826263944)
  for [P179a](https://github.com/PerfectThymeTech/agentic-engineering/blob/7fb3e32933db2ebfbeff95e7a517c3e30cc0404e/specs/179-validation-tiers/questions.md)
  on `b0da223`: show actual coverage, revision, evidence and remaining work
  first, with expandable details. This layout remains applicable; advice is
  separate from actual evidence.
- [Q21's isolation question](https://github.com/PerfectThymeTech/agentic-engineering/blob/09cfa419ce6a5262f3c59e6764237e890bcacda5/specs/179-validation-tiers/questions.md)
  is superseded for the advisory scope by the
  [revised direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884),
  not answered as an isolation review. Independent execution, installation
  and activation remain on hold. Earlier findings remain in
  [research](research.md) and [gate history](gates.md).

<!-- Frozen presentation. Keep the scan, choices, options, recommendation, ready
set, source records and revision unchanged until this round is answered or
superseded. Verification is scan-local and is not stored as human consent.
{
  "feature": "179-validation-tiers",
  "gate": "analyze",
  "revision": "8fe1bb20f4e439e425db68bce54299698d57a626",
  "scan": {
    "revision": "8fe1bb20f4e439e425db68bce54299698d57a626",
    "pass": 9,
    "finding_ids": ["I1", "C1", "U1", "SIZE"]
  },
  "presentation": {
    "gate": "analyze",
    "revision": "8fe1bb20f4e439e425db68bce54299698d57a626",
    "presentation_id": "P179f",
    "ready_ids": ["Q25", "Q24", "Q26", "Q27"],
    "prior_ids": ["P179a", "P179b", "P179c", "P179d", "P179e"]
  },
  "previous": [
    {
      "feature": "179-validation-tiers", "id": "Q22",
      "decision": "advisory-mapping-scope",
      "question": "Which paths should the initial advisory mapping cover?",
      "scope": "initial mapping",
      "premises": ["only the latency path is mapped today", "unknown or mixed changes remain full coverage", "advice changes no executed checks"],
      "consequences": "the choice determines initial scope and eligible population.",
      "prerequisites": [],
      "options": {
        "A": "Retain only the existing latency path, reporting zero eligible drafts when applicable.",
        "B": "Include additional explicitly reviewed paths and report eligibility for each.",
        "C": "Use no focused mapping initially and classify all changes as full coverage.",
        "Short": "Provide a different short answer (up to five words)."
      },
      "recommendation": "A",
      "rationale": "Keep the existing single path and report zero eligibility honestly if none qualify.",
      "requirements": ["spec.md#functional-requirements"],
      "findings": [],
      "evidence": [{
        "feature": "179-validation-tiers", "authority": "human", "author": "@marvinbuss",
        "answer": "Retain only the existing latency path, reporting zero eligible drafts when applicable.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513",
        "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5",
        "scope": "initial mapping",
        "premises": ["only the latency path is mapped today", "unknown or mixed changes remain full coverage", "advice changes no executed checks"],
        "rationale": "The human answer is preserved in the current specification clarifications."
      }],
      "presented": {"gate": "clarify", "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "presentation_id": "P179e", "status": "ready"}
    },
    {
      "feature": "179-validation-tiers", "id": "Q23",
      "decision": "measurement-population",
      "question": "Which real drafts should the initial performance evaluation cover?",
      "scope": "measured population",
      "premises": ["no isolated main modification of the mapped path is known", "hypothetical savings do not establish benefit", "missing observations must be explicit"],
      "consequences": "the choice determines the sample, window and evidence.",
      "prerequisites": [],
      "options": {
        "A": "A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly.",
        "B": "A bounded prospective sample of real repository drafts after the advisory is available.",
        "C": "Both retrospective and prospective bounded samples, reported separately.",
        "Short": "Provide a different short answer (up to five words)."
      },
      "recommendation": "A",
      "rationale": "Use an identified historical sample without waiting for future drafts, and disclose zero or unavailable observations.",
      "requirements": ["spec.md#acceptance-criteria"],
      "findings": [],
      "evidence": [{
        "feature": "179-validation-tiers", "authority": "human", "author": "@marvinbuss",
        "answer": "A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513",
        "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5",
        "scope": "measured population",
        "premises": ["no isolated main modification of the mapped path is known", "hypothetical savings do not establish benefit", "missing observations must be explicit"],
        "rationale": "The human answer is preserved in the current specification clarifications."
      }],
      "presented": {"gate": "clarify", "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "presentation_id": "P179e", "status": "ready"}
    }
  ],
  "candidates": [
    {
      "feature": "179-validation-tiers", "id": "Q22", "decision": "advisory-mapping-scope",
      "question": "Which paths should the initial advisory mapping cover?", "scope": "initial mapping",
      "premises": ["only the latency path is mapped today", "unknown or mixed changes remain full coverage", "advice changes no executed checks"],
      "consequences": "the choice determines initial scope and eligible population.", "prerequisites": [],
      "options": {
        "A": "Retain only the existing latency path, reporting zero eligible drafts when applicable.",
        "B": "Include additional explicitly reviewed paths and report eligibility for each.",
        "C": "Use no focused mapping initially and classify all changes as full coverage.",
        "Short": "Provide a different short answer (up to five words)."
      },
      "recommendation": "A", "rationale": "Keep the existing single path and report zero eligibility honestly if none qualify.",
      "requirements": ["spec.md#functional-requirements"], "findings": [],
      "evidence": [{
        "feature": "179-validation-tiers", "authority": "human", "author": "@marvinbuss",
        "answer": "Retain only the existing latency path, reporting zero eligible drafts when applicable.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513",
        "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "scope": "initial mapping",
        "premises": ["only the latency path is mapped today", "unknown or mixed changes remain full coverage", "advice changes no executed checks"],
        "rationale": "The human answer is preserved in the current specification clarifications."
      }]
    },
    {
      "feature": "179-validation-tiers", "id": "Q23", "decision": "measurement-population",
      "question": "Which real drafts should the initial performance evaluation cover?", "scope": "measured population",
      "premises": ["no isolated main modification of the mapped path is known", "hypothetical savings do not establish benefit", "missing observations must be explicit"],
      "consequences": "the choice determines the sample, window and evidence.", "prerequisites": [],
      "options": {
        "A": "A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly.",
        "B": "A bounded prospective sample of real repository drafts after the advisory is available.",
        "C": "Both retrospective and prospective bounded samples, reported separately.",
        "Short": "Provide a different short answer (up to five words)."
      },
      "recommendation": "A", "rationale": "Use an identified historical sample without waiting for future drafts, and disclose zero or unavailable observations.",
      "requirements": ["spec.md#acceptance-criteria"], "findings": [],
      "evidence": [{
        "feature": "179-validation-tiers", "authority": "human", "author": "@marvinbuss",
        "answer": "A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513",
        "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "scope": "measured population",
        "premises": ["no isolated main modification of the mapped path is known", "hypothetical savings do not establish benefit", "missing observations must be explicit"],
        "rationale": "The human answer is preserved in the current specification clarifications."
      }]
    },
    {
      "feature": "179-validation-tiers", "id": "Q25", "decision": "task-field-coverage",
      "question": "How should implementing tasks trace the constraints in the data model?", "scope": "advisory implementation task coverage",
      "premises": ["The analysis rule requires exact data-model.md Entity.field citations for constrained fields.", "T027 implements draft classification and T029 records the retrospective cohort and timing."],
      "consequences": "Without canonical field citations and required sample fields, an implementer may omit identity, completeness, reason and timing rules.",
      "prerequisites": ["Q22", "Q23"],
      "options": {
        "A": "Add exact Draft classification.<field> citations in T027 and Retrospective sample.<field> / Attempt timing observation.<field> citations in T029; record the collection timestamp and each candidate's inclusion or exclusion reason.",
        "B": "Define separate bounded tasks, each naming its canonical Entity.field references and verification outcome.",
        "Short": "Provide a different short answer (up to ten words)."
      },
      "recommendation": "A", "rationale": "The existing tasks can remain independently verifiable while explicitly tracing model constraints.",
      "requirements": ["data-model.md#draft-classification", "data-model.md#retrospective-sample", "data-model.md#attempt-timing-observation", "tasks.md#L157", "tasks.md#L183"],
      "findings": [{
        "revision": "8fe1bb20f4e439e425db68bce54299698d57a626", "pass": 9, "id": "C1", "severity": "HIGH",
        "location": "tasks.md:157,183; data-model.md:8-46",
        "summary": "T027 and T029 do not cite the applicable data-model fields; T029 also omits the model's sample collection timestamp and per-candidate included/excluded reason.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L157-L183"
      }],
      "evidence": []
    },
    {
      "feature": "179-validation-tiers", "id": "Q24", "decision": "isolation-wording",
      "question": "How should the wording about an isolated mapped change be reconciled with the advisory-only design?", "scope": "classification terminology",
      "premises": ["A path match does not establish runtime dependency isolation.", "Advice must not claim execution or authorize readiness."],
      "consequences": "The wording determines whether readers interpret the suggestion as proof of isolation.", "prerequisites": [],
      "options": {
        "A": "Describe a complete change limited to the mapped path and state that it is not isolation evidence.",
        "B": "Retain 'isolated' but define it solely as a path-set label and repeat the no-isolation-proof limitation.",
        "C": "Accept the wording as a known risk with a reason.",
        "Short": "Provide a different short answer (up to ten words)."
      },
      "recommendation": "A", "rationale": "The contract explicitly says the mapping does not prove runtime isolation.",
      "requirements": ["spec.md#current-scope-and-acceptance", "plan.md#design", "contracts/validation.md#classification-behavior"],
      "findings": [{
        "revision": "8fe1bb20f4e439e425db68bce54299698d57a626", "pass": 9, "id": "I1", "severity": "MEDIUM",
        "location": "spec.md:27-30; plan.md:54-58; contracts/validation.md:37-39",
        "summary": "The spec and plan call a mapped-path change isolated, while the contract explicitly says the mapping does not establish dependency isolation.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/spec.md#L27-L30"
      }],
      "evidence": []
    },
    {
      "feature": "179-validation-tiers", "id": "Q26", "decision": "final-ci-verification",
      "question": "How should T031 verify required CI on the completed head?", "scope": "final verification",
      "premises": ["The constitution requires CI to be green before a feature is done.", "The quickstart calls for the existing Harness and CI checks."],
      "consequences": "Local commands alone do not demonstrate that required workflow checks passed on the final revision.", "prerequisites": [],
      "options": {
        "A": "Require the existing CI workflow's Harness checks and Project checks to pass on the final head in addition to the local commands.",
        "B": "Keep the listed local checks and explicitly rely on the SDD merge gate to verify remote required-check status on the final head.",
        "C": "Accept the omission as a known risk with a reason.",
        "Short": "Provide a different short answer (up to ten words)."
      },
      "recommendation": "A", "rationale": "This makes the final task's expected outcome directly observable on the same revision.",
      "requirements": [".specify/memory/constitution.md#core-principles", "quickstart.md#final-safety-checks", "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/.github/workflows/ci.yml#L27-L59", "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/.github/workflows/ci.yml#L280-L316"],
      "findings": [{
        "revision": "8fe1bb20f4e439e425db68bce54299698d57a626", "pass": 9, "id": "U1", "severity": "MEDIUM",
        "location": "tasks.md:193; quickstart.md:55-57; constitution.md:37-43",
        "summary": "T031 lists local tests but does not state that the required Harness and Project checks must pass on the final head.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L193"
      }],
      "evidence": []
    },
    {
      "feature": "179-validation-tiers", "id": "Q27", "decision": "size-delivery",
      "question": "How should the advisory feature be delivered given the task-size limits?", "scope": "delivery of issue #179",
      "premises": ["Measured total is 27 tasks (limit 40).", "Measured story phases are 7 (limit 4), exceeding the limit by 3.", "Largest phase is 5 tasks (limit 15), at Phase 4 line 45.", "Only story_phases is exceeded.", "The validated classification/status and retrospective-measurement slices have no dependencies and can be independently tested.", "Q22 fixes the initial single-path mapping; Q23 fixes the bounded retrospective sample."],
      "consequences": "The choice determines whether these deliverables remain together, move into separate issue-linked work, or have explicitly reduced scope; no option approves implementation.",
      "prerequisites": ["Q22", "Q23"],
      "options": {"A": "Split", "B": "Keep one PR with #176 checkpoints", "C": "Trim scope"},
      "recommendation": "A", "rationale": "The validated proposal covers all four acceptance criteria in two dependency-free slices, so each can provide independently testable value.",
      "requirements": ["spec.md#current-scope-and-acceptance", "spec.md#functional-requirements", "spec.md#acceptance-criteria", "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884", "https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513"],
      "findings": [{
        "revision": "8fe1bb20f4e439e425db68bce54299698d57a626", "pass": 9, "id": "SIZE", "severity": "MEDIUM",
        "location": "tasks.md:139-193; largest section: Phase 4 at line 45",
        "summary": "The task inventory has 27 tasks, 7 story phases against a limit of 4, and a largest phase of 5 against a limit of 15; only story_phases exceeds its limit.",
        "source": "https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/tasks.md#L139-L193"
      }],
      "evidence": []
    }
  ],
  "replies": []
}
-->
