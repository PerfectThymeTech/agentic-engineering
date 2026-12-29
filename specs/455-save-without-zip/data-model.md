# Data model: Save from Cowork without a zip

No schema changes.

| Item | Today | Change |
| --- | --- | --- |
| `transfer-files.json` in an uploaded folder | Doesn't exist | `{"files": {"<relative path>": "<SHA-256>"}}` for every other file. Never part of the record |
| `project-manifest.json`, `locations.localPath` | Full path at `init`, also from a temporary folder | Path of `Architecture` on a Windows PC with `%USERPROFILE%` for the profile, or `null`. Set by `init` on Windows, `upload prepare --pc-path` for a new project, and the import on Windows |
| `cycle.json`, `handoffDigest` | Covers all files of a reviewed handoff | Unchanged; the list isn't covered |
| Mapping evidence file | Written by hand | Same fields, written by `confirm-access` in the private folder |
| `sources.json` of a new project | Stays in the project folder until the person deletes it | Moved to the private folder after it was registered |

Integrity: The list names every uploaded file, so a missing, changed or additional file is found before the import writes anything. A reviewed handoff is bound by `handoffDigest` as before; whoever changes both a file and the list is still refused there. Listed paths that leave the folder are refused. The list isn't a signature and doesn't replace the person's summary and confirmation.

Transition: No migration. An existing `localPath` stays until the next import on a Windows PC replaces it with the real folder. A folder without a list is checked as before. A project folder with a zip that was already uploaded can be finished with the instructions that came with it.

Uploaded files stay until the person deletes them: `Architecture-drafts/<cycle>`
for a cycle, `transfer-files.json` for a new project.
