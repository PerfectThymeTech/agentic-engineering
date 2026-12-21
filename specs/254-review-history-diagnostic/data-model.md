# Data Model: Diagnose hosted review history without changing PR state

All entities live in memory for one run, except the reviewed digest file
(read-only, default branch). Nothing is persisted.

## Stage

| Field | Type | Rules |
| --- | --- | --- |
| `name` | `gates` \| `sweep` \| `precheck` \| `snapshot` \| `publication` | Fixed set (FR-001) |
| `level` | `1` \| `2` | `snapshot` and `publication` are Level 2 |
| `binding` | Stage binding | Level 1 only |
| `outcome` | Diagnostic outcome | Exactly one (FR-005) |

## Stage binding (FR-002, R1, R4)

| Field | Values | Rules |
| --- | --- | --- |
| `scope` | demonstrated \| `unknown` | Checked first (#241 Observation). Repository and PR equal the approval's and the reviewed digests'; live head equals the approval's head (Q13). A mismatch at authorization refuses the run; `unknown` here means the head moved after authorization and before this stage binds (Q18), with zero history requests. `incident_head` is no scope gate (Q17). The read interval is recorded |
| `revision` | 40-hex SHA or `unknown` | Pinned default-branch commit of the reader bytes |
| `reader_digest` | demonstrated \| `unknown` | SHA-256 of reader bytes equals the hosted stage's source per R1 |
| `identity` | demonstrated \| `unknown` | Installation token of this repository |
| `access` | demonstrated \| `unknown` | Same read visibility on every endpoint the reader used; a 403/404, hidden or `ghost` actor or `null` node → `unknown`, reason `access differs` (Q21) |

Any `unknown` → outcome `equivalence not established` with the reason of the
first unknown field, in the order above (`scope` mismatch → reason
`scope mismatch`). `scope`, `revision`, `reader_digest` and `identity`
are bound before the stage reads history; `access`
is confirmed from the reads themselves and, if it differs, replaces any
comparison result with `equivalence not established`.

## View

| Field | Type | Rules |
| --- | --- | --- |
| `source` | `rest` \| `graphql` | REST timeline or GraphQL label timeline |
| `read` | bool | `false` when the stage's reader didn't request it |
| `pages` | int ≤ 20 | Counted by the transport |
| `complete` | bool | Explicit exhaustion: no next link / `hasNextPage=false` with a valid end cursor |
| `faults` | set of `partial`, `duplicate`, `ambiguous`, `invalid` | From the transport and the reader's own `HistoryIncomplete` category |
| `starts` | list of Start record | Canonicalized, ordered as returned |
| `boundaries` | set of Boundary record | Canonicalized |

## Canonical records (R5)

- **Start**: `event_id` (string), `actor_id` (string; in the GraphQL
  view from the diagnostic's own `nodes(ids:)` actor query, R1, Q16),
  `action`
  (`labeled`), `label` (`sdd:review-triage`), `utc`
  (`YYYY-MM-DDTHH:MM:SSZ`), `order` (0-based index within the view),
  `eligible` (bool, per the reader's lock rule).
- **Boundary**: `thread_id`, `instruction_id`, `reply_id`,
  `start_event_id` (all strings), `eligible` (bool, per #215's boundary
  rule, as in #241's Boundary; Q12).
- **Boundary identity**: the same Boundary record without `eligible`.
  Used only to tell an eligibility-only difference from any other (Q13).

Validation: IDs match `[A-Za-z0-9_+/=-]{1,128}`; times parse as UTC; any
other shape is `invalid` for that view.

## Reviewed digest set (FR-004, Q8, Q9)

Bound to `repository`, `pr`, `incident`, `incident_head`,
`reference_version`, `report` (the approved #241 acceptance report),
`algorithm`, `cutoff`; per view `start_digest`, `boundary_digest`,
`boundary_id_digest`, `starts`, `boundaries`. Each view's digests and
counts encode the complete verified incident set in that view's own IDs,
never the incident-time view with its omissions (Q14). `incident_head`
names the accepted report's head; it is validated (40 hex), is neither an
authorization nor a scope gate, and is compared with the live head only
to classify an eligibility-only difference (Q13, Q17). `incident` is
verified by the digest file PR's independent review, not by the run
(Q20). `report` is non-empty. Schema in
[contracts/reviewed-digests.md](contracts/reviewed-digests.md). A binding
or version mismatch stops the run before any history read.

## Run authorization (FR-008, Q10, Q11)

| Field | Source | Rule |
| --- | --- | --- |
| `comment_id` | dispatch input `approval` | Digits only; also in the run name |
| `author` | `GET /repos/{r}/issues/comments/{id}` | Maintainer under the existing rule |
| `named` | parsed comment body | Repository, PR, head SHA, reference version, workflow file, run number |
| `created_at`, `updated_at` | comment | `created_at` < run `created_at`; `updated_at` ≤ run `created_at` |
| `run_number`, `run_attempt`, `workflow` | `GITHUB_RUN_NUMBER`, `GITHUB_RUN_ATTEMPT`, `GITHUB_WORKFLOW_REF` | Equal the named values; attempt `1` |
| `prior_use` | workflow run listing | Another run naming the ID → refuse; empty listing proves nothing |

State: `unchecked → authorized | refused(reason)`. Only `authorized`
allows any history read.

## Diagnostic outcome (FR-005, FR-007)

Fixed values: `agree`, `rest incomplete`, `graphql inconsistent`,
`source skipped`, `observation changed`, `equivalence not established`,
`stopped`, `unverified`. Carried fields: stage, level, revision (short
SHA), reference version, start and boundary counts per view (observed /
reviewed), observation start and end (UTC), fixed reason, and the literal
`present agreement only` qualifier on Level 1 lines.

## Outcome state machine (per Level 1 stage, R6)

```text
authorized ──► bind ──unknown──► equivalence not established
                 │
                 ▼
               read (transport) ──cap/rate/refused/own read uncertain/missing──► stopped(reason)
                 │
                 ▼
               403/404, hidden or ghost actor, null node on a reader endpoint
               ──► equivalence not established (access differs)
                 │
                 ▼
               head/reference/input changed, or records after cut-off ──► observation changed
                 │
                 ▼
               a view not read by the reader ──► source skipped
                 │
                 ▼
               live head ≠ incident_head and, in a complete, fault-free
               view, start digest, boundary identity digest and counts
               match but boundary digest differs ──► equivalence not
               established (eligibility at later head); wins over a
               mismatch in the other view
                 │
                 ▼
               REST: incomplete, faulted or digest/count mismatch ──► rest incomplete
                 │
                 ▼
               GraphQL: incomplete, faulted or digest/count mismatch ──► graphql inconsistent
                 │
                 ▼
               agree (present agreement only)
```

Level 2 stages: always `unverified`, reason `needs controlled integration
verification (#258)`.

Run conclusion: success when every stage has an outcome; failure when
authorization is refused, the digest file is rejected, the run cap or exit
reserve is reached before every stage has an outcome, or the diagnostic
itself errs. The conclusion is never a verdict on the PR (FR-007).
