# Research: Diagnose hosted review history without changing PR state

Every decision below traces to the spec (FR/SC), the clarify answers
(Q1–Q11) and the analyze answers (Q12–Q21). Line references are to the default branch at plan time; the
implementation re-verifies them against the pinned revision.

## R1. Which code each Level 1 stage runs

**Decision**:

| Stage | Hosted job | Reader logic | Code source in the hosted job |
| --- | --- | --- | --- |
| gates | `sdd-gates.yml` → "Count review threads" | `triage_sweep.py --count-review-threads` → `verified_review_history(..., head=None)` | Gate scripts from the default branch, **unless the PR changes `tooling/ci`**, then from the PR's merge commit (`sdd-gates.yml` "Pick the gate scripts") |
| sweep | `sdd-triage-sweep.yml` → `sweep` job | `triage_sweep.py --sweep-one` → `verified_review_history(..., head=<selected head>)` | Checkout of `github.event.repository.default_branch` |
| pre-check | `sdd-review-triage.md` / `.lock.yml` → "Find review threads that need triage" | Inline `actions/github-script` JavaScript | The compiled lock file on the default branch |

`--prepare-group` (locked snapshot) and `--verify-decisions` (publication)
also call `verified_review_history`, but only inside a real lock; they are
Level 2 and always `unverified`, naming #258 as owner (FR-001).

**Rationale**: FR-002 requires the stage's own logic from one pinned
default-branch revision. For gates, a PR that changes `tooling/ci` ran
candidate code; the diagnostic never runs candidate-PR code (constraint), so
that stage reports `equivalence not established` (reason: `gates ran PR
code`) instead of substituting the default-branch reader.

**GraphQL actors** (Q16 A): no Level 1 reader requests a label event's
actor (`LABELS_QUERY` in `triage_sweep.py` and the pre-check's labels
query return only `id`, `createdAt` and `label`). After a stage's reader
finishes, the diagnostic sends its own reviewed, read-only query
`query($ids: [ID!]!) { nodes(ids: $ids) { ... on LabeledEvent { id actor
{ ... on Node { id } } } } }` for the event IDs that reader's GraphQL view
returned, in batches of at most 100 IDs, through the same transport and
caps. It never changes the reader's request or response. A missing node,
a missing or `null` actor, an ID not returned by the reader or a response
of another shape makes that GraphQL view `graphql inconsistent` (`invalid
record`). If the reader didn't read GraphQL, no actor query is sent.

**Alternatives considered**: Treat gates and sweep as one stage because they
share `verified_review_history`: rejected; they differ in head binding and
code source, and FR-002 forbids inferring equivalence from shared names.

## R2. Python readers: transport replacement, not reimplementation

**Decision**: Import `triage_sweep` from the trusted checkout and replace
only its `gh_text` subprocess boundary with the diagnostic's read-only
transport. `gh api --paginate --slurp` is served by the transport following
`Link: rel="next"` to exhaustion and returning the list-of-pages shape; `gh
api graphql` is served as one POST per page, cursors still driven by the
reader's own `_pr_nodes`/`_review_nodes`. The reader's stdout (its `Review
history:` report) is captured in memory and discarded; only its fixed
category (`HistoryIncomplete` reason) and the recorded pages are used.
Each stage's `decides` callable is the one its hosted entry point passes,
taken from the same module.

**Rationale**: The reader's inputs, source order, page validation, boundary
rules and head binding stay byte-identical. The transport is the only
change, and it is the FR-009 refusal point. Pagination equivalence at the
transport level (link following, page shape, empty and partial pages) is a
listed equivalence item proved by contract tests against `gh`'s documented
`--slurp` shape; if the reviewer doesn't accept it, both stages report
`equivalence not established` (fail closed).

**Alternatives considered**: Real `gh` CLI (no per-request refusal or page
cap; rejected). A `gh` wrapper on `PATH` (same pagination reimplementation
plus argument parsing; rejected). Forking the reader (reimplementation;
rejected by FR-002).

## R3. Pre-check: extract and host the inline script unchanged

