# Research: Diagnose hosted review history without changing PR state

Every decision below traces to the spec (FR/SC), the clarify answers
(Q1–Q11) and the analyze answers; [questions.md](questions.md) lists
every current answer under *Settled*. Line references are to the default branch at plan time; the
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

**Entry-point skips** (Q55 A): the hosted sweep calls the module's own
`precheck(pr)` before `verified_review_history` (triage_sweep.py:1799,
defined at :216) and reads no history for a closed, draft or fork PR
or one labeled `sdd:review-triage` or `sdd:re-triage`
(`auto_continue.TRIAGE_BUSY_LABELS`). Before the sweep stage reads
history, the diagnostic evaluates that unchanged `precheck(pr)` on a
`pulls/{pr}` response it reads when the stage binds (a diagnostic read
during the stage, counted in the caps). Unreadable means a 403 or 404, a
non-JSON body, or any exception the unchanged `precheck(pr)` raises on
the body (for example `labels: [null]`); it stops only that stage
(`stopped`, `visibility uncertain`) with zero history reads, and the run
continues (Q24, Q55). A non-empty reason is `source skipped` (`not
read`) in both views, with zero history reads. Gates has no entry-point
skip: `--count-review-threads` calls `verified_review_history` directly
(:1392). The pre-check's own early returns run inside its script (R3,
R5).

**Rationale**: FR-002 requires the stage's own logic from one pinned
default-branch revision. For gates, a PR that changes `tooling/ci` ran
candidate code; the diagnostic never runs candidate-PR code (constraint), so
that stage reports `equivalence not established` (reason: `gates ran PR
code`) instead of substituting the default-branch reader.

**Gates' code selection** (Q30 A): gates picks the PR's scripts when
`git diff $(git merge-base origin/<default> HEAD) HEAD -- tooling/ci` is
non-empty (`sdd-gates.yml` "Pick the gate scripts"). The diagnostic reads
the same three-dot diff with `GET /repos/{r}/pulls/{pr}/files`
(`per_page=100`, `Link` pagination, counted in the caps). Any file path
under `tooling/ci/`, an unreadable list, or a list GitHub truncates
(more than 3000 files, or a page cap) makes gates `equivalence not
established` (`gates ran PR code`).

**GraphQL actors** (Q16 A, Q24 A): no Level 1 reader requests a label event's
actor (`LABELS_QUERY` in `triage_sweep.py` and the pre-check's labels
query return only `id`, `createdAt` and `label`). After a stage's reader
finishes, the diagnostic sends one reviewed, read-only query document
`query($ids: [ID!]!) { nodes(ids: $ids) { ... on LabeledEvent { id actor
{ ... on Node { id } } } } }` for the event IDs that reader's GraphQL view
returned, as one request per batch of at most 100 IDs (GraphQL's
`nodes(ids:)` limit), through the same transport and caps. It never
changes the reader's request or response, and it isn't evidence of
reader equivalence (R4). A 403 or 404 on it is `access differs`; a
missing node, a missing or `null` actor, an ID not returned by the
reader or a response of another shape makes that GraphQL view `graphql
inconsistent` (`invalid record`). If the reader didn't read GraphQL, no
actor query is sent.

**Alternatives considered**: Treat gates and sweep as one stage because they
share `verified_review_history`: rejected; they differ in head binding and
code source, and FR-002 forbids inferring equivalence from shared names.
Decide gates' code selection with `git diff` in the trusted checkout
(Q30 B): rejected; the checkout is the default branch only, without the
PR's commits or credentials, so gates could never be evaluated.
Classify every actor-query fault, including 403 or 404, as `invalid
record` (Q24 B): rejected; a 403 or 404 on the actor query hits the same
`/graphql` endpoint as the reader's reads, so it means the same access
difference; only body faults are specific to enrichment (Q42).

## R2. Python readers: transport replacement, not reimplementation

**Decision**: Import `triage_sweep` from the trusted checkout and replace
only its `gh_text` subprocess boundary with the diagnostic's read-only
transport. `gh api --paginate --slurp` is served by the transport following
`Link: rel="next"` to exhaustion and returning the list-of-pages shape; `gh
api repos/{repo}/pulls/{n} --jq .head.sha` (the readers' `_review_head`)
is served as the raw head SHA plus a newline, and every other `--jq`
filter is refused (Q45); `gh
api graphql` is served as one POST per page, cursors still driven by the
reader's own `_pr_nodes`/`_review_nodes`. The reader's stdout (its `Review
history:` report) is captured in memory and discarded; only its fixed
category (`HistoryIncomplete` reason) and the recorded pages are used.
Each stage's `decides` callable is the one its hosted entry point passes,
taken from the same module. For the Q28 cross-check (R5), the reader's
reply-time set is computed by the reader module's own
`decisive_boundaries` over the threads and REST label starts the reader
returned, with the same `decides`; nothing is reimplemented.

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
`paginate.iterator`), `context` (`repo`, `eventName` = `workflow_dispatch`,
`payload` bound to the target PR as an `item_number` dispatch input with no
`decision_id`, the shape of a sweep-dispatched triage run, so neither the
grouped-validation return nor the approval-only `decisionsOnly` path
applies), `core` (`info`, `setOutput`,
`setFailed`, captured in memory) and `process.env` limited to
`GITHUB_WORKFLOW_SHA` (set to the checkout revision R4 binds, the
revision the extracted lock file comes from; never the diagnostic's own
workflow-file revision), `GITHUB_SERVER_URL` and `BLOCKED_USERS`. The Node
process gets no token, and the script's only route out is the host's
bridge: every client call is a JSON line to the Python parent, which
applies the transport rules. Any other global, method, environment read
or code-generation attempt makes the stage `equivalence not established`
(`unexpected script global`).
`process.env.BLOCKED_USERS` carries the same `GH_AW_GITHUB_BLOCKED_USERS`
variable the hosted step receives (R9). The Node child runs under a
timeout equal to the remaining stage or run budget (R8). For the Q28
cross-check (R5, Q39), the parent keeps the per-view `pages`, `events`
and `locks` counts of the script's captured `Review history:` line and
whether its `timeline` field says `not required`, in memory; none of it
is printed. `needs_triage` is kept in memory but not compared.

