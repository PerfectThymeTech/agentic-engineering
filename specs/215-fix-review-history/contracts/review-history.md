# Review history reader contract

**Inputs:** Same live PR and head, ordered thread and comment pages,
author permissions, blocked users and primary history. Follow REST next
links and GraphQL cursors to explicit exhaustion. Reject missing pages,
non-advancing cursors, malformed decisive events, partial responses and
changed head or conflicting ordering during the read. Distinguish the
workflow revision from the live PR head. Apply the [decision model](../data-model.md)
to each fresh observation, including the locked snapshot.

**Independent view:** Fetch once per observation with decisive resolved
threads, never otherwise. Compare normalized UTC acquisition times for
`sdd:review-triage` through each relevant reply. A clean end alone does
not establish coverage. Never union inconsistent histories.

**Valid result:** Preserve `--count-review-threads` outputs `unresolved`,
`escalated` and `escalated_ids`. Compare pending decisions by thread and
instruction identity in tests, not by comparing escalations with agent
work. Preserve `needs_triage`, `run_agent`, grouped validation, publication
guards and other gate requirements.

**Incomplete result:** Fail the affected check before emitting actionable
counts, dispatching, publishing decisions or reporting no work. Preserve
lock cleanup. The sweep must not continue to dispatch for the affected PR
after a verification failure. Example: “Review history incomplete: round
starts disagree. Check timeline access and refresh the check on a stable
PR head.” No `sdd:re-triage` advice or automatic retry.

**Diagnostics:** At each reader log the selected script or workflow SHA,
live head, UTC read boundaries, source, coverage state, page, event and
lock counts per source, and first mismatch category. Use `not required`
for a skipped independent read and `unknown` for unavailable measurements.
Only allow fixed categories, validated revisions, times and counts. Never
dump payloads, identities, raw errors, comment text or private history.
