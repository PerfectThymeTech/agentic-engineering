# Review triage data model

- **Check observation**: workflow path, event, run and attempt, named job,
  link, `Check.revision` (associated full SHA), `Check.checkout` (head,
  merge or unknown and tested SHA only if proven), `Check.result` (latest attempt)
  and limitations. A later push never changes the observation's subject.
  A separate local observation names command, outcome and restoration impact.
- **Entry**: original thread ID and root database ID, review path, resolution
  and outdated flags, ordered comment IDs, authors, edit times and bodies,
  trusted escalation, latest authorized instruction and any handoff. Display
  `Entry.id` as `E` plus root ID. Never derive identity from position, path or author.
- **Index**: one bot-owned PR comment with an exact dedicated marker distinct
  from round footers. Bind `Index.code` to repository, PR, head, ordered entries
  including unselected ones, and their decision context. A refresh never
  creates a second active index. Omit actionable codes for empty or incomplete
  views. Rotate the code after consumption or partial publication, even
  if the visible selection returns to its earlier state. The rendered
  comment is not the source of truth.
- **Grouped response**: `Response.source` is the original unedited human
  PR comment ID, URL, unblocked writer and timestamp. `Response.action` is
  apply, resolve or reject. `Response.selection` contains one to 30 distinct
  listed IDs and the live code. `Response.reason` is nonblank for reject
  and absent otherwise. `Response.winner` is the unique newest complete
  eligible response for the code; never fall back on ties or replay.
  Revalidate current authority and freshness. A dispatch ID is only a locator.
  Accepted associations are noted under triage's own identity on each
  selected thread; earlier acknowledged work is never dispatched again.
- **Handoff**: `Handoff.key` combines thread, source decision ID and starting
  revision. `Handoff.branch` is the original branch. Include evidence,
  next action and verification owner. Reuse the same
  handoff for the same key. A later explicit decision can initiate a new check.

State progression: escalated -> human decision pending triage -> acknowledged
and completed, or handed off awaiting a maintainer. A newer eligible inline
reply or changed snapshot prevents stale grouped work. An explanation is
not a decision. Resolved-but-undecided and unverified handoffs stay visible.
Partial results invalidate the old code; remaining items require a fresh
decision rather than replaying the old selection.
