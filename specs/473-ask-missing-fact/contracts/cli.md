# Contract: Command line changes

No command or argument is added.

| Command | Change |
| --- | --- |
| `question next`, `question budget` | In a round, open questions that a provisional technology decision waits for come first, whatever audience and depth they have. A round that ended by itself goes on when one appears later |
| `question card --mark-asked` | Accepts these questions |
| `question stop --reason no-blocking-questions` | Refused while one of them was never asked |
| `option select` | The result has `ask`: the missing questions that nobody was asked yet. Refuses a condition that no route to another option names, a condition in words that doesn't say who can know the fact, a linked open question that is neither a condition nor named after `Check before acceptance:`, and an open condition repeated in the reason |
| `option text`, and every page with a decision | New form of the lists (see the example) |
| `question continue` | Also possible after a round that ended by itself, if such a question appeared later |
| `cycle preflight`, last review, `cycle summary` and every save | Refused while a question that a provisional decision waits for was never asked, unless the person stopped the questions or the limit of a first conversation is used up |
| `adr accept` | As today: waits for missing facts and for every open question of the decision and its record |
| `question card --mark-asked` for a finding | Sets the answers for the current review: `resolved`, `fix-now`, `defer` if it no longer raises the finding, otherwise as today |
| `question answer` on that card | "Yes", "It's resolved" and similar words in free text count as `resolved` |
| `finding dispose --disposition resolved` | Needs that answer. The phrase `Confirm resolved F-###` is still accepted, but no skill asks for it |
| `render current-status` | One line per decision with technology and state |

Compatibility: Existing calls keep their meaning; `option select` refuses four
cases that it accepted or demanded before. Stored decisions, facts, answers and
digests stay valid, and none changes its state by the update, except that a
question that is only linked no longer makes a decision provisional. A cycle is finished with the package it was started with, as
before.

Example with the facts of the live test (`claims-check`):

```text
Provisional: Microsoft Foundry

Why: Checking a claim needs judgement with open steps and Proseware's own calculation rules, and six own developers can maintain it.

Deciding facts:
- It must judge text and photos; it only prepares the proposal and a clerk decides (Q-002)
- The steps are open: what has to be checked next depends on the damage. (EVD-017)
- Proseware has its own calculation rules for the proposal. (EVD-018)
- Six own developers will look after the solution. They also run the portal. (EVD-019)

Missing:
- Which AI model did the supervisor approve, and for which region? (Security / compliance officer can know it; Q-008) Own model hosting on Azure wins if: the approved model is not offered in Microsoft Foundry in that region.

This would change it: a source that says the steps follow a fixed order would reopen Copilot Studio.

You can object at any time.
```

Example of the status page:

```text
## Decisions

- AI platform for checking claims: Microsoft Foundry (provisional; DP-001)
- Runtime for the checking logic: Azure Functions (not accepted yet; DP-002)
```
