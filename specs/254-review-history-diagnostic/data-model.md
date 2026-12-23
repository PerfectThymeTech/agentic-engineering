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
| `revision` | 40-hex SHA or `unknown` | Pinned default-branch commit of the reader bytes: the job's checkout and dispatch revision `GITHUB_SHA`, which the checkout's `HEAD` must equal; never the diagnostic's own `GITHUB_WORKFLOW_SHA` (its workflow file's revision). The extracted pre-check receives this revision as its `GITHUB_WORKFLOW_SHA` (R3, R4, review E5016787546) |
| `reader_digest` | demonstrated \| `unknown` | SHA-256 of reader bytes equals the hosted stage's source per R1 |
| `identity` | demonstrated \| `unknown` | Installation token of this repository: `GET /installation/repositories` succeeds and lists it (Q29); otherwise reason `identity unknown` |
| `access` | demonstrated \| `unknown` | Same read visibility on every request the reader made: each REST response's `x-accepted-github-permissions` names only read permissions, each GraphQL response has no `errors` (Q29). A missing or non-read header, a 403/404, a hidden or `ghost` actor or a `null` node on a reader read (auxiliary reader reads included, Q54), or a 403/404 on the actor query → `unknown`, reason `access differs` (Q21, Q24). Each REST reader response also needs an accepted permission set within the stage job's effective permissions (reviewed constants in contracts/transport.md; `write` covers `read`; `metadata: read` is implicit in every `GITHUB_TOKEN`, not a grant; Q41, Q46, Q47) |
| `decision` | demonstrated \| `unknown` | The derivation matches the reader's own decision (Q28, Q39, Q40): when the reader succeeds, the reply-time set for gates and sweep, and for the pre-check the per-view `pages`, `events` and `locks` report counts and whether it read REST (`not required` ⇔ no derived eligible boundaries, Q51; `needs_triage` isn't compared); when it fails closed or returns early, the view outcome research.md R5's category table assigns. Compared by view and outcome class, never by reason (Q49). Otherwise reason `reader decision differs` |

Any `unknown` → outcome `equivalence not established` with the reason of the
first unknown field, in the order above (`scope` mismatch → reason
`scope mismatch`). `scope`, `revision`, `reader_digest` and `identity`
are bound before the stage reads history; `access` and `decision`
are confirmed from the reads themselves and, if either differs, replaces any
comparison result with `equivalence not established`. For gates,
`reader_digest` is also `unknown` (reason `gates ran PR code`) when
`pulls/{pr}/files` lists a `tooling/ci/` path or can't be read in full
(Q30).

## View

| Field | Type | Rules |
| --- | --- | --- |
| `source` | `rest` \| `graphql` | REST timeline or GraphQL label timeline |
| `read` | bool | `false` when the stage's reader didn't request it. Review-thread and comment reads and auxiliary reader reads never set it (Q50, Q54) |
| `pages` | int ≤ 20 | Counted by the transport, timeline pages only; review-thread, comment and auxiliary reader reads count only in the request caps (Q50, Q54) |
| `complete` | bool | Explicit exhaustion: no next link / `hasNextPage=false`; a missing end cursor is allowed on the last page, a valid, advancing one is required when another page exists (Q34), and a cursor that repeats an earlier one is a `partial` fault even on the last page (Q40) |
| `faults` | set of `partial`, `duplicate`, `ambiguous`, `invalid` | From the transport and the reader's own `HistoryIncomplete` category |
| `starts` | list of Start record | Derived from the recorded pages (Q28), ordered as returned |
| `boundaries` | set of Boundary record | Derived from the recorded pages (Q28) |

## Canonical records (R5)

