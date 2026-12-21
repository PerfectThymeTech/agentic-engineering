# Contract: Read-only transport

The only path from any reader to GitHub during a run. Lives in the Python
process that holds `GITHUB_TOKEN`; the Node host and imported readers never
see the token.

## Allowed requests (everything else is refused before sending)

| Method | Endpoint (relative to `GITHUB_API_URL`) |
| --- | --- |
| `GET` | `/repos/{this repo}/...` paths on the allow-list: `issues/{pr}/timeline`, `issues/comments/{id}`, `pulls/{pr}`, `collaborators/{user}/permission`, `actions/runs/{id}`, `actions/workflows/{file}/runs`. No other path, including `contents/...` |
| `POST` | `/graphql` only (reader queries and the diagnostic's own reviewed `nodes(ids:)` actor query, research.md R1), body `{"query", "variables"}` whose document is a single anonymous or named `query` operation; any `mutation` or `subscription` token outside string literals, a second operation, or a non-JSON body refuses |

Also refused: any other host, scheme or port; `PUT`, `PATCH`, `DELETE`,
`POST` elsewhere; request bodies on `GET`; redirects to another host;
`gh` subcommands other than `api`; `gh api` with `-X`/`--method` other than
`GET`, `--input`, `-f`/`-F` on a REST path, or `--hostname`.

## Caps (FR-006)

| Cap | Limit | On reaching it |
| --- | --- | --- |
| Pages per view | 20 | stage `stopped` (`page cap`) |
| Requests per stage | 60 | stage `stopped` (`stage request cap`) |
| Time per stage | 3 min | stage `stopped` (`stage time cap`) |
| Requests per run | 200 | run `stopped` (`run request cap`) |
| Time per run | 10 min (job timeout 12) | run `stopped` (`run time cap`) |
| Rate-limit headroom | `remaining` ≥ 50% of `limit`, REST and GraphQL separately | stage `stopped` (`rate limit reserve`) |

Caps are checked before each request, including actor queries; a missing
rate-limit header counts as `visibility uncertain`. A 403 or 404 on an
endpoint the reader used is returned to the stage as `access differs`,
not as a stop.

## Pagination

REST: follow `Link: rel="next"` on the same path to exhaustion; return the
list of pages (the `gh api --paginate --slurp` shape). A repeated `next`
URL, a non-list page, or an empty page followed by another page is a
partial page. GraphQL: one request per reader-supplied cursor; the reader's
own cursor checks apply.

## Recording

Each response body is kept in memory, tagged with stage, view and page
number, for canonicalization, and dropped at exit. Nothing is written to
disk.