**Decision**: Extract the `script: |` block of the "Find review threads that
need triage" step byte-for-byte from the pinned default-branch
`.github/workflows/sdd-review-triage.lock.yml` (the file GitHub runs), check
that it equals the block in `sdd-review-triage.md` and that its SHA-256
matches the digest pinned in the diagnostic, then run it in
`review_history_precheck.mjs` as an async function body with the same
globals `actions/github-script` provides and the script uses: `github`
(`rest.issues.listEventsForTimeline`, `rest.issues.getComment`,
`rest.pulls.get`, `rest.repos.getCollaboratorPermissionLevel`, `graphql`,
`paginate.iterator`), `context` (`repo`, `eventName`, `payload` bound to the
target PR as an `item_number` dispatch input), `core` (`info`, `setOutput`,
`setFailed`, captured in memory) and `process.env` limited to
`GITHUB_WORKFLOW_SHA`, `GITHUB_SERVER_URL` and `BLOCKED_USERS`. The Node
process gets no token and no network use: every client call is a JSON line
to the Python parent, which applies the transport rules. Any other global,
method or environment read makes the stage `equivalence not established`.

**Rationale**: Q2 A. The script runs unchanged; its client can't send a
state-changing request because the only route out is the read-only
transport.

**Alternatives considered**: `actions/github-script` with `base-url`
pointing to a local proxy (full Octokit with write methods in reach, no
offline test path; rejected). Python port (reimplementation; rejected).

## R4. Identity, effective access and scope per stage

**Decision**: Demonstrate per stage, independently:

- **Revision**: SHA-256 of the reader bytes at the pinned revision equals
  the bytes the hosted stage loads per R1.
- **Identity**: the reads authenticate with this job's `GITHUB_TOKEN`, the
  same installation identity as the stages' `github.token`; demonstrated by
  a read that only that installation token can perform for this repository,
  never by the workflow name or permission block.
- **Effective access**: Q3 A, Q21 A. The diagnostic requests only the
  endpoints the stage's reader requests and checks each succeeds with the
  same visibility. A 403 or 404, a hidden or `ghost` actor or a `null`
  node on any of them is `equivalence not established` (`access differs`).
  `stopped` (`visibility uncertain`) is kept for the diagnostic's own
  completeness and binding reads (authorization, run values, rate-limit
  headers) that it can't make.
- **Scope** (checked first): repository and PR number equal the
  approval's and the reviewed digests' binding; the live head equals the
  head the approval names, and is re-read after the stage. A mismatch at
  authorization refuses the run (`approval mismatch`, R7); a stage
  reports `scope mismatch`, with zero history requests, only when the
  live head moved after authorization and before that stage binds
  (Q18 A). The reviewed digests' `incident_head` is neither an
  authorization nor a scope gate (Q13 B, Q17 A): #185's head has moved
  past the incident head. It is compared with the live head only to
  classify an eligibility-only difference (R6).

**Rationale**: FR-002 forbids inferring any of these. Where the
implementation can't demonstrate one, the stage stops with a fixed reason.

**Alternatives considered**: Reuse the stages' own reported `revision`
field (self-reported by the reader; insufficient alone).

## R5. Canonical records and digests

**Decision**: Canonicalize each view into records `{event_id, actor_id,
action, label, utc, order, eligible}` for starts and `{thread_id,
instruction_id, reply_id, start_event_id, eligible}` for boundaries (Q12
A), plus the boundary identity records without `eligible`, serialize each as
sorted-key compact JSON, join with `\n` and hash with SHA-256 (see
[contracts/reviewed-digests.md](contracts/reviewed-digests.md)). The same
function computes the reviewed digests offline from the private reference.
Records after the reviewed cut-off are drift. Two starts at the same UTC
second whose relative order the view can't fix make the view ambiguous.

**Rationale**: Q4, Q8 A. A match covers every field FR-004 lists; a
substitution at an equal timestamp changes the digest even with equal counts
(US1-6). Each view's reviewed digests encode the complete verified set
(Q14 A), so an incident-time omission can't be reviewed in as `agree`.
The eligibility-free boundary digest lets the run tell an eligibility-only
difference at a later head (`equivalence not established`) from a missing
or substituted boundary (Q13 B).

**Alternatives considered**: Counts only (can't see substitution;
rejected). Per-record digests (more data in the file, no gain; rejected).

