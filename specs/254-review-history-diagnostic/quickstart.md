# Quickstart: Validate the diagnostic offline, then (only with approval) run it

No step here runs the hosted diagnostic during development (FR-015).

## 1. Offline validation (developers and reviewers)

Prerequisites: Python 3.12, Node.js 24 (CI's `Harness checks` job and the
diagnostic job select it with a SHA-pinned `actions/setup-node` step; any
Node with `vm.constants.DONT_CONTEXTIFY`, 22.8 or later, runs the tests
locally). The tests need no network or
token; the actionlint line needs Go and module download, as in CI.

```bash
python3 -m unittest discover -s tooling/tests -p 'test_review_history_diagnostic.py' -v
python3 -m unittest discover -s tooling/tests -v    # full harness, must stay green (SC-007)
python3 tooling/ci/check_action_pins.py             # SHA pins
go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color .github/workflows/review-history-diagnostic.yml   # as ci.yml "Lint workflows"
```

Expected results:

| Scenario | Expected |
| --- | --- |
| Synthetic 19-start/7-boundary control, every Level 1 stage (gates, sweep, precheck) | `agree`, 19/19 starts, 7/7 boundaries in both views (SC-001) |
| Omission in REST only | `rest-incomplete` |
| Substitution at an equal UTC second (GraphQL) | `graphql-inconsistent`, counts equal |
| Duplicate event | non-agreeing (`rest-incomplete` or `graphql-inconsistent` by view) |
| Two starts at one UTC second, order unfixable | non-agreeing (`ambiguous order`) |
| Label event after the cut-off | `observation-changed` (`drift`) |
| Reader skips GraphQL (no decisive boundary) | `source-skipped` |
| Partial page / repeated cursor / empty middle page | non-agreeing (`partial page`) |
| Head changes between reads | `observation-changed` (`head changed`) |
| Live head other than the incident head, one boundary's eligibility flipped | `equivalence-not-established` (`eligibility at later head`), never `agree` |
| Approval's repository, PR or head differs from the live scope at authorization | run `refused` (`approval mismatch`), no stage reads history |
| Live head moves after authorization, before a stage binds | that stage `equivalence-not-established` (`scope mismatch`), no history read |
| Pre-check reads GraphQL but not REST | precheck `source-skipped` (`not read`) |
| GraphQL actor can't be established for a returned event | `graphql-inconsistent` (`invalid record`) |
| 101 returned label events | two actor-query requests (100 + 1), both counted in the caps; the reader's own requests unchanged |
| 403/404 on the actor query | `equivalence-not-established` (`access differs`) |
| 403/404, hidden or `ghost` actor, `null` node on a reader request | `equivalence-not-established` (`access differs`) |
| REST reader response without a read-only `x-accepted-github-permissions` header, or a GraphQL reader response with `errors` | `equivalence-not-established` (`access differs`), never `agree` |
| `GET /installation/repositories` fails or doesn't list the repository | every Level 1 stage `equivalence-not-established` (`identity unknown`) |
| Derived boundaries or counts differ from the reader's own decision (reply-time set; pre-check per-view report counts or REST read vs `not required`) | `equivalence-not-established` (`reader decision differs`); in the pre-check only a difference the report shows, not one hidden behind another boundary that already needs REST (Q66) |
| Hosted script attempts code generation or reaches outside its stubs: the constructor chain through `{}`, `this`, a sloppy-mode function's `this`, `globalThis`, a stub method, a delivered response or a refused call's error; direct or indirect `eval`; `Function`; the async or generator function constructors; `WebAssembly` compilation; caught by the script or not | precheck `equivalence-not-established` (`unexpected script global`), as for any unlisted global; no host `process` reached (R3, Q72 A) |
| Node host without `vm.constants.DONT_CONTEXTIFY` (constant absent) | precheck `stopped` (`diagnostic error`); the script never runs (R3 *Node runtime*, Q73) |
| Pre-check `needs_triage` differs from anything derived | not compared; no effect on the outcome (Q39) |
| Latest start removed before a boundary reply (reader raises `missing round start` or `round starts disagree`) | `rest-incomplete` or `graphql-inconsistent` for the view whose starts differ, not `reader decision differs` (Q40) |
| Pre-check on a closed, draft or fork PR (early return) | precheck `source-skipped` (`not read`) in both views (Q40) |
| Cursor that repeats an earlier one on the last page | `partial page` in that view (Q40) |
| REST reader response accepts only a scope the stage job lacks (pre-check: only `issues=read`) | `equivalence-not-established` (`access differs`) (Q41) |
| Collaborator-permission read accepting `metadata=read`, in any stage | fits (implicit in every `GITHUB_TOKEN`, not a grant) (Q46) |
| Gates response accepting `pull_requests=read` against the job's `pull-requests: write` | fits (`write` covers `read`) (Q47) |
| A stage workflow's permissions changed without updating the constants | parity test fails offline (Q47) |
| GraphQL `errors` or a null author raised by a reader | `equivalence-not-established` (`access differs`), ahead of any source fault or `source-skipped` (Q48) |
| Same fault named differently by two readers; null REST label (`review data unavailable or invalid`) | the same view and outcome class in every stage, not `reader decision differs` (Q49) |
| Review-thread fault while the label timeline wasn't read | `graphql-inconsistent`, not `source-skipped`; thread pages don't count in the GraphQL view (Q50) |
| Pre-check where every derived boundary is ineligible | REST `not required` matches; no `reader decision differs` (Q51) |
| Gates REST duplicate stops the reader before the GraphQL label read | `rest-incomplete` (`duplicate event`), not `source-skipped` (Q52) |
| Pre-check review-thread fault stops the reader before the REST read | `graphql-inconsistent`, not `source-skipped` (Q52) |
| Grouped-decision completion in the control (IssueComment source, permission read) | `agree` in every stage; these reads count only in the request caps (Q54) |
| 403/404, GraphQL `errors` or a `null` node on an auxiliary reader read | `equivalence-not-established` (`access differs`) in every stage (Q54, Q48) |
| IssueComment node response the reader dereferences and can't read (a reached node key missing; other envelope shapes as T019 observes them, Q67); pre-check `issues/comments/{id}` response it can't read (a truthy non-string `user.login`); unclassifiable permission body | `graphql-inconsistent`; `rest-incomplete`; `equivalence-not-established` (`access differs`) (Q54, Q63) |
| Gates open-thread grouped completion whose IssueComment node read has a reached shape fault (R5), no decisive boundary (GraphQL `not required`) | `graphql-inconsistent`, not `source-skipped` (Q50, Q54, Q63) |
| Pre-check `getComment` source with a reached shape fault (R5, such as a truthy non-string `user.login`, or a `created_at` that `stamp()` rejects with `updated_at` equal to it), on a thread with a later valid completion | `rest-incomplete`, not `source-skipped`: the throw ends the script before the later source is read and before the REST timeline is read or `not required` (Q50, Q54, Q68) |
| Well-shaped auxiliary source the stage's reader rejects (pre-check: an `id` other than the requested one, foreign or missing `html_url`, app-posted, `updated_at` ≠ `created_at`, minimized, non-`User` author, node `lastEditedAt` set or missing, `isMinimized` true, node author not `User` or a different login, a numeric REST `body`; gates and sweep: their `parse` or `original_response` rejections, including an `author` with an extra field; every stage: a numeric node `body`), then a valid completion | the source isn't credited, as in that stage's reader: no auxiliary fault, the escalation boundary stays in place and the completion is no boundary (reviews E5016787240, E5016787356, Q58, Q63). A rejected source followed by a second, valid source on the same thread (such as a changed `created_at` alone, which the `updated_at` guard rejects first) reaches the later completion with no auxiliary fault (Q68). In the pre-check, a source the unchanged script accepts and the derivation rejects (an `author` with an extra field) is `equivalence-not-established` (`reader decision differs`) on an isolated thread where it alone decides REST use; elsewhere the report may not show it (Q66). The script's verdict is consumed as is |
| Auxiliary shape fault where the stage's reader throws (examples only; T019's matrix against the unchanged readers decides each case, Q67) (pre-check: `null` REST data, a truthy non-string `user.login`, a `created_at` that `stamp()` rejects with `updated_at` equal to it; gates and sweep: a timeline item's truthy non-string `body`, a missing timeline `node_id` on an accepted source, a node key `original_response` reaches and finds missing, such as `lastEditedAt` after matching `databaseId`, `body` and `createdAt`); the same field missing after an earlier rejection | `graphql-inconsistent` or `rest-incomplete` by the record's view; the later missing field is no fault (Q54, Q58, Q63, R5 *Auxiliary shape and acceptance*) |
| Pre-check throw with no recorded transport fault whose records leave a possible throw site in both views (R5, E5034153418): its last read is a REST source with a non-string `user.login`, or the object node read of a source whose `created_at` `stamp()` rejects with `updated_at` equal to it, and a later thread has a `createdAt` or `databaseId` the script would throw on; the same records with no such thread value | `equivalence-not-established` (`fault source unknown`); without the thread value, `rest-incomplete` as before |
| Sweep's `pulls/{pr}` read for its `precheck` returns 403/404, non-JSON or a malformed body (`labels: [null]`) | sweep `stopped` (`visibility uncertain`), zero history reads, `run=complete` (Q24, Q55) |
| Sweep stage on a closed, draft or fork PR, or one labeled `sdd:review-triage` or `sdd:re-triage` | sweep `source-skipped` (`not read`), zero history reads; gates still reads (Q55) |
| `GET /rate_limit` unreadable, or headroom already below the reserve | run `refused` (`visibility uncertain` or `rate limit reserve`) before any other read (Q43) |
| Reference input or digest file rejected | every stage line prints `reference=-` (Q44) |
| `gh api ... --jq .head.sha` on `pulls/{pr}`; any other `--jq` filter | served as the raw SHA plus a newline; any other filter refused (Q45) |
| Empty single GraphQL page with `hasNextPage=false` and no cursor | complete view (a count mismatch, not `partial page`) |
| Digest file or input changes during a stage | `observation-changed` (`input changed`) |
| Every state-changing request type (`PUT`, `PATCH`, `DELETE`, REST `POST`, GraphQL mutation, other host) | refused before sending (SC-002) |
| Each cap and the rate-limit reserve | `stopped` with its fixed reason, within the cap (SC-005) |
| A request that is still running at its stage or run deadline | ends at the deadline with `stage time cap` or `run time cap` |
| Real opener against a loopback peer, deadline reached while resolving the name (blocked resolver), connecting, in the TLS handshake (peer never answers), waiting for headers, or reading a body that sends a byte well inside every socket timeout | returns within the deadline plus a small tolerance with the cap; the peer sees the connection close; a late lookup result opens no connection; no partial response recorded (review E5015883375) |
| A response whose headroom is already below the reserve | no further send; `stopped` (`rate limit reserve`) |
| Concurrent dispatches (a listing of this run and another run naming the approval; Q69), rerun (attempt 2), lagging listing, wrong run number or workflow, run created before approval, approval ever edited (including between two runs), unreadable run values | refused before any history read (SC-008) |
| Run listing over 100 runs with an earlier run carrying the approval ID on a later page; a listing that can't be shown complete (a repeated or foreign `next` URL, a short middle page, an empty last page after a full one, a last page over 100 runs, a changed `total_count`, a duplicate or missing ID, this run not listed, more than 20 pages, a cap reached) | refused (`approval reused`) before any history read (review E5016787449) |
| `GITHUB_WORKFLOW_SHA` differs from `GITHUB_SHA` while `HEAD` equals `GITHUB_SHA`; `HEAD` differs from `GITHUB_SHA` | readers bound to `GITHUB_SHA`, and the extracted pre-check sees it as its `GITHUB_WORKFLOW_SHA`; `equivalence-not-established` (`reader digest mismatch`) with no history read (review E5016787546) |
| Configured `SDD_MAINTAINERS` list; an actor or approval author in `BLOCKED_USERS` | the list decides who is a maintainer; a blocked user is refused |
| PR whose `pulls/{pr}/files` lists a `tooling/ci/` path, or can't be read in full | gates `equivalence-not-established` (`gates ran PR code`) |
| Altered pre-check script bytes | precheck `equivalence-not-established` |
| Any run | `snapshot` and `publication` `unverified`, owner #258 (SC-004) |
| Refused run | five stage lines (Level 1 `stopped` with the refusal reason, counts and `observed` `-`) and `run=refused`, non-zero exit |
| Run cap reached mid-run | finished stages keep their outcome, the rest `stopped`; `run=stopped`, non-zero exit |
| Stage cap only | that stage `stopped`; `run=complete`, exit 0 |
| All captured stdout and stderr across tests, including refused and stopped runs and Node failures | no IDs, logins, bodies, digests or tokens (SC-003) |
| Workflow inspection | `workflow_dispatch` only, read scopes only, `SDD_MAINTAINERS` and `BLOCKED_USERS` from repository variables, no artifacts, caches, outputs, concurrency, dispatches (SC-002) |

Contracts: [dispatch-and-approval](contracts/dispatch-and-approval.md),
[reviewed-digests](contracts/reviewed-digests.md),
[outcome-log](contracts/outcome-log.md), [transport](contracts/transport.md).

## 2. Before any hosted run (all required; any missing one is a blocker)

1. This feature is merged after analyze, approval, converge and human
   review; #247's two-level contract is merged and reconciled (FR-014).
2. An independent reviewer (not the implementing agent) has reviewed the
   isolation design from the docs, the workflow file and the offline tests
   and recorded the review (FR-012, SC-006). The review treats the
   pre-check's `vm` context as detection of unexpected use by the reviewed
   script, not as a security boundary (research.md R3 *Limitations*).
3. The reference version is accepted under #241's offline reference
   acceptance, and the reviewed digest file computed from it is on the
   default branch through its own reviewed PR (Q9, FR-004).
4. A separate written approval for this one run exists, in the
   [approval format](contracts/dispatch-and-approval.md), naming the next
   run number of the workflow. It has never been edited: to correct it,
   write a new comment, because any edited approval is refused (Q23).

## 3. Operator procedure (only after section 2)

1. Confirm the PR's head equals the approval's `head` and the workflow's
   next run number equals `run-number`. If either changed, stop and get a
   new approval.
2. Actions → *Review history diagnostic* → *Run workflow* on the default
   branch with `pr`, `approval`, `reference`. Dispatch once; never rerun.
   Approve and dispatch only one diagnostic at a time: don't start one
   while another is queued or running. Each run's rate-limit reserve is
   per run, so this is a precaution, not a guarantee.
3. To stop: cancel the run. A cancelled or refused run consumes the
   approval; a new run needs a new approval. That includes a refusal
   because the run listing lagged behind the run (`approval reused`):
   wait until the run shows in the workflow's run list, then request a
   new approval for the next run number (Q59).
4. Read the five `review-history-diagnostic stage=` lines and the run line
   in the log. `agree` means present agreement at the observation time,
   not historical reconstruction.
5. Record the outcome privately if needed; don't paste log lines into
   issues as proof of identities.

A passing diagnostic does not unblock #185, #237 or #224, and grants no
repair, review, readiness, publication, activation or merge authority.
