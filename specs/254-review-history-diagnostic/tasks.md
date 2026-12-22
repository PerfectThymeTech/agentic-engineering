# Tasks: Diagnose hosted review history without changing PR state

**Input**: Design documents from `specs/254-review-history-diagnostic/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md,
contracts/, quickstart.md

**Tests**: Required. The spec mandates offline control, fault-class,
negative transport, authorization and workflow-inspection tests (FR-010,
FR-011, SC-001–SC-008). Each task writes its tests first, in the same
commit as the code they cover.

**Checks** (from `.github/workflows/ci.yml` "Harness checks"; "Project
checks" has no commands): `python3 -m unittest discover -s tooling/tests -v`,
`python3 tooling/ci/check_action_pins.py`, and actionlint on
`.github/workflows/*.yml` (non-lock files). Each task names the narrow
check to run before its push; the full harness must stay green after every
task (SC-007).

**Never**: run the hosted diagnostic (FR-015), edit an existing workflow,
reader or test, add a secret, permission, lock or concurrency group, or put
results in this file. Record observed results with `gates.py log` or in
the pull request.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1–US4 from spec.md

## Path Conventions

`tooling/ci/` for code, `tooling/tests/` for tests and fixtures,
`.github/workflows/` for the workflow, `docs/` for the operator
documentation. Module: `tooling/ci/review_history_diagnostic.py`; tests:
`tooling/tests/test_review_history_diagnostic.py`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Synthetic offline control and the reference directory.

- [X] T001 Add the synthetic 19-start, 7-boundary control in `tooling/tests/fixtures/review_history_diagnostic/control.json` (REST timeline pages, GraphQL label timeline pages, review threads with instruction and reply comments, a grouped-decision completion whose IssueComment source and author permission the readers read (Q54), PR head; synthetic IDs and logins only, never live identities), `tooling/ci/review_history_references/README.md` (points to `specs/254-review-history-diagnostic/contracts/reviewed-digests.md` and states that digest files arrive only through their own reviewed PR), a per-endpoint table of GitHub's documented `x-accepted-github-permissions` sets for the fake transport (for example `metadata=read` on `collaborators/{user}/permission`, Q46), and a first `tooling/tests/test_review_history_diagnostic.py` test that loads the fixture and asserts 19 `sdd:review-triage` starts and 7 boundaries in both views.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_review_history_diagnostic.py' -v` (quickstart.md §1) passes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Transport, caps, canonicalization, reference loading and log
output that every stage uses. All tasks edit the same two files, so none
is `[P]`.

- [X] T002 Implement the read-only transport per `contracts/transport.md` in `tooling/ci/review_history_diagnostic.py`: request allow-list (including `GET /installation/repositories`, `GET /rate_limit` and `pulls/{pr}/files`; `gh api ... --jq .head.sha` on `pulls/{pr}` served as the raw SHA plus a newline, any other `--jq` filter refused, Q45), GraphQL single-`query` check, request purpose tags (reader read, auxiliary reader read, actor enrichment, diagnostic read, identity read; Q54), REST `Link` pagination with the `--slurp` page shape, partial-page detection and in-memory recording tagged by stage, view and page (`data-model.md` View.source, View.read, View.pages, View.complete, View.faults, View.starts, View.boundaries). Tests first in `tooling/tests/test_review_history_diagnostic.py`: every state-changing request type (`PUT`, `PATCH`, `DELETE`, REST `POST`, GraphQL `mutation` and `subscription`, a second operation, other host or scheme, redirect off-host, body on `GET`, `gh` non-`api` subcommands and write flags) is refused before any send, using a fake opener that fails the test if called; an empty single GraphQL page with `hasNextPage=false` and no end cursor is a complete view, while a missing or repeated cursor with `hasNextPage=true` is a partial page (Q34), and a cursor that repeats an earlier one on the last page is also a partial page (Q40); `--jq .head.sha` returns the head SHA and `--jq .title` is refused before any send (Q45).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_review_history_diagnostic.py' -v` passes; the fake opener records zero calls for refused requests (SC-002).
- [X] T003 Add the FR-006 caps, timeouts and rate-limit reserve to the transport in `tooling/ci/review_history_diagnostic.py` per research.md R8 (20 pages per view, 60 requests and 3 minutes per stage, 200 requests and 10 minutes per run counted from the run's `created_at`; each request's timeout ends at the earlier of the stage and run deadlines; before each send, last observed headroom minus one request's cost (largest observed drop in `x-ratelimit-remaining`, at least 1) ≥ 50%, REST and GraphQL separately; a missing rate-limit header as `visibility uncertain`), with an injectable clock and opener. Tests first: each cap stops at its limit with its fixed reason, never one request past it; a slow request ends at its stage deadline (`stage time cap`) and at its run deadline (`run time cap`); a response that shows headroom already below the reserve stops before the next send (`rate limit reserve`); a send whose expected cost would cross the reserve is never made; `GET /rate_limit` is the first request and the run record the second, and no other request is sent before both (Q43); an unreadable `/rate_limit` or headroom already below the reserve refuses the run (`visibility uncertain`, `rate limit reserve`) (SC-005).
  Check: the same targeted unittest command passes, including one test per cap row in `contracts/transport.md` and the slow-request and reserve-crossing cases.
- [X] T004 Implement the record derivation and `sha256-canonical-v1` canonicalization (research.md R5; `data-model.md` Canonical records: Start.event_id, Start.actor_id, Start.action, Start.label, Start.utc, Start.order, Start.eligible; Boundary.thread_id, Boundary.instruction_id, Boundary.reply_id, Boundary.start_event_id, Boundary.eligible; Boundary identity) and the reviewed digest file loader per `contracts/reviewed-digests.md` (`data-model.md` Reviewed digest set.repository, Reviewed digest set.pr, Reviewed digest set.reference_version, Reviewed digest set.algorithm, Reviewed digest set.cutoff, Reviewed digest set.incident_head, Reviewed digest set.report, Reviewed digest set.start_digest, Reviewed digest set.boundary_digest, Reviewed digest set.boundary_id_digest, Reviewed digest set.starts, Reviewed digest set.boundaries) in `tooling/ci/review_history_diagnostic.py`. Tests first: the derivation turns the control's recorded pages into 19 starts and 7 boundaries per view, including boundaries at equal times and escalation-specific replies, and marks a start eligible only when the reader's start rule accepts it; uses the auxiliary reader reads' responses for the control's grouped-decision completion, with one fault per auxiliary reader read (Q54): a malformed IssueComment `node(id:)` body that the readers pass over without raising yields a GraphQL-view `invalid` fault and leaves the REST view unaffected, a malformed pre-check `issues/comments/{id}` body yields a REST-view `invalid` fault, and an unclassifiable permission body yields `access differs`; the control's digests are stable; flipping one boundary's eligibility changes `boundary_digest` but not `boundary_id_digest`; equal-count substitution at an equal UTC second changes the digest; records after the cut-off are reported as drift; two starts in one UTC second are ambiguous; hostile files (extra or missing fields, wrong schema, algorithm, version, repository or PR, non-hex digests, negative counts, bad cut-off, a missing or non-40-hex `incident_head`, a missing or empty `report`) are rejected; an `incident_head` that differs from the live head is accepted (it is no scope gate, Q17); the actor query response parser (research.md R1) maps each returned event ID to its actor ID and rejects a missing node, a missing or `null` actor, an unrequested ID or another shape; the #247 sanitized fixture digest is rejected as a reviewed set.
  Check: the same targeted unittest command passes.
- [X] T005 Implement the outcome and run log lines with the fixed outcome and reason tokens of `contracts/outcome-log.md` (`data-model.md` Diagnostic outcome, Stage.outcome) in `tooling/ci/review_history_diagnostic.py`, plus a test helper that scans captured output for IDs, logins, comment text, digests, tokens and headers. Tests first: unknown outcomes or reasons raise; each outcome token is the spec name with spaces replaced by hyphens (Q37); `input changed`, `reader decision differs` and `diagnostic error` are accepted reasons; `access differs` and `visibility uncertain` render as distinct reasons; every rendered line matches the contract grammar, including `-` counts, `observed=-` and `reference=-` (Q44); the scanner flags planted secrets and identities and passes clean lines (SC-003).
  Check: the same targeted unittest command passes.

**Checkpoint**: Transport, caps, digests and output are ready for the stages.

---

## Phase 3: User Story 1 - Learn whether each trusted reader sees the reviewed history (Priority: P1) 🎯 MVP

**Goal**: One fixed outcome per Level 1 stage from that stage's own reader.

**Independent Test**: Replay the control and every fault class through
gates, sweep and pre-check offline; each yields its one intended outcome.

- [X] T006 [US1] Implement the gates and sweep stage runners in `tooling/ci/review_history_diagnostic.py` per research.md R1, R2, R5 (`data-model.md` Stage.name, Stage.binding): import `triage_sweep` from the trusted checkout, replace only its `gh_text` with the transport, discard the reader's stdout, pass each entry point's own `decides`, bind gates with `head=None` and sweep with the selected head, and fill `data-model.md` Stage binding.revision, Stage binding.reader_digest, Stage binding.scope and Stage binding.decision. Gates reads `pulls/{pr}/files`: a `tooling/ci/` path, an unreadable list or a truncated list → `equivalence not established` (`gates ran PR code`). The derivation (T004) is cross-checked against the reply-time set from the reader module's own `decisive_boundaries` over the threads and starts the reader returned when the reader succeeds, and against the outcome research.md R5's category table assigns when it fails closed (Q40); a disagreement → `equivalence not established` (`reader decision differs`). Before the sweep stage reads history, evaluate the module's own `precheck(pr)` on a `pulls/{pr}` response read at bind (research.md R1, Q55). Tests first: the control yields `agree` with 19/19 starts and 7/7 boundaries for gates and sweep, in both views, also at a live head other than the incident head; a live head that moves after authorization and before the stage binds yields `equivalence not established` (`scope mismatch`) with zero history requests (the authorization-time refusal is tested in T010); 101 returned label events send two actor-query requests (100 + 1), both counted in the caps, with the reader's own request sequence unchanged; a missing actor yields `graphql inconsistent` (`invalid record`) and a 403 or 404 on the actor query yields `equivalence not established` (`access differs`); a changed reader digest, a `tooling/ci` path in the PR's files and an unreadable or truncated file list each yield `equivalence not established`; a derivation that differs from the reader's reply-time set yields `reader decision differs`; each reader category in the R5 table, raised with a derivation that shows its assigned view and outcome class, never yields `reader decision differs`, and the comparison ignores the exact reason (Q49); GraphQL `errors` (`partial review history response`) and a null author yield `access differs`, ahead of any source fault and of `source skipped` (Q48); a null REST label (`review data unavailable or invalid` with no transport fault) yields `rest incomplete` (`invalid record`) (Q49); a review-thread fault while the label timeline wasn't read yields `graphql inconsistent`, not `source skipped`, and thread pages never count in the GraphQL view's `pages`, `read` flag or page cap (Q50); a closed, draft or fork PR, or one labeled `sdd:review-triage` or `sdd:re-triage`, yields sweep `source skipped` (`not read`) with zero history reads, while gates still reads (Q55); one fault per auxiliary reader read (403/404 and IssueComment `errors` or a `null` node → `access differs`, matching the pre-check; a malformed IssueComment body → `graphql inconsistent`; an unclassifiable permission body → `access differs`) and none of them changes `View.read` or `pages` (Q54); an open-thread grouped completion whose IssueComment body is passed over, with no decisive boundary, yields `graphql inconsistent`, not `source skipped` (Q50, Q54); a 403/404, non-JSON or malformed (`labels: [null]`) `pulls/{pr}` response for the sweep's `precheck` yields sweep `stopped` (`visibility uncertain`) with zero history reads and `run=complete` (Q24, Q55); `tooling/ci/triage_sweep.py` stays byte-identical.
  Check: the targeted unittest command passes, and `git diff --stat origin/main -- tooling/ci/triage_sweep.py` shows no change.
- [X] T007 [US1] Implement the R6 outcome precedence (`data-model.md` Outcome state machine) for the Python stages in `tooling/ci/review_history_diagnostic.py`, mapping the reader's `HistoryIncomplete` categories and the transport's faults to fixed outcomes. Tests first, for gates and sweep: REST omission → `rest incomplete`, including removing the latest start before a boundary reply so the reader raises `missing round start` or `round starts disagree` (still `rest incomplete`, never `reader decision differs`, Q40); a REST duplicate that stops the reader before the GraphQL label read → `rest incomplete` (`duplicate event`), not `source skipped` (Q52); GraphQL substitution at an equal UTC second → `graphql inconsistent`; duplicates and ambiguous order → the faulted view's outcome; drift and head change → `observation changed`; a digest file or input that changes during the stage → `observation changed` (`input changed`); GraphQL not read because the reader's own rule found no decisive boundary → `source skipped`; partial page → the faulted view's outcome; at a live head other than the incident head, one flipped boundary eligibility → `equivalence not established` (`eligibility at later head`), while at the incident head it → the view's own mismatch outcome; precedence: drift or a head change wins over the eligibility outcome, a start-digest or count mismatch in the same view prevents it, and it wins over a mismatch in the other view; guards (Q35): an equal-count boundary identity substitution, and an incomplete or faulted view whose digests otherwise satisfy the rule, never yield `eligibility at later head`; no fault case yields `agree` (SC-001).
  Check: the targeted unittest command passes with one test per fault class per stage.
- [X] T008 [US1] Add `tooling/ci/review_history_precheck.mjs` (Node built-ins only) and the pre-check stage runner in `tooling/ci/review_history_diagnostic.py` per research.md R3, R5 (`data-model.md` Stage.name, Stage.binding, Stage binding.decision): extract the "Find review threads that need triage" script byte-for-byte from the pinned `.github/workflows/sdd-review-triage.lock.yml`, check it equals the block in `sdd-review-triage.md` and its pinned SHA-256, and run it with `github`, `context`, `core` and `process.env` stubs (including `BLOCKED_USERS`) whose client calls go only to the Python transport over stdin/stdout (no token in Node), under a timeout ending at the stage or run deadline. The derivation is cross-checked against the per-view `pages`, `events` and `locks` counts of the script's captured `Review history:` line and whether it read REST (`not required` ⇔ no derived eligible boundaries, Q51), kept in memory; `needs_triage` isn't compared (Q39). A reader that fails closed or returns early is checked against R5's category table (Q40). Tests first: the control yields `agree` with 19/19 starts and 7/7 boundaries in both views; a live head that moves after authorization yields `equivalence not established` (`scope mismatch`) before the script runs; the GraphQL actor query runs for `precheck` as in T006; a report count, or a REST read versus `not required`, that differs from the derivation yields `equivalence not established` (`reader decision differs`), while a different `needs_triage` alone changes nothing; a closed, draft or fork PR (early return) yields `source skipped` (`not read`) in both views; the bound context is `workflow_dispatch` with `item_number` and no `decision_id`; one fault per auxiliary reader read (a malformed `getComment` body → `rest incomplete`, a malformed IssueComment `graphql` body → `graphql inconsistent`, an unclassifiable permission body → `access differs`, 403/404 and IssueComment `errors` → `access differs`, the same outcomes as T006) (Q54); a passed-over `getComment` source followed by a valid completion, with REST `not required`, yields `rest incomplete`, not `source skipped` (Q50, Q54); a pre-check where every derived boundary is ineligible reports `not required` and matches (Q51); an out-of-order comment, which the pre-check reports as `invalid review comment` and gates as `review history out of order`, yields the same view and outcome class as in T006 (Q49); altered script bytes, a failed extraction, an unexpected global, method or environment read each yield `equivalence not established`; a Node child that hangs ends at its deadline with `stage time cap`; the Node process environment holds no token. Tests fail, not skip, when `CI=true` and `node` is missing.
  Check: the targeted unittest command passes; `node --check tooling/ci/review_history_precheck.mjs` exits 0.
- [X] T009 [US1] Apply the R6 precedence to the pre-check stage in `tooling/ci/review_history_diagnostic.py`. Tests first in `tooling/tests/test_review_history_diagnostic.py`: the same seven fault classes plus head change, `input changed` and eligibility at a later head yield the same intended outcomes as T007 for `precheck`, including the same precedence cases, both Q35 guards, the Q40 removed-latest-start case, the Q48 access-fault precedence and the Q50 thread-fault case, which stops the pre-check before its REST read and still yields `graphql inconsistent`, not `source skipped` (Q52); REST not read (GraphQL read) → `source skipped`; no fault case yields `agree`.
  Check: the targeted unittest command passes with one test per fault class for `precheck`.

**Checkpoint**: US1 is testable offline for all three Level 1 stages.

---

## Phase 4: User Story 2 - Verify isolation before any hosted run (Priority: P1)

**Goal**: Authorization, single use and a workflow that can't change state.

**Independent Test**: Negative transport and authorization tests plus the
workflow inspection test, with no hosted run.

- [X] T010 [US2] Implement the authorization and single-use checks of `contracts/dispatch-and-approval.md` in `tooling/ci/review_history_diagnostic.py` (`data-model.md` Run authorization.comment_id, Run authorization.author, Run authorization.named, Run authorization.created_at, Run authorization.updated_at, Run authorization.run_number, Run authorization.run_attempt, Run authorization.workflow, Run authorization.prior_use), reusing the existing maintainer rule (`tooling/ci/notify.py` `maintainers()`, the collaborator permission read and the `BLOCKED_USERS` exclusion) without editing those files. Tests first (SC-008): two concurrent dispatches naming one approval (only the matching run number proceeds), a rerun (attempt 2), a lagging or empty listing (never proof), a listing showing prior use, a wrong run number or workflow, a run created before its approval, an approval edited after the run was created, an approval edited between two runs to name a later run number while the listing lags (`approval edited`, Q23), unreadable run values (`run values missing`) and any other unreadable authorization value refused with its check's fixed reason, never `stopped` (Q24), a configured `SDD_MAINTAINERS` list, an actor or approval author listed in `BLOCKED_USERS` (Q30), a non-maintainer actor or author, a malformed, duplicated or mismatched approval block, an approval whose repository, PR or head differs from the live scope (`approval mismatch`); `GET /rate_limit` and the run record are read before the approval, permission and listing reads (Q43); every refusal happens with zero history reads.
  Check: the targeted unittest command passes; the fake transport records no timeline or label-timeline request in any refusal test.
- [X] T011 [US2] Implement the CLI entry point in `tooling/ci/review_history_diagnostic.py`: validate inputs, load the reviewed digest file, authorize, run each Level 1 stage under the run caps, print exactly five stage lines and one run line in the shapes of `contracts/outcome-log.md` (`data-model.md` Stage.outcome, Run log shape and conclusion), and set the run conclusion. Tests first: end-to-end with a fake transport for the control (`run=complete`, exit 0); a refused authorization (five stage lines, Level 1 `stopped` with the refusal reason, counts and `observed` `-`, `run=refused`, non-zero exit, no stage reads); a rejected reference (the same shape with `reference rejected` and `reference=-`, no reads, Q44); run-cap exhaustion mid-run (finished stages keep their outcome, the rest `stopped` with the run's reason, `run=stopped`, non-zero exit); a stage-local cap (`run=complete`, exit 0); an unexpected exception (`diagnostic error`, its text never printed); the SC-003 scanner from T005 finds nothing in the captured stdout and stderr of every case, including refused and stopped runs and Node failures (Q36); nothing is written to `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY` or any file (temporary paths assert unchanged).
  Check: the targeted unittest command passes.

**Checkpoint**: Authorization and the CLI are testable offline; the
workflow entry point lands in Phase 5 after T013 (Q31).

---

## Phase 5: User Story 3 - Keep unprovable stages visibly unverified (Priority: P1)

**Goal**: Level 2 always `unverified`; unprovable identity or access never
yields a comparison. US2's workflow entry point (T012) lands here, after
T013, so no push has a dispatchable entry point whose binding isn't yet
fail-closed (Q31).

**Independent Test**: Every outcome set has `unverified` Level 2 lines;
identity or access gaps yield `equivalence not established`.

- [X] T013 [US3] Implement the identity and effective-access demonstrations of research.md R4 (`data-model.md` Stage binding.identity, Stage binding.access) and the always-`unverified` Level 2 lines (`data-model.md` Stage.level) in `tooling/ci/review_history_diagnostic.py`. Tests first: identity demonstrated when `GET /installation/repositories` succeeds and lists the repository; that read failing or not listing it yields `equivalence not established` (`identity unknown`) for every Level 1 stage; access demonstrated when every REST reader response has a read-only `x-accepted-github-permissions` header and every GraphQL reader response has no `errors`; a successful REST response with a missing or non-read header, a pre-check REST response whose header accepts only `issues=read` (no accepted set within the stage job's compiled `pull-requests: read`, Q41), and a GraphQL response with `errors`, each yield `equivalence not established` (`access differs`) and never `agree`; a `metadata=read` permission read fits every stage without any workflow listing `metadata` (Q46); a gates response accepting `pull_requests=read` fits the job's `pull-requests: write`, and sweep cases mirror it (Q47); an offline parity test parses `sdd-gates.yml`, `sdd-triage-sweep.yml` and `sdd-review-triage.lock.yml`, applies the job-else-workflow rule and asserts each equals the reviewed constant in `contracts/transport.md`, and fails when a fixture copy changes a stage's permissions (Q47); a 403 or 404 on a reader read, a hidden or `ghost` actor, or a `null` node each yield `equivalence not established` (`access differs`) with no comparison result; an unreadable diagnostic read during a stage (the head re-read, rate-limit headers) yields `stopped` (`visibility uncertain`); `snapshot` and `publication` are `unverified` with reason `needs controlled integration verification (#258)` in every test outcome, including refused and stopped runs (SC-004).
  Check: the targeted unittest command passes.
- [X] T012 [US2] Add `.github/workflows/review-history-diagnostic.yml` per research.md R9 and `contracts/dispatch-and-approval.md` (`workflow_dispatch` with `pr`, `approval`, `reference`; `run-name` with the approval ID; default-branch `if:`; `permissions: {}` plus job read scopes `contents`, `issues`, `pull-requests`, `actions`; `actions/checkout` at the repository's pinned SHA with `persist-credentials: false`; `timeout-minutes: 12`; one step running the CLI with `SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}` and `BLOCKED_USERS: ${{ vars.GH_AW_GITHUB_BLOCKED_USERS }}`). Depends on T013. Tests first: a workflow inspection test parses the file text and asserts the only trigger, read-only scopes, the default-branch guard, both trust-input lines, and no `concurrency`, `outputs`, `needs`, `services`, `upload-artifact`, `cache`, `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY`, `workflow_dispatch`/`repository_dispatch` API calls or `gh workflow run` (SC-002), and that no existing workflow file changed (FR-013).
  Check: the targeted unittest command passes, including T013's tests that an unproven identity or access binding never yields `agree`; `python3 tooling/ci/check_action_pins.py` passes; actionlint (Harness checks "Lint workflows") reports no findings for the new file.

**Checkpoint**: Isolation is reviewable from code, workflow and tests.

---

## Phase 6: User Story 4 - Follow a safe operator procedure (Priority: P2)

**Goal**: Documented isolation review, approval and operator procedure.

**Independent Test**: A reviewer walks the procedure against the workflow
and finds every precondition enforced or explicitly operator-checked.

- [X] T014 [US4] Write `docs/review-history-diagnostic.md`: the two levels (Level 2 owned by #258), the independent isolation review required before any hosted run, the separate written approval per run (format from `contracts/dispatch-and-approval.md`, never edited after posting), the operator procedure and stop conditions from quickstart.md §2–3, the disclosed run metadata (research.md R10), and the explicit statement that a passing diagnostic does not unblock #185, #237 or #224 and grants no repair, review, readiness, publication, activation or merge authority, that three diagnostic matches aren't five verified readers, and that the reviewed digests require a reference accepted under #241's offline reference acceptance, with `data-model.md` Reviewed digest set.incident verified by the digest file PR's review, not by the run (Q20). Link it from `tooling/ci/review_history_references/README.md`.
  Check: manual walk-through: every precondition in the document maps to a check in T010–T013 or is marked operator-checked; the non-unblock statement names #185, #237 and #224; the document matches the merged #247 contract (`d081219`) and #258's ownership of Level 2 (FR-014); the full harness command stays green.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T015 Run the full quickstart.md §1 validation: `python3 -m unittest discover -s tooling/tests -v`, `python3 tooling/ci/check_action_pins.py`, actionlint on the new workflow, and confirm `git diff --stat origin/main` touches no existing workflow, reader or test file. Record the observed results with `gates.py log`, not here.
  Check: all commands pass; the diff lists only the new files from plan.md and this feature directory (SC-006, SC-007).

---

## Phase 8: Cross-cutting review follow-up (request deadline, one run at a time, reader parity, complete listing, revision binding)

**Purpose**: Maintainer decisions on review escalations E5015883375 and
E5016249898 (PR #257 comment 7950059751), Q57 A, and reviews
E5016787240, E5016787356, E5016787449, E5016787546 and E5017077029
(PR #257 comment 7950979126), analyze answers Q58–Q62 (PR #257
comment 7951538281), analyze answers Q63–Q65 (PR #257 comment
7953237054) and analyze answers Q66–Q70 (PR #257 comment 7953849400).
No workflow change.

- [X] T016 [US1] Replace `urllib_opener` in `tooling/ci/review_history_diagnostic.py` with the end-to-end deadline opener of research.md R8 and `contracts/transport.md` Caps and timeouts: an absolute monotonic deadline per request; name resolution in a daemon thread awaited no later than the deadline; TLS with certificate and host-name verification for `api.github.com`, no proxy whatever the proxy environment variables say (review E5017077029), no redirect following; a watchdog that shuts down the TCP socket at the deadline; each socket operation given only the remaining time; a cancelled or late request raises the timeout the transport maps to its cap; other connection failures map to `visibility uncertain` in `Transport.send`. Resolver, TLS wrapping and clock are injectable for tests only. Tests first, offline against loopback peers with real sub-second deadlines: a blocked resolver stops at the deadline and its late result opens no connection; a peer that accepts TCP but never completes the TLS handshake, one that never sends headers, and one that sends a body byte well inside every socket timeout each return within the deadline plus a small tolerance with the cap, the peer observes the connection close, and no partial response is recorded; a resolution error, refused connection and truncated body are `visibility uncertain`; no request thread other than an abandoned lookup outlives the call, and the token never reaches the lookup or watchdog thread; with `HTTPS_PROXY` and `https_proxy` pointing at a loopback listener, that listener receives no connection.
  Check: the new tests fail with the current `urllib_opener` (at least the slow-body and blocked-resolver cases) and pass with the new opener; all existing module tests pass unchanged.
- [X] T017 [US4] Add the operator precaution to `docs/review-history-diagnostic.md` (stop conditions or procedure): approve and dispatch one diagnostic at a time, never while another is queued or running; each run's rate-limit reserve is per run, so this is a precaution, not a guarantee (quickstart.md §3); and a refusal because the run listing lagged behind the run consumes the approval, so the operator waits until the run shows in the run list and requests a new approval (research.md R7, Q59).
  Check: manual review of the guide: it says not to approve or dispatch a diagnostic while another is queued or running, that the reserve is per run with no global enforcement, and that a lagging-listing refusal needs a new approval.
- [X] T019 [US1] Apply research.md R5 *Auxiliary shape and acceptance* in `_check_auxiliary` and `derive` in `tooling/ci/review_history_diagnostic.py` (`contracts/transport.md` Purposes and faults, Auxiliary reader read): after the access checks, each stage accepts or rejects an auxiliary source with its own reader's rule in that reader's order, keeping a rejection (source uncredited), a shape fault (the reader throws locally) and an API error (access path, existing precedence) apart where the unchanged readers actually reject, throw or fail (Q63); this task's test matrix, run against the unchanged readers, decides each case, and R5's table is illustrative (Q67). Pre-check: the unchanged script's own `groupSource` and `groupCompleted`, consumed as is through its verdict; no Python port of `groupSource` and no re-application of Python's rules to a source the script accepted; an accepted `groupCompleted` only suppresses that escalation boundary. Gates and sweep: the reader module's `parse`, `decides` and `original_response` as they are, inside `with_group_history`. A shape fault takes the Q54 outcome of the view whose record the reader dereferenced (GraphQL `graphql inconsistent`, REST `rest incomplete`), whatever exception type it raises; a field the reader never reaches is no fault; any stricter check is diagnostic-only and changes neither the credited source nor the outcome. Tests first in `tooling/tests/test_review_history_diagnostic.py`, using the control and the real extracted script, asserting exact boundary identities on an isolated thread, not only the aggregate cross-check: for each value a stage's reader rejects without throwing (pre-check: an `id` other than the requested one, foreign `html_url`, app-posted, `updated_at` ≠ `created_at`, minimized, non-`User` author, blocked or non-writer login, a numeric REST `body`, node `lastEditedAt` set, `isMinimized` true, node author not `User`, different login, body or `createdAt` differing from REST; gates and sweep: an `author` with an extra field; every stage: a numeric node `body`), followed by a valid completion, the source isn't credited, the escalation boundary stays in place and the completion is no boundary; for an accepted source, the escalation boundary is absent; in the pre-check, a source the script accepts and the derivation rejects (an `author` with an extra field) gives `reader decision differs` on an isolated thread where that difference alone flips whether the pre-check reads REST, the test asserting the unchanged script's verdict (its `Review history:` report) separately from the independent derivation; a difference the report can't show isn't asserted as detected (Q66); each genuine reached shape fault (pre-check: `null` REST data, a truthy non-string `user.login`, a `created_at` `stamp()` rejects with `updated_at` equal to it; gates and sweep: a missing timeline `node_id` on an accepted source, a reached node key missing) gives its view's outcome in the stage whose reader throws, the precedence tests use these faults, and a missing field after an earlier rejection is no fault. A reached pre-check throw on a thread with a later valid source gives `rest incomplete` with the REST timeline unread and the later source not read (Q68). Split the two existing pre-check fixtures that change only `created_at`, which the `updated_at` guard rejects first: the malformed-comment case in `test_auxiliary_faults_by_request_purpose` (test line 1719) and `test_a_passed_over_source_then_a_valid_completion_is_rest_incomplete` (lines 1770–1803) become rejection tests, where the later valid completion is reached and credited with no auxiliary fault, and their fault expectations move to a genuine reached throw (Q68). In the same test-first task, turn the numeric-body fixtures in `test_auxiliary_read_faults`, the pre-check auxiliary-fault cases, `test_a_passed_over_grouped_completion_with_no_decisive_boundary_is_graphql_inconsistent` and the malformed-issue-comment case (test lines 692, 1281, 1312 and 1732) into rejection tests, and move their fault expectations onto a genuine reached fault; the unchanged control still gives `agree` in every stage.
  Check: the new tests fail with the current code (at least the foreign `html_url` case, the numeric-body rejection and the boundary assertion for a rejected source) and pass after; the fixtures named above are updated as stated; all other existing module tests pass unchanged.
- [X] T020 [US2] Make check 7 in `authorize` in `tooling/ci/review_history_diagnostic.py` read the complete run listing per research.md R7 and `contracts/dispatch-and-approval.md` check 7 (`data-model.md` Run authorization.prior_use): an envelope-aware reader (each page an object with an integer `total_count` and a `workflow_runs` list, not the generic list paginator) follows `Link: rel="next"` to exhaustion, at most 20 pages, each counted in the run request cap under the run deadline; refuse (`approval reused`) on any other run carrying the approval ID, and whenever completeness isn't shown (a repeated or foreign `next` URL, a page of another shape, a short middle page, a changed `total_count`, a duplicate or missing ID, this run's ID not listed because the listing lags, more than 20 pages, a cap reached). Tests first: a 150-run listing whose earlier use of the approval is on page 2 refuses; each incompleteness, including a listing that lags behind this run, refuses before any history read; a complete two-page listing that contains this run's ID and no other run carrying the approval ID authorizes; the listing pages appear in the run request count; a complete 20-page listing followed by stage traffic that reaches the run cap stops with `run request cap` (Q61), distinct from the cap reached during check 7 (refused, `approval reused`). An empty last page linked after a full page and a last page over 100 runs each refuse (Q65). In the same test-first task, update `test_a_lagging_or_empty_listing_is_never_proof`, whose empty or own-run-less listings now refuse, so each authorizing listing contains this run's ID (Q59), rebuild `test_a_listing_showing_prior_use_refuses` as paired listings that both contain this run and differ only in the earlier run's approval ID: the one naming this approval refuses, the other authorizes (Q65), and update `test_two_concurrent_dispatches_naming_one_approval`: a listing of only this run authorizes, a listing of this run and another run naming the approval refuses (`approval reused`), and its wrong-run-number assertion stays (Q69).
  Check: the page-2, lagging-listing and last-page tests fail with the current single-page read and pass after; the three updated tests pass; all other existing authorization tests pass unchanged.
- [X] T021 [US1] Bind the reader revision to the checkout and dispatch revision per research.md R3 and R4 (`data-model.md` Stage binding.revision) in `tooling/ci/review_history_diagnostic.py`: read `GITHUB_SHA` instead of `GITHUB_WORKFLOW_SHA` for `_pinned_reader` and the stage bindings, and keep passing that same revision to the extracted pre-check as its `GITHUB_WORKFLOW_SHA`. Set `GITHUB_SHA` in the shared CLI test fixture (Q60). Tests first: with `GITHUB_WORKFLOW_SHA` different from `GITHUB_SHA` and `HEAD` equal to `GITHUB_SHA`, every Level 1 stage binds `GITHUB_SHA` and the pre-check's `Review history:` report carries it; `test_workflow_revision_must_match_the_checkout` now varies `GITHUB_SHA` and still gives `reader digest mismatch` with no history read.
  Check: the differing-revision test fails with the current binding and passes after; all other existing tests pass unchanged.
- [X] T018 Repeat the T015 validation for the changed files. Record the observed results with `gates.py log`, not here.
  Check: all commands pass; no existing workflow, reader or test file changed (SC-006, SC-007).

---

## Phase 9: Cross-cutting pre-check execution context (review E5018654019)

**Purpose**: Converge answer Q72 A (PR #257 comment 7957527543): run the
unchanged, digest-pinned pre-check script in the restricted `node:vm`
context of research.md R3 *Execution context*, and state its limitations.
No workflow change, no new process or OS boundary.

- [ ] T022 [US2] Run the pre-check script in the restricted `node:vm` context of research.md R3 *Execution context* and `contracts/transport.md`. Tests first, in the same commit, in `tooling/tests/test_review_history_diagnostic.py`, through the real `tooling/ci/review_history_precheck.mjs` host and the pre-check stage runner (research.md R3 *Execution context*, quickstart.md §1 escape row): for each escape probe, both uncaught and caught by the script itself, the host reports a violation, the stage gives `equivalence not established` (`unexpected script global`) as it does today, and the probe never reaches the host `process` (each probe reports only `typeof process.pid` and `typeof process.getBuiltinModule("node:net").connect`, never calls them, and both read as unreachable). Probes: the constructor chain through `{}`, the `this` receiver, a sloppy-mode function's `this` (the context global), `globalThis`, a `github` stub method, a delivered response object and a refused call's error; `eval`, `Function` and `WebAssembly` read from the context global; direct and indirect `eval`; `Function`; the async, generator and async generator function constructors; `WebAssembly.Module` and `WebAssembly.compile`. Also assert: the review E5018654019 probe (`({}).constructor.constructor("return process")()` reporting `typeof pid` and `net.connect`) no longer yields a report; the real extracted script from the pinned lock file runs with no violation and the unchanged control still gives `agree` in every stage; the child environment stays empty. Then rewrite the host in `tooling/ci/review_history_precheck.mjs`: a context from `vm.createContext(vm.constants.DONT_CONTEXTIFY, { codeGeneration: { strings: false, wasm: false } })`; a bootstrap `vm.Script` compiled in that context that builds the `github`, `context`, `core` and `process.env` stubs, the guard proxies, the scope proxy and the frozen receiver, captures `JSON.parse` and `JSON.stringify` before the script runs, installs the non-configurable `constructor` accessors on the four function-kind prototypes and the `eval`, `Function` and `WebAssembly` accessors on the context global, and leaves no stub, bridge, `deliver` or scope value on that global; one closure-held host bridge that takes only strings, never throws and returns `undefined`; replies delivered by calling an in-context `deliver` with primitives only; the script wrapped and run as before, byte-for-byte, its completion and captured report sent through the bridge. Node built-ins only (`node:vm`, `node:readline`); the stdin/stdout protocol, the empty child environment, the digest pin and the Python parent stay unchanged. Update the file's header comment to state the R3 *Limitations*.
  Check: every new probe test fails against the current `with (scope)` host and passes with the rewrite; the existing pre-check tests pass; no existing test is weakened; `git diff` shows no change to the extracted script's handling, the parent protocol or any existing workflow.
- [ ] T023 [US4] State the limitation in `docs/review-history-diagnostic.md` (isolation review precondition): the pre-check's `vm` context detects unexpected use by the reviewed, digest-pinned script; Node documents `node:vm` as not a security mechanism, so it isn't a security boundary for untrusted code and doesn't contain an engine or Node exploit, stack-trace hooks or resource exhaustion; the empty child environment, the read-only transport and the digest pin keep the token and state-changing requests out of reach (research.md R3 *Limitations*). The isolation review treats it that way (quickstart.md §2 item 2). Depends on T022.
  Check: the page's statement matches research.md R3 *Limitations* and claims no containment.
- [ ] T024 Repeat the T015 validation for the changed files. Record the observed results with `gates.py log`, not here. Depends on T022 and T023.
  Check: all commands pass; no existing workflow, reader or test file changed (SC-006, SC-007).

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (T001) → Foundational (T002–T005, in order) → US1 (T006–T009) →
  US2 (T010–T011) → US3 (T013, then T012) → US4 (T014) → Polish (T015)
  → Cross-cutting review follow-up (T016, T017, T019, T020, T021, then T018)
  → Cross-cutting pre-check execution context (T022, T023, then T024).
- US2's CLI (T011) needs the stage runners from US1; US3 (T013) extends the
  binding from T006 and T008 and the CLI from T011.
- T012 (the workflow entry point) depends on T013, so every push that has
  a dispatchable entry point already fails closed on identity, access and
  Level 2 (Q31).
- US4 (T014) needs the final procedure and checks from T010–T013.
### Within Each Task

Tests first in the same commit; they must fail without the task's code and
pass with it. One pushed commit per task, ticked `[X]` in the same commit.

### Parallel Opportunities

None in practice: T002–T013 edit the same module and test file. T014 edits
only documentation and could run beside T012 once T013 is done.

## Parallel Example: User Story 1

```text
Sequential: T006 → T007 → T008 → T009 (shared module and test file).
```

## Implementation Strategy

### MVP First (User Story 1 Only)

Setup, Foundational and US1 give an offline-verified comparison for all
three Level 1 stages. Nothing is hosted; T012 adds the only entry point,
after the US3 safeguards (T013).

### Incremental Delivery

Each phase is pushed and tested on its own. One implement session takes at
most one phase (≤10 tasks). Implementation starts only after
`approval: approved`; #247's contract is already reconciled (FR-014).

## Notes

- Never run the hosted diagnostic, even to test the workflow (FR-015).
- Observed results go to `gates.py log`, `research.md` or the pull request.
