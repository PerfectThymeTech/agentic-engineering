# Contract: Read-only transport

The only path from any reader to GitHub during a run. Lives in the Python
process that holds `GITHUB_TOKEN`; the Node host and imported readers never
see the token. The pre-check script reaches it only through the Node
host's closure-held bridge, from a restricted `node:vm` context with code
generation from strings and Wasm disabled (research.md R3, Q72 A). That
context detects unexpected use by the reviewed, digest-pinned script and
isn't a security boundary for untrusted code (R3 *Limitations*): the
empty child environment, this transport and the digest pin are what keep
the token and state-changing requests out of reach. The host runs on
Node 24, selected by a SHA-pinned `actions/setup-node` step, and before it
reads the start message it checks that `vm.constants.DONT_CONTEXTIFY` is a
symbol; otherwise it exits without `done`, the stage is `stopped`
(`diagnostic error`) and the script never runs (R3 *Node runtime*, Q73 B).

## Allowed requests (everything else is refused before sending)

| Method | Endpoint (relative to `GITHUB_API_URL`) |
| --- | --- |
| `GET` | `/repos/{this repo}/...` paths on the allow-list: `issues/{pr}/timeline`, `issues/comments/{id}`, `pulls/{pr}`, `pulls/{pr}/files` (gates' code selection, research.md R1), `collaborators/{user}/permission`, `actions/runs/{id}`, `actions/workflows/{file}/runs`. No other path, including `contents/...` |
| `GET` | `/installation/repositories` (identity, research.md R4) |
| `GET` | `/rate_limit` (the run's first request; counts in the request caps, not against the rate limit, Q43) |
| `POST` | `/graphql` only (reader queries and the diagnostic's own reviewed `nodes(ids:)` actor query, research.md R1), body `{"query", "variables"}` whose document is a single anonymous or named `query` operation; any `mutation` or `subscription` token outside string literals, a second operation, or a non-JSON body refuses. The actor query is one reviewed document, sent once per batch of at most 100 event IDs |

Also refused: any other host, scheme or port; `PUT`, `PATCH`, `DELETE`,
`POST` elsewhere; request bodies on `GET`; redirects to another host;
`gh` subcommands other than `api`; `gh api` with `-X`/`--method` other than
`GET`, `--input`, `-f`/`-F` on a REST path, `--hostname`, or any `--jq` filter other than `.head.sha` on `repos/{this repo}/pulls/{pr}`. That one filter, which the readers' `_review_head` uses, is served as the raw head SHA plus a newline (Q45).

## Request purposes and faults (Q24)

Each request is tagged with its purpose when it is made. Enrichment and
diagnostic reads never change the reader's own request sequence.

| Purpose | 403 / 404 | Body faults | Unreadable value |
| --- | --- | --- | --- |
| Reader read | `access differs` | hidden or `ghost` actor, `null` node → `access differs`; GraphQL `errors` → `access differs` (R4) | — |
| Actor enrichment | `access differs` | missing node or actor, unrequested ID, other shape → `graphql inconsistent` (`invalid record`) | — |
| Auxiliary reader read (collaborator permission, grouped-decision IssueComment `node(id:)`, pre-check `issues/comments/{id}`; research.md R5, Q54) | `access differs` | first the Reader read access checks (GraphQL `errors`, `null` node, hidden or `ghost` author, missing or non-fitting REST permissions header → `access differs`); then shape faults (the reader's own code throws locally while dereferencing the input, at the point in its own order where the unchanged reader actually throws, as T019's matrix against the unchanged readers decides; research.md R5 *Auxiliary shape and acceptance* lists examples only, Q58, Q63, Q67; an API error stays on the access path): GraphQL → `graphql inconsistent`, REST `issues/comments/{id}` → `rest incomplete`, unclassifiable permission body → `access differs`; each outranks `source skipped` for its view (Q50, Q54). A value the stage's reader rejects without throwing (its own `groupSource`, or `parse`/`original_response`), such as a numeric node `body`, isn't a fault: the source isn't credited, and an escalation boundary it would have closed stays in place. The pre-check's acceptance is the unchanged script's own, consumed as is through its verdict; it isn't re-evaluated in Python | same |
| Diagnostic read at authorization (`/rate_limit`, run record, approval, permission, listing) | run `refused` with that check's fixed reason (`visibility uncertain` for `/rate_limit`) | same | same (`run values missing` for run values); headroom below the reserve at `/rate_limit` → run `refused` (`rate limit reserve`) |
| Identity read | `identity unknown` | repository not listed → `identity unknown` | same |
| Diagnostic read during a stage (head re-read, the sweep stage's `pulls/{pr}` read for its `precheck`, where any exception `precheck` raises counts as unreadable, `pulls/{pr}/files`, rate-limit headers) | stage `stopped` (`visibility uncertain`); `pulls/{pr}/files` → `gates ran PR code` | same | same |

Every REST reader response must carry `x-accepted-github-permissions`
whose every `<permission>=<level>` pair has level `read`; a missing or
non-read header is `access differs` (R4). At least one accepted permission set must also fit within the stage job's effective permissions below; otherwise `access differs` (Q41). `write` covers `read`. `metadata: read` is implicit in every `GITHUB_TOKEN` and fits every stage (the collaborator-permission read accepts `metadata=read`); it is a property of the token, not a grant, and no workflow gains a `metadata` key (Q46). GraphQL has no such header;
error-free success is its evidence.

## Stage job permissions (Q47)

Reviewed constants. An offline parity test parses each file, applies
the rule "job `permissions`, else the workflow-level block" and asserts
that the result equals the constant; the harness fails on any drift.

| Stage | File and job | Effective permissions |
| --- | --- | --- |
| gates | `.github/workflows/sdd-gates.yml`, job `gates` (inherits the workflow block) | `actions: read`, `checks: read`, `contents: read`, `pull-requests: write`, `issues: write` |
| sweep | `.github/workflows/sdd-triage-sweep.yml`, job `sweep` | `actions: write`, `contents: read`, `issues: read`, `pull-requests: write` |
| precheck | `.github/workflows/sdd-review-triage.lock.yml`, job `pre_activation` | `pull-requests: read` |

These describe the stages, not the diagnostic: the diagnostic job keeps
its own read scopes (R9).

## Caps and timeouts (FR-006)

| Cap | Limit | On reaching it |
| --- | --- | --- |
| Pages per view (timeline pages only; thread, comment and auxiliary reader reads count in the request caps, Q50, Q54) | 20 | stage `stopped` (`page cap`) |
| Requests per stage | 60 | stage `stopped` (`stage request cap`) |
| Time per stage | 3 min | stage `stopped` (`stage time cap`) |
| Requests per run | 200 | run `stopped` (`run request cap`) |
| Time per run | 10 min from the run's `created_at` (job timeout 12) | run `stopped` (`run time cap`) |
| Rate-limit headroom | last observed `remaining` minus one request's cost ≥ 50% of `limit`, REST and GraphQL separately | stage `stopped` (`rate limit reserve`) |

The run's first request is `GET /rate_limit`, which gives REST (`resources.core`) and GraphQL (`resources.graphql`) headroom; the second is the run record, which gives `created_at` and so the run deadline. No other request is sent before both (Q43).

Caps are checked before each request, including actor queries and
diagnostic reads. Each request, and the pre-check's Node child, has its
earliest applicable deadline (Q70): the two bootstrap reads above have
only the job timeout (research.md R8, *Bootstrap rule*); an
authorization request has the run deadline (`created_at` + 10 minutes);
a stage request or the Node child has the earlier of the stage deadline
(stage start + 3 minutes) and the run deadline, with no
further deduction (the exit reserve is already outside the run
deadline; Q62), so it can't outlive either cap (Q26). That deadline is
one end-to-end deadline per request, enforced
in this process by cancellation, not a socket timeout: name resolution
waits no later than the deadline and a late lookup opens no connection;
a watchdog shuts down the TCP socket at the deadline whether the
request is connecting, in the TLS handshake, sending, waiting for
headers or reading a body that keeps making slow progress (research.md
R8). A timed-out or cancelled request reports the cap whose deadline it
hit, and its partial response is never recorded. A lookup still running
at the deadline is abandoned in its token-free thread; its late result
is ignored, and no connection is initiated and no credential sent after
the deadline (Q57 A). The opener uses no proxy, whatever the proxy
environment variables say (review E5017077029). Any other connection
failure (resolution error, refused connection, TLS error, truncated
body) is `visibility uncertain`, as before. One
request's cost is the largest drop in `x-ratelimit-remaining` seen
between consecutive responses of that API in this run, and at least 1.
The transport never sends when its last observation, minus that cost,
would fall below the reserve; it can't bound other workflows' use
between observations, including another diagnostic run's. Approving
and dispatching one diagnostic at a time is an operator precaution
(quickstart.md §3), not a guarantee. A missing rate-limit header is
`visibility uncertain`. The run caps bound the authorization reads, the
complete run listing and every stage together, so their maxima aren't
jointly available: after a 20-page listing and the six other
authorization reads, 174 requests remain for the stages (Q61, research.md
R7).

## Pagination

REST: follow `Link: rel="next"` on the same path to exhaustion; return the
list of pages (the `gh api --paginate --slurp` shape). A repeated `next`
URL, a non-list page, or an empty page followed by another page is a
partial page. GraphQL: one request per reader-supplied cursor; the reader's
own cursor checks apply. A page with `hasNextPage=false` ends the view
whatever its `endCursor`, if that cursor doesn't repeat an earlier one (both readers reject a repeated cursor even on the last page: `partial page`, Q40); a valid, advancing
cursor is required only when another page exists (Q34).

The authorization listing (`actions/workflows/{file}/runs?per_page=100`,
dispatch-and-approval.md check 7) follows `Link: rel="next"` the same
way, but with its own envelope-aware reader: each page is an object with
an integer `total_count` and a `workflow_runs` list, not the bare list the
generic REST rule above accepts (Q59). At most 20 pages, each counted in
the run request cap. It is complete only when
every page has the same `total_count`, the pages hold exactly
`total_count` unique run IDs, every page but the last holds 100, the
last page holds 1–100 runs (an empty or oversized last page refuses,
Q65) and this run's ID is listed; anything else refuses the run (`approval reused`,
research.md R7). A listing that lags behind this run refuses it too, and
consumes the approval (Q59).

## Recording

Each response body is kept in memory, tagged with stage, view and page
number, for canonicalization, and dropped at exit. Nothing is written to
disk.
