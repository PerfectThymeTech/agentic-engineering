# Conflict scan state

| Field | Identity and checks |
| --- | --- |
| `Scan.repository`, `Scan.event` | Target owner/repository and triggering push or manual dispatch. A push SHA is not proof of PR membership. |
| `Scan.scope` | Full, exact case-sensitive branch, or one PR for the existing numbered CLI mode. A missing branch is not a request for full scope. |
| `Scan.deadline` | One monotonic cutoff for all work per the [polling contract](contracts/conflict-scan.md#polling-and-deadline). |
| `Candidate.number` | Positive PR number, unique within the scan. Union both filtered results even if one is incomplete. |
| `Candidate.polls`, `Candidate.preparations` | Per-PR counts across rounds, never reset by a head change. Limits are in the polling contract. |
| `CurrentPR.state`, `CurrentPR.draft`, `CurrentPR.head_repository` | Require open, explicitly non-draft and a local head repository. Missing evidence is not an explicit exclusion. |
| `CurrentPR.head_ref`, `CurrentPR.base_ref` | Current nonempty names. Either must match the exact pushed branch in branch scope. |
| `CurrentPR.head_sha`, `CurrentPR.base_sha` | Both revisions must be present and unchanged through the final check. |
| `CurrentPR.mergeability` | Confirmed conflict, confirmed clean or unresolved. Missing or contradictory evidence cannot establish clean. |
| `CurrentPR.closing_issue`, `CurrentPR.author` | Resolve the closing issue's author when available, otherwise the PR author. Re-evaluate changed inputs. |
| `Notice.repository`, `Notice.number`, `Notice.head_sha` | Together identify one notice for the current head of this PR, not other PRs at the same commit. |
| `Notice.marker` | Only a matching conflict marker from `github-actions[bot]` counts, never a freshness marker or user copy. |
| `Run.push_ref`, `Run.default_branch` | Preserve exact case-sensitive event values for scope, freshness and replacement-role decisions; a folded concurrency key is not proof of ref equality. |
| `Run.replacement_eligibility` | `eligible` only when the event is admitted by the bounded lowercase route and exact ref identity plus non-default role are provable. Otherwise `ineligible` and use non-replacing execution; this never excludes the ref from scanning. |
| `Run.concurrency_group` | Native GitHub group identity, which compares case-insensitively. A collision between distinct exact refs or roles must not silently discard either signal. |
| `Replay.events`, `Replay.expected_notices` | Recorded offsets, exact refs and roles, modeled runner windows and durations, expected scopes and independent current PR/head pairs and recipients, not inferred from posts. |
| `Replay.observations` | Label modeled vs observed by trace and revision. Separate workflow creations, attempts, starts, skips, cancellations, runner seconds, queue delay, per-page reads, notices and event-to-notice latency. Record missing evidence as unknown. Live runner assignments do not reveal spare capacity. |

## Transitions

1. Discover → complete empty, candidates, or incomplete with any usable
   candidates. Track failures across the entire scan.
2. Refresh each candidate under the writer lock. Closed, draft, fork or
   out-of-scope → skip. Confirmed mergeable → clean. Confirmed conflict →
   read prior notices and resolve recipients. Unknown → next shared round.
3. Revalidate before posting. Changed head, base or requester inputs invalidate
   the prepared comment; repeat against current data within the attempt
   limit. Do not follow an old branch name to an unrelated PR. A cleared
   conflict needs no notice. Reopened PRs reuse the same notice identity.
4. Trusted prior notice → already notified. Otherwise post once. Failure,
   missing proof, exhausted churn or deadline expiry with work left →
   incomplete, even if other PRs succeed.
   Recovery repeats discovery and history checks; no new durable state.
