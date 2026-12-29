# Research: One PowerShell block per save

Read at commit `73c2a18a`, in `cowork/architecture-workbench/`. The live run of
2026-12-29 used synthetic data.

| Question | Evidence | Decision |
| --- | --- | --- |
| How much does the person do today? | Four blocks and four copied results for a new project and one cycle; the import prints several hundred lines of JSON | One command that prints text |
| Does a question in the terminal work? | `confirm-access` asks there and refuses without a terminal. It worked in the live run | Same way for the final confirmation |
| Why did the same block fail after an interruption? | `_stage` takes the lock before it copies. The new run gets a new `workId`, and `_acquire_lock` refuses a lock of the same person with another one | Keep the `workId` in a private marker and use it again |
| Can the shared lock tell which PC holds it? | It has person, time, cycle and `workId`, no computer | The marker beside the working copy is the proof |
| Can two runs on one PC meet? | Import, start and commit hold a mutex on the PC for the record and the working copy | No further check |
| Can a new run recognize its own earlier import? | The import writes `drafted.from` into `cycle.json`: the `handoffDigest` or, without one, the folder's path | Compare it; use the digest of the list instead of the path |
| Can `save` tell that a cycle is already saved? | The commit keeps `drafted.from` in the record. The import refuses a cycle that is already there | Compare before the import |
| Can `save` tell that a working copy contains only the upload? | `_snapshot` covers every file except the private marker and the `commit` entry. Resume by the same person and the summary change only the marker | Store the snapshot after the import and compare it after No |
| Can the summary be shown again? | `_summarize_cycle` sets the snapshot each time, and the commit accepts only the last one shown | Yes, no change |
| What happens if writing was interrupted? | `commit_cycle` finishes only the confirmed snapshot with the same confirmer | Call it again without a new question |
| Why are there two readiness runs for a new project? | R5 and R6 have to be recorded before sources can be registered, and the first run ends with an error because R9 is still open | One run in Python that evaluates the result only at the end |
| Can `save` run twice for a new project? | `add` registers the same rows again, and the upload check fails once readiness has changed files | Compare rows; remember the digest of the list that passed |
| Do Cowork and the PC have the same list? | Yes: 72 of 72 files were identical after the upload | Compute the check value from it on both sides |
| Does a path that is added later change the list? | For a new project, `upload prepare --pc-path` writes `locations.localPath` into the manifest | Leave the manifest out of the check value |
| Is the publication folder removed after a commit? | Yes, `_write_commit` deletes it. It stays only after an interruption or a failed refresh, which gives a warning | Clean up only after a commit without a warning |

**Limits**: Not tested live are the final question in a real PowerShell window,
how the summary looks there with a long text, and whether Cowork compares the
line exactly. The run with an interruption covered only a window that was
closed after the lock was taken.
