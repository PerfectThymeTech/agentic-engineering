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
file. The records come from one reviewed derivation of the recorded pages,
cross-checked against each reader's own decision (Q28); identity and read
visibility rest on observable reads (Q29). Each stage gets exactly one fixed outcome in the run log; Level 2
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

Review E5034153418 (maintainer decision, design only): when a reader
fails closed with no recorded transport fault and the stage's records
leave a possible throw site in both views, the stage reports
`equivalence not established` (`fault source unknown`) instead of a
guessed view outcome; a possible throw site in only one view keeps that
view's outcome ([research.md](research.md) R5 *Unproven fault source*,
R6). The change sits in `_check_auxiliary` and `derive` only: no new
reader, no copy of `groupSource`, no host signal, no transport change
(Phase 10, T027–T028).

## Technical Context

**Language/Version**: Python 3.12 standard library only (repository rule
for helper scripts; same interpreter as `tooling/ci/`). Node.js 24,
selected by a SHA-pinned `actions/setup-node` step in the diagnostic job
and in `ci.yml`'s `Harness checks` job (R3 *Node runtime*, R9, Q73 B), with
a host check that fails closed without `vm.constants.DONT_CONTEXTIFY`
(Node 22.8 or later); built-in modules only, solely to host the pre-check's extracted inline JavaScript unchanged in a
restricted `node:vm` context (R3, Q72 A). That context detects unexpected
use by the reviewed script; it isn't a security boundary for untrusted
code (R3 *Limitations*).

**Primary Dependencies**: None new. Reuses `tooling/ci/triage_sweep.py`
(reader logic, imported from the trusted checkout) and the existing
maintainer rule (`tooling/ci/notify.py` `maintainers()`,
`tooling/ci/readiness_github.py` collaborator check). Workflow actions:
`actions/checkout` pinned to the SHA already used in this repository, and
one new action, `actions/setup-node` pinned to the full SHA of v7.2.0
(`# v7.2.0`), with no token, cache or registry inputs (Q73 B).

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

**Linter**: actionlint, the Harness checks step "Lint workflows":
`go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color`
over every non-lock workflow file (`ACTIONLINT_REF` pinned to the v1.7.12
commit in `ci.yml`). It covers the new workflow. The feature adds no
shell or PowerShell scripts, so the ShellCheck and PSScriptAnalyzer steps
of the same job apply unchanged; no Python linter runs in CI.

**Target Platform**: GitHub Actions, `ubuntu-latest`, `workflow_dispatch`
only, default branch only.

**Project Type**: Repository tooling (CLI module plus one workflow).

**Performance Goals**: Finish within the FR-006 caps: 20 pages per view,
60 requests and 3 minutes per stage, 200 requests and 10 minutes per run.
The run caps bound the authorization reads, the complete run listing
(up to 20 pages) and every stage together, so their maxima aren't
jointly available (research.md R7, R8; Q61).

**Constraints**: Read-only transport; `GITHUB_TOKEN` read scopes only;
≥50% REST and GraphQL rate-limit headroom kept before every send;
`GET /rate_limit` and the run record read first, then an end-to-end
per-request deadline (resolution through body, cancelled in-process,
research.md R8) and a Node-child timeout, both ending at the earliest
applicable deadline (R8 *Bootstrap rule*, Q70);
run budget counted from the run's `created_at`, with a 2-minute exit
reserve (job `timeout-minutes: 12`); trust inputs from the existing
`SDD_MAINTAINERS` and `GH_AW_GITHUB_BLOCKED_USERS` repository variables;
fixed sanitized log lines only; no new secret, variable, permission,
lock, concurrency group or infrastructure.

**Scale/Scope**: One PR and one reference version per run; three Level 1
stages; two Level 2 stages reported `unverified`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
| --- | --- | --- |
| I. Specification before code | Pass | Every component maps to FR-001–FR-015; nothing beyond the spec. |
| II. Humans own decisions | Pass | Q1–Q11 and analyze Q12–Q57 answered by a maintainer, plus the maintainer's decisions on review escalations; #247's contract reconciled before analyze (FR-014); each hosted run needs a separate written approval (FR-008). |
| III. Test-first | Pass | Offline control, fault classes, negative transport, authorization and workflow-inspection tests are written first and must fail without the implementation (quickstart.md). |
| IV. One issue, one PR | Pass with note | The feature *is* a tooling change, so `tooling/ci/` and one new workflow are its deliverable, not a side effect. The reviewed digest file is excluded and lands in its own PR (Q9). No existing reader or shared asset is edited. The one edit to an existing workflow is part of the deliverable, chosen by the maintainer (Q73 B): a `setup-node` step in `ci.yml`'s `Harness checks` job so this feature's tests run on the Node the diagnostic uses; it changes no check command, trigger, permission, secret or token holder, and a test bounds the diff to that step (R9). |
| V. Separation of duties | Pass | Independent isolation review is documented as a precondition of any hosted run (FR-012); this agent reviews nothing. |
| VI. Secure by default | Pass | Read scopes only, `persist-credentials: false`, SHA-pinned actions (including the new `actions/setup-node`, checked by `check_action_pins.py` and dependency review; `token: ''`, no cache), hostile-input tests for transport, approval parsing, digest file and recorded pages. |
| VII. Simplicity and traceability | Pass with note | One Python module, one Node host file, one workflow. The Node file is a justified exception to the Bash/Python helper convention (Complexity Tracking). Every rejected alternative is recorded below with its reason (Rejected alternatives); the linter and CI commands are named in Technical Context. |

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
├── ci.yml                               # CHANGED: one setup-node step (Node 24) in Harness checks (Q73 B)
└── review-history-diagnostic.yml        # NEW: workflow_dispatch only, read scopes, one job

