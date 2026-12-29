# Data model: Save with one zip

No register, schema, manifest field or file format changes.

| Item | Content | Status |
| --- | --- | --- |
| Zip of a new project | The complete `Architecture` folder that `init` created | A transfer until `readiness --write` succeeds on the PC |
| Zip of a cycle | The folder that `cycle handoff` created, or an unverified draft | A transfer until `cycle commit` succeeds on the PC |

Neither zip is part of the record. After the save, the person can delete it.
