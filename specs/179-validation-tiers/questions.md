---
feature: 179-validation-tiers
gate: analyze
round: 11
status: open
presentation_id: P179i
---

# Analysis pass 11 · presentation P179i

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
in one comment that names this presentation, for example
`@copilot P179i Q29: A, Q30: A, Q31: A`, or answer in a live session. Omitted
questions stay open. These answers do not approve implementation; a separate
approval prompt follows a fresh clean pass.

## Analysis scan

`{"revision":"d0b6f371046ce230a1cc09ec41cac23415bf94d3","pass":11,"finding_ids":["C1","C2","U1","SIZE"]}`

Fresh, complete read-only pass of the advisory-only design at
[`d0b6f371046ce230a1cc09ec41cac23415bf94d3`](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers) (spec, plan, data model, contract, quickstart and tasks are
unchanged by the clean `origin/main` merge for #255). It replaces the
unsubstantiated pass 10
([E4995575304](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4995575304);
[maintainer direction 1](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7906707462)).
Q28 remains superseded and no earlier approval carries forward.

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| C1 | Coverage | HIGH | [contracts/validation.md:43-49](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/contracts/validation.md#L43-L49), [T028](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/tasks.md#L172) | A-FR-003 requires check outcome, environment, tested revision and tree, run and attempt to stay distinguishable. The contract has no rule for this and no open task covers it; completed T032 shows only the check head SHA ([E4995665817](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4995665817)). |
| C2 | Coverage | HIGH | [contracts/validation.md:43-49](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/contracts/validation.md#L43-L49), [T028](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/tasks.md#L172) | A-FR-003 keeps pending work distinct from unavailable work. No contract rule or task covers the `waiting`, `requested` and `pending` check statuses, which T032 renders as unavailable ([E4995665827](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4995665827)). |
| U1 | Underspecification | MEDIUM | [contracts/validation.md:43-49](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/contracts/validation.md#L43-L49) | The persisted check summary has no snapshot label or UTC observation time, so readers can't tell a stale outcome (A-FR-003) from a current one ([E4995665800](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4995665800)). |
| SIZE | Size | MEDIUM advisory | [tasks.md:45](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/tasks.md#L45) | 28 tasks (limit 40), 7 story phases (limit 4, exceeded), largest phase 5 (limit 15). There's no newly exceeded limit compared with Q27, so this is a continuing keep (see Settled). |

**Coverage:**

| Requirement | Tasks | Notes |
| --- | --- | --- |
| A-FR-001 | T027 | Sole mapped path; every fixture class. |
| A-FR-002 | T032, T028 | Advice is separate from evidence. |
| A-FR-003 | T026, T032, T031 | Gaps C1, C2 and U1. |
| A-FR-004 | T029 | Fixed 20-PR cohort. |
| A-FR-005 | T029 | Separate timings; no speedup claim. |
| A-FR-006 | T026, T030, T031 | No execution or activation. |
| Acceptance 1–4 | T027; T026/T028/T031; T029; T026/T031 | Readiness and queue behavior keep the baseline tests. |

There are no constitution conflicts, no evidence-in-`tasks.md` directions and no `[P]`
file conflicts (T029 edits `research.md` and T030 edits `docs/`). T031's commands match
the CI Harness job. The 16/16 requirements checklist is complete. Accepted risks: 0.

## Ready

## Q29: Check metadata in status details

**Question:** How should check details keep the tested revision, environment, tree/base, run and attempt distinguishable? (C1, HIGH)

Why it matters: results from different attempts or trees at the same head can't be told apart, so A-FR-003 isn't met.

**Recommended:** Option A: this matches the [maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7906707462) on E4995665817 and adds no new access.

| Option | Description |
| --- | --- |
| A | Add a `Status presentation` rule to `contracts/validation.md` that labels the check head separately from the tested revision, environment, tree/base, run and attempt, uses only verified check-run metadata and marks every other value `unavailable`. Add new task T033 (Phase 12, after T032 and before T028) with regressions first in `tooling/tests/test_pr_state.py`, then the change in `tooling/ci/status_block.py`. |
| B | Narrow A-FR-003 in `spec.md` so the status shows only the check head and outcome, and link run details instead. This is a spec change and reopens clarify. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C1, [A-FR-003](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/spec.md#L53-L58).

## Q30: Pending check statuses

**Question:** How should `waiting`, `requested` and `pending` check statuses be shown? (C2, HIGH)

Why it matters: a check waiting for approval currently looks like missing evidence rather than outstanding work.

**Recommended:** Option A: this matches the [maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7906707462) on E4995665827.

| Option | Description |
| --- | --- |
| A | Add a contract rule that keeps `waiting`, `requested` and `pending` statuses with a `pending` outcome, distinct from `unavailable` and never successful. Cover it in T033 with targeted regressions for each status. |
| B | Map these statuses to `in_progress` without preserving the original status. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C2, A-FR-003.

## Q31: Snapshot label for persisted outcomes

**Question:** How should the persisted check summary show how old it is? (U1, MEDIUM)

Why it matters: the PR body is refreshed before the gates check completes, so it can show an earlier pending or retry outcome.

**Recommended:** Option A: this matches the [maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7906707462) on E4995665800 and adds no new refresh workflow.

| Option | Description |
| --- | --- |
| A | Add a contract rule that labels the check summary a snapshot with its UTC observation time and adds no refresh workflow. Cover it in T033 with a regression. |
| B | Add a completion-driven status refresh workflow instead. |
| C | Accept as a known risk (state a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: U1, A-FR-003.

## Blocked

None.

## Settled

- **Q27 — B, Keep one PR with #176 checkpoints:** [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7896458159), [P179f](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/questions.md). Current measurements: 28 tasks, 7 story phases and a largest phase of 5 at `tasks.md:45`. Only `story_phases` is exceeded, which is the answered limit set, and the comparison shows no added limit. This resolves the SIZE advisory only.
- **Q22–Q26:** [P179e](https://github.com/PerfectThymeTech/agentic-engineering/blob/09cfa419ce6a5262f3c59e6764237e890bcacda5/specs/179-validation-tiers/questions.md) and P179f decisions, verified as integrated in [spec clarifications](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/spec.md#clarifications); the pass-9 findings didn't reappear.

## Historical context

- [Q28 / P179h](https://github.com/PerfectThymeTech/agentic-engineering/blob/d0b6f371046ce230a1cc09ec41cac23415bf94d3/specs/179-validation-tiers/questions.md) is a superseded approval prompt for design revision `3abe3a1`. It doesn't authorize implementation, and T028 hasn't started.

<!-- Frozen presentation P179i. Keep the scan, choices, options, recommendation,
ready set and revision unchanged until this round is answered or superseded.
{"feature":"179-validation-tiers","gate":"analyze","revision":"d0b6f371046ce230a1cc09ec41cac23415bf94d3",
 "scan":{"revision":"d0b6f371046ce230a1cc09ec41cac23415bf94d3","pass":11,"finding_ids":["C1","C2","U1","SIZE"]},
 "presentation":{"gate":"analyze","revision":"d0b6f371046ce230a1cc09ec41cac23415bf94d3","presentation_id":"P179i","ready_ids":["Q29","Q30","Q31"],"prior_ids":["P179a","P179b","P179c","P179d","P179e","P179f","P179h"]},
 "dispositions":{"C1":"Q29 ready","C2":"Q30 ready","U1":"Q31 ready","SIZE":"Q27 settled"}}
-->
