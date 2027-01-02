# Contract: Command line changes

| Command | Change | Compatible |
| --- | --- | --- |
| `upload prepare --folder DIR [--pc-path PATH --user NAME] [--helper-path PATH]` | New. Writes `transfer-files.json`; returns `fileCount`, `files`, `pcCommands`, `next` | Yes: new |
| `upload check --folder DIR` | New. Returns `complete`, `missing`, `changed`, `unexpected`; exit 1 if not complete; writes nothing | Yes: new |
| `confirm-access --root DIR --by NAME --out FILE` | New. Asks in the terminal and writes the evidence file only after Yes | Yes: new |
| `cycle handoff` | Also writes the list and returns `fileCount`, `files` and `pcCommands` | Yes: additional fields |
| `cycle import`, `cycle stage`, `cycle preflight --draft` | Compare with the list if there is one; accept a cycle folder next to the record | Yes: a folder without a list is checked as before |
| `init` | Stores a Windows path with `%USERPROFILE%`, otherwise no PC path | Yes: the field may be empty |

`pcCommands` is an empty object without a PC path. Otherwise it has `first`
and, except for `cycle stage`, `second`, each one a complete PowerShell block.
For a cycle, `second` contains the final confirmation. It is run only after
the result of `first` was read.

A wrong path, a name or path with a double quote or a line break, a folder
that is neither a cycle nor a new project, or a session without a terminal
ends with an existing error code and changes no file. Without a terminal, the
message says that a person has to run `confirm-access` in PowerShell.

Compatibility: Existing calls, records and drafts stay valid. Pending drafts
and reviewed handoffs still require the matching build that created them.
Finish pending work with that build before upgrading, or recover the complete
idle base as described in the [operating guide](../../../cowork/architecture-workbench/docs/operating-guide.md#upgrading-and-resuming).