**Execution context (Q72 A, review E5018654019)**: The host runs the
script, unchanged, as a `vm.Script` in a fresh context created with
`vm.createContext(vm.constants.DONT_CONTEXTIFY, { codeGeneration: {
strings: false, wasm: false } })`, so the context's global belongs to its
own realm and no host object backs it.

- A bootstrap script compiled in that context, before the pre-check
  script, builds every value the script can reach: the `github`,
  `context`, `core` and `process.env` stubs, the guard proxies, the
  `with (scope)` free-identifier proxy and the frozen `this` receiver.
- The host passes the bootstrap exactly one host function, the bridge,
  which the bootstrap keeps in a closure the script can't name. The bridge
  takes only strings (JSON text), never throws and returns `undefined`.
  The host answers each call by invoking an in-context `deliver` function
  with primitives only, and the bootstrap parses the reply with the
  `JSON.parse` it captured before the script ran. No host object,
  function, `Promise` or `Error` enters the context: any host function the
  script could reach would expose the host's `Function` through
  `constructor`.
- Before the script runs, the bootstrap replaces `constructor` on the
  prototypes of ordinary, async, generator and async generator functions,
  and `eval`, `Function` and `WebAssembly` on the context's global object,
  with non-configurable accessors that record a violation, so an attempt
  the script catches is still reported. The bootstrap leaves no stub,
  bridge, `deliver` or scope value on the context's global object, which a
  sloppy-mode function's `this` reaches; there it finds only the
  context's own built-ins. Code generation from strings
  (`eval`, `Function`, the constructor chain) then throws `EvalError` and
  Wasm compilation throws `CompileError`, as a backstop.
- Free identifiers outside the allowed set, including `eval`, `Function`,
  `WebAssembly` and `globalThis`, stay violations through the scope proxy.
- The script bytes, the digest pin, the empty child environment, the
  JSON-line protocol, the R8 deadline and the outcome for a violation are
  unchanged.

**Node runtime (Q73 B, analyze F1)**: `vm.constants.DONT_CONTEXTIFY`
exists only from Node 22.8. Both places that run the host select Node 24
with `actions/setup-node`, pinned to the full commit SHA of its v7.2.0
release with a `# v7.2.0` comment, before any step that starts Node: the
diagnostic job (R9) and the `Harness checks` job in
`.github/workflows/ci.yml`, which runs `tooling/tests`. Inputs in both:
`node-version: 24`, `package-manager-cache: false`, no `cache`, no
`registry-url`, no `mirror`, `check-latest` left off, and `token: ''`, so
the step holds no token, saves no cache and, when the runner's tool cache
already has a Node 24 (as the current Ubuntu image does), downloads
nothing. The selection pins the major version the probes below ran on;
it doesn't replace the host's own check:

- Before it reads the start message, the host checks that
  `vm.constants?.DONT_CONTEXTIFY` is a symbol. Otherwise it exits at once
  without `done`, so the stage is `stopped` (`diagnostic error`) through
  the existing host-failure path, and the script never runs. On Node 20
  `vm.constants` is missing; on 21.7–22.7 the constant reads `undefined`
  and `vm.createContext` would silently build an ordinary contextified
  context. Either way the check fails closed instead.

Offline probes on Node v24.22.1, the major version the step above
selects (design evidence, not tests): in such a context the constructor chain through `{}`, `this`,
`globalThis` and a stub method, direct and indirect `eval`, `Function`,
the async and generator function constructors and `WebAssembly.Module`
all throw; ordinary async functions and async generators run unchanged;
and a caught constructor-chain attempt is recorded by the accessor. A
host function placed in the context reaches the host `process`, which is
why the bridge stays closure-held.

**Limitations (Q72 A)**: Node documents `node:vm` as not a security
mechanism. The restricted context detects unexpected use by the reviewed,
digest-pinned script: a global, method, environment read or
code-generation attempt that this section doesn't list. Reads of the
context's own built-ins through a sloppy-mode function's `this` aren't
recorded one by one; they reach no host value, and the accessors above
record any code-generation attempt through them. It isn't a
security boundary for untrusted code, and the isolation review (FR-012)
must not treat it as one. It doesn't contain a script that exploits a V8
or Node defect, uses engine hooks such as stack-trace customization to
reach host frames, or exhausts memory or CPU; only the R8 deadline bounds
the last. What keeps the token and state-changing requests out of reach
lies outside the context: the Node child gets an empty environment and no
token, every client call goes through the Python parent's read-only
transport (contracts/transport.md), and the digest pin admits only the
reviewed bytes.

**Rationale**: Q2 A. The script runs unchanged; its client can't send a
state-changing request because the only route out is the read-only
transport. Q72 A: the restricted context makes the "any other global"
rule checkable for built-in constructor chains without a new process or
OS boundary.

**Alternatives considered**: `actions/github-script` with `base-url`
pointing to a local proxy (full Octokit with write methods in reach, no
offline test path; rejected). Python port (reimplementation; rejected).
A `with (scope)` wrapper in the host realm (review E5018654019: an
offline probe reached the host `process` and `net.connect` through
`({}).constructor.constructor` with no recorded violation; rejected).
Stubs built in the host and copied into the context (any host function
exposes the host `Function`; rejected). Node's `--permission` model (it
doesn't restrict network access in Node 24; rejected). Unprivileged
`unshare -n` (refused on the hosted runner; rejected). OS-level isolation
such as a network-less container (Q72 B; a new trust boundary outside
this feature; not chosen). The capability check alone on the runner's
preinstalled Node (Q73 A; the image's default could change under the
check without notice; not chosen). `setup-node`'s default `token` (gives a
new step the job's token; blanked instead) and its package-manager cache
(R9 allows no caches; disabled).

## R4. Identity, effective access and scope per stage

**Decision**: Demonstrate per stage, independently:

