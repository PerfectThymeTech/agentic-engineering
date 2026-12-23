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
| `source_unavailable` | A request fails, returns a body that is too large or invalid JSON, or lacks its required allowance, and its response reports no usable allowance below 50% in its headers or body and no usable GraphQL cost above the declared charge |
| `incomplete_read` | Completion isn't proven (R2) |
| `repeated_page` | A page, cursor or event repeats, including a nonempty page whose content equals an earlier page of the same read, with or without event IDs; it stops before the next page is requested |
| `invalid_event` | A start is missing, or has a malformed, required field |
| `untrusted_actor` | A start isn't by the trusted actor (FR-004) |
| `no_starts` | A source has no review starts |
| `ambiguous_order` | Starts share a second or go backwards, such as `C A` with the original times |
| `head_changed` | Any head sample (a REST head read or a GraphQL page's `headRefOid`) differs from the head named in the authorization |
| `passes_differ` | The two passes of one source aren't identical |
| `page_limit` | A read would need more than 10 pages |
| `request_limit` | The next request would exceed 40 history requests or 60 in total |
| `time_limit` | A deadline from FR-009 is reached |
| `rate_reserve` | The next request's charge would take its API below 50% of its limit, the allowance is unknown, any usable allowance a response reports, in its headers or body, is less than 50% (whatever its status, the baseline, an error response and an unreadable or too large body included), or a GraphQL response reports a usable cost above the declared charge (whatever its status, with or without `errors`, even without a usable allowance) |
| `internal_error` | Any other exception |

A stop never includes a classification or counts (FR-008).
