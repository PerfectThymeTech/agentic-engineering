# Research: One prompt per upload, test agent only, and a cycle that goes on

Read at commit `5c3888ee`, in `cowork/architecture-workbench/`. The live run of
2026-12-29 used synthetic data.

| Question | Evidence | Decision |
| --- | --- | --- |
| Where did the real name come from? | The example projects list a real person as owner. In one of four projects Cowork used it for the start, the approvals and the PC block | Replace it in the examples, and let the helper write the name |
| Which commands name an acting person? | `--by`, `--user` and `--confirmed-by`, plus `init` and `by` in rows for `add` and `update` | One replacement after reading the arguments, and three special cases |
| Does the approval check still fit? | `_source_permission` compares `includedBy.by` with the approval's `by` | Both become "Test agent" |
| Does a scripted answer count less than one by a person? | CP6 accepts both; in a real project only `human` | No change of rules |
| Why is a rule for the upload not enough? | It is read at the start. After a reminder directly before the upload, one prompt came for 51 files | Put it into the result that is read directly before |
| Why does a new note need a new cycle? | `write_review` refuses a fourth review, and the handoff refuses changes after the last one | Let the limit rise with an approved source |
| Is the time of the approval reliable? | `_source_permission` requires `includedBy.at` between the approval and now, in the current cycle | Use it; ignore times in the future |
| Do sources of earlier cycles raise the limit? | They are older than every review of this cycle, so no review counts | No filter needed |
| Do statements in the chat raise it? | Their source is created by the helper without `includedBy` | No |
| Why was the documentation approved again and the count wrong? | Both are read from the cycle's own files, and the discarded cycle was gone | Nothing to carry over once the cycle goes on |
| Can `save` tell an unchanged older copy? | `_drop_copy` compares the copy with the snapshot of its import | Reuse it |
| What does `cycle discard` do without a copy? | It returns a fixed note and keeps the lock, because the lock's `workId` can't be compared | Compare person and state of the lock instead |
| Can the test note be added after the review? | The review takes fingerprints of all pages in `00-` to `07-` and of its report | Add it before |

**Limits**: Whether Cowork follows the text in the result, and whether it tells
the person what a new source repeats, only a live test can show.