- **Revision**: SHA-256 of the reader bytes the diagnostic runs equals
  the reviewed digests for the files R1 names. The pinned revision is the
  job's checkout and dispatch revision, `GITHUB_SHA` (for
  `workflow_dispatch`, the default branch's last commit at dispatch,
  which `actions/checkout` checks out without a `ref`); the checkout's
  `HEAD` must equal it, and every reader's bytes (the Python modules,
  the lock file's pre-check script and its `.md` source) are read from
  that checkout. The diagnostic runs the default-branch readers at its
  own checkout and claims nothing about the bytes a past hosted run
  used (Q60): the hosted sweep job checks out the default branch by
  name (sdd-triage-sweep.yml:378-389), and review triage fetches its
  files at `GITHUB_SHA`, "the default-branch dispatch revision"
  (sdd-review-triage.md), so neither pins an earlier run's bytes. A
  match describes the current observation, not a reconstruction.
  `GITHUB_WORKFLOW_SHA` is a different value, the revision of the
  running workflow file (review E5016787546). The diagnostic's own
  value names `review-history-diagnostic.yml`, not a reader, and binds
  nothing. The extracted pre-check receives the checkout revision as
  its `GITHUB_WORKFLOW_SHA` (R3), because in the hosted triage step that
  variable names the revision its script's lock file came from. A
  `HEAD` that differs from `GITHUB_SHA` leaves the revision
  undemonstrated, as before.
- **Identity** (Q29 A): the reads authenticate with this job's
  `GITHUB_TOKEN`, the same installation identity as the stages'
  `github.token`. Demonstrated by `GET /installation/repositories`, which
  only an installation token can make: it must succeed and list this
  repository. Never by the workflow name or permission block. Otherwise
  `equivalence not established` (`identity unknown`).
- **Effective access** (Q3 A, Q21 A, Q29 A): the diagnostic requests the
  endpoints the stage's reader requests and shows the same read
  visibility: every REST reader request succeeds and its
  `x-accepted-github-permissions` header names only read permissions
  (each `<permission>=<level>` pair has level `read`); every GraphQL
  reader request succeeds without `errors`. GitHub defines that header
  for REST endpoints only, so GraphQL rests on error-free success. A
  missing or non-read header is `equivalence not established` (`access
  differs`); success alone never yields `agree`. The diagnostic job holds
  more read scopes than some stage jobs (the pre-check's `pre_activation`
  job has `pull-requests: read` only), so each REST reader response must
  also have at least one accepted permission set that fits within that
  stage job's effective `permissions`; otherwise `access differs` (Q41).
  Fit rules (Q46, Q47): `write` covers `read`; `metadata: read` is
  implicit in every `GITHUB_TOKEN` and fits every stage, so the
  collaborator-permission read (`metadata=read`) fits. That implicit
  scope is a property of the token, not a grant: no workflow gains a
  `metadata` key or any other permission. The stage jobs' effective
  permissions are reviewed constants in
  [contracts/transport.md](contracts/transport.md): gates `actions`,
  `checks` and `contents` read, `pull-requests` and `issues` write
  (job `gates` inherits the workflow block of `sdd-gates.yml`); sweep
  `contents` and `issues` read, `actions` and `pull-requests` write
  (job `sweep` of `sdd-triage-sweep.yml`); pre-check `pull-requests` read
  (job `pre_activation` of `sdd-review-triage.lock.yml`). An offline
  parity test parses each workflow or lock file, applies the job-else-
  workflow inheritance rule and asserts the constant equals the result,
  so the harness fails whenever a stage's permissions change.
- **Fault classes by request purpose** (Q24 A):

  | Purpose | Requests | 403 / 404 | Body faults | Unreadable value |
  | --- | --- | --- | --- | --- |
  | Reader read | Every request the stage's reader makes, including its auxiliary reads (R5) | `access differs` | hidden or `ghost` actor, `null` node, GraphQL `errors` → `access differs`; for an auxiliary read, other non-access faults take R5's auxiliary outcome (Q54) | — |
  | Actor enrichment | The R1 `nodes(ids:)` batches | `access differs` | missing node or actor, other shape → `graphql inconsistent` (`invalid record`) | — |
  | Diagnostic read, at authorization | `GET /rate_limit` (first), run record (second), approval comment, collaborator permission, run listing | run `refused` with that check's fixed reason (R7); `/rate_limit` → `visibility uncertain` | run `refused` with that check's fixed reason | run `refused` (`run values missing` for run values; `visibility uncertain` for `/rate_limit`); headroom already below the reserve → run `refused` (`rate limit reserve`) |
  | Identity read | `GET /installation/repositories` | every Level 1 stage `equivalence not established` (`identity unknown`) | repository not listed → same | same |
  | Diagnostic read, during a stage | Head re-read, the sweep stage's `pulls/{pr}` read for its `precheck` (R1), `pulls/{pr}/files`, rate-limit headers | stage `stopped` (`visibility uncertain`), except `pulls/{pr}/files` → `gates ran PR code` (R1) | same | stage `stopped` (`visibility uncertain`) |

  Enrichment and diagnostic reads leave the reader's own request
  sequence unchanged.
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

**Alternatives considered**: Bind the readers to the diagnostic's own
`GITHUB_WORKFLOW_SHA` (the earlier design): rejected; it names the
diagnostic's workflow file, not the checkout the readers' bytes come
from (review E5016787546). Demonstrate the bytes a past hosted run
loaded (Q60 B): rejected; the diagnostic observes the current readers
only. Reuse the stages' own reported `revision`
field (self-reported by the reader; insufficient alone). Declare that no
admissible identity or visibility evidence exists, so every Level 1
stage reports `equivalence not established` (Q29 B): rejected; the
diagnostic could then never report `agree`. Require the permissions
header on GraphQL too: rejected; GitHub doesn't define it there, so no
GraphQL-reading stage could ever be demonstrated. Test the fit against a
pinned table of each endpoint's documented accepted sets (Q46 B):
rejected; it adds a table to maintain, while the live header plus the
implicit `metadata: read` is exact. Parse the stage workflows' job-else-
workflow permissions at run time (Q47 A): rejected; reviewed constants
with an offline parity test are simpler and fail the harness on drift.
Narrow FR-002's hidden actor to REST `ghost` users so GraphQL null
authors stay `invalid record` (Q48 B): rejected; it would reopen the
settled Q21 classification.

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

