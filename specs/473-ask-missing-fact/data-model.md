# Data model: Missing facts and the finding card

No field, register or file is added. No saved project needs a conversion.

| Stored data | Change |
| --- | --- |
| `recommendation.conditions[]` | Existing, same meaning. A new decision needs each ID here in `routes[].when` of another option. A condition in words has the form "{fact} ({role} can know it)"; stored ones in another form stay valid |
| `recommendation.routes[]` | Existing `{when, option}`. The text shows the route to the other option next to the missing fact |
| `selection.facts[]` | Unchanged, also in wording. Only the display leaves out the question |
| `blockedBy`, `blocks` | Unchanged. They no longer make a decision provisional; they are checks before the acceptance, unless the question is also a condition |
| `questions.json`: `askedInCycle`, `answerEvents`, `status` | Read only. A question that was asked or skipped isn't asked again, unless its file answer no longer counts, as today |
| `options[].code` on a finding card | New value `resolved`. The card of a finding that the last review no longer raises has `resolved`, `fix-now`, `defer`; every other finding card `fix-now`, `accept-risk`, `defer`, as today. Set when the card is bound to the review |
| `technicalRound`, `askedBecause` of a question | Unchanged. They alone say that a question was properly asked in a round |
| `clarification` of a cycle | Unchanged. A stop `no-blocking-questions` doesn't count while a deciding question was never asked, and moves to `clarificationHistory` when one is asked or the round continues |

**States of a technology decision**

| State | Condition |
| --- | --- |
| Provisional | A fact is missing that can lead to another option, a deciding fact no longer counts, or the recommendation is conditional |
| Decided, not accepted | Nothing is missing. Open questions of the decision and its record are checks before the acceptance |
| In force | A named person, or a test agent in a test project, accepted the record |

Integrity: The code of the finding card is part of its digest, as today. A
finding is closed only with an answer that belongs to the current card, review
and finding.

Transition: No migration. Stored decisions keep their conditions, facts, wording
and digests. A finding card that is still open gets its answers when it's shown;
an answered one stays valid with its earlier answers and phrase. A cycle is
finished with the package it was started with, as before.

Expected state in the example projects: `waitsFor` in the check
`technology-decisions` of `expected.json` names, per decision, words that occur
only in the answer that it waits for, and `conditionMatches` a pattern for the
question. It's test data, not part of a project.
