# Feature Specification: Keep resolved, undecided escalations visible

**Feature Branch**: `marvinbuss-261-keep-escalations-visible`

**Issue**: #261

**Created**: 2026-12-22

**Status**: Draft

**Input**: Bug #261: escalated review threads are resolved on GitHub before a
maintainer decides, which hides pending decisions. Restores the edge case "A
resolved but undecided escalation remains visible" of
[specs/154-review-evidence-decisions](../154-review-evidence-decisions/spec.md)
(FR-003, the decision index) and the matching edge case of
[specs/191-grouped-escalation-guidance](../191-grouped-escalation-guidance/spec.md).

## Evidence (read-only, 2026-12-22)

**Who resolves the threads.** The `Copilot` resolutions are Copilot code
review's native auto-resolution of its own comments during a re-review (GitHub
changelogs of 2026-09-11 and 2026-09-18), not the cloud agent and not this
repository's automation:

- On #234, 28 of the 29 escalated threads resolved by `Copilot` appear in the
  "resolved since last review" section of `copilot-pull-request-reviewer`
  overview reviews posted before the maintainer's decisions (2026-12-21 14:25
  UTC). The 29th thread is also a Copilot code review comment. Three of the
  29 weren't outdated.
- On #234, #224, #237 and #185, every thread resolved by `Copilot` started
  with a `copilot-pull-request-reviewer` comment. No spec-review thread
  (started by `github-actions`) was resolved by `Copilot`, although cloud
  agent sessions changed the code those threads refer to. The cloud agent
  replies as `copilot-swe-agent` (#237).
- Every escalated thread resolved by `github-actions[bot]` on those PRs was
  resolved after a maintainer `triage:` decision, as the review triage rubric
  requires.

**What already holds.** `SDD gates` counts a resolved, undecided escalation as
unresolved and escalated (`tooling/ci/triage_sweep.py`
`undecided_resolutions`, `review_thread_counts`); the sweep refreshes gates
when no event ran them (`gates_stale`); the 🔔 notice labels each such thread
"resolved, still undecided" (`tooling/ci/notify.py` `escalation_reason`; on
#234 it listed up to 29); and the maintainer docs say a **Resolve** isn't a
decision (`docs/process.md`, `docs/setup.md`).

**What is not controllable here.** GitHub documents no repository setting
that disables only the auto-resolution. Copilot code review says it honors a
reply that asks to leave the issue open, but the escalation replies on #234
didn't stop it, and whether a bot's reply counts is undocumented. Turning off
Copilot code review's re-review of new pushes would stop it, but removes
reviews and is a settings change. An unresolve bot is out of scope.

**Remaining gap.** The **Review decisions** index lists a resolved, undecided
escalation exactly like an open one ("undecided · Next: maintainer"), so a
maintainer can't tell from it that GitHub collapsed the linked thread. The
docs also say Copilot code review resolves its threads once a push makes them
outdated, while #234 shows it resolves addressed threads during any
re-review, outdated or not.

## Clarifications

### Session 2026-12-22

Answered by @marvinbuss in the Project clarification form for `P261-C1`, as
relayed by the coordinating session. The full record is `questions.md` at
commit `8e7c535`.

- Q: What should the fix for #261 change? (Q1) → A: The index marker, the docs
  correction and one focused regression test (option A).
- Q: Should escalation replies ask Copilot code review to leave the thread
  open? (Q2) → A: No. Defer until a separate change verifies it (option A).
- Q: How should a resolved, undecided entry read in the decision index?
  (Q3) → A: The same entry, with the state `undecided · resolved on GitHub,
  not a decision · Next: maintainer` (option A).

Answered by @marvinbuss on the pull request for analyze presentation
`P261-A2`
([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7949322028)),
for design revision 2 at `4713c56`:

- Q: When marked entries' excerpts are too short to make room under the
  60,000-byte limit, what should the index show? (Q5, analyze finding F1)
  → A: Every entry unmarked with full excerpts, as before this fix; the
  spec states the whole size boundary as an edge case (option A).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See which pending decisions GitHub hides (Priority: P1)

As a maintainer, when I open **Review decisions**, I can tell which
undecided escalations GitHub shows as resolved, so I expand those threads
instead of assuming the pull request has nothing waiting.

**Why this priority**: It's the visibility gap that remains after the gates
and the 🔔 notice already hold.

**Independent Test**: Render the index for one open and one resolved
undecided escalation and check that only the resolved one says it's
resolved on GitHub and still needs a decision.

**Acceptance Scenarios**:

1. **Given** an escalation that GitHub shows as resolved and no maintainer
   decision, **When** the index refreshes, **Then** its entry's state reads
   `undecided · resolved on GitHub, not a decision · Next: maintainer`.
2. **Given** an open undecided escalation, **When** the index refreshes,
   **Then** its entry is unchanged.
3. **Given** a resolved escalation that a maintainer decided, **When** the
   index refreshes, **Then** its entry shows the decision and the next actor,
   as today.

---

### User Story 2 - Accurate guidance about who resolves threads (Priority: P2)

As a maintainer reading the docs, I learn that Copilot code review resolves
its own addressed comments during any re-review, so I don't look for an
agent session that closed them.

**Why this priority**: Correct cause, no behavior change.

**Independent Test**: Read the docs' description of resolved escalations.

**Acceptance Scenarios**:

1. **Given** the maintainer docs, **When** a maintainer looks up why an
   escalated thread was resolved, **Then** they find Copilot code review's
   re-review named as the usual cause and that the resolution isn't a
   decision.

### Edge Cases

- A maintainer resolves an undecided escalation by hand: same entry as a
  Copilot code review resolution.
- A thread is resolved, then unresolved by a person: the entry is that of an
  open thread.
- An entry with a decision, a blocked handoff or a pending resolution keeps
  its current state text.
- Changing the entry text changes the rendered index; the existing refresh
  and single-use code rules still decide whether a grouped reply is valid.
- **Size boundary** (Q5): the index keeps its 60,000-byte UTF-8 limit. An
  index that fit before this fix keeps every entry, ID, link and reply
  option. If the marker takes it over the limit, only marked entries'
  Recommended and Evidence excerpts get shorter, all to the same length;
  other entries don't change. If it's still over the limit with those
  excerpts empty, every entry renders as before this fix: unmarked, with
  full excerpts. This is the only case where a resolved, undecided entry
  isn't marked. An index that was already over the limit keeps the
  existing inline-only fallback.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The **Review decisions** index MUST show the state of each
  undecided entry whose thread GitHub shows as resolved as `undecided ·
  resolved on GitHub, not a decision · Next: maintainer`. The entry keeps its
  ID, position, links and reply options. Near the size limit, the
  size boundary edge case applies.
- **FR-002**: Entries for open threads and for decided, handoff or
  resolution-pending threads MUST keep their current text.
- **FR-003**: Gate counts, the 🔔 notice, recipients, timing, labels,
  permissions and every human gate MUST stay unchanged.
- **FR-004**: The maintainer docs MUST name Copilot code review's re-review
  auto-resolution as the usual cause of a resolved, undecided escalation,
  without limiting it to outdated threads.
- **FR-005**: The fix MUST NOT add state, unresolve automation, a settings
  change, or an instruction that asks Copilot code review to leave a thread
  open.

### Key Entities

- **Decision index entry**: one outstanding escalation with its ID, state,
  next actor, recommendation and evidence.
- **Resolved, undecided escalation**: an escalated thread that GitHub shows
  as resolved, with no `triage:` decision from a person with write access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every resolved, undecided escalation's index entry says so,
  except in the size boundary edge case (regression test).
- **SC-002**: Entries for open, decided, handoff and resolution-pending
  threads are unchanged (regression test).
- **SC-003**: Existing gate, sweep, notice and decision tests pass unchanged.
- **SC-004**: An index that fit before this fix keeps every entry and reply
  option within 60,000 UTF-8 bytes (near-limit regression test).

## Assumptions

- The cloud agent does not resolve escalated threads; no instruction change
  for it is needed (see Evidence).
- Escalation handling from #181 is unaffected; this fix only adds text to an
  existing entry state and, near the size limit, shortens that entry's
  excerpts.
- No live experiment is run; the native "leave open" behavior stays
  unverified.