## R6. Outcome precedence

**Decision**: Per stage, the first that applies: `stopped` (cap, rate
limit, refused request, `visibility uncertain` on the diagnostic's own
completeness or binding reads, missing input) → `equivalence not
established` (binding unknown, `scope mismatch`, `access differs`) →
`observation changed` (head change, drift after cut-off, reference or
input changed during the stage) → `source skipped` (the reader didn't
read a view) → `equivalence not established` (`eligibility at later
head`: live head ≠ `incident_head`, and in at least one view that is
complete and fault-free the start digest, boundary identity digest and
counts match while the boundary digest doesn't) → `rest incomplete`
(REST view incomplete, partial, duplicated, ambiguous or mismatched) →
`graphql inconsistent` (GraphQL view the same) → `agree`.

Precedence for the eligibility rule (Q17 A): drift and a head change
win; a start-digest or count mismatch, or any fault, in the same view
prevents it (that view's own mismatch outcome applies); when one view
qualifies and the other view has a mismatch, the eligibility outcome
wins. The same predicate is stated in FR-005 and the state machine. See the state machine in
[data-model.md](data-model.md).

**Rationale**: FR-005 needs exactly one outcome; the order puts safety and
validity before comparison, so no fault can reach `agree` (SC-001).

**Alternatives considered**: Report several outcomes per stage (violates
FR-005).

## R7. Authorization and single use

**Decision**: Before any history read: actor is a maintainer; the approval
comment (dispatch input `approval`) exists in this repository, its author is
a maintainer, it parses to exactly the grammar in
[contracts/dispatch-and-approval.md](contracts/dispatch-and-approval.md),
and it names this repository, PR, live head SHA, reference version, workflow
file and run number. The job's own `GITHUB_WORKFLOW_REF` path and
`GITHUB_RUN_NUMBER` match, `GITHUB_RUN_ATTEMPT` is `1`, the run (read via
`GET /actions/runs/{GITHUB_RUN_ID}`) was created after the approval, and the
approval's `updated_at` isn't after the run's `created_at`. The run name
carries the comment ID; any other run of the workflow listed with that ID
refuses (Q10), but an empty or lagging listing never counts as proof.

**Rationale**: Q10, Q11 A. GitHub assigns run numbers once per workflow and
keeps them on rerun, so the number and attempt prove single use without a
lock, secret or permission change.

**Alternatives considered**: Listing only (can't prove absence; rejected by
the maintainer). Second confirmation comment (Q11 B, not chosen).

## R8. Caps and rate limits

**Decision**: The transport counts requests per stage and per run and pages
per view, checks the monotonic clock against the per-stage and per-run
deadlines before each request, reads `x-ratelimit-remaining` /
`x-ratelimit-limit` from every response and stops when headroom is below
50%. The job's `timeout-minutes: 12` is the 10-minute run cap plus the
2-minute exit reserve; the internal deadline is 10 minutes.

**Rationale**: Q6 A, FR-006, SC-005.

## R9. Workflow isolation

**Decision**: `on: workflow_dispatch` with inputs `pr`, `approval`,
`reference`; `run-name` carries the approval ID; job `if:` requires
`github.ref` to be the default branch; `permissions: {}` at the top and
`contents: read`, `issues: read`, `pull-requests: read`, `actions: read` on
the job; no `concurrency`, `outputs`, `needs`, services, artifacts, caches,
`GITHUB_OUTPUT`/`GITHUB_STEP_SUMMARY` writes or `workflow_run` consumers;
`actions/checkout` at the pinned SHA with `persist-credentials: false`. A
test parses the workflow text and asserts each property (FR-010, SC-002).

**Rationale**: FR-008, FR-009, FR-013. Each read scope is one existing
workflows already hold; nothing is added to any existing workflow.

**Alternatives considered**: An agentic (gh-aw) workflow (adds an agent and
safe outputs; rejected).

## R10. Disclosed effects

**Decision**: The documentation lists the unavoidable run metadata: the
workflow run and its name (including the approval comment ID), logs, actor,
times, run number and rate-limit use. Nothing else is claimed absent without
the negative tests and workflow inspection as evidence (FR-009).
