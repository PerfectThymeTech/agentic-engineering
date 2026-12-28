# Data model: Explanation of a question

| Field | Where | Meaning |
| --- | --- | --- |
| `explanation` | Question, optional text | The latest explanation that the person got after **Explain** |

A later explanation replaces the text. `explainCount` and the history keep
counting as today. The field stays with the answered question.

Integrity: The tool compares the pending card with its stored digest before it saves the explanation, and then stores the digest of the new card. The digest of the choices doesn't include the explanation, so an approval still refers to the same choices. A refused call writes nothing.

Transition: No migration. A question without the field is valid and shows no explanation line. A cycle that was started with another build is refused, as today. An idle record never contains a pending card, so no stored card digest changes with the build. An earlier build ignores the field.

The brief, agenda, question sheet and slides keep their format. The summary of
a committed cycle has one more line with the CP8 confirmation.