**Derivation and cross-check** (Q28 A): neither reader returns the
records it chose. The sweep and gates reader returns the REST timeline and
review threads, and its boundaries exist only as a set of reply times.
The pre-check outputs only `needs_triage` and its `Review history:` report.
So one reviewed derivation of #215's and #241's rules turns the pages the
transport recorded into Start and Boundary records. A start is eligible
when the reader's start rule accepts the event (an `sdd:review-triage`
`labeled` event the reader counts as a lock start). The derivation is then
cross-checked against the reader's own decision:

- gates and sweep, when the reader succeeds: the set of boundary reply
  times the derived eligible boundaries give equals the reader's
  reply-time set (R2);
- pre-check, when the reader succeeds: the per-view `pages`, `events` and
  `locks` counts in its `Review history:` report (R3) equal the
  derivation's, and its `timeline` field is `not required` exactly when
  no derived boundary is eligible (Q39, Q51). `needs_triage` isn't
  compared.

When the reader fails closed or returns before reading history, the
cross-check expects the outcome this table assigns to its category (Q40).
The source is the one the transport was serving when the reader stopped:
the REST timeline is the REST view; the GraphQL label timeline is the
GraphQL view. Review-thread and comment pages are GraphQL reads but not
part of the label-timeline view: they never feed its `pages`, `events`
or `locks` counts, `View.read` or the page cap, and count only in the
request caps (Q50). A fault while reading them is `graphql inconsistent`
with its reason, even when the label timeline wasn't read (it takes
precedence over `source skipped` for the GraphQL view).

**Auxiliary reader reads** (Q54 A) are the reader's own reads outside both
views: the collaborator-permission read (`collaborators/{user}/permission`,
all three readers, for `decides`), the grouped-decision IssueComment
`node(id:)` query (gates and sweep through `with_group_history` →
`original_response`, triage_sweep.py:1004-1017; the pre-check's `graphql` call,
sdd-review-triage.md:189) and the pre-check's `issues/comments/{id}` read
(`getComment`, :181). They decide escalation boundaries, so the
derivation uses their responses. They count only in the request caps and
never set `View.read`, `pages`, `events`, `locks` or the page cap. They
are reader reads, so R4's access rules apply to them first: a 403 or 404,
GraphQL `errors`, a `null` node, a hidden or `ghost` author, or a REST
response without a read-only `x-accepted-github-permissions` header that
fits the stage job is `access differs` (FR-002, Q21, Q29, Q48). Only
other, non-access faults (a malformed or non-JSON body, missing fields)
take the auxiliary outcome: a GraphQL auxiliary read → `graphql
inconsistent`, the REST `issues/comments/{id}` read → `rest incomplete`,
and a permission read whose body can't be classified with no transport
fault (`permission unavailable`) → `access differs`. Access failures keep
their precedence. Like a review-thread fault (Q50), a non-access
auxiliary fault takes precedence over `source skipped` for its view, even
when the reader chose not to read that view (Q50, Q54): for example, a
gates open-thread grouped completion whose IssueComment node read has a
shape fault the reader reaches (*Auxiliary shape and acceptance* below,
Q63), with no decisive boundary, is `graphql inconsistent`. The same fault therefore gives the same outcome in
every stage: gates and sweep raise `partial review history response` for
IssueComment `errors` (triage_sweep.py:1181-1188), the pre-check
throws an untyped error, and both reach `access differs` through the
access fault the transport recorded.

**Auxiliary shape and acceptance** (reviews E5016787240 and E5016787356,
maintainer: match the readers' existing validation, no new policy; Q58,
Q63). Each stage accepts or rejects an auxiliary source with its own
reader's rule, evaluated in that reader's own order; there is no shared
rule.

- **Pre-check**: the unchanged script's own `groupSource` and
  `groupCompleted` (sdd-review-triage.md:179-213), run inside the script
  (R3). The diagnostic doesn't re-evaluate them in Python: no port of
  `groupSource` runs in front of `with_group_history`, and Python's
  rules never re-reject a source the script accepted. The stage's
  verdict is the script's own `Review history:` report and the REST reads
  it made, consumed as is by the Q28/Q39 cross-check against the one
  reviewed derivation. An accepted `groupCompleted` only suppresses that
  thread's escalation boundary (sdd-review-triage.md:288, `!await
  groupCompleted(cs, prior)`); it adds no boundary of its own. Where the
  script's acceptance and the derivation's differ for a source the stage
  reaches (for example an `author` with an extra field, which the script
  accepts and `original_response` rejects), the diagnostic doesn't
  reconcile it, and the cross-check reports `reader decision differs`
  only when the difference changes a value it compares in the report
  (Q66): whether REST was read or `not required`, the per-view `pages`,
  `events` and `locks` counts, or the outcome class. A difference the
  report can't show isn't detected: for example, when another boundary
  already needs REST, crediting or rejecting one source changes no
  compared value, and the stage can still `agree`. The script's
  conditions, for reference, on the REST comment: the
  command grammar on `body`, unique entry IDs, a reason exactly for
  `reject`, `String(c.id)` equal to the requested ID, `html_url` equal
  to `{GITHUB_SERVER_URL}/{repo}/pull/{pr}#issuecomment-{id}`, no
  `performed_via_github_app`, `updated_at === created_at`, not
  `minimized`, `user?.type === "User"`, a truthy `user.login` that
  isn't blocked and has write. Then the node read by the comment's
  `node_id`: `String(databaseId)` equal to the ID, `body` and
  `createdAt` equal to the REST comment's, `lastEditedAt === null`,
  `isMinimized === false`, `author?.__typename === "User"` and
  `author.login` equal to the REST login. Extra `author` fields pass. A
  different well-typed `id` is a rejection, not a fault.
