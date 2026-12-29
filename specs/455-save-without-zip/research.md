# Research: Save from Cowork without a zip

Read at commit `429acadc`, in `cowork/architecture-workbench/`. The live runs
of 2026-12-29 used synthetic data.

| Question | Evidence | Decision |
| --- | --- | --- |
| How many prompts does a direct upload need? | One for 32 files in 14 folders and one for 56 files in 17 folders, with one parallel call per file. All files were equal by hash | Upload directly |
| What leads to more prompts? | A script asked once per target folder. Creating empty folders needed another prompt | Rule out both in the text; empty folders aren't uploaded |
| Which wording worked? | "Call the OneDrive upload tool directly, once per file, with all N calls in parallel in one single step. Don't call it from a script, and don't create folders first: the upload creates them.", 2 of 2 times | Use it word for word |
| What does the person see? | The prompt shows file names, not the folder. Text right before the call is folded away; the text of a question card stays visible | Name the folder in a card |
| What if somebody unchecks files? | The other files are written. After Cancel, Cowork can't tell a decline from an error. A second request for the rest needs one more prompt | Compare names and offer the rest |
| Can Cowork count? | It named wrong numbers of prompts and files | The helper returns the number of files; prompts are never counted |
| Does a new project work without the empty folders? | Yes, tested in #430 | No placeholder files |
| Does the import notice an incomplete folder? | `handoffDigest` covers all files, but the message only says that the handoff changed | Name the files from a list first |
| Can the import read `<project>/Architecture-drafts/C001`? | `resolve_draft` refuses it if the project folder isn't named like the slug. In the live runs it wasn't | Also accept the folder next to the record |
| Where can a PC path be stored? | `locations.localPath` exists, may be empty and is read by nothing. `init` in Cowork stored a `/tmp` path there | Reuse it |
| What did the first PC commands lack? | They had placeholders, no `python` and no helper path. The person asked back and got complete blocks that ran unchanged in Windows PowerShell 5.1 | The helper prints them |
| Can a block run twice? | `add` registers the same sources again; the other steps can be repeated | Move `sources.json` away after `add` |
| Does anything still need a zip? | The task's output folder syncs to the PC, and the import already accepts it | No |

**Limits**: Not tested live are binary files, more than 56 files or 700 KB, an
import from an uploaded folder, existing names at the target, and whether a
card earlier in the cycle stays visible above the prompt. The path of the
skill folder on the PC was seen on one PC.
