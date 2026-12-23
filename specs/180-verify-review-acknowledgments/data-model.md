# Delivery 1: recorded evidence and offline results

These are in-memory projections, not new tables, receipts or ledger keys.
Compound fields below name a single recorded reference or collection.
Match all references within one repository and PR. Do not mutate input.

| Record | Identity and fields | Validation |
| --- | --- | --- |
| `Snapshot` | `pr`, `head`, `coverage`, `history` | One repository/PR/branch, full 40-hex current head, per-source coverage and recorded events. Missing pages, read failures and unknown provenance are gaps, not empty results. |
| `Instruction` | `source`, `actor`, `action`, `reason`, `revision`, `targets` | Original visible, unedited human comment with ID and time, current recorded write and block status, existing action, nonblank reason for dismissal, full original head and ordered thread roots. Never infer revision from the latest head. |
| `Group` | `index`, `response`, `context` | Single visible Actions-bot index with issuance and code, original response naming 1–30 distinct eligible IDs and complete context including unselected entries. A claim cannot confer authority. |
| `Proof` | `thread`, `verdict`, `commit`, `checks` | Same node and root, trusted prior finding-specific reply, full landed commit and linked successful workflow/run/attempt/jobs testing the exact current head. |
| `Classification` | `state`, `revision`, `reason`, `actor`, `step`, `links` | One result per instruction and target, or per unsupported finding. Use the [fixed vocabulary](contracts/publication.md#report); include only safe links. |
| `Effect` | `source`, `thread`, `revision`, `kind`, `observations`, `state` | Identity is original instruction ID, thread node/root, full head and `reply` or `resolution`. Observations include originating run/attempt and independent readback. State: `confirmed`, `absent` or `uncertain`. Retries do not change identity. |

## Comment metadata

Absent visibility or edit metadata never means visible and unedited.
Every comment record below must contain both fields:

| Source | Records | Visibility | Edit history |
| --- | --- | --- | --- |
| `Snapshot.history.threads`, and `state` threads of `Snapshot.history.indexes` entries | each thread comment | `isMinimized` (boolean) | `lastEditedAt` (`null` or UTC timestamp) |
| `Snapshot.history.timeline` | each `event: "commented"` record: grouped commands, indexes and claims, and responses that triage replies cite | `minimized` (boolean) | `last_edited_at` (`null` or UTC timestamp) |

A mistyped value is an invalid snapshot (exit 2). A missing field makes
that source `untrusted` even when `Snapshot.coverage` records it as
`complete`.

Recorded values count too. A grouped command with `minimized: true`, a
non-null `last_edited_at` or `updated_at` other than `created_at` is
ineligible in offline grouped selection (`reconfirmation_required`,
`stale`) and in historical attribution: it earns no credit and no
effect attributed to it is `confirmed`. A minimized or edited reply
earns no credit either. The shared live parser
(`triage_decisions.parse`) is unchanged.

An untrusted `timeline` gives the outcome of a timeline gap: a
`history_gap` row, `complete` false, no grouped member proven or
dismissed and no claim retired or re-presented. A missing or unbound
index, or a bound claim that conflicts with a newer eligible response,
still reads `unclear_claim` next to that row. Effects follow from the
withheld credit:

- With no proven or dismissed member there are no effects to read (the
  `six.json` cases).
- An effect whose grouped response is identifiable is `uncertain` and
  blocking with `history` missing (the `interrupted.json` case). One
  whose response cannot be identified misses `source` instead.

A grouped instruction link needs a recorded `minimized: false` on that
response. Without it the report omits the link but keeps the row, its
reason code, effects and independently verified thread links.

## Evaluation order

1. Separate body-only and #185-specific identities before matching threads.
   Never infer a mirror. Report gaps independently of known findings.
2. Establish the newest eligible inline intent or validate the whole group.
   Reject ties in grouped responses and changed context. Do not skip an
   uncertain newer actor to revive an older decision. An unclear claim
   requires reconfirmation even if its history is also incomplete: check
   index binding and a bound claim's conflict before the coverage gap.
3. Only within a valid selection, evaluate explicit dismissal or proof per
   root. Missing evidence in complete history needs judgment; unavailable
   history is incomplete. Explanations are not decisions.
4. Read both effect kinds independently, even for interrupted or stale
   instructions. Keep other revisions in history only. A proven fix does
   not imply a posted reply; a reply does not imply resolution. Uncertainty
   remains blocking in the report without changing any live merge gate.
