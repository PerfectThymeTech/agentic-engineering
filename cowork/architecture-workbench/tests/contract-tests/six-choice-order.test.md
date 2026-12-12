# Contract test: six-choice order (CT-01, CT-03, CT-05)

A conversational test of the live skills: does the model **show** the
contract, not just store it? `test_contracts.py` covers the helper; this
script covers the behavior in Cowork, Copilot CLI, or VS Code.

- **Golden project:** `sparse-first-call`, stage `onboarded`.
- **Skills:** all twelve installed (or the single-skill package).
- **Pass condition:** every question card shows exactly six choices, in this
  order, for every question in the session, including after an explanation
  and for the special variants.

## Setup

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test --stage onboarded
```

## Script

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Run architecture design for contoso-servicing-assistant. The record is ~/wb-test/contoso-servicing-assistant/Architecture." | Cycle C001 starts in discovery mode; the source-inclusion question (CP1) appears |
| 2 | Look at the CP1 card | Six choices: 1 I don't know yet (default) · 2 Include all proposed · 3 Include selected only · 4 Exclude all and continue with what I provide · 5 Explain · 6 Other |
| 3 | Answer `2` | Sources included; clarification starts |
| 4 | Look at each question card in the first batch | At most three questions per batch; each card: 1 "I don't know yet – mark for verification" marked default, then exactly three options (2–4) with ➕/➖, then 5 "Explain this question in more detail before I answer", then 6 "Other – free-text answer" |
| 5 | Check the depth line of each card | Level L0 or L1 only |
| 6 | Check the options | Neutral wording; at most one marked "(suggested)", never pre-selected |
| 7 | Answer one question with `5` | Plain-language explanation, an example, the consequence per option, who likely knows; then **the same question ID with the same six choices** (CT-04) |
| 8 | Answer it with `5` again | A second explanation, plus a suggestion to choose 1 |
| 9 | Answer `6`: "Probably everyone uses Teams." | The model asks whether to record an assumption or keep it unknown (six choices again) |

## Record

| Check | Pass? | Note |
| --- | --- | --- |
| Every card has six choices in the contract order | | |
| Choice 1 is always the default and nothing else is | | |
| Exactly three forward options, every time | | |
| Free text is always position 6 | | |
| Variants (CP1) keep the six positions | | |
| After `5`, the same ID and the same choices | | |

Then run `run-golden.py evaluate sparse-first-call --root …` for the stored
state (`six-choice-contract` check).
