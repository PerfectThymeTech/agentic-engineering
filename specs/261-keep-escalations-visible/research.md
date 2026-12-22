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
