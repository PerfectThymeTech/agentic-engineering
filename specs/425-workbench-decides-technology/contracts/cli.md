# Contract: Command line changes

| Command | Change |
| --- | --- |
| `option select --dp --option --by "<name>"` | Unchanged: a person's selection with an answered CP3 card |
| `option select --dp --option --reason "<text>"` | New form without `--by`: the Workbench decides. The option must be the recommended one. Open facts are allowed only with a conditional recommendation. Records no approval |
| `... --objection "<words>" --objection-by "<name>"` | Added to the form with `--reason`: records the objection with its outcome. The option may stay the same |
| `question add` with `purpose: CP3` | Refused when an option names a technology of the shared list or whether to use AI. The message names `option select --reason` |
| `question add` for an information question | Returns a warning when the title or an answer names a technology of the shared list or asks whether to use AI: allowed only to ask for a fact |
| `question follow-up --id OLD --follow-up NEW` | Also hands over a question without an answer, for example to the customer question for the same fact. The decision then waits for the new one |
| `adr accept` | Refuses a provisional decision and names what is open |
| `render handoff` | Shows who decided, the reason, "Provisional" with the open facts, and the last objection |

Combining `--by` with `--reason` or an objection stops with exit code 2 and no
change, as does `--objection` without a name.

Example of a decision that stays after an objection:

```text
python scripts/workbench.py option select --root WORK --dp DP-002 --option OPT-005 --reason "Copilot Studio: ..." --objection "We already pay for another tool" --objection-by "Jane Doe"
```

Compatibility: Existing calls keep their meaning. The only stricter case is a new CP3 card about a technology, and the skills that create it change in the same package. Cards that are already answered stay valid.
