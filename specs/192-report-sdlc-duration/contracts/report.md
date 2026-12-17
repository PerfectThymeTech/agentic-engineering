# Report command contract

From the repository root:

```text
python3 -m tooling.repo.sdlc_duration --repo OWNER/REPO --issue N --pr M
```

Require one GitHub.com owner/name and positive decimal numbers. Reject
URLs, path traversal, option-like values and control characters before
requests. Use fixed `gh api --hostname github.com` argument lists without
a shell, explicit REST GET and static GraphQL queries with variables only.
Use the caller's existing access; no authentication changes or fallback token.

## Reads

1. Check repository, issue and PR identity, closing reference and SDD feature
   match. Recheck head and merge state before publishing dependent rows.
   Do not combine conflicting or changing snapshots.
2. Page PR commits, timeline, reviews, threads, comments and relevant push
   history. Read only needed feature blobs at validated revisions. Extract
   question IDs, decisions and transitions in memory. Use check histories,
   applicable ruleset versions and queue events for the final head.
3. Follow directly associated Actions check/run IDs; verify repository,
   PR and tested revision. List jobs for every attempt including retries.
   A branch or shared revision alone does not prove association. Check
   repository task pull artifacts against the PR database or node ID before
   fetching session details. Check task/session ownership and completeness.
4. Validate counts, page progression, IDs and response types. Do not follow
   arbitrary returned URLs. Missing pages, invalid responses, denied sources,
   timeouts and rate limits must identify affected coverage, never trigger writes.

## Output

Print Markdown to stdout. Identify the change and lead with opening to
merge or its gap. Then show **Stages**, **CI attempts** and **Agent sessions**
in that order. Within each section order by first known instant, then stable
identity, with undated rows last. Use a common UTC scale.

| Stage / occurrence | Start event (UTC) | End event (UTC) | Elapsed or gap | Overlap | Evidence |
| --- | --- | --- | --- | --- | --- |
| Clarify 1 | Request 2026-12-16 09:12:00Z | Final reply 2026-12-16 09:16:00Z | 4 min | No | Request #10 → reply #12 |

The example is synthetic. For real rows identify both sources with constructed
GitHub links or stable identifiers and fields, including supporting evidence
for derived boundaries. Use explicit units and preserve nonzero fractions.
Give `incomplete`, `unavailable` or `ambiguous` plus a safe reason for each
gap, including empty sections. Separate elapsed time from effort and savings.

- **0:** Report produced, including partial coverage. If the link cannot be
  established, show the identity gap and only independently verified facts.
- **1:** Cannot read either target or run the required client. Give a short
  sanitized diagnostic on stderr.
- **2:** Invalid invocation. Show safe usage without echoing rejected data.

Only validated identifiers, fixed labels, constructed references and derived
values may reach output. Never print raw payloads, names from job or task
text, conversation bodies, prompts, logs, credentials or subprocess errors.
Never persist responses, edit SDD files or change GitHub state.
