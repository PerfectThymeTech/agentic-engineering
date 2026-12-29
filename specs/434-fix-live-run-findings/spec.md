# Feature Specification: Fix the findings of the live run of 2026-12-29

**Issue**: #434

**Feature Branch**: `marvinbuss-fix-live-run-findings`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #434, "Cowork Workbench: the meeting date can't be set later, and the committed agenda lists closed findings"

## Observed and expected

The live Cowork run of 2026-12-29 used synthetic data and the build from
commit `f050887a`.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | The date of the next meeting can only be set by `init`. In a later cycle, folder, `meeting.json`, `START-HERE.md`, `current-status.md` and the agenda say TBD | Date and title can be set in a later cycle, and all pages show them |
| 2 | The committed agenda has a table with F-001 and F-002 as major, but both are resolved | After the commit, no page lists a closed finding as open |
| 3 | The skill asks for `cycle preflight --before-review` in a working copy, where it can't run | The skill asks for it only where it works |
| 4 | The brief says "Not yet known" under risks although `risks.json` has an open risk | A page doesn't say so when the record has an entry |
| 5 | The card before Stop or Continue hides the only question without any answer behind "and 2 more" | Questions without any answer come first |
| 6 | Cowork's own Skip button leads to "I couldn't tell whether you skipped" | Skip counts as Skip, whichever button was used |
| 7 | `docs/platform-verification.md` only knows one confirmation per file | It also records the one confirmation for three files |

```sdd-scope
{
  "repair": false,
  "expected": "The meeting date and title can be set in any open cycle and reach every page, no committed page lists a closed finding as open, and Skip, open questions and open risks are shown as they are.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People see another date, another order of open questions and another reaction to Cowork's Skip button."},
    "intentChanged": {"value": "yes", "fact": "Issue 434 reverses one deliberate rule: a card that comes back without a choice counts as Skip instead of being asked again."},
    "interaction": {"value": "yes", "fact": "The repeated card after Cowork's own Skip button goes away, and the Stop or Continue card lists questions without any answer first."},
    "interface": {"value": "yes", "fact": "The meeting command gets two optional arguments, --date and --title; without them it works as today."},
    "data": {"value": "no", "fact": "state.nextMeeting and meeting.json keep their fields, types and schema; the command only makes their existing values editable, and the import takes them from meeting.json."},
    "access": {"value": "no", "fact": "Lock, mapping evidence, operator and named confirmations stay as they are."},
    "security": {"value": "no", "fact": "No credential, trust boundary or external call changes; date and title are checked before they are written."},
    "privacy": {"value": "no", "fact": "No further data is collected or shared; tests and documentation use synthetic data."},
    "breaking": {"value": "no", "fact": "Existing records, drafts and commands stay valid; the new arguments are optional."},
    "destructive": {"value": "no", "fact": "No file is deleted; only date and title change, and only in the private working copy of an open cycle."},
    "irreversible": {"value": "no", "fact": "Reverting the commit restores the earlier texts and behavior; no record is converted."}
  }
}
```

## Clarifications

### Session 2026-12-29

No open question: the issue says what is expected for each point. The approval
confirms two choices that go with it, the new arguments (AC-001) and the
changed Skip rule (AC-007).

Visual decision: no new visual; the existing Stop or Continue card keeps its layout and reading order, and only the order of the questions in it changes

Diagram decision: not required

Acceptance scenarios: AC-001 to AC-008 with the edge cases below

## Acceptance criteria

- **AC-001**: Given an open cycle, when the person names a date or a title for
  the next meeting, then one command sets it. The meeting pack,
  `START-HERE.md`, `current-status.md` and the generated part of the agenda
  show it after the commit. This also holds if the pack was reserved before,
  and if the last review is done.
- **AC-002**: Given a reviewed handoff or a manual draft from Cowork whose pack
  has another date or title than the record, when it is imported and committed
  on the PC, then the record has the values of the pack. The digests that the
  person compares don't change.
- **AC-003**: Given a finding on the agenda that is closed in the last review
  round, then after the commit no page lists it as open. Open findings,
  conflicts and carried-forward findings are still on the agenda.
- **AC-004**: The skills and the guide ask for `cycle preflight --before-review`
  only for a draft folder. For a private working copy they say that the last
  review runs the same check itself.
- **AC-005**: The skill that writes the brief lists every open risk of the
  record in the risk section and says "Not yet known" only without one.
- **AC-006**: Given more open questions than the Stop or Continue card names,
  then questions without any answer come first. Otherwise the order stays.
- **AC-007**: Given a question card that comes back from the person without a
  choice, then it is saved as Skip, whichever button was used, and the next
  step follows. After an error, a reported cancellation, an interruption or
  while the card is still open, nothing is saved and the card stays pending. A
  skipped gate approves nothing and stays pending.
- **AC-008**: `docs/platform-verification.md` records the exact wording of the
  one confirmation for three files, and its limits. One zip stays the standard.

## Edge cases

- The date isn't `yyyy-mm-dd` or `TBD`, or the title is empty: the command
  fails and changes nothing.
- No cycle is open: the command fails, as today.
- Only one of the two values is given: the other one stays.
- The cycle already has a pack: its pages, its folder and the folder's name
  stay, because findings and reviews refer to them. Only `meeting.json`
  changes. The folder name can then still say "TBD".
- A draft without a pack: the record keeps its date.
- An imported `meeting.json` that doesn't belong to the cycle or has a wrong
  date: refused, and the record stays as it is.

## Scope and non-goals

- No new check that blocks a commit because of the wording of an agenda.
- No additional text in `arch-orchestrator/SKILL.md`: the single-skill package
  has almost no characters left there.
- Existing records aren't corrected; the next cycle writes correct pages.
- Things seen once without a clear cause and limits of Cowork itself, as in
  the issue.
- No package version, build or installation in this change.

## Success criteria

- **SC-001**: In the next live test, a date named in the chat is on every
  committed page without a manual change on the PC.
- **SC-002**: Cowork's own Skip button needs no second answer.