- **Gates and sweep**: the reader module's own functions as they are,
  through `with_group_history` (triage_sweep.py:780-824,1004-1017,
  triage_decisions.py:65-75): `triage_decisions.parse` on the timeline
  comment, then `decides(login)`, then `original_response`, which reads
  the node by the timeline comment's `node_id` and short-circuits in
  order on `str(databaseId)`, `body`, `createdAt`, `lastEditedAt is
  None`, `isMinimized is False` (strict since #266) and `author ==
  {"__typename": "User", "login": …}` exactly, so extra `author` fields
  reject. These stages make no
  auxiliary REST read and don't check `html_url`.

Each auxiliary input has three separate results per reader (Q63): a
**rejection** (a well-shaped value the reader's rule declines: the source
isn't credited, as in the reader, so no completion or handoff rests on
it, and an escalation boundary it would have closed stays in place); a
**shape fault** (the reader's own code throws locally while
dereferencing the input); and an **API error** (the request itself
fails, which is the access path of R4, with its existing precedence over
every fault). A field the reader never reaches, because an earlier
condition already rejected the source, gives neither. The table below is
illustrative, not normative (Q67): T019's test matrix, run against the
unchanged readers, decides each case, and where the two differ the
readers' observed behavior wins. Envelope shapes (GraphQL `data` that is
`null` or has no `node`) and non-string field types other than the
examples are left to T019. The points, in each reader's order:

| Input | Pre-check (`groupSource`) | Gates and sweep (`parse`, `original_response`, `with_group_history`) |
| --- | --- | --- |
| Timeline item | not read (the pre-check reads the REST comment by ID) | shape fault: a truthy non-string `body` (`COMMAND.fullmatch` raises `TypeError`); a truthy `user` that isn't an object (`.get` raises); a missing `node_id` on a parsed, decider-accepted source (`source["node_id"]` raises `KeyError` before any node request); a `created` time `_ordered_time` rejects after the node matched (`invalid review history time`). Rejection: a `parse` condition that fails and `decides(login)` false |
| REST comment | shape fault: `null` response data (`c.body` throws); a truthy non-string `user.login` (`.toLowerCase()` throws); a `created_at` that `stamp()` rejects once every condition passed (`invalid time`). Rejection: a numeric `body` (`.exec` coerces it and the grammar fails) and a condition that fails | not read |
| GraphQL node | API error: a `node_id` the API refuses as a variable, `errors`, or a `null` node (`access differs`, R4). Rejection: a node value that fails a comparison, including a numeric `body` (`!==`) | API error as for the pre-check; shape fault: a node key that `original_response` reaches and finds missing, in order `databaseId`, `body`, `createdAt`, `lastEditedAt`, `isMinimized`, `author` (`KeyError`). Rejection: a value that fails a comparison, including a numeric `body` (`==`), a `lastEditedAt` other than `None`, an `isMinimized` other than `False` and an `author` with an extra field |

A shape fault takes the Q54 outcome of the view whose record the reader
dereferenced (GraphQL → `graphql inconsistent`, REST → `rest
incomplete`), whatever exception type the reader raises. Any check
stricter than the reader is diagnostic-only: it never changes which
source is credited or the stage's outcome.

**Unproven fault source** (review E5034153418, maintainer decision
[discussion_r5034728711](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034728711)
on the evidence in
[discussion_r5034580164](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034580164)).
A reader category that names its view (R5's table, and the pre-check's
own typed reasons) already proves the view. When a reader fails closed
with an untyped error (the pre-check's `review data unavailable or
invalid`) and no recorded transport fault, the derivation attributes the
throw to a view only by elimination over the stage's records: it lists each possible throw site the records hold, a
value the reader would throw on if it reached it (the shape faults in
the table above, and an invalid value in thread data the reader had
already read, such as a later thread's `createdAt` or `databaseId`; a
value the reader rejects with a category of its own is no such site),
without deciding whether the reader's acceptance conditions let it reach
that value. When every possible throw site lies in one view, the throw
is proven to be in that view and the stage keeps that view's outcome.
When the records leave possible throw sites in both views, the stage
reports `equivalence not established` (`fault source unknown`). The
known case is the pre-check: its last read is a REST source whose
`user.login` isn't a string, which the script reaches only past earlier
conditions, or the object node read of a source whose `created_at`
`stamp()` rejects, which it reaches only past the node comparisons (Q77 A),
and a later thread holds a value the script throws on. The reads and the
`Review history:` report are the same whether the script threw on the
source or rejected it and threw on the thread, so neither view is proven
(discussion_r5034580164). Telling them apart would need `groupSource`'s
conditions in Python, a throw site reported by the host, or another
read; the design adds none of them. The rule changes only the printed
outcome and reason, not the counts, and no unknown-source case reaches
`agree`. The cross-check (Q49) is satisfied by a fault in either
candidate view, so this case is never `reader decision differs`.
Gates and sweep raise typed categories or a Python exception in their
own frame; the same rule applies to them, and T027's matrix shows
whether any of their cases leaves both views possible. The aggregate cross-check
compares only the view and the outcome class, so it can miss a
per-boundary difference; parity is shown by T019's per-boundary tests on
an isolated thread, where crediting or rejecting the one source decides
whether the pre-check reads REST, not by the cross-check alone.

The cross-check compares the view and the outcome class (`rest
incomplete` or `graphql inconsistent`, `observation changed`, `source
skipped`, `access differs`), never the exact reason, so readers that
name the same fault differently agree; the printed reason comes from the
derivation (Q49). Access failures (R4) take precedence over every
ordinary source fault in the table and over `source skipped` (Q48).

| Reader category (gates/sweep `HistoryIncomplete`, pre-check `HistoryError`) | The derivation must also show |
| --- | --- |
| `missing round start`, `round starts disagree` | a view whose derived starts differ from the reviewed ones (that view's `rest incomplete` or `graphql inconsistent`) |
| Early return before any history read (pre-check: closed, draft or fork PR; sweep: its own `precheck(pr)` reason, R1, Q55) | `source skipped` (`not read`) in both views |
| `partial review history response` (GraphQL `errors`), `missing triage reply author`, `missing decision author` (a null, hidden or `ghost` author) | `access differs` (FR-002, R4; Q48) |
| `repeated review history cursor` (even on the last page), `review history cursor did not advance`, `missing review history page`, `invalid review history page`, `missing timeline page` | `partial page` in the source's view |
| `repeated timeline event` | `duplicate event` in the REST view |
| `review history out of order` | `ambiguous order` in the source's view |
| `invalid timeline event`, `invalid label history`, `invalid label event identity`, `missing label identity`, `invalid review history time`, `invalid review thread`, `invalid review comment`, `missing review comments` | `invalid record` in the source's view |
| `PR head changed`, `missing PR head` | `head changed` (`observation changed`) |
| A category raised while the other view was still unread (the reader failed closed) | the row above for that category; the unread view isn't `source skipped` (Q52) |
| `permission unavailable` | `access differs` (an auxiliary reader read, Q54) |
| `review data unavailable or invalid`, the pre-check's untyped errors | the transport fault that caused it (`access differs`, a cap or `refused request`); with no recorded transport fault, a fault (outcome class) in the source's view, where an auxiliary reader read's view is the one Q54 assigns (Q49) |

The table lists only categories the Level 1 readers can raise inside
`verified_review_history` or the pre-check script. `invalid grouped
response time` and `missing grouped response author` come only from
`_choose_group` (triage_sweep.py:879-901), which runs after
`verified_review_history` returns (the sweep's grouped decision) or in
Level 2 (`validate_group`), so they aren't listed (Q53).

Any disagreement makes the stage `equivalence not established` (`reader
decision differs`); it applies only when the reader's decision and the
derivation don't match. When they match, the outcome follows R6 from the
derivation. A REST omission before a boundary reply therefore stays
`rest incomplete`. The derivation's tests include boundaries at equal
times, escalation-specific replies, removing the latest start before a
boundary reply, the pre-check's early return, the same fault named
differently by two readers, a grouped-decision completion with one fault
per auxiliary reader read, a null REST label (`review data unavailable
or invalid`), a thread fault with the label timeline unread, and a
pre-check case where every boundary is ineligible.

**Rationale**: Q4, Q8 A. A match covers every field FR-004 lists; a
substitution at an equal timestamp changes the digest even with equal counts
(US1-6). Each view's reviewed digests encode the complete verified set
(Q14 A), so an incident-time omission can't be reviewed in as `agree`.
The eligibility-free boundary digest lets the run tell an eligibility-only
difference at a later head (`equivalence not established`) from a missing
or substituted boundary (Q13 B).

**Alternatives considered**: Counts only (can't see substitution;
rejected). Per-record digests (more data in the file, no gain; rejected).
Derive the pre-check's `needs_triage` with #215's "pending triage" rule
and compare it (Q39 A): rejected; it re-implements the pre-check's
pending logic, and any small difference would fail every run. When the
reader fails closed, skip the cross-check and use the derivation alone
(Q40 B): rejected; it drops the cross-check on exactly the incident
path. Compare exact categories per stage with a per-stage table (Q49 B):
rejected; the readers name the same fault differently, and the table
would track two code bases. Keep thread faults in a separate `threads`
attribution where `source skipped` still wins (Q50 B): rejected; a fault
in a read the reader made would print as a skipped source.
Compare only what the reader returns and report boundary digests from an
unchecked derivation (Q28 B): rejected; an independent selector could
build different boundaries and still reach `agree`. One shared
auxiliary shape rule, labeled stricter than the readers (Q58 B):
rejected; it would credit or fault sources differently from a stage's
own reader.

## R6. Outcome precedence

**Decision**: Per stage, the first that applies: `stopped` (cap, rate
limit, refused request, `visibility uncertain` on a diagnostic read
during the stage, missing input) → `equivalence not established`
(binding unknown: `identity unknown`, `gates ran PR code`, `reader digest
mismatch`, script faults, `scope mismatch`, `access differs`, `reader
decision differs`) → `observation changed` (`head changed`, `drift`
after cut-off, `input changed`: the digest file or a dispatch input
changed during the stage) → `source skipped` (the reader intentionally
didn't read a view: its own rule found no decisive or eligible boundary,
or an R5 early return before any history read) → `equivalence not established` (`eligibility at later
head`: live head ≠ `incident_head`, and in at least one view that is
complete and fault-free the start digest, boundary identity digest and
counts match while the boundary digest doesn't) → `equivalence not
established` (`fault source unknown`: the reader failed closed and the
records leave a possible throw site in both views, R5 *Unproven fault
source*; position Q76 A) → `rest incomplete`
(REST view incomplete, partial, duplicated, ambiguous or mismatched) →
`graphql inconsistent` (GraphQL view the same) → `agree`. The log writes
each outcome with spaces replaced by hyphens (Q37 A,
[contracts/outcome-log.md](contracts/outcome-log.md)).

A view left unread because the reader failed closed on the other view,
or on a review-thread read, isn't skipped (Q52): the stage keeps the
fault outcome R5 assigns to the reader's category (for example, a gates
REST duplicate that stops the reader before the GraphQL label read is
`rest incomplete`; a pre-check thread fault that stops it before the
REST read is `graphql inconsistent`). A review-thread fault (Q50) or a
non-access auxiliary reader fault (Q54) also outranks `source skipped`
for its view when the reader chose not to read that view. Access
failures keep their precedence over all of these.

Precedence for the eligibility rule (Q17 A): drift and a head change
win; a start-digest or count mismatch, or any fault, in the same view
prevents it (that view's own mismatch outcome applies); when one view
qualifies and the other view has a mismatch, the eligibility outcome
wins. The same predicate is stated in FR-005 and the state machine. See the state machine in
[data-model.md](data-model.md).

**Rationale**: FR-005 needs exactly one outcome; the order puts safety and
validity before comparison, so no fault can reach `agree` (SC-001).

**Log shape** (Q27 A): every run prints the same five stage lines plus
the run line. A refused run prints each Level 1 line as `stopped` with
the refusal reason, counts `-` and `observed=-`. A run-level stop
mid-run keeps the outcomes of finished stages and prints the rest as
`stopped` with the run's reason. A stage-local stop (a stage cap or the
rate-limit reserve) still allows `run=complete`; only a run cap, a
refusal or a rejected reference sets `run=stopped` or `run=refused` and a
non-zero exit. Level 2 lines are `unverified` in every shape.

**Alternatives considered**: Report several outcomes per stage (violates
FR-005). Report `source skipped` whenever a fail-closed reader leaves the
other view unread and change the tests to match (Q52 B): rejected; a
fault in a read the reader made would print as a skipped source, the
outcome Q50 rejected. Classify every non-access auxiliary-read fault as
`reader decision differs` (Q54 B): rejected; it hides which view's data
failed. Attribute an unproven fault source to the view of the last read
(the behavior before E5034153418): rejected by the maintainer; when the
script rejected that source and threw on earlier-read thread data, it
prints the wrong view. Rank `fault source unknown` with the binding
reasons, above `observation changed`: not chosen; a proven head change,
drift or input change would be hidden behind an unproven one (Q76 B;
Q76 A chose the position above).
Evaluate `groupSource`'s conditions in Python, report the throw site
from the host or read again to tell the two paths apart: rejected by
the maintainer (no new reader, no copy of `groupSource`, no host signal,
no transport change). Treat an auxiliary value the reader rejects (an edited,
minimized or app-posted source, a foreign `html_url`) as `rest
incomplete` or `graphql inconsistent` (reviews E5016787240 and
E5016787356 as worded): rejected by the maintainer's direction to reuse
the readers' behavior; the readers treat it as an uncredited source,
not a fault, and only a shape fault takes the auxiliary outcome. Leave the sweep's selection skip out of scope (Q55 B): rejected;
sweep could print `agree` for a PR the hosted sweep would skip. Print only the run line for a refused run and only started
stages for a stopped run (Q27 B): rejected; it drops the Level 2 lines
SC-004 requires and makes the log's shape depend on the failure.

## R7. Authorization and single use

**Decision**: Before any history read: actor is a maintainer; the approval
comment (dispatch input `approval`) exists in this repository, its author is
a maintainer, it parses to exactly the grammar in
[contracts/dispatch-and-approval.md](contracts/dispatch-and-approval.md),
and it names this repository, PR, live head SHA, reference version, workflow
file and run number. The job's own `GITHUB_WORKFLOW_REF` path and
`GITHUB_RUN_NUMBER` match, `GITHUB_RUN_ATTEMPT` is `1`, the run (read via
`GET /actions/runs/{GITHUB_RUN_ID}`) was created after the approval, and the
approval was never edited: its `updated_at` equals its `created_at`
(Q23 A, reason `approval edited`). An edit between two runs could
rebind one approval to a later run number, and the listing can't
disprove the earlier use. The run name
carries the comment ID; any other run of the workflow listed with that ID
refuses (Q10), but an empty or lagging listing never counts as proof.
The listing must also be complete, or the run is refused (review
E5016787449, maintainer decision): the transport follows `Link:
rel="next"` from `actions/workflows/{file}/runs?per_page=100` to
exhaustion with an envelope-aware reader (each page is an object with
`total_count` and a `workflow_runs` list, not the bare list the generic
REST paginator accepts), within the existing limits: at most 20 pages (the per-view
page cap's number, so 2,000 runs), every page counted in the run
request cap and bounded by the run deadline. The listing is complete
only when every page has the same `total_count`, the pages hold
exactly `total_count` runs with unique IDs, every page but the last
holds 100, the last page holds 1–100 (Q65), and this run's own ID is
among them (so the listing doesn't
lag behind it, and earlier runs come before it). A repeated or
foreign `next` URL, a page that isn't that object or whose
`workflow_runs` isn't a list, a short middle page, an empty or
oversized last page, a changed
`total_count`, a duplicate or missing ID, the 20-page limit or a cap
reached first refuses the run with check 7's fixed reason, `approval
reused`, before any history read. A complete listing is still only an
extra refusal; single use rests on the run number and attempt (Q11).
Listing lag (Q59 A, maintainer: complete or refuse): when the listing
doesn't yet show this run, the run refuses, and because the run number
is already bound, that refusal consumes the approval. The operator
waits until the run shows in the workflow's run list and requests a new
approval for the next run (quickstart.md §3, the operator guide).
Budget (Q61 A): the run request cap and run deadline bound the listing,
the other authorization reads and every stage together; their maxima
aren't jointly available. A 20-page listing plus the six other
authorization reads leaves 174 requests for the stages; stage traffic
that reaches the run cap after a complete listing stops with `run
request cap` (R8), while the cap reached during check 7 refuses the run
(`approval reused`).
The maintainer rule reads `SDD_MAINTAINERS` and `BLOCKED_USERS` from the
same repository variables the existing workflows pass (R9). Any value
these checks can't read refuses the run with that check's fixed reason
(Q24 A); the run never treats it as a stage-level stop. The run record
(`GET /actions/runs/{GITHUB_RUN_ID}`) is read right after `GET
/rate_limit` and before every other authorization read, so the run
deadline (R8) bounds them too (Q43); its comparisons are still made in
check order.

**Rationale**: Q10, Q11 A. GitHub assigns run numbers once per workflow and
keeps them on rerun, so the number and attempt prove single use without a
lock, secret or permission change.

**Alternatives considered**: Listing only (can't prove absence; rejected by
the maintainer). Second confirmation comment (Q11 B, not chosen). Read
the comment's edit history (GraphQL `userContentEdits`) and refuse only
if an earlier version named another run number (Q23 B): rejected; it
adds a query and a parse surface to prove what refusing any edit proves
with values the run already reads. Read only the listing's first 100 runs and
ignore the rest (the earlier design): rejected; once the workflow has
more runs, an earlier use of the approval can sit on a later page
(review E5016787449). Accept a listing that lags behind this run (Q59
B): rejected; complete or refuse stays, and an operator re-approves
after lag.

## R8. Caps and rate limits

**Decision**: The run's first request is `GET /rate_limit` (it counts in
the request caps but not against the rate limit), which gives the REST
(`resources.core`) and GraphQL (`resources.graphql`) headroom before
anything else is sent; the second is the run record, which gives
`created_at` (Q43). **Bootstrap rule** (Q70): until both are read, only
the job timeout bounds time, and no other request is sent; this is the
one rule FR-006, SC-005 and transport.md refer to. The transport counts requests per stage and per run and pages
per view, and checks before each request that a page or request cap
isn't reached and that the stage and run deadlines haven't passed. The
run budget starts at the run's `created_at` (read second, R7): the
job's `timeout-minutes: 12` is the run budget, and after the 2-minute
exit reserve the run deadline is `created_at` + 10 minutes; each stage's
deadline is its start + 3 minutes. Each request, and the pre-check's Node
child, gets the earliest applicable deadline (Q70): after the bootstrap,
an authorization request gets the run deadline (`created_at` + 10
minutes), and a stage request or the Node child gets the earlier of the
stage deadline (stage start + 3 minutes) and the run deadline, with no
further deduction: the exit reserve is already outside the run deadline
(Q62, H6; FR-006 states it so, Q64, Q70). So
a slow request ends at its deadline (`stage time cap` or `run time cap`)
instead of overrunning it (Q26 A). That deadline covers the whole
request end to end, not a per-socket-operation timeout
(review E5015883375). The opener fixes it as an absolute monotonic
deadline when the request starts and enforces it in the existing
Python process across every phase: name resolution, connect, TLS
handshake, sending, response headers and body consumption. Name
resolution runs in a daemon thread that gets only the host name; the
opener waits for it no later than the deadline and, when it's late,
stops with the cap before any connection opens, so no request byte or
credential is sent and a late result is discarded. The connection then
tries the resolved addresses in order, all within the same deadline,
with the same certificate and host-name
verification for the API host, no proxy (proxy environment variables
are ignored, review E5017077029) and no redirect following (the
transport still routes every hop). A per-request watchdog timer shuts
down the TCP socket under TLS at the deadline, so a phase blocked in
connect, handshake, send or a read that keeps making slow progress
returns at once; each blocking socket operation also gets only the time
left to the deadline. A request cancelled this way reports the cap
whose deadline it hit, and its partial response is never recorded or
classified. The token stays in this process's request headers; the
lookup and watchdog threads never see it, and the route, method and
GraphQL checks still run before resolution. Trade-off (Q57 A,
maintainer decision): CPython can't interrupt a running `getaddrinfo`,
so a late lookup is abandoned, not killed. It holds no credential,
sends no API request and ends with the process; its late result is
ignored, and no connection is initiated and no credential sent after
the deadline. A caller that only stops waiting isn't cancellation: the
offline tests prove the peer sees the connection close at the deadline.
The transport reads
`x-ratelimit-remaining` / `x-ratelimit-limit` from every response
(REST and GraphQL separately) and, before each send, requires the last
observed headroom minus one request's cost to be at least 50% of the
limit. One request's cost is the largest drop in `x-ratelimit-remaining`
seen between consecutive responses of that API in this run, and at
least 1 (REST and GraphQL separately). It never sends when its last
observation would fall below the reserve; other workflows' use between
observations can't be bounded, and the guarantee is stated that way. A
response that shows headroom already below the reserve stops the stage
before the next send (`rate limit reserve`). Another diagnostic run is
one of those other workflows: the reserve is per run, not global. The
run request cap (200) and run deadline bound the authorization reads,
the complete run listing and every stage together, so their individual
maxima aren't jointly available (Q61 A, R7).
Operators approve and dispatch one diagnostic at a time (quickstart.md
§3); that's a precaution, not a guarantee, and the workflow adds no
concurrency group or shared budget (review E5016249898, maintainer
decision).

**Rationale**: Q6 A, Q26 A, FR-006, SC-005.

**Alternatives considered**: Keep the check-before-send rule only and
restate SC-005 as "never starts a request past a cap" (Q26 B): rejected;
a slow request could overrun the stage or run cap, weakening a
fail-closed bound. Send each API's first request without a headroom
check and the authorization reads under the job timeout only (Q43 B):
rejected; SC-005's guarantee would be empty for exactly those requests.
Keep `urllib` with its socket timeout (review E5015883375): rejected; it
bounds each blocking operation, not name resolution or the whole
request, so a slowly streaming body can overrun the cap. Wait for the
request in a thread and return at the deadline: rejected; a caller
timeout isn't cancellation, and the request keeps running with the
token. Resolve names in a terminable child process killed at the
deadline (Q57 B): rejected by the maintainer; it adds a process beyond
the existing one, and the abandoned lookup holds no credential. Send authenticated requests from a terminable child process:
rejected; it moves the token across the process boundary. A concurrency
group or a shared cross-run rate-limit budget (review E5016249898):
rejected by the maintainer; the per-run contract stays.

## R9. Workflow isolation

**Decision**: `on: workflow_dispatch` with inputs `pr`, `approval`,
`reference`; `run-name` carries the approval ID; job `if:` requires
`github.ref` to be the default branch; `permissions: {}` at the top and
`contents: read`, `issues: read`, `pull-requests: read`, `actions: read` on
the job; no `concurrency`, `outputs`, `needs`, services, artifacts, caches,
`GITHUB_OUTPUT`/`GITHUB_STEP_SUMMARY` writes or `workflow_run` consumers;
`actions/checkout` at the pinned SHA with `persist-credentials: false`;
then `actions/setup-node` at its pinned SHA with exactly the R3 *Node
runtime* inputs (`node-version: 24`, `package-manager-cache: false`,
`token: ''`, no `cache`), which selects Node and runs nothing else (Q73 B).
The one run step passes `SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}` and
`BLOCKED_USERS: ${{ vars.GH_AW_GITHUB_BLOCKED_USERS }}`, exactly as
`sdd-gates.yml` and `sdd-triage-sweep.yml` do (Q30 A), so the hosted run
uses the same trust inputs as the tests; no new variable. A
test parses the workflow text and asserts each property (FR-010, SC-002).

**Rationale**: FR-008, FR-009, FR-013. Each read scope is one existing
workflows already hold. The only change to an existing workflow is the
same `setup-node` step in `ci.yml`'s `Harness checks` job, before its unit
tests, so this feature's tests run on the Node the diagnostic uses (Q73
B). It changes no check command, trigger, permission, secret or token
holder there; a test in `tooling/tests/test_review_history_diagnostic.py`
asserts that `ci.yml` differs from the merge base only by that step. That
test runs only while the diff from the merge base adds the diagnostic
workflow, so it checks this feature's own pull request and skips with a
reason on later branches that change a workflow after the merge (Q74 A).

**Alternatives considered**: An agentic (gh-aw) workflow (adds an agent and
safe outputs; rejected).

## R10. Disclosed effects

**Decision**: The documentation lists the unavoidable run metadata: the
workflow run and its name (including the approval comment ID), logs, actor,
times, run number and rate-limit use. Nothing else is claimed absent without
the negative tests and workflow inspection as evidence (FR-009).
