# Data model: Facts, missing facts and approvals

All changes are optional additions. No new file or register, no conversion.

| Field | Meaning |
| --- | --- |
| `answer.evidence`, `answerEvents[].evidence` on a question | New. The evidence that answers it. Only with `responseSource: file`. Both are equal; `at` is the time of recording, and the date of the source stays with the evidence |
| `facts[]` on a decision point | New. IDs of the questions, evidence and requirements that decide a technology. At least one for a new technology decision |
| `selection.facts[]` | New. `{ref, text}` for each of them, with the wording at the time of the decision |
| `early` on a decision point | New. `true` when a technology was decided before the full design began. Set by the helper only, never changed |
| `answerEvents[].responseSource` | New value `file`. `scripted` now answers the question, but only in a test project |
| `scope` on a CP1 approval | New. `official-docs`: the approval covers the fixed list of sites instead of `refs` |
| `responseSource` on a CP6 approval | New value `scripted`, only in a test project |
| `recommendation.conditions[]` | Existing. The ID of a question, or of the research entry with the conclusion `unresolved` for a product fact without which another option would win. Words only if no page could be read |
| `selection.reason` | Existing. For new decisions only *Why*, *This would change it* and optionally *Check before acceptance*; the helper writes the other parts when it's shown |

**States of a decision** (unchanged names)

| State | Condition |
| --- | --- |
| Provisional | A question that is linked to the decision is open, a deciding fact no longer counts, or the recommendation has a condition |
| Decided, not accepted | Nothing is missing, status `proposed`. Its record can still have open questions, which are listed under *Check before acceptance* |
| Effective | A named person, or a test agent in a test project, accepted the record |

Integrity: An answer from a file loses its effect when its evidence is replaced
or in conflict; the entry itself stays. An accepted record keeps an answer that was
there at its acceptance. `selection.facts` is part of the decision's digest. Answers, approvals and objections stay
append-only. The record of a real project has no name that begins with "Test
agent".

Transition: Projects of earlier builds stay valid. Scripted suggestions keep
their status `unknown-verify`, and decisions without `facts` keep their text. An
earlier build doesn't know `file` and refuses the record, so a project must not go back to an older package, as after #425.
