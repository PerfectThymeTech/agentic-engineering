# Research: Fix the findings of the live run of 2026-12-29

Read at commit `c98a9416`, in `cowork/architecture-workbench/`.

| Question | Evidence | Decision |
| --- | --- | --- |
| Who writes the date? | Only `init` writes `state.nextMeeting`. `meeting` reads it, and `START-HERE.md`, `current-status.md` and the generated part of the agenda show it | Let `meeting` write it |
| What happens to an existing pack when the date changes? | `latest_meeting_pack` ignores a pack with another date, so a second one is made. The first one stays, and lint reports its missing pages if it is empty | Change the existing pack in place |
| Is the folder name bound to the date? | No. The check needs the cycle and the instance at the end of the name | The pack keeps its name |
| When is a pack reserved? | `cycle provisional` reserves one in discovery, before `arch-meeting` runs | The text says to set the date as soon as it is named; otherwise only the folder name keeps "TBD" |
| Does a new date invalidate the last review? | The reviewed inputs are the design folders 00 to 07 without status pages, and the authored text of an agenda that a finding names. The manifest counts only with project, governance and capabilities | Possible after the last review; a shown summary is refused and shown again |
| How does the date get to the PC? | A handoff leaves out the manifest. `meeting.json` in the pack is part of it | Take the values from there |
| Which list of findings is current? | `render handoff` writes the open blocking and major findings, conflicts, and deferred or accepted findings into the agenda, and `check_handoff` refuses a stale block | Remove the authored table |
| Can the ID checks still pass? | They look for the IDs anywhere on the agenda, so the generated part is enough | No change to the checks |
| Does a working copy need the check before the review? | The last review runs the same check itself, before it is counted | Text only |
| Which questions are "without any answer"? | Not marked `unknown-verify` or `deferred`, and without a proposed answer | Sort by that |
| What does Skip do? | It keeps the question open for verification. For a gate it approves nothing | An empty return can count as Skip without risk |

**Limits**: What Cowork returns after its own Skip button, and whether the
model follows the texts, can only be seen live.
