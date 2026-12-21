# Implementation Plan: Diagnose hosted review history without changing PR state

**Branch**: `copilot/feature-diagnose-hosted-review-history` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/254-review-history-diagnostic/spec.md`

## Summary

Add a manually dispatched, read-only diagnostic that runs each Level 1
stage's own pinned default-branch reader (gates, sweep, triage pre-check)
against one PR through a read-only transport. The transport records every
page the reader received. The diagnostic canonicalizes the REST timeline and
GraphQL label timeline it recorded, computes the aggregate digests of
[contracts/reviewed-digests.md](contracts/reviewed-digests.md) and compares
them with the independently reviewed digests in a versioned default-branch
file. Each stage gets exactly one fixed outcome in the run log; Level 2
(locked snapshot, publication) is always `unverified`, owned by #258. Authorization
(FR-008) and single use (Q10, Q11) are checked with reads only, before any
history read. Nothing is written anywhere except the run log.

The reader code is never reimplemented or edited. Only the process boundary
it calls (`gh` for the Python readers, the Octokit client for the inline
JavaScript pre-check) is replaced by the read-only transport, and each
stage's binding is demonstrated or reported `equivalence not established`
([research.md](research.md) R1–R4).

#247's two-level contract is merged (`d081219`) and reconciled (FR-014):
#258 owns Level 2, and the reviewed digests come only from a reference
accepted under #241's offline reference acceptance. No hosted run happens
during development (FR-015).

## Technical Context

**Language/Version**: Python 3.12 standard library only (repository rule
for helper scripts; same interpreter as `tooling/ci/`). Node.js as
preinstalled on GitHub-hosted Ubuntu runners, built-in modules only, solely
to host the pre-check's extracted inline JavaScript unchanged (R3).

**Primary Dependencies**: None new. Reuses `tooling/ci/triage_sweep.py`
(reader logic, imported from the trusted checkout) and the existing
maintainer rule (`tooling/ci/notify.py` `maintainers()`,
`tooling/ci/readiness_github.py` collaborator check). Workflow actions:
`actions/checkout` pinned to the SHA already used in this repository.

**Storage**: One versioned JSON digest file per reference version on the
default branch (`tooling/ci/review_history_references/`), added only
through its own independently reviewed PR (Q9). No other storage: no
artifacts, caches, outputs, step summaries or temporary files outside the
runner's working directory.

**Testing**: `unittest` (`python3 -m unittest discover -s tooling/tests -v`,
the "Harness checks" job in `.github/workflows/ci.yml`). Node-hosted
pre-check tests run under the same command; they fail, not skip, when
`CI=true` and `node` is missing. Pin and workflow checks:
`python3 tooling/ci/check_action_pins.py`; the existing `SDD gates` check.

**Target Platform**: GitHub Actions, `ubuntu-latest`, `workflow_dispatch`
only, default branch only.

**Project Type**: Repository tooling (CLI module plus one workflow).

**Performance Goals**: Finish within the FR-006 caps: 20 pages per view,
60 requests and 3 minutes per stage, 200 requests and 10 minutes per run.

**Constraints**: Read-only transport; `GITHUB_TOKEN` read scopes only;
≥50% REST and GraphQL rate-limit headroom kept; 2-minute exit reserve
(job `timeout-minutes: 12`); fixed sanitized log lines only; no new secret,
permission, lock, concurrency group or infrastructure.

**Scale/Scope**: One PR and one reference version per run; three Level 1
stages; two Level 2 stages reported `unverified`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
| --- | --- | --- |
| I. Specification before code | Pass | Every component maps to FR-001–FR-015; nothing beyond the spec. |
| II. Humans own decisions | Pass | Q1–Q11 and analyze Q12–Q21 answered by a maintainer; #247's contract reconciled before analyze (FR-014); each hosted run needs a separate written approval (FR-008). |
| III. Test-first | Pass | Offline control, fault classes, negative transport, authorization and workflow-inspection tests are written first and must fail without the implementation (quickstart.md). |
| IV. One issue, one PR | Pass with note | The feature *is* a tooling change, so `tooling/ci/` and one new workflow are its deliverable, not a side effect. The reviewed digest file is excluded and lands in its own PR (Q9). No existing workflow, reader or shared asset is edited. |
| V. Separation of duties | Pass | Independent isolation review is documented as a precondition of any hosted run (FR-012); this agent reviews nothing. |
| VI. Secure by default | Pass | Read scopes only, `persist-credentials: false`, SHA-pinned actions, hostile-input tests for transport, approval parsing, digest file and recorded pages. |
| VII. Simplicity and traceability | Pass with note | One Python module, one Node host file, one workflow. The Node file is a justified exception to the Bash/Python helper convention (Complexity Tracking). |

Post-design re-check: unchanged (Pass). No violation needs a waiver.

## Project Structure

### Documentation (this feature)

```text
specs/254-review-history-diagnostic/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R10
├── data-model.md        # Entities, canonical records, outcome state machine
├── quickstart.md        # Offline validation and the operator procedure
├── contracts/
│   ├── dispatch-and-approval.md   # Workflow inputs, approval grammar, single-use checks
│   ├── reviewed-digests.md        # Digest file schema and canonicalization
│   ├── outcome-log.md             # The only lines the run may emit
│   └── transport.md               # Read-only transport rules and caps
├── checklists/requirements.md
├── questions.md
└── gates.md
```

### Source Code (repository root)

```text
.github/workflows/
└── review-history-diagnostic.yml        # NEW: workflow_dispatch only, read scopes, one job

tooling/ci/
├── review_history_diagnostic.py         # NEW: authorization, transport, stage runners,
│                                        #      canonicalization, comparison, outcomes
├── review_history_precheck.mjs          # NEW: Node host for the extracted pre-check script
└── review_history_references/
    └── README.md                        # NEW: format pointer; digest files arrive in their own PR

tooling/tests/
├── test_review_history_diagnostic.py    # NEW: control, faults, transport, auth, workflow inspection
└── fixtures/review_history_diagnostic/  # NEW: synthetic 19-start/7-boundary control (no live IDs)

docs/
└── review-history-diagnostic.md         # NEW: isolation review, approval, operator procedure, non-unblock statement
```

**Structure Decision**: Single tooling module beside the readers it
imports, following `tooling/ci/` and `tooling/tests/` conventions. Existing
files are not modified, so every mandatory check, trigger, permission and
runtime trust rule stays unchanged (FR-013, SC-007). If an existing test
enumerates workflows (for example, pin or permission checks), the new
workflow must satisfy it as-is rather than the test being changed.

## Complexity Tracking

| Violation | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| Node host file (`review_history_precheck.mjs`) beside Bash/Python helpers | The pre-check reader is inline JavaScript; Q2 requires running it byte-for-byte, not reimplementing it | Porting it to Python is reimplementation (FR-002). Running it in `actions/github-script` would give the script a full Octokit client with write methods and no offline test path; the read-only boundary couldn't be proved before sending (FR-009). |
| Replacing `triage_sweep.gh_text` at the process boundary | The diagnostic must see, cap and refuse each request before it is sent | Running the readers through the real `gh` CLI lets `--paginate` send pages past the cap and gives no per-request refusal point. A `gh` PATH wrapper would still have to reimplement pagination, with more moving parts. |
