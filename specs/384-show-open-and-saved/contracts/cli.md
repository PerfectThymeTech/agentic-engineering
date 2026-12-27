# Contract: Command line changes

| Command | Change |
| --- | --- |
| `question card --format native` | `question` holds the title and one line per point; `header` stays the title alone. The other fields stay |
| `question card` in the other formats | Shows the explanation, if there is one |
| `question answer --choice 5` | Needs `--text` with the explanation; without it, exit code 2 and no change. The returned `card` contains the explanation |
| `question answer` with choices 1 to 4 | Still refuses `--text` |
| `question summary` | `decision` gets `header`, `message` and `descriptions`, and its `question` names the open points. `options` stays `["Stop", "Continue"]`. `saveStatus` is a full phrase that starts with "pending:" |
| `render handoff`, `cycle preflight` | Report a save status or a CP8 request on a page as a problem |
| `add OPT` | Refused with the same message as its decision point would be |
| `add DP`, `add OPT` in a draft | The refusal names the fields in `cycle.json` |
| `review outcome --no-longer-detected F-###=<path>` | Also accepts the agenda of the current pack |

Compatibility: The tool and the skills that call it are in one package, and all calls in the skills change with it. The only stricter calls are Explain without text and a page or option that would have failed later. A pending cycle of another build is refused as today.
