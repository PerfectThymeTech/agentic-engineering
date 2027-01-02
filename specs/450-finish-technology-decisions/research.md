# Research: Why decisions stayed provisional

Sources: the report of the live test of 2026-12-29 and its conversation texts,
and the helper at `429acadc`.

| Question | Finding | Consequence |
| --- | --- | --- |
| Why didn't the note count in `service-desk`? | `answered` accepts only `status: answered` with a named person. Evidence never closes a question, so the decision kept waiting for Q-001 and Q-002 although EVD items had both facts | Design item 1 |
| Why did the same kind of note count in `bike-library`? | There the skill linked only one other question to the decisions. The facts were used from evidence, and the open questions about them weren't linked | Items 1 and 4 |
| Why was `handbook-helper` provisional with "no customer fact" missing? | 2.8 evidence items per core topic. Below 3, decision points are refused | Item 3 |
| Why had `claims-check` no decision point? | It wasn't thin any more, but a first decision point needs all core topics at L2, and sign-in was at L0 | Item 3 |
| Why didn't the tests find this? | The prepared example projects have every core topic at L2 and 3.1 to 4.1 facts per topic. I checked this by running all four | Item 7 |
| Why did the text name other missing facts than the conditions? | The skill writes *Missing* as free text; `blockedBy` is a separate field. Nothing compares them | Item 4 |
| Why did the brief say "No decision points or ADRs yet"? | Sections 4 and 9 are written by the skills. Only the part at the top is generated, and only by `render handoff` | Item 5 |
| Why is one open decision called CP6 and CP1? | The status page lists every major finding under "CP6", also when only a source approval (CP1) is waiting. CP6 is for blocking findings | Item 5 |
| Can an approval for documentation live in the settings? | No. The check before a save refuses changed settings inside a cycle | Item 6 |
| Can an answer of a test project reach a real one? | A draft is refused when the test mark differs, and an answer set when its record ID differs. Nothing checks the names themselves, also not in JSON input | Item 2 |
| What else does a decision point in a thin project trigger? | It freezes the saved assessment, skips `candidate-design`, and with a must requirement and a quality scenario it raises the maturity to M2. That demands four architecture views, which a thin project may not have | Item 3 |
| What happens to an accepted decision when its fact changes? | The check before a save refuses an accepted record with an unresolved question. Without a rule for this, a new contradiction couldn't be saved at all | Item 1 |
