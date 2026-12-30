# Data model: One prompt per upload, test agent only, and a cycle that goes on

No new field.

| Item | Today | Change |
| --- | --- | --- |
| `startedBy`, `lockHolder`, `approvals[].by`, answers, `includedBy.by`, `approval.by`, `lock.heldBy` in a test project | The name that a command gives | Always "Test agent" |
| `responseSource` in a test project | As given | `scripted` instead of `human`; `delegated` stays |
| Owner, deciders, reviewers, `speakerOrAuthor`, objections | Names of the project and its notes | Unchanged |
| Number of a review in `cycle`, `finding`, `question` and `result-envelope` | 0 or 1 to 3 | No maximum |
| Limit of reviews | Fixed at 3 | Computed: reviews before the newest approved source + 3 |
| Test note on Markdown pages | On some generated pages | On every page except copies of sources and pages of earlier cycles |
| `state.lock` | Stays after `cycle discard` without a copy | Released if it belongs to the same person and no save was interrupted while writing |

Integrity: Reviews keep consecutive numbers and their archive, and the rule that
a count is never reset stays. The note is written before a review takes its
fingerprints. An older copy is removed only if it is identical to its import.
In a real project no name is replaced.

Transition: No migration. Old entries of a test project keep their names, and a
lock under another name counts as another person's (`--take-over` or
`lock release --force`, as today).
