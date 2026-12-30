# Contract: command line

| Command | Change | Compatible |
| --- | --- | --- |
| Every command with `--by`, `--user` or `--confirmed-by`, except `cycle reconcile` | In a test project the value is replaced by "Test agent" | Yes: same arguments |
| `question answer --response-source human` | Recorded as `scripted` in a test project | Yes |
| `add SRC` | `next` says what is repeated if the open cycle was already reviewed | Yes: additional text |
| `cycle handoff`, `upload prepare` | `next` contains the upload rule with the number of files | Yes: other text in the same field |
| `review write` | Allows further reviews after a newly approved source | Yes |
| `cycle discard` | `note` says what happened; releases the person's own lock without a working copy | Yes: same fields |
| `save` | Replaces an unchanged copy of an earlier upload of the same cycle | Yes |

Compatibility: Existing projects stay valid. An earlier build refuses a cycle
with more than three reviews; a cycle is saved with the build that wrote it, as
today.
