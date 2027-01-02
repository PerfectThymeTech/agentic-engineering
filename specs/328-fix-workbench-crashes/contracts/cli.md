# Contract: Command line changes

| Command | Change | Compatible |
| --- | --- | --- |
| `route` | Accepts `--mapping-evidence FILE`, with the same meaning as elsewhere | Yes: optional |
| `question add` | Uses the `--mapping-evidence` that it already accepted | Yes |
| `cycle start`, `cycle import`, `cycle stage`, `cycle handoff` | A refused folder rename exits with code 2 and the usual JSON error instead of a raw error with code 1 | Yes: still a failure |

The error names the folder, says that nothing was started or handed off, and
says which option to change. If the earlier working copy couldn't get its name
back, it also names the folder that holds it.

If only deleting the earlier copy fails, the command succeeds. Its JSON result
on stdout is unchanged, and a note on stderr names the folder to delete.
