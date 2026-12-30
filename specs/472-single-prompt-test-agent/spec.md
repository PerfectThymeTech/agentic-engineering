# Feature Specification: One prompt per upload, test agent only, and a cycle that goes on

**Issue**: #472

**Feature Branch**: `marvinbuss-single-prompt-test-agent`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #472, "Cowork Workbench: one prompt per upload, no real names in test projects, and a new note continues the cycle"

## Observed and expected

The live Cowork run of 2026-12-29 used synthetic data.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | In one of four test projects, Cowork entered the project's owner as the person who starts and approves. The example project named a real person as owner | The helper records "Test agent", whatever name a command gives. The examples name invented people only |
| 2 | In two of three later uploads, Cowork called the upload tool from a script and got one prompt per file, more than 50 each | The result that lists the files says how to upload them with one prompt |
| 3 | After three reviews, a new note forced a new cycle. The approval to read documentation was asked again, files were deleted by hand, and the summary said that no question was asked live although five were | The same cycle goes on, with its answers, approvals and counts |
| 4 | `cycle discard` without a working copy reported that one was removed, and the lock stayed | It says what it did and releases the person's own lock |
| 5 | Several pages of a test project don't say that it is a test | Every page says so |

```sdd-scope
{
  "repair": false,
  "expected": "In a test project only the test agent is recorded as acting and every page says that it is a test; an upload result says how to upload with one prompt; a new source after the last review continues the same cycle; discard says what it did and releases the person's own lock.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People see other names and notes in test projects, fewer prompts, and a text before a new source is approved."},
    "intentChanged": {"value": "yes", "fact": "Issue 472 lets a new source allow further reviews; until now a cycle ended after three."},
    "interaction": {"value": "yes", "fact": "Before a person approves a new source after a review, Cowork says what is repeated."},
    "interface": {"value": "yes", "fact": "Results of add, upload prepare, cycle handoff and cycle discard change, and name arguments are replaced in a test project."},
    "data": {"value": "yes", "fact": "Test projects store Test agent, and a cycle and its findings can have a review number above 3, so four schemas lose that maximum."},
    "access": {"value": "yes", "fact": "cycle discard releases the lock of the same person when there is no working copy at the given place."},
    "security": {"value": "no", "fact": "Real projects keep every check on who approves and confirms; only projects marked as a test are affected."},
    "privacy": {"value": "yes", "fact": "Names of real people no longer get into the records of test projects, and the example projects lose a real name."},
    "breaking": {"value": "no", "fact": "Existing records and commands stay valid. An earlier build can't read a cycle with more than three reviews, and pending work is finished with its own build anyway."},
    "destructive": {"value": "yes", "fact": "save removes an unchanged working copy of an earlier upload of the same cycle."},
    "irreversible": {"value": "no", "fact": "The removed copy holds only what an upload contained, and a released lock can be taken again."}
  }
}
```

## Clarifications

### Session 2026-12-29

Answered in [this comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/474#issuecomment-8201618768)
(P472a).

- Q: How many reviews does a cycle get after a person approves a new source?
  → A: Three after the newest source, as at the start of a cycle (Q1: A).
- Q: Which new information allows further reviews? → A: Only a source that a
  person approved, except public documentation (Q2: A).
- Q: What happens to real names that are already in test projects? → A: Old
  entries stay; only new ones say "Test agent". An old lock counts as another
  person's (Q3: A).
- Q: What happens to the limit if a person withdraws an approved source later?
  → A: It doesn't fall, because the withdrawal has to be reviewed, too (agent
  decision Q4).

Visual decision: text in results and pages, no mockup

Diagram decision: not required

Acceptance scenarios: AC-001 to AC-009 with the edge cases below

## Acceptance criteria

- **AC-001**: Given a test project, when a command names a person who starts,
  answers, approves, confirms or holds the lock, then the project
  records "Test agent", whatever name was given. This includes the start of
  the project, the approval of sources and spikes, and the block for the PC.
  An answer is marked as scripted, not as given by a person.
- **AC-002**: Given a test project, then its owner, deciders and reviewers, the
  people quoted in its notes and somebody who objects to a decision keep their
  invented names. Given a real project, then nothing changes.
- **AC-003**: Given the example projects and the tests, then no real person is
  named in them.
- **AC-004**: Given a finished cycle, a draft or a new project that is ready
  for the upload, then the result that lists the files also says, with their
  number: call the upload tool directly, once per file, all calls in one step,
  not from a script, because a script needs one prompt per file.
- **AC-005**: Given a cycle that has used its last review, when a person
  approves a new source that isn't public documentation, then the same cycle
  can be reviewed again. Its answers, approvals and counts stay, and the
  approval to read documentation isn't asked again. Without a new source, no
  further review is possible.
- **AC-006**: Given a cycle that was already reviewed, when a new source is
  proposed, then the result says before the approval what goes on, what is
  repeated and why, and which uploaded folder has to be deleted first.
- **AC-007**: Given a PC that still holds an unchanged copy of an earlier
  upload of the same cycle, when the person runs the block for the new upload,
  then that copy is replaced without another command. A changed copy stays,
  as today.
- **AC-008**: Given `cycle discard`, then the result says whether a working
  copy was removed and whether the lock was released, and if not, why. Without
  a working copy at the given place, a lock of the same person is released
  unless a save was interrupted while writing. Other locks stay.
- **AC-009**: Given a test project, then every Markdown page that the
  Workbench or a skill wrote says once that it is a test, before the cycle is
  reviewed, handed off or saved. Copies of sources and pages of earlier cycles
  don't change, and the note doesn't count as a change after the review.

## Edge cases

- Cowork writes a draft by hand, without the helper: names in it stay as
  written. The skill still says to use "Test agent" there.
- `cycle reconcile` in a test project still needs the owner's name, because it
  checks that the owner calls it (agent decision Q5).
- An existing test project holds real names: old entries stay. A lock under
  another name counts as another person's.
- The new source is approved before the first or between two reviews: three
  reviews are possible after it.
- A person answers a question after the last review without a new source: the
  answer is recorded for the next cycle's review, as today.
- The new note is rejected before it was approved: the limit stays as it was.
- An approved source is withdrawn later: the limit doesn't fall, so the
  withdrawal can still be reviewed.
- The working copy lies in another folder than the one given to `cycle
  discard`: the lock is released, and the message says that the copy can be
  resumed and takes the lock again.
- A page already has the note, or has no heading: it gets no second one, or
  gets it at the top.
- The upload tool can't take all files in one step: as today, the rest follows
  the same way.

## Scope and non-goals

- The skills lose instructions that the helper now carries out. No new option
  and no new card.
- After a real discard nothing is carried over into the next cycle.
- Not part of it: the content of the generated pages, the status page and the
  short summary (#469), and the decision texts and finding cards (#473).
- The name of the author of the design documents stays; it says who wrote
  them.
- No package version, build or installation.

## Success criteria

- **SC-001**: In the next live test, no test project contains the name of a
  real person.
- **SC-002**: Every upload in it takes one prompt, also late in a
  conversation.
- **SC-003**: A note that arrives after the last review leads to a saved
  cycle with the same number, without a repeated approval.
