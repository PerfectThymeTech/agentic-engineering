# Research: Why the deciding facts weren't asked

Sources: the log of the eighth live run (2026-12-30), the archived drafts of `claims-check`
and `bike-library`, and the helper at `cb4657be`.

| Question | Finding | Consequence |
| --- | --- | --- |
| Did the helper know the open facts, and the skill didn't look? | No. `_deciding_questions` reads what a recorded decision waits for. `claims-check` had no decision point, because a thin project only has a direction in words | The helper needs the list and what the round is about |
| Was the question about the model there? | Yes, Q-007 with `audience: customer`, status `open`, `blocks: []`. Nothing marked it as deciding | `decides` on the question |
| Was the question about the predictability of the steps there? | No | Only a comparison with a list finds it |
| What used the five slots? | Q-002 and Q-003 decide the AI platform, Q-004 the runtime. Q-005 (fixed date) and Q-006 (clerks' sign-in) decide nothing | Nothing else is eligible while a deciding fact is open |
| Why did the round end? | All five slots were used and no question for the lead was left: `no-blocking-questions` | An open fact keeps the round at Stop or Continue |
| Did the skill text ask for it? | Yes: "take the missing facts from `technology-decisions.md`, the one that separates most candidates first" | More text doesn't solve it |
| Why wasn't "no AI" said in `bike-library`? | The question (Q-014) was for the customer and never asked; `TOP-ai` has no level and no statement whether it applies | Same rule, plus one line when the topic doesn't apply |
| Why was a question offered that the cycle couldn't take? | The reviews were used up (3 of 3). `question next` doesn't look at that | `ask` is empty after the last allowed review |
| How many facts decide? | 14 codes stand under *Ruled out by*, 6 of them for the AI platform. In `claims-check` the notes give three of these six | A first round of five is enough for what is left |
| Why the false alarm? | The card about the documentation names the pages it asks for | Cards about sources ask for permission, not for a fact |
