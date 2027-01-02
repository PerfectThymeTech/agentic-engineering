# Data model: What the summary and the pages read

No field, register or file is added. No saved project needs a conversion.

| Stored data | Use in this change |
| --- | --- |
| `conflicts.json`: `evidence`, `question`, `status` | Contradictions with both statements, and who can settle them (the role of the question) |
| `questions.json`: `verifyWith.stakeholderRole`, `verifyWith.targetMeeting`, `answerEvents` | Who can know the answer. The question's own date wins over the project's next meeting. A skipped question is one whose last event is a skip |
| `options.json`, `decisions.json` | Decisions with their state |
| `drivers.json`: `priority: must` | Mandatory requirements |
| `project-manifest.json`: `state.nextMeeting` | The one place for date and title of the next meeting |
| `project-manifest.json`: `onboarding.readinessChecks`, `state.readiness` | Existing. Now refreshed together by each commit, not only written during onboarding |
| `cycle.json`: `inputs.newSources` | Existing. Filled by the commit with the sources whose `createdCycle` is this cycle |
| `cycle.json`: `approvals` | Shown in the generated cycle summary |
| `findings.json`: `description`, `consequence`, `suggestedQuestion` | New wording. Refreshed when the same check raises a known finding again that nobody has decided about. `checkId`, `affectedArtifacts` and `evidence` still identify it |

**Generated files** (written from the registers, never by a skill)

| File | Written by | Input of the review |
| --- | --- | --- |
| `START-HERE.md`, `current-status.md` | Commit, `render all` | No, as today |
| `verification-backlog.md` | `render handoff`, commit | No, as today |
| `context-summary.md` | `render handoff`, commit | No; until now yes, because a skill wrote it |
| `cycle-summary.md`, `question-sheet.md` | `render handoff`; the commit changes the status of the summary | As today |

Integrity: A finding keeps its ID, decision and history when its wording changes.
The own text of a person in a marked page stays unchanged. `context-summary.md`
has no marks: it's written anew each time, like the backlog.
