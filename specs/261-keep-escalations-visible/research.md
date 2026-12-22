# Research: Keep pending decisions visible on resolved threads

The spec's [Evidence](spec.md#evidence-read-only-2026-12-22) section identifies who resolves the
threads. This file covers only the design choices.

## Where to show it

- **Decision:** Change the undecided state text in `View.render()`
  (`tooling/ci/triage_decisions.py`).
- **Rationale:** `decision_view` already keeps resolved, undecided threads in
  the index and carries `isResolved`. Nothing in the repository parses the
  state text.
- **Alternatives considered:** New counts in the status block or the 🔔
  notice. The notice already says "resolved, still undecided", and more
  counts add output without a new fact.

## Single-use code

- **Decision:** Keep the code and freshness rules as they are.
- **Rationale:** The code's digest already covers each entry's `isResolved`,
  so a resolution already changes the code today. The new text causes no
  extra change after rollout.
- **Alternatives considered:** Ignoring the text when checking freshness.
  That would weaken a safety check to save one refresh.

## Which entries change

- **Decision:** Only entries without a decision.
- **Rationale:** For decided, claimed, handoff and resolution-pending
  entries, the existing text names the next actor correctly. An unanswered
  `triage: explain` on a resolved thread waits on triage, not the maintainer.
- **Alternatives considered:** Marking every resolved entry. That contradicts
  FR-002 and suggests action where none is needed.

## Which passages to correct

- **Decision:** `docs/process.md`, `docs/setup.md` and one docstring in
  `tooling/ci/triage_sweep.py`.
- **Rationale:** These describe current behavior.
- **Alternatives considered:** Also rewriting `docs/versioning.md` and older
  `CHANGELOG.md` entries. They record past releases, so they stay.

## Size boundary

- **Decision:** When the marker pushes the full render over the existing
  60,000-byte limit, shorten only the marked entries' Recommended and
  Evidence excerpts to the largest common length that fits. If even empty
  excerpts don't fit, render the text from before this fix
  ([contract](contracts/decision-index.md#size-boundary)).
- **Rationale:** The excerpts are summaries; the escalation link keeps the
  full text. Each marked entry adds 38 bytes, so an index that fit before
  could cross the limit and lose every entry and reply option to the
  inline-only fallback
  ([review](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016062948)).
  A common length cut by characters and measured in UTF-8 bytes is
  deterministic, never splits a character and needs no stored state.
- **Trade-off:** Room isn't guaranteed: an entry may quote one-word excerpts
  that free fewer than 38 bytes. Then every entry and reply option stays,
  but no entry is marked. The gates and the 🔔 notice still flag those
  threads. A human chose this over the inline-only fallback (Q5 A,
  [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7949322028)),
  and the spec states it as the size boundary edge case.
- **Alternatives considered:** Raising the limit, shortening every entry,
  dropping markers first and storing the length; see the
  [plan](plan.md#rejected-alternatives).
