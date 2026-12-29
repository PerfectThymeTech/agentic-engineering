# Data model: Save with one zip

No register, schema, manifest field or file format changes.

| Item | Content | Status |
| --- | --- | --- |
| Zip of a new project | The complete `Architecture` folder after onboarding step 8, with the copied source files, and `sources.json` with the sources to register | A transfer until `readiness --write` succeeds on the PC |
| Zip of a cycle | The folder that `cycle handoff` created, or an unverified draft | A transfer until `cycle commit` succeeds on the PC |

Neither zip is part of the record, and neither is `sources.json`. After the final
confirmation, the person can delete them.
