# Research: Show what is open, explained and saved

Read on commit `a425ecc8`. The live Cowork test of 2026-12-27 used synthetic
data; its records were only read.

| Question | Evidence | Decision |
| --- | --- | --- |
| Which dialog fields does Cowork show? | In every captured case: the question, the option names and their descriptions, never `message` | Put the context in the question ([P384a Q1](questions.md)) |
| Why is the explanation missing? | `--choice 5` refuses `--text`, so the tool never receives it and returns the same card | Require and store it |
| Why are the gaps missing at Stop or Continue? | The summary returns them beside the dialog text, not in it | Build them into the question |
| Why do pages say "not committed" after a commit? | No template contains "(computed; not committed)". The model wrote it because the orchestrator skill says "Say 'pending: not committed' until then" | Limit that rule to chat and the summary's status line, and check the pages |
| Can the commit correct the pages? | The brief is a hashed review input. The agenda and summary aren't, unless a finding cites them | Change only the summary at commit |
| Is a page problem found early enough? | `render handoff` runs the page checks and is required before the review | No new check step |
| Can a transferred answer be Explain? | No: `transfer.schema.json` allows choices 2, 3, 4 and 6 | No change to transfers |
| Why can't the agenda finding be closed? | One function accepts only `question-sheet.md` of the current pack | Accept `agenda.md` of the same pack too |
| Why do options stay behind? | Options are added first, and only the decision point is checked | Use the same check for both |

**Limits**: Cowork's own prompts can't be changed. How Cowork lays out a longer
question can only be seen live.
