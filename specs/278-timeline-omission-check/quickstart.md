# Quickstart: validate the ordered omission check

## Offline (any clone, no network or credentials)

```bash
python3 -m unittest tooling.tests.test_timeline_omission -v
python3 -m unittest discover -s tooling/tests -v   # the whole CI suite still passes (SC-005)
python3 tooling/ci/check_action_pins.py            # the new workflow is pinned
```

Expected results:

| Scenario (spec) | Expected line |
| --- | --- |
| `A C` vs `A B C` (US1-1) | `classification=ordered-omission timeline=2 history=3 omission=internal` |
| `A B` vs `A B C` (US1-2) | `... omission=end` |
| `A C` vs `A B C D` (US1-3) | `... omission=both` |
| `A B C` vs `A B C` (US1-4) | `classification=agreement timeline=3 history=3` |
| `A D`, and `C A` with C's time before A's, vs `A B C` (US1-5) | `classification=not-ordered-omission ...` |
| `C A` with the original times vs `A B C` (US1-5) | `stopped=ambiguous_order` |
| Same event, other actor (US1-6) | `stopped=untrusted_actor` |
| Same second, incomplete paging, changed pass (US1-7) | `stopped=ambiguous_order`, `stopped=incomplete_read`, `stopped=passes_differ` |
| Each authorization rule broken (US2-2, SC-007) | `stopped=authorization_missing` or `authorization_mismatch`, with zero history requests |
| Head sample differs from the authorized head (US2-3) | `stopped=head_changed` |
| Repeated nonempty page without event IDs, in both passes (US2-6) | `stopped=repeated_page` |
| Repeated page with a further page linked, REST and GraphQL (US2-6) | `stopped=repeated_page`, and the fake transport never saw the next page request |
| Request would spend the reserve, REST and GraphQL (US2-4) | `stopped=rate_reserve`, and the fake transport never saw that request |
| Last response below the reserve (US2-7) | `stopped=rate_reserve` |
| Error response below the reserve, REST headers and GraphQL `rateLimit` with `errors` (US2-7) | `stopped=rate_reserve`, with no further request |
| Error response without usable rate information | `stopped=source_unavailable` |
| Each limit reached (US2-4) | `stopped=page_limit`, `request_limit`, `time_limit` or `rate_reserve` |
| Attempt 2 (US2-5) | `stopped=not_first_attempt`, with zero history requests |

Each test also asserts that no hostile value from its fixture appears in the
output (SC-004), and that the fake transport saw no write method (SC-005).

## Hosted (later, outside this feature)

Not part of validation and not authorized by merging. The documentation page
`docs/timeline-omission-check.md` covers the steps: the maintainer amends the
#185 hold, posts the [authorization](contracts/authorization.md) and
dispatches the workflow once from the default branch. That run is
**blocked** (FR-010, Q13: B): no trusted entry point can be established, so
the workflow isn't dispatched and no run's result counts until a separate
human decision lifts the block.
