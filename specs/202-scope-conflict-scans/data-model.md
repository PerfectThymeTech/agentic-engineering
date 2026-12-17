# Conflict scan state

| Record | Identity and checks |
| --- | --- |
| Scan | Repository, event, exact branch or full scope, attempt. A push SHA is a signal, not proof of PR membership. |
| Candidate | Positive PR number, unique within the scan. Merge both filtered result sets. A failed direction never invalidates known matches from the other. |
| Current PR | Open, explicitly non-draft, local head repository, head ref and SHA, base ref and SHA, mergeability, requester inputs. Match either exact ref in branch scope. Require sufficient evidence to classify; an explicit exclusion needs no further reads. |
| Notice | Repository + PR number + current head SHA. Only a trusted `github-actions[bot]` conflict marker counts. A freshness marker or a different PR with the same SHA does not. |
| Replay | Event times, run and job attempts, starts, skips, cancellations, per-page reads, notices and publication times. Expected PR/head pairs and recipients are fixture inputs, not inferred from actual posts. |

## Transitions

1. Discover → complete empty, candidates, or incomplete with any usable
   candidates. Track failures across the entire scan.
2. Refresh each candidate under the writer lock. Closed, draft, fork or
   out-of-scope → skip. Confirmed mergeable → clean. Confirmed conflict →
   read prior notices and resolve recipients. Unknown → bounded polling.
3. Revalidate before posting. Changed head, base or requester inputs invalidate
   the prepared comment; repeat against current data within the attempt
   limit. Do not follow an old branch name to an unrelated PR. A cleared
   conflict needs no notice. Reopened PRs reuse the same notice identity.
4. Trusted prior notice → already notified. Otherwise post once. Failure,
   missing proof or exhausted churn → incomplete, even if other PRs succeed.
   Recovery repeats discovery and history checks; no new durable state.