tooling/ci/
├── review_history_diagnostic.py         # NEW: authorization, transport, stage runners,
│                                        #      canonicalization, comparison, outcomes
├── review_history_precheck.mjs          # NEW: Node host for the extracted pre-check script (restricted vm context, R3)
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

## Rejected alternatives

Every alternative considered in [research.md](research.md) R1–R10, with
the reason it was rejected (constitution VII). R10 has none.

| Research | Rejected alternative | Reason |
| --- | --- | --- |
| R1 | Treat gates and sweep as one stage because they share `verified_review_history` | They differ in head binding and code source; FR-002 forbids inferring equivalence from shared names. |
| R1 | Decide gates' code selection with `git diff` in the trusted checkout (Q30 B) | The checkout holds only the default branch, without the PR's commits or credentials, so gates could never be evaluated. |
| R1 | Classify every actor-query fault, including 403/404, as `invalid record` (Q24 B) | A 403/404 on the actor query hits the same `/graphql` endpoint as the reader's reads, so it means the same access difference; only body faults are specific to enrichment (Q42). |
| R2 | Run the readers through the real `gh` CLI | `--paginate` can send pages past the cap, and there's no per-request refusal point. |
| R2 | Put a `gh` wrapper on `PATH` | It still reimplements pagination, plus argument parsing. |
| R2 | Fork the reader | Reimplementation, forbidden by FR-002. |
| R3 | `actions/github-script` with `base-url` pointing to a local proxy | Gives the script a full Octokit with write methods in reach and no offline test path. |
| R3 | Port the pre-check to Python | Reimplementation, forbidden by FR-002 and Q2. |
| R3 | A `with (scope)` wrapper in the host realm (review E5018654019) | The built-in constructor chain reaches the host `process` and `net.connect` with no recorded violation. |
| R3 | Build the stubs in the host and copy them into the `vm` context | Any host function in the context exposes the host `Function` through `constructor`. |
| R3 | Node's `--permission` model or unprivileged `unshare -n` | `--permission` doesn't restrict network access in Node 24; `unshare -n` is refused on the hosted runner. |
| R3 | OS-level isolation such as a network-less container (Q72 B) | A new trust boundary outside this feature; not chosen. |
| R3 | The capability check alone on the runner's preinstalled Node (Q73 A) | The image's default Node can change under the check without notice; Q73 B pins Node 24 and keeps the check. |
| R3 | `setup-node` with its default `token` or package-manager cache | The default gives a new step the job's token, and R9 allows no caches; both are switched off. |
| R4 | Bind the readers to the diagnostic's own `GITHUB_WORKFLOW_SHA` (review E5016787546) | It names the diagnostic's workflow file, not the checkout the reader bytes come from; the diagnostic runs the default-branch readers at its own checkout, `GITHUB_SHA`. |
| R4 | Demonstrate the bytes a past hosted run loaded (Q60 B) | The hosted sweep checks out the default branch by name, so no past run's bytes are pinned; a match describes the current observation only. |
| R4 | Reuse the stages' own reported `revision` field | Self-reported by the reader; insufficient alone. |
| R4 | Declare no admissible identity or visibility evidence, so every stage reports `equivalence not established` (Q29 B) | The diagnostic could never report `agree`. |
| R4 | Require `x-accepted-github-permissions` on GraphQL too | GitHub defines the header for REST only, so no GraphQL-reading stage could ever be demonstrated. |
| R4 | Test the permission fit against a pinned table of each endpoint's documented accepted sets (Q46 B) | Adds a table to maintain; the live header plus the implicit `metadata: read` is exact. |
| R4 | Parse the stage workflows' job-else-workflow permissions at run time (Q47 A) | Reviewed constants with an offline parity test are simpler and fail the harness on drift. |
| R4 | Narrow FR-002's hidden actor to REST `ghost` users (Q48 B) | Would reopen the settled Q21 classification. |
| R5 | Compare counts only | Can't see substitution at equal counts (US1-6). |
| R5 | Per-record digests | More data in the reviewed file, no gain. |
| R5 | Report boundary digests from an unchecked derivation (Q28 B) | An independent selector could build different boundaries and still reach `agree`. |
| R5 | Derive the pre-check's `needs_triage` with #215's pending-triage rule and compare it (Q39 A) | Re-implements the pre-check's pending logic; any small difference would fail every run. |
| R5 | Skip the cross-check when the reader fails closed and use the derivation alone (Q40 B) | Drops the cross-check on exactly the incident path. |
| R5 | Compare exact reader categories per stage (Q49 B) | The readers name the same fault differently; the table would track two code bases. |
| R5 | A separate `threads` attribution where `source skipped` still wins (Q50 B) | A fault in a read the reader made would print as a skipped source. |
| R5 | Treat an auxiliary value the reader rejects as `rest incomplete` or `graphql inconsistent` (reviews E5016787240, E5016787356 as worded) | The readers treat it as an uncredited source, not a fault; the maintainer asked to reuse their behavior. Only a shape fault takes the auxiliary outcome. |
| R6 | Report several outcomes per stage | Violates FR-005 (exactly one outcome). |
| R6 | Report `source skipped` whenever a fail-closed reader leaves the other view unread (Q52 B) | A fault in a read the reader made would print as a skipped source, the outcome Q50 rejected. |
| R5 | Classify every non-access auxiliary-read fault as `reader decision differs` (Q54 B) | Hides which view's data failed. |
| R5 | Attribute an unproven fault source to the view of the last read (behavior before E5034153418) | Prints the wrong view when the script rejected that source and threw on earlier-read thread data (discussion_r5034580164). |
| R5 | Tell the two paths apart with `groupSource`'s conditions in Python, a host-reported throw site or another read | Rejected by the maintainer (discussion_r5034728711): no new reader, no copy of `groupSource`, no host signal, no transport change. |
| R6 | Rank `fault source unknown` with the binding reasons, above `observation changed` (Q76 B) | A proven head change, drift or input change would be hidden behind an unproven fault source. |
| R5 | One shared auxiliary shape rule, labeled stricter than the readers (Q58 B) | It would credit or fault sources differently from a stage's own reader; each stage uses its reader's rule in its own order. |
| R5 | Keep the numeric-body fixtures as diagnostic-only faults stricter than both readers (Q63 B) | Both readers reject that value without throwing; the tests would assert a fault no reader has. The pre-check's acceptance is its own script's, consumed as is, not re-evaluated in Python. |
| R1 | Leave the sweep's selection skip out of scope (Q55 B) | Sweep could print `agree` for a PR the hosted sweep would skip. |
| R6 | Refused run prints only the run line; stopped run prints only started stages (Q27 B) | Drops the Level 2 lines SC-004 requires and makes the log shape depend on the failure. |
| R7 | Prove single use from the run listing only | A listing can't prove absence; rejected by the maintainer (Q10, Q11). |
| R7 | Read only the listing's first 100 runs (review E5016787449) | An earlier use of the approval can sit on a later page. |
| R7 | Accept a listing that lags behind this run (Q59 B) | Complete or refuse stays; a lagging listing refuses and the operator re-approves. |
| R7 | Leave the last runs page unconstrained (Q65 B) | An empty or oversized last page could satisfy the count rules; the last page must hold 1–100 runs. |
| R7 | A second confirmation comment (Q11 B) | Not chosen; the run number and attempt prove single use without it. |
| R7 | Read the approval's edit history (`userContentEdits`) and refuse only if an earlier version named another run number (Q23 B) | Adds a query and a parse surface to prove what refusing any edit proves with values the run already reads. |
| R8 | Keep check-before-send only and restate SC-005 as "never starts a request past a cap" (Q26 B) | A slow request could overrun the stage or run cap, weakening a fail-closed bound. |
| R8 | Keep FR-006's "remaining budget minus the exit reserve" and explain its reading in R8 (Q64 B) | The spec text would still read as shortening each 3-minute stage by the reserve; FR-006 now names the earliest applicable deadline (Q64, Q70). |
| R8 | Send each API's first request without a headroom check and the authorization reads under the job timeout only (Q43 B) | SC-005's guarantee would be empty for exactly those requests. |
| R8 | Keep `urllib` with its socket timeout (review E5015883375) | Bounds each blocking operation, not name resolution or the whole request; a slow body can overrun the cap. |
| R8 | Wait for the request in a thread and return at the deadline | A caller timeout isn't cancellation; the request keeps running with the token. |
| R8 | Resolve names in a terminable child process killed at the deadline (Q57 B) | Adds a process beyond the existing one; the maintainer chose to abandon the token-free lookup (Q57 A). |
| R8 | Send authenticated requests from a terminable child process | Moves the token across the process boundary. |
| R8 | A concurrency group or shared cross-run rate-limit budget (review E5016249898) | Rejected by the maintainer; the per-run contract stays, one run at a time is an operator precaution. |
| R9 | An agentic (gh-aw) workflow | Adds an agent and safe outputs to a read-only diagnostic. |
