# Implementation Plan: Controlled verification of the two locked review stages on #185

**Branch**: `258-locked-stage-verification` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/258-locked-stage-verification/spec.md`

**Status**: Design only. The procedure is proposed and **unverified**. This
plan authorizes no run, lock, dispatch, retry, private read, change to #185
or its hold, setting change, readiness or merge.

## Summary

Deliver a reviewed, GitHub-native procedure for one future Level 2 run that
observes the two locked review stages on #185 (locked snapshot and
publication) under a real trusted lock. The run stays separate from the 19
pinned starts and 7 boundaries (set P), the two historical observations
(set H) and its own lock and release (set R). The approach (research
D1–D13): reuse #257's Level 1 digests, transport, derivation and outcomes;
add own-start and release binding, bounded effects with separately counted
gates-run effects that must be attributed by more than the shared bot
identity (FR-009a) and whose overlap coverage is never assumed complete
(Q22) and whose uncertain V1 coverage refuses before the lock (Q24),
an unverified-opening stop for both stages (Q21), a maintainer's
read-only post-run check that gates the run report (FR-012a), a
120-request cap ledger with fixed reserves, a written
single-use authorization on a tracking issue bound to one `run_number`, a
maintainer-owned cleanup runbook, an offline fixture catalog and an
independent review by a different model family after #257 merges. The
production verification mode, its runtime records and the fixture
execution are a separate feature, which also owns the open feasibility
blockers (rate-limit pre-funding, `run_number` availability, gates-run
attribution, including overlap coverage and the post-run check).

## Technical Context

**Language/Version**: Markdown documents only. No code in this feature.

**Primary Dependencies**: Read-only references: the trusted triage workflow
`.github/workflows/sdd-review-triage.md` (gh-aw) and
`tooling/ci/triage_sweep.py` on `main` at `8e65ebe`; #257's Level 1
contract at `1bd0d58` (open); merged `specs/241-hosted-lock-history`.

**Storage**: Files in this feature directory. The future run stores nothing
beyond sanitized log lines (FR-016).

**Testing**: Document checks in [quickstart.md](quickstart.md) (ledger,
markers, privacy scan, effects match, cap arithmetic, non-claims) and the
independent review R1–R9 ([contracts/review.md](contracts/review.md)). The
offline fixture catalog ([contracts/fixtures.md](contracts/fixtures.md)) is
executed by the verification-round feature. CI: the `SDD gates` check.

**Target Platform**: For the future run: GitHub-hosted Linux runners under
the trusted triage workflow. Nothing runs in this feature.

**Project Type**: Process design (procedure, contracts, review packet).

**Performance Goals**: Not applicable to documents. The future run's bounds
are in [Cap accounting](spec.md#cap-accounting-q6).

**Constraints**: Design only; no shared-asset changes (`tooling/`,
`.github/`, `.specify/`, `docs/`); no reads of #185's private data; no
event or actor IDs, logins or comment text in any document (FR-016).

**Scale/Scope**: One PR (#185), two stages, one future run, 19 starts and
7 boundaries per view.

## Constitution Check

*Initial check before Phase 0, re-checked after Phase 1 and after the
P258c and P258d answers (unchanged).*

| Principle | Status | Note |
| --- | --- | --- |
| I Specification before code | Pass | Issue #258, spec in this directory; no behavior change ships here |
| II Humans own decisions | Pass | P258a, P258b, P258c and P258d answered by the maintainer; feasibility blockers are owned, never resolved by relaxing a rule; analyze and approval are human gates; future runs need separate approvals (FR-017) |
| III Test-first acceptance | Pass with note | Every FR maps to a document check, a review criterion or a fixture. No executable tests here because there is no code; the fixtures run in the verification-round feature. See Complexity Tracking |
| IV One issue, one feature | Pass | Only this directory changes; #257, #241 and shared assets are read only |
| V Separation of duties | Pass | Independent review by a different model family plus the spec-conformance reviewer (Q7); the author never reviews |
| VI Secure by default | Pass | No secrets; least-privilege bot token unchanged; recording transport refuses writes; unattributable bot writes stop the run (FR-009a); privacy rules (FR-016) |
| VII Simplicity and traceability | Pass | Simplest procedure that reuses #257; rejected alternatives in research.md and below |

## Project Structure

### Documentation (this feature)

```text
specs/258-locked-stage-verification/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── questions.md
├── gates.md
├── checklists/
│   └── requirements.md
├── contracts/
│   ├── procedure.md       # run sequence, stop conditions, abort and cleanup
│   ├── authorization.md   # run authorization template and validation
│   ├── review.md          # independent review criteria, report, approval
│   └── fixtures.md        # offline fixture catalog with expected outcomes
├── review/                # created by tasks after #257 merges
│   └── report.md
└── tasks.md
```

### Source Code (repository root)

None. This feature changes no source, workflow or tooling file.

**Structure Decision**: Documents only, in this feature directory. The
verification-round production change and its tests belong to a separate
feature with its own issue, gates and pull request (Q1, FR-017).

## Rejected alternatives

| Alternative | Rejected because |
| --- | --- |
| Offline reference implementation under `tooling/` | Shared asset and implementation, both out of scope (research D1) |
| A `docs/` page | The procedure is incident-specific and its review is bound to this revision (D1) |
| Fixed split between stages | Changes #257's per-stage cap that Q6 kept (D2) |
| Counting step requests in the 120 | The unchanged steps can't use the recording transport (D2, FR-010) |
| A run-wide deadline from `created_at` | Cuts the release job; deadlines are per job (D5) |
| A synthetic agent output for the publication reader | Substituted evidence (D6, FR-001) |
| Attributing gates-run writes by the bot identity alone | The lock step, gates runs and other workflows share it (D9, FR-009a) |
| Treating separate run-status lists as one snapshot | A run can change status between reads and miss every list (D9, FR-009a) |
| Reporting post-window and linked-issue effects as not observed | The bounded-effects claim couldn't be checked (D11, FR-012a) |
| Running S2 after an unverified opening | S2 wouldn't observe the real publication stage (D12, R4) |
| Taking the lock with uncertain V1 coverage | Spends the single-use lock on a run that can't attribute its gates-run effects (D13) |
| Authorization on #185, on a pull request or bound by run ID | A write on the held pull request, or a binding that exists only after dispatch (D10, FR-013) |

## Complexity Tracking

| Item | Why | Simpler alternative rejected because |
| --- | --- | --- |
| No executable tests in this feature (Constitution III note) | The deliverable is a design; executable fixtures need the binding code of the verification-round feature | Writing harness code here would implement production behavior and change shared assets, which the maintainer excluded |
