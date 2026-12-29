# Data model: One PowerShell block per save

No schema changes and no new field in the shared project.

| Item | Today | Change |
| --- | --- | --- |
| `last-save.json` in `%LOCALAPPDATA%\ArchWorkbench\<slug>` | Doesn't exist | Status, line, full summary, warnings, error details and the digest of the list that passed. Replaced by every run |
| Private temporary folder of `cycle start` and `cycle import` | No marker until the copy is finished | A marker with record, record ID, cycle, work path and `workId` before the lock is taken |
| Private marker of the working copy | Record, cycle, `workId` and the last snapshot shown | Also `uploadSnapshot`: the snapshot of the finished import |
| `drafted.from` in `cycle.json` | `handoffDigest`, otherwise the path of the uploaded folder | Without a `handoffDigest`: the digest of the upload's list, or the path if there is no list |
| `state.lock` in the manifest | Person, time, cycle, `workId` | Unchanged. A continued run keeps the `workId` |
| `sources.json` of a new project | Moved to the private folder after it was registered | Stays until the person deletes it |
| `cycle.json`, CP8 entry | Named person and time | Unchanged |

Integrity: The final Yes counts only for the snapshot that was shown; the commit
compares it again. A lock is continued only if person, cycle, record, work path
and `workId` all match the private marker. After No, a working copy is removed
only if its snapshot is still `uploadSnapshot`. The check value finds mistakes
and old lines. It isn't a signature and proves no save.

Transition: No migration. A lock from an earlier build has no private marker
and is handled as strictly as today. The same goes for a working copy from an
earlier build whose `drafted.from` is a path or that has no `uploadSnapshot`.
Printed blocks from an earlier build keep working. Pending work is finished with the build that started it, as
today.
