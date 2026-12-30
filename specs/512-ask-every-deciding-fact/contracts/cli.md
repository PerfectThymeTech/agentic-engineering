# Contract: Command line changes

No command is added.

| Command | Change |
| --- | --- |
| `question start` | New `--decision` (repeatable: `AI platform`, `Runtime`, `Data store`, `Integration`, or `none`), required. New `--known CODE=ID` (repeatable): a deciding fact that a source or an answer already gives. The result has `factsWithoutQuestion` |
| `question add` | Optional field `decides`: one code of a deciding fact |
| `add --prefix DP` | Optional field `technology`: `AI platform`, `Runtime`, `Data store`, `Integration` or `other`. Required for a technology decision while a round is about a technology |
| `question next`, `question budget` | Deciding questions come first and alone. New `factsWithoutQuestion`: code and words of each fact that is neither known nor has a question. After the last allowed review, `ask` is empty |
| `question stop --reason no-blocking-questions` | Refused while a deciding fact is open |
| `cycle preflight`, last review, `cycle summary` and every save | Refused while a deciding fact of the round is open, unless the person stopped, and for a round that doesn't state its technologies |
| `question summary`, `question summary --upload-to`, `option text`, `render handoff` | Name each technology of the round without a final decision, its missing facts and who can know them, or that the solution uses no AI and why |

Compatibility: `question start` needs one more argument; its only callers are the skills
in the same package. Stored questions, decisions and cycles without the new fields stay
valid and aren't checked. A cycle is finished with the package it was started with, as before.

Example for section 4 of the brief and `option text` (`claims-check`, person stopped):

```text
Not decided yet: AI platform

Missing:
- Which AI model did the supervisor approve, and for which region? (Security / compliance officer can know it; Q-007)
- How predictable the steps are (Product owner can know it; nobody was asked)

Not decided yet: Runtime

Missing:
- Does Proseware already have a prepared Azure foundation? (Technical lead can know it; Q-004)
```

Example on a card: `Not decided yet: AI platform (approved AI model: Security / compliance officer, Q-007; how predictable the steps are: Product owner, nobody was asked)`

Example without AI: `No AI: fixed rules are enough (Q-014).`
