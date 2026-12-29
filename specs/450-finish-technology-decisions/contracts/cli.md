# Contract: Command line changes

| Command | Change |
| --- | --- |
| `question answer --id Q --choice N --evidence EVD` | New. Records an answer from a file. Author, date and statement come from the evidence, so `--by`, `--text` and `--response-source` are refused. For choice 6 the answer is the statement. Refused for checkpoint cards, for a card that is pending, and for evidence that is public documentation, inferred, outdated or in an open conflict |
| `question answer --response-source scripted` | In a test project the response now answers the question or card. It is stored as `Test agent` or `Test agent for <name>`. Refused in a real project, as today |
| `lint`, and so every save | Outside a test project, a name that begins with "Test agent" is a problem. `cycle commit --confirmed-by` refuses it, too |
| `approve --checkpoint CP1 --official-docs --decision include\|exclude --by "<name>"` | New. Without `--ref`. Also with `--basis explicit-request --quote` |
| `add --prefix SRC` | A `web-public` page on the list is included at once when the approval exists. Otherwise as today |
| `add --prefix DP` | `options` also accepts the three options as objects and creates them with the decision point, all or nothing. A technology needs `facts` with at least one ID that counts; then a thin project is no obstacle when nothing is missing. The helper marks such a decision point as `early` |
| `option select --reason "<why, what would change it, what to check before acceptance>" [--fact ID ...]` | Refuses a text with its own first line, *Deciding facts* or *Missing* part, and a fact that doesn't count. `--fact` replaces the list of deciding facts. Links question IDs in the conditions. Asks for a new decision when the wording of a deciding fact has changed. Writes sections 4 and 9 of the brief. The result has `text`, the decision text to show |
| `option text [--dp DP]` | New, read-only. Prints the text of one or all decisions |
| `question answer` | The result lists under `decideAgain` the technology decisions that now miss nothing |
| `review checks` | New finding `DQ-08` (major, `UNSUPPORTED_RECOMMENDATION`): nothing is missing, but the decision is still provisional |
| `render current-status` | Names CP6 only for a blocking finding or an open CP6 card, and CP1 for sources that wait |

Compatibility: Existing calls keep their meaning, with two exceptions that the
issue asks for: a scripted response in a test project answers instead of
suggesting, and `option select --reason` no longer takes the parts that the
helper writes. Decisions that are already recorded need no change.

Example:

```text
python scripts/workbench.py question answer --root WORK --id Q-002 --choice 2 --evidence EVD-026
python scripts/workbench.py option select --root WORK --dp DP-001 --option OPT-001 --fact Q-002 --fact EVD-025 --reason "Why: ... This would change it: ..."
python scripts/workbench.py option text --root WORK
```
