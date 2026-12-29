# Research: Save with one zip and one confirmation

Read and tried on commit `f050887a` with synthetic projects.

| Question | Evidence | Decision |
| --- | --- | --- |
| Can a project be created in one folder and used in another? | `init` in a temporary folder, zip, unpack, `readiness --write`, `destination --access write` and `cycle start` exit with 0 for a shared project, a synced test record and a local test record. All 31 files are identical | No new command |
| Does the project need its empty folders? | Four folders are empty after `init`: `01-Evidence/snapshots`, `04-Diagrams/rendered`, `04-Diagrams/src` and `09-Meeting-Packs`. All steps also pass without them (#413) | Keep them in the zip, but don't depend on them |
| When is a shared project ready? | `init` reports `not-ready`, because R5 and R6 need a named person. After `readiness --write` with both attested and the mapping evidence, it is `ready-with-exceptions` | This is the final confirmation for a new project |
| Can sources be registered before the zip? | `add` and `readiness --write` in the temporary copy exit with 10 for a shared project, because the mapping can't be proven there; `add` works for the two kinds of test records. With the source file and a source list in the zip, attesting R5 and R6, `add`, `readiness --write` and `cycle start` work on the PC for all three kinds, with and without empty folders | Copy the files before the zip, register the sources on the PC |
| Is the temporary path a problem? | `init` stores it in `locations.localPath`, and no code reads that field. A local test record without a web address also keeps it as its address; the later steps still pass | Pass `--sharepoint-url` whenever the final folder has a web address |
| What does Cowork ask? | One confirmation per file in the live tests. One upload of a zip needed one | One zip |
| Is one save of several files possible? | SharePoint REST batches exclude multi-file uploads, and Graph batching gives no single confirmation (`docs/platform-verification.md`) | Keep the zip until Cowork shows one confirmation for several files |
| Where does the zip fit? | `cycle handoff` already makes one folder that `cycle import` checks against its digests | Reuse it for a finished cycle |

**Limits**: Whether Cowork follows the texts can only be seen live.
