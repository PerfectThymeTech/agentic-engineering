# Contract: Command line changes

| Command | Change | Compatible |
| --- | --- | --- |
| `save --root DIR --by NAME [--cycle C###]` | New. Checks, asks and saves a new project or an uploaded cycle | Yes: new |
| `upload prepare`, `cycle handoff` | `pcCommands` has the key `save` instead of `first` and `second`; also return `savedLine` | Yes for people; only the skills read these keys, and they come with the same build |
| `cycle start`, `cycle import` | Continue an own interrupted run on the same PC instead of refusing the lock | Yes: only a refusal goes away |
| `add`, `readiness`, `lint`, `confirm-access`, `upload check`, `cycle summary`, `cycle commit`, `cycle discard`, `lock release` | None | Yes: same output and exit codes |

`save` prints text on standard output. The last line is the line for Cowork:

```text
C001 saved, 54 files, check 7f3a9c
Project saved, 31 files, check 04be51
C001 not saved: 1 blocking finding is open (F-003). Correct the cycle in Cowork.
```

| Exit code | Meaning |
| --- | --- |
| 0 | Saved, or already saved earlier |
| 10 | The person answered No, or there is no terminal. Nothing was saved |
| 1 to 5 | As in the single command that stopped; 5 is an interrupted write |

Files that haven't arrived yet end with 1 and without a line for Cowork.

Compatibility: Existing calls, records, uploads and working copies stay valid.
A block that was printed by an earlier build uses single commands that don't
change. The steps for people are in the
[operating guide](../../../cowork/architecture-workbench/docs/operating-guide.md).
