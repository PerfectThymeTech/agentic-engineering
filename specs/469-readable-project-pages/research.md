# Research: Where the pages contradicted each other

Sources: the report of the live test of 2026-12-29 (fifth run), its private copy
of cycle C001, the texts of its cards, and the helper at `73c2a18a`.

| Question | Finding | Consequence |
| --- | --- | --- |
| Where do the contradictions stand? | In the agenda, the cycle summary, the question sheet and the context summary, always in the part written by hand. The generated part of the same page was right | Design item 2: remove these parts |
| Why didn't the last review correct them? | They got old after it: findings are settled after the review, and reviewed text must not change then | A check alone can't solve this |
| What does the written part of these pages add? | The question sheet and the summary add nothing that isn't in the registers. The agenda adds goal, people, minutes and next steps | The agenda keeps a written part |
| Why was there no summary before the upload? | `question summary` returns a card only when the round is full. A round that ends by itself returns none, and the skill goes on "without another prompt" | Design item 1 |
| Can the summary be the same in Cowork and on the PC? | Yes. Contradictions, questions, decisions, requirements and the next meeting are in files that the import takes over. The date of today and paths have to stay out | FR-003 |
| Why "TBD" in the backlog? | `render_backlog` reads only the question's own date, which the skill sets to "TBD" while the date is unknown | Design item 2 |
| Why was the readiness note old? | The result of the checks is stored once, during onboarding. The status page evaluates them again and is right | The commit refreshes them |
| Can the helper find a wrong citation? | For product names, yes. Tried on the brief of the live test: one hit, the sentence about Dataverse, and no false one. The word isn't in any evidence item | Design item 3 |
| Where did four findings "by a slip" come from? | `CV-01` reports each mandatory requirement without a component or decision record, also in a first conversation in which nobody has designed a solution. The reviewer wanted to exclude them and couldn't take them back | Design item 4, Q2 |
| Does new wording break known findings? | No. A finding is recognized by check, affected items and evidence, not by its text | Design item 4 |
| What else reads the text of a finding? | The binding of a CP6 decision. A new wording would make that decision invalid | Findings with a decision keep their wording |
| Can a page be written without Python? | Yes, in a manual draft. The import demands the pages and doesn't write them. Text between the two marks is replaced by the first refresh on the PC | Design item 2 |
| Which low findings are already solved or belong elsewhere? | Major findings are no longer called CP6 and have their own heading on the status page (#450). The message about two prompts and the private folder on the PC belong to #468 | Not part of this change |
