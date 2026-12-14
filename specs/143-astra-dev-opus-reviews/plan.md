# Implementation Plan: Develop with GPT-6.3 Astra, review with Claude Opus

**Branch**: `marvinbuss-143-astra-dev-opus-reviews` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/143-astra-dev-opus-reviews/spec.md`

## Summary

Swap the harness's model split. The implementing agents (`sdd-developer`,
`idea-assessor`) move from Claude Opus 5.5 to `gpt-6.3-astra`; the spec
review, review triage's strong tier and fallback, and both review workflows'
threat detection move from `gpt-6.2-sol` to `claude-opus-5.5` at high effort;
triage's cheap tier moves from `gpt-6.1-terra` to `claude-sonnet-5.5` at
medium; and the intakes and the dashboard move from Claude Haiku 5.5 at low
to `claude-opus-5.5` at high. Every setting is listed in
[data-model.md](data-model.md); the invariants that the harness tests enforce
are in [contracts/model-settings.md](contracts/model-settings.md). Docs,
upgrade notes, and the CHANGELOG follow, and live runs measure the new cost,
which roughly doubles per feature ([research R2](research.md#r2-prices-and-expected-cost-change-sc-005)).

## Technical Context

**Language/Version**: Markdown agentic workflow sources compiled by gh-aw
v1.4.8 (`GH_AW_VERSION` in `ci.yml`) into `*.lock.yml`; Python 3 standard
library for `tooling/ci/notify.py` and the tests; Markdown docs.

**Primary Dependencies**: gh-aw v1.4.8 (Copilot CLI 1.0.115); the Copilot
cloud agent; the Copilot model catalogs of the assigning user and the
`COPILOT_GITHUB_TOKEN` account.

**Storage**: N/A (repository files only).

**Testing**: `python3 -m unittest discover -s tooling/tests` (the
`Harness checks` job runs it with `-v`); `gh aw compile --validate
--no-check-update` with a clean diff (also in `Harness checks`); live runs
per [quickstart.md](quickstart.md).

**Target Platform**: GitHub-hosted Linux runners (gh-aw) and Copilot cloud
agent sessions.

**Project Type**: Process template (harness configuration and docs).

**Performance Goals**: N/A. Run times stay within the workflows' existing
`timeout-minutes` (30 for spec review and triage, 15 for the dashboard).

**Constraints**: Exact catalog IDs (R1); `model-routing: false` stays;
effort suffixes limited to `low|medium|high` in gh-aw; profiles load from
the default branch, so the developer profile change takes effect only after
the merge (R7); automated assignment can't set effort.

**Scale/Scope**: 16 model settings in 8 source files plus 5 recompiled lock
files ([data-model.md](data-model.md)); 3 docs (`docs/setup.md`,
`docs/process.md`, `docs/versioning.md`) and `CHANGELOG.md`; 1 test file.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
| --- | --- | --- |
| I. Specification before code | Every change traces to FR-001 to FR-014 of #143's spec | ✅ |
| II. Humans own intent and decisions | The cheap tier, threat detection, and the intakes' and dashboard's models were decided by the human in clarify; the release type is proposed here for the analyze and approval gates | ✅ |
| III. Test-first | The invariant tests (C1 to C4) and the *Models per agent* table change first; with the table naming the new models, C4 fails against today's settings, and passes only once every setting follows | ✅ |
| IV. One issue, one feature, one branch, one PR | Only `specs/143-astra-dev-opus-reviews/` among features. The feature *is* a change to shared assets (`.github/`, `tooling/`, `docs/`), made in this dedicated pull request, not as a side effect | ✅ |
| V. Separation of duties | Strengthened: reviewers stay on a different family (Claude) from the developer (OpenAI), and a test (C3) now enforces it | ✅ |
| VI. Secure by default | No new secrets, tokens, or permissions. Threat detection stays on the strongest review model at high effort. Pins unchanged | ✅ |
| VII. Simplicity and traceability | Only model values, their comments, one display-name table, and docs change; no new mechanism. Rejected alternatives are in research.md | ✅ |
| Technology constraints | Stack is the existing one: gh-aw, Python 3 stdlib, unittest, the `Harness checks` CI job | ✅ |

Post-design re-check (after Phase 1): unchanged, all ✅.

## Design

### Settings (FR-001, FR-004 to FR-008)

Change each row of [data-model.md](data-model.md) to its *New* value, update
the comments next to them that name a family ("OpenAI … Anthropic") or call
the model "cheap, fast", then run `gh aw compile` for the five changed
workflows (`sdd-intake`, `assess-intake`, `sdd-dashboard`, `sdd-spec-review`,
`sdd-review-triage`). In `sdd-review-triage.md`, keep the comment on threat
detection ("the cheap tier saves on the agent, not on the security check").

### Notifications (FR-002)

`tooling/ci/notify.py`: `AGENT_MODELS` values and the `sdd:approval` hint
name **GPT-6.3 Astra** and High. Their comments already say "tests check
that"; C1 makes it true.

### Tests (SC-001; contract C1 to C4)

In `tooling/tests/test_gates.py`:

- `AgentModelTest`: add C1's display-name check against `notify.AGENT_MODELS`
  and `HINTS`, and that both developer profiles share one model.
- `TriageWorkflowTest.test_the_round_runs_on_the_routed_model_and_threat_detection_stays_strong`:
  replace `startswith("gpt-")` with the C2 and C3 checks (spec review and
  reviewer profiles equal the strong tier; reviewer families differ from the
  developer's).
- A new `ModelDocsTest` for C4: each row of the *Models per agent* table
  names its agent's current setting (with effort for the workflows).

### Docs (FR-003, FR-009, FR-011, FR-012)

- `docs/setup.md`:
  - *Models per agent*: new table rows and "Why" texts (developer: the
    maintainer's choice of GPT-6.3 Astra at High, 2026-12-14; reviewers:
    Claude, a different family than the developer's OpenAI; intakes and
    dashboard: Claude Opus at High by the maintainer's choice, with their
    cost); the opening paragraph's "cheap tasks use a cheap model" and the
    verification date and method (R1); the rule to keep reviewers on a
    different family.
  - *Review triage model tiers*: the two models; replace the "Why
    `gpt-6.1-terra`" paragraph with why `claude-sonnet-5.5` at medium (R3),
    keeping the 2026-12-11 replay findings as history.
  - *Cloud agent model and effort*: model names in the entry-point table and
    the two verified paths; keep the 2026-12-08 log excerpt and #81 as
    history, labeled with Claude Opus 5.5; the cost paragraph with R2's
    developer numbers.
  - *Intake assignment*: GPT-6.3 Astra in both rows.
  - *Reasoning effort, measured*: keep the rows (they measured the old
    models), add a note that they predate #143 and that the pull request for
    #143 records the new models' first measurements.
- `docs/process.md`: the Assign-dialog row, the `sdd:ready` note, and the
  approval hint name GPT-6.3 Astra.
- `docs/versioning.md`: a *1.4.0 to 1.5.0* section: what changes, the
  catalogs to check per account and how (R1), the Copilot policy that may
  need enabling in an organization, the cost change (R2), and how to switch
  back (each setting and its previous value from data-model.md, then
  `gh aw compile` and the tests). Earlier sections stay as history.
- `CHANGELOG.md`: an **Unreleased → Changed** entry; its text says the
  release is minor and why (R8).

### Live verification (FR-013)

Per [research R7](research.md#r7-live-verification-fr-013) and
[quickstart.md](quickstart.md) step 3. The developer session needs a
maintainer to use the Assign dialog on a throwaway issue (the dialog is the
only entry point that sets High). Results go into the pull request body:
model, effort, and AIC per run, compared with R2's expectation.

### Expected cost change (SC-005)

From [research R2](research.md#r2-prices-and-expected-cost-change-sc-005):

| Path | Today | Expected |
| --- | --- | --- |
| Developer session | ~95 AIC (Opus High) | ~190 AIC (2×) |
| Spec review | ~34 AIC | ~68 AIC (2×) |
| Triage, strong tier | ~50 AIC | ~100 AIC (2×) |
| Triage, cheap tier | ~7 AIC | ~14 AIC (2×) |
| Intake | ~0.8 AIC | ~35–50 AIC (≥ 40×) |
| Dashboard | ~1.1 AIC per run | ~45–60 AIC per run |
| A typical feature | ~790 AIC | ~1,600 AIC (about 2×) |

### Release

**Minor, 1.5.0** ([research R8](research.md#r8-release-type)): no new secret,
variable, label, check, gate, or workflow, and the human steps stay the same
(only the model they pick changes), as with the minor model switches in
1.1.0 and 1.3.0.

## Project Structure

### Documentation (this feature)

```text
specs/143-astra-dev-opus-reviews/
├── spec.md
├── plan.md                    # this file
├── research.md                # R1–R9
├── data-model.md              # the 16 model settings, entry points, tiers
├── quickstart.md              # offline checks, catalogs, live runs
├── contracts/
│   └── model-settings.md      # invariants C1–C4, effort per path
├── checklists/
│   └── requirements.md
├── gates.md
└── tasks.md                   # /speckit-tasks
```

### Source Code (repository root)

```text
.github/
├── agents/
│   ├── sdd-developer.agent.md      # M1
│   ├── idea-assessor.agent.md      # M2
│   ├── spec-reviewer.agent.md      # M7
│   └── review-triager.agent.md     # M9
└── workflows/
    ├── sdd-intake.md (+ .lock.yml)         # M3, M14
    ├── assess-intake.md (+ .lock.yml)      # M4, M15
    ├── sdd-dashboard.md (+ .lock.yml)      # M16
    ├── sdd-spec-review.md (+ .lock.yml)    # M8
    └── sdd-review-triage.md (+ .lock.yml)  # M10–M13
tooling/
├── ci/notify.py                    # M5, M6
└── tests/test_gates.py             # C1–C4
docs/
├── setup.md
├── process.md
└── versioning.md
CHANGELOG.md
```

**Structure Decision**: No new files outside the feature directory; every
change edits an existing harness file.

## Complexity Tracking

No constitution violations.
