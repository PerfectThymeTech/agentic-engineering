# Data model: Ordered omission check

All of these exist only in memory, and nothing is stored.

## ReviewStart

| Field | REST timeline | GraphQL label history | Rule |
| --- | --- | --- | --- |
| repository | the target constant | the target constant | must equal `PerfectThymeTech/agentic-engineering` |
| pull request | the target constant | the target constant | must equal 185 |
| event identity | `node_id` | `id` | non-empty string, unique within a source |
| actor account ID | `actor.id` | `actor.databaseId` (Bot) | must equal the trusted bot's ID |
| actor type | `actor.type` | `actor.__typename` | must equal `Bot` |
| action | `event == "labeled"` | `__typename == "LabeledEvent"` | normalized to `labeled` |
| label | `label.name` | `label.name` | `sdd:review-triage` |
| UTC time | `created_at` | `createdAt` | `YYYY-MM-DDTHH:MM:SSZ` |

Only events whose action is `labeled` and whose label is `sdd:review-triage`
become starts. All other events are skipped, but still have to be well-formed
enough to be counted (R2). A missing or malformed field on a start stops the
check with `invalid_event`.

## Observation

The ordered tuple of `ReviewStart`s from one complete read of one source at one
head. Validation:

- not empty (`no_starts`);
- no repeated event identity (`repeated_page`);
- no nonempty page whose canonical content equals an earlier page of the
  same read (`repeated_page`), whether or not its events have IDs;
- every actor trusted (`untrusted_actor`);
- times strictly increasing (`ambiguous_order`).

The repeated-page check runs on each nonempty page as it is received, before
the next page is requested (design revision 3). Only complete observations
that pass every check are classified, so `C A` with the original times stops
with `ambiguous_order`.

Two observations of the same source match when the tuples are equal.

## Authorization

Parsed from one #185 comment ([contract](contracts/authorization.md)): the
comment ID, the author's account ID and login, the creation time, the edit
state, the declared repository, the pull request, the head SHA, the workflow
path, the revision SHA, the run number and the hold-amendment URL.

## Budget

Counters and deadlines from FR-009, and for each API the last reported
remaining allowance and limit (unknown until `GET /rate_limit` reports it)
and the declared charge per request (REST 1, GraphQL 1). Before a request:
refuse unless `remaining − charge ≥ ⌈limit × 50%⌉`. After a response: refuse
when the reported allowance is below 50% or a GraphQL cost exceeds the
declared charge. Every usable allowance a response reports (its
`X-RateLimit-*` headers for the request's API, a GraphQL `data.rateLimit`
with or without `errors`, the baseline's `resources`) is checked the same
way, whatever the status and even when the body is unreadable or too large,
before a failure is reported; of several for one API, the most cautious
becomes the last known allowance (design revision 4). A usable (integer)
GraphQL `data.rateLimit.cost` above the declared charge in a readable body
refuses with `rate_reserve` whatever the status, with or without `errors`,
before a failure is reported; a missing or unusable cost on a failed
response leaves it `source_unavailable` (design revision 5). The cost
refuses even when the response reports no usable allowance (design
revision 6, FR-009); a failure with neither a usable allowance nor such a
cost is `source_unavailable`. States: `open → refused(<limit>)`. A refusal is final for
the run.

## Outcome

One of:

- `Classified(kind, timeline_count, history_count, position)`, where `kind`
  is `ordered-omission`, `agreement` or `not-ordered-omission`, and `position`
  is `internal`, `end` or `both` for an ordered omission only;
- `Stopped(reason)`, where `reason` comes from the [fixed list](contracts/output.md).

```text
rate baselines → authorize (checks 1–7, then the authorization head read) ─fail→ Stopped
    │ok
head₀ → REST₁ → head₁ → GraphQL₁ → head₂ → REST₂ → head₃ → GraphQL₂ → head₄ (Q12),
every sample and every GraphQL headRefOid equal to the authorized head ─any change/limit/invalid→ Stopped
    │all equal
compare(pass1.REST, pass1.GraphQL) → Classified
```
