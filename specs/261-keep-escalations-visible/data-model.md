# Data model: existing state only

This fix adds no entity, field, storage or migration. The index is rendered
from records that `decision_view` in `tooling/ci/triage_sweep.py` already
builds and passes to `View` in `tooling/ci/triage_decisions.py`.

- **Escalated thread**: the review thread's `id`, `isResolved` and ordered
  `comments`. The first comment's `databaseId` gives the entry ID
  `E<databaseId>` and its link. `decision_view` may add `handoff`,
  `completed_action` and `completed_reply`.
- **Escalation**: the trusted triage reply's `databaseId` (the escalation
  link), `body` (the source of the Recommended and Evidence excerpts) and
  `isMinimized`.
- **Decision**: empty (undecided), a recorded action such as `apply` or
  `explain`, `handoff`, or `resolution pending`.
- **Index entry**: one `(thread, escalation, decision)` per ID. It's
  rendered, never stored.
- **Marked entry** (derived): an entry with an empty decision, a thread with
  `isResolved` true, and no claim on it in the current render (FR-001).

## Invariants

- The digest and the reply code come from the entries, not the rendered
  text, so the marker and any shortened excerpt change neither.
- `selectable` stays the entries without a decision.
- `render()` is a function of the view's current state, so the same state
  always renders the same text. Nothing about the size boundary is stored.
