# Data model: Deciding facts of a round

| Stored data | Change |
| --- | --- |
| `questions.json`: `decides` | New, optional: one code such as `QB-AI-12` |
| `options.json`: `technology` of a decision point | New, optional: one of the four technologies, or `other` |
| `cycle.json`: `technicalRounds.decisions` | New: the technologies that the round is about, empty for none. Saved cycles may lack it |
| `cycle.json`: `technicalRounds.known` | New, optional: code to the ID of the statement, answer or requirement that gives the fact |
| Everything else | Unchanged |

**States of a deciding fact**, the first one that fits. Its questions are those with its code,
each followed to its last follow-up.

| State | Condition |
| --- | --- |
| Open | One of its questions was never asked in the sense of #473: a handed-over one counts as asked, an outdated file answer and an open one of an earlier cycle don't |
| Open, without a question | It has no question, and `known` names nothing that still counts |
| Asked | One of its questions has no answer that counts |
| Known | Everything else |

Asked and open facts are named as missing. Only an open one keeps the round going.

Integrity: `known` takes only an item that counts as a fact (#450). If that item no longer
counts, the fact is open again.

Transition: No migration. A question without `decides`, a decision without `technology` and a
saved round without `decisions` are valid and aren't checked. An earlier package ignores the fields.

The check `deciding-facts` in `expected.json` names technologies. It's test data, not part
of a project.
