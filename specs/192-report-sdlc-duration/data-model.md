# SDLC timing model

## Facts and coverage

- **Change**: `Change.identity` combines repository ID and name, issue and PR
  numbers and IDs, and feature directory. Track head history, final head
  (`Change.head`) and merge event separately. Keep the PR head
  distinct from a synthetic test merge, queue commit and squash result.
- **Event**: `Event.key` combines source, immutable identifier and kind.
  Include change ID, optional revision and occurrence key, offset-aware
  `Event.instant` and safe `Event.reference`.
  Convert to UTC without rounding. Keep source precision. Reject date-only
  values and invalid offsets. Deduplicate identical events by source, ID
  and kind; contradictory copies make the affected measurement ambiguous.
- **Interval**: stage, `Interval.occurrence` (keys below), start and end events,
  supporting references, `Interval.result` (elapsed time or gap with reason).
  Compute end minus start only
  for a unique, ordered pair. Equal instants give observed zero. Keep known
  endpoints on incomplete pairs. Missing source or access is unavailable;
  multiple plausible matches, reversed endpoints or incompatible evidence
  are ambiguous. Track incomplete source coverage independently of valid rows.
- **Overlap**: `Interval.overlap` marks positive intervals when each starts before
  the other ends. Mark both rows; touching endpoints and zero-length rows
  do not overlap. Compare component rows, not the overall delivery span.
  Never add row durations to obtain delivery time.

## Pairing rules

| Row | Identity and boundaries |
| --- | --- |
| Delivery | Issue creation → PR `merged_at`. Never use closing time or now. |
| Specification | Issue creation → first evidenced publication of this feature's `spec.md` on the linked branch. Require an addition and a timestamped matching push, not just a later snapshot. |
| Human wait | Gate, round and request identity. Use the first evidenced publication of that request (open questions or explicit request notice) → last required human decision. |
| Implementation | First recorded transition to `implement: in-progress` → final recorded `converge: converged` with implementation done and all tasks checked. Use timestamped records of these transitions; include pauses and new tasks. Reopening invalidates the earlier end. |
| Review | Request ID, reviewer and applicable revision: request → corresponding review submission. Preserve unrequested submissions with an absent start. |
| Triage | Review ID and triage round: submission → linked outcome. Match trusted thread replies or explicit round summary references; use the last required outcome for that round. Keep repeat rounds separate. |
| Merge wait | Start of final sustained readiness → actual merge, **not** queue entry. Keep supporting evidence for all conditions. |
| CI | Repository, run ID, attempt number and job ID. Split `created_at` → `started_at` and `started_at` → `completed_at`. An unstarted/skipped job cannot prove execution. |
| Agent | Repository, pull artifact, task ID and session ID. Session `created_at` → `completed_at` measures elapsed session lifetime, not active work. Omit unattributed durations; state missing coverage. |

### Requests and responses

Recover each historical question set from `questions.md` at its revision.
Match notifications by GitHub Actions bot, PR and gate/round marker. Collapse
duplicate notifications, not reopened rounds. Track outstanding question IDs.
Accept only attributable human answers for that request, corroborated by
the recorded decisions. An approval needs its own explicit request and
human approval, not a favorable review. A partial reply removes only the
questions it settles. Close when the last required decision arrives, not
when the agent updates the ledger. A superseded round without a complete
answer stays incomplete. Flag ambiguous edits, actors or reused IDs.

### Final readiness

Identify the successful queue admission (ignore removed entries), or direct
merge if queue history establishes no admission. Replay the applicable rules,
required checks, reviews, dismissals, thread and revision changes up to that
boundary. Start a candidate when the last outstanding condition becomes
satisfied on the final head; clear it on invalidation. Require continuous
evidence through the boundary. Missing policy history, unresolved ordering
or undated thread resolution prevents dating readiness. Preserve observable
queue and merge facts independently. A later queue build cannot date PR readiness.