- **Start**: `event_id` (string), `actor_id` (string; in the GraphQL
  view from the diagnostic's own `nodes(ids:)` actor query, R1, Q16),
  `action`
  (`labeled`), `label` (`sdd:review-triage`), `utc`
  (`YYYY-MM-DDTHH:MM:SSZ`), `order` (0-based index within the view),
  `eligible` (bool: the reader's start rule accepts the event, Q28).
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
| `created_at`, `updated_at` | comment | `created_at` < run `created_at`; `updated_at` = `created_at` (never edited, Q23), otherwise reason `approval edited` |
| `run_number`, `run_attempt`, `workflow` | `GITHUB_RUN_NUMBER`, `GITHUB_RUN_ATTEMPT`, `GITHUB_WORKFLOW_REF` | Equal the named values; attempt `1` |
| `prior_use` | workflow run listing, every page | Another run naming the ID → refuse; an incomplete listing (not every page within 20 pages and the run caps, a page that isn't a `total_count` and `workflow_runs` object, a short middle page, an empty or oversized last page (it must hold 1–100 runs, Q65), a changed `total_count`, a duplicate or missing ID, this run not listed because the listing lags, which consumes the approval) → refuse (R7, review E5016787449, Q59); a complete listing without that ID still proves nothing alone |

State: `unchecked → authorized | refused(reason)`. Only `authorized`
allows any history read.

## Diagnostic outcome (FR-005, FR-007)

Fixed values: `agree`, `rest incomplete`, `graphql inconsistent`,
`source skipped`, `observation changed`, `equivalence not established`,
`stopped`, `unverified`. The log writes each value with spaces replaced
by hyphens (`rest-incomplete`, Q37). Carried fields: stage, level,
revision (short SHA), reference version, start and boundary counts per
view (observed / reviewed, `-` when not read), observation start and end
(UTC, `-` when the stage didn't run), fixed reason, and the literal
`present agreement only` qualifier on Level 1 lines.

## Outcome state machine (per Level 1 stage, R6)

```text
authorized ──► bind ──unknown──► equivalence not established
                 │                (identity unknown, gates ran PR code,
                 │                 reader digest mismatch, scope mismatch, ...)
                 ▼
               read (transport) ──cap/rate/refused/diagnostic read uncertain/missing──► stopped(reason)
                 │
                 ▼
               reader read: 403/404, hidden or ghost actor, null node,
               missing or non-read REST permissions header, GraphQL errors;
               actor query: 403/404
               ──► equivalence not established (access differs)
                 │
                 ▼
               derivation ≠ reader's own decision
               ──► equivalence not established (reader decision differs)
                 │
                 ▼
               head changed, digest file or input changed, or records after cut-off
               ──► observation changed (head changed | input changed | drift)
                 │
                 ▼
               a view the reader intentionally didn't read (its own rule
               found no decisive or eligible boundary, or an early return)
               ──► source skipped; a view left unread because the reader
               failed closed keeps the fault's outcome below (Q52); a
               review-thread fault or a non-access auxiliary reader fault
               in a view outranks source skipped for that view (Q50, Q54)
                 │
                 ▼
               live head ≠ incident_head and, in a complete, fault-free
               view, start digest, boundary identity digest and counts
               match but boundary digest differs ──► equivalence not
               established (eligibility at later head); wins over a
               mismatch in the other view
                 │
                 ▼
               reader failed closed with no recorded transport fault and
               the records leave a possible throw site in both views
               ──► equivalence not established (fault source unknown);
               a possible throw site in only one view keeps that view's
               outcome below (R5, E5034153418)
                 │
                 ▼
               REST: incomplete, faulted or digest/count mismatch ──► rest incomplete
                 │
                 ▼
               GraphQL: incomplete, faulted (including a missing actor on
               the actor query) or digest/count mismatch ──► graphql inconsistent
                 │
                 ▼
               agree (present agreement only)
```

Level 2 stages: always `unverified`, reason `needs controlled integration
verification (#258)`.

## Run log shape and conclusion (FR-007, Q27)

Every run prints exactly five stage lines and one run line
([contracts/outcome-log.md](contracts/outcome-log.md)):

| Run | Level 1 lines | Level 2 lines | Run line | Exit |
| --- | --- | --- | --- | --- |
| Every stage reached an outcome, including a stage-local stop (stage cap, rate-limit reserve) | each stage's outcome | `unverified` | `run=complete` | 0 |
| Refused at authorization or rejected reference | `stopped`, reason = the refusal reason, counts `-`, `observed=-` | `unverified` | `run=refused` | non-zero |
| Run cap or exit reserve reached mid-run | finished stages keep their outcome; the rest `stopped` with the run's reason | `unverified` | `run=stopped` | non-zero |
| The diagnostic itself errs (an unexpected exception; its text is never printed) | finished stages keep their outcome; the rest `stopped` (`diagnostic error`) | `unverified` | `run=stopped`, reason `diagnostic error` | non-zero |

The conclusion is never a verdict on the PR (FR-007).