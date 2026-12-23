# Contract: output

The check prints exactly one line to standard output and the same line to the
step summary. Nothing else is printed: no tracebacks, response bodies,
identifiers, logins, URLs or tokens. Exit code 0 means classified, and 1 means
stopped.

## Classified

```text
classification=ordered-omission timeline=<n> history=<m> omission=<internal|end|both>
classification=agreement timeline=<n> history=<n>
classification=not-ordered-omission timeline=<n> history=<m>
```

`<n>` and `<m>` are the numbers of review starts in the timeline and the
label history.

## Stopped

```text
stopped=<reason>
```

| Reason | When |
| --- | --- |
| `not_default_branch` | The job isn't running from the default branch |
| `not_first_attempt` | `run_attempt` isn't 1 |
| `wrong_repository` | The repository isn't the target |
| `authorization_missing` | No input, the input isn't digits, or the comment can't be read |
| `authorization_mismatch` | The comment breaks any rule in [authorization.md](authorization.md) |
| `source_unavailable` | A history or head request fails or returns invalid JSON |
| `incomplete_read` | Completion isn't proven (R2) |
| `repeated_page` | A page, cursor or event repeats |
| `invalid_event` | A start is missing, or has a malformed, required field |
| `untrusted_actor` | A start isn't by the trusted actor (FR-004) |
| `no_starts` | A source has no review starts |
| `ambiguous_order` | Starts share a second or go backwards |
| `head_changed` | head₀ differs from the authorized head, or a later head check or GraphQL `headRefOid` differs from head₀ |
| `passes_differ` | The two passes of one source aren't identical |
| `page_limit` | A read would need more than 10 pages |
| `request_limit` | The next request would exceed 40 history requests or 60 in total |
| `time_limit` | A deadline from FR-009 is reached |
| `rate_reserve` | An API's remaining allowance is below 50% |
| `internal_error` | Any other exception |

A stop never includes a classification or counts (FR-008).
