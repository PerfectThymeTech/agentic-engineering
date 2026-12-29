# Data model: Fix the findings of the live run of 2026-12-29

No schema, field or file format changes.

| Item | Today | Change |
| --- | --- | --- |
| `project-manifest.json`, `state.nextMeeting` (`date`, `title`) | Written by `init` only | Also written by `meeting --date/--title` in an open working copy, and by the import from `meeting.json` |
| `09-Meeting-Packs/<pack>/meeting.json` (`date`, `title`, `instance`, `cycle`) | Written once | Date and title follow the manifest; instance and cycle never change |
| `cycle.json` (`nextMeetingPack`, `meetingInstance`) | Points to the pack | Unchanged |
| `questions.json` | A returned card without a choice changes nothing | It is saved as the existing Skip event |

The record gets the date only with the commit. Until then, only the private
working copy has it.
