# Research: Why nobody was asked, and why "final" was unclear

Sources: the report of the live test of 2026-12-29 (sixth run), its uploaded
drafts and private copies, the texts of its cards, and the helper at `b89efe86`.

| Question | Finding | Consequence |
| --- | --- | --- |
| Why was Q-008 of `claims-check` never asked? | Not because of its depth: L3 was allowed, because the topic was at L2. It has `audience: customer`, and a round only asks questions with `audience: technical-lead`. One of five slots was still free | Design item 2: what decides is asked, whoever it's meant for |
| Did the question exist when the round ended? | The round ended by itself after four questions. The decision and Q-008 may have come after that. A stop is final today for the rest of the cycle | A round that ended by itself goes on |
| Was provisional right for the platform? | Yes. Its second route says that own hosting wins if the approved model isn't offered | Design item 1 keeps this |
| Was provisional right for the runtime of the same project? | No. It waited for Q-001 (Azure foundation), but the route to the other option doesn't depend on it. The helper had demanded a condition, because an open question was linked | Design item 1: the helper offers both ways and refuses a condition that leads nowhere |
| Was final right for the runtime of `bike-library`? | Yes. Own calculations or constant load would rule out the first candidate; no answer about the maintainer does | The example expects it to be final |
| Do linked questions keep decisions provisional, too? | Yes, every question whose `blocks` names the decision, also Q-009 about the network path | They become checks before the acceptance |
| Why is "Deciding facts" so long? | The stored wording of an answered question is question plus answer. It's part of the digest | Only the display leaves the question out |
| Where does ".;" come from? | The helper joins the skill's sentence and the linked question with "; ", also if the sentence names the same question | Design item 3 |
| What stands below "Written earlier" in `bike-library`? | "Provisional, no decision yet. The notes leave seven technology choices open …", the direction of the first conversation | Design item 4 |
| Why was "Yes, it is resolved" rejected? | The card has three fixed answers for an unresolved finding. Closing it needs the free text `Confirm resolved F-002` | Design item 5 |
| Would a stricter check of the text help the conversation? | No. Cowork left out exactly the longest part, one line with many facts | Shorter text, no new rule |
| Can the helper tell from stored routes whether a condition decides? | No. "Q-008 permits this model: A; otherwise: B" names the question only in A's route, although it decides | No reinterpretation; the check is at the moment of the decision, where the skill can correct its text |
| Which checks assume that a round only has questions for the lead? | The round summary, the live reason and the lint of the round | They go by the recorded round |
| When does the finding card know its review? | When it's shown, not when it's created | Its answers are set at that moment |
| Does #472 touch the same places? | It changes names of test agents, the upload, the review limit, `cycle discard` and `seed.json` | Kept apart; `expected.json` and `facts.md` are only changed here |
