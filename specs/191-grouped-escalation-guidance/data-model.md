# Notification data and invariants

These are in-memory views of existing data, not new stored records.

| Input | Meaning and checks |
| --- | --- |
| `Waiting.threads` | Ordered gate thread IDs for the repository and PR. These IDs, not index entries, determine the list and deduplication marker. Preserve count, recipients and other reasons. |
| `Thread.id`, `Thread.root`, `Thread.reviewer` | Join by review thread ID. The first comment supplies the positive numeric root ID (`E` plus that ID) and original author login, including bot reviewers. Never substitute the escalation author. |
| `View.entries`, `View.selectable` | Rebuild with the live PR head and branch, all pages of threads and timeline, verified grouped history, lock times and the sweep's blocked-user and permission rules. Key entries by stable `E` ID and confirm the matching thread ID. |
| `View.index` | A single visible `github-actions[bot]` index on this PR with valid comment ID, header and issue time. The entire body must equal the current complete view's rendering, not just its head or code. |

## Derivation on each due notice

1. Start with inline help. Collect thread links and attribution separately
   from grouped availability. Derive status from trusted thread state,
   including blocked handoffs even when the index is absent or duplicated.
2. Offer grouping only for an open, eligible same-repository PR, a current
   unclaimed index and no newer authorized response attempt. Use the
   sweep's precheck and recheck the live target before offering the link.
   Any uncertainty about permissions, completeness or currency rules out
   grouping. Never claim, refresh, rotate, dispatch or record a decision.
3. Mark only notified entries in `View.selectable` as groupable. No
   intersection means no index link. A refreshed valid code can qualify
   again; do not send another notice just because it changed.
4. When enrichment fails, keep independently verified details and the
   original count. Unknown authors or targets get a neutral fallback,
   never guessed links. A changed state awaiting triage or resolution
   must not prompt replay. Posting and deduplication errors keep their
   existing handling; they are not enrichment failures.
