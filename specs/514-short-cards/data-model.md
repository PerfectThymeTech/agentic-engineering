# Data model: Where the two lines come from

Nothing is stored in addition, so there is no transition. Every part is read from the record.

| Part | Source |
| --- | --- |
| New: answers | Questions whose last entry in `answerEvents` has this cycle and whose answer counts (`answered`). No checkpoint, no proposal |
| New: sources | `includedBy.cycle` |
| New: experiments, demos | `approvals` of the cycle with CP4 or CP7 and the item in `refs`, or `createdCycle` |
| New: switched on | What #527 stores in the cycle about experiments and demos for this project |
| New: decisions | An entry of this cycle in `history` of the decision point or of its record, in the words of `_decision_state` |
| Open: contradictions | `_open_conflicts` |
| Open: technologies | `_undecided`, plus technology decisions without a choice or with a provisional one, each technology once |
| Open: rules | Other decision points without a choice |
| Open: questions | `_open_information`, without the questions of a named contradiction. At the end of a round in two numbers: those that wait for the lead, and the others |
| Continue | Deciding questions, facts without a question, and the lead's open questions that are allowed now, each once. None after the last allowed review |

Integrity: an entry that doesn't count any more (an outdated file answer, a withdrawn
source) isn't counted. The lines never depend on the clock, the machine or a path.
