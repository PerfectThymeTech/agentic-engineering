# Contract: independent review checklist (FR-018)

The repository's usual review agents and the maintainer who merges check these
items. The author of the check doesn't tick them.

## Identity binding

- [ ] Starts are matched by event node ID, actor account ID and the Bot actor
  type, never by login, count or time alone.
- [ ] The trusted actor constants are GitHub Actions' bot, and the tests pin
  them.
- [ ] Only complete, validated sequences are classified: tests reach the
  classification only through the full comparison, and `C A` with the
  original times stops with `ambiguous_order` (US1 acceptance 5).
- [ ] The authorization author is bound by account ID across the comment and
  the permission lookup.

## Isolation

- [ ] The workflow has only `workflow_dispatch`, runs only on the default
  branch, attempt 1, with read permissions only.
- [ ] No pull request code or input is executed. The input goes through `env`
  and must be digits.
- [ ] No existing reader, gate, triage or sweep file changed (FR-015).
- [ ] The hosted run is recorded as blocked (FR-010, Q13: B): the ledger and
  the documentation say the workflow must not be dispatched and no run's
  result counts, and the workflow file is unchanged by design revisions 2
  to 5. No
  claim of a trusted entry point rests on the job condition, the script's
  own checks or a checkout pin.
- [ ] Head stability is described as sampled. head₀ to head₄ bracket every
  read, every sample is compared with the authorized head, and the
  documentation names the gap between samples.

## Budgets

- [ ] Each limit in FR-009 is checked before every request, and tests reach
  each one.
- [ ] The reserve is checked before sending, with the request's charge, and
  after every response, the last included. Tests show that a refused request
  is never sent, for REST and for GraphQL.
- [ ] Every usable allowance a response reports (its `X-RateLimit-*`
  headers for either API, a GraphQL `rateLimit` with or without `errors`,
  the baseline's `resources`) is checked before a source failure, whatever
  the status and even when the body is unreadable or too large: below the
  reserve stops with `rate_reserve` and no further request, and the most
  cautious report becomes the last known allowance; without any usable
  reported allowance and without a usable GraphQL cost above the declared
  charge the stop is `source_unavailable`.
- [ ] A usable (integer) GraphQL cost above the declared charge stops with
  `rate_reserve` and no further request, whatever the status and with or
  without `errors`, before a source failure, even when the response
  reports no usable allowance (FR-009). A missing or unusable cost
  leaves a failed response `source_unavailable`, and a successful response
  whose cost isn't an integer from 0 to the declared charge stops with
  `rate_reserve`.
- [ ] A repeated nonempty page stops the read even when its events have no
  IDs, and valid pages with unrelated ID-less events still pass. The check
  runs before the next REST link or GraphQL cursor is followed, and tests
  show the next page is never requested.
- [ ] Nothing retries, and no limit can be raised at run time.

## Sanitized output

- [ ] Every path prints exactly one line from [output.md](output.md).
- [ ] Tests feed hostile values (logins, IDs, tokens, bodies) and find none of
  them in the output.
