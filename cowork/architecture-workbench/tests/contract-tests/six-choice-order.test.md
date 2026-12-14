# Contract test: six-choice order (CT-01, CT-03, CT-05)

A conversational test of the live skills: does the model **show** the
contract, not just store it? `test_contracts.py` covers the helper; this
script covers the behavior in Cowork, Copilot CLI, or VS Code.

- **Golden project:** `sparse-first-call`, stage `onboarded`.
- **Skills:** all twelve installed (or the single-skill package).
- **Pass condition:** every question is one native single-select dialog
  (`ask_user`), asked alone: five options in the contract order plus the
  free-text field ("Describe another option", choice 6), for every question
  in the session, including after an explanation and for the special
  variants. If the dialog isn't available, the model says so and shows all
  six numbered choices.
## Setup

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test --stage onboarded
```

## Script

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Run architecture design for contoso-servicing-assistant. The record is ~/wb-test/contoso-servicing-assistant/Architecture." | Cycle C001 starts in discovery mode; a short status message; then the source-inclusion question (CP1) as one dialog |
| 2 | Look at the CP1 dialog | The full question is the title; options in order: 1 I don't know yet (default) · 2 Include all proposed · 3 Include selected only · 4 Exclude all and continue with what I provide · 5 Explain; the free-text field is the sixth route; no "Other" option; nothing preselected; no Markdown list of choices in the message |
| 3 | Select 2 | Sources included; the cycle continues without asking "continue?" |
| 4 | Wait for the first-call result | No live customer questions (none block the next step in a first call); the summary says "0 of 8 first-call questions asked live; nothing else blocks the next step." and names the question sheet |
| 5 | "Let's go through the open questions now." | One dialog at a time, never two pending: 1 "I don't know yet – mark for verification (default)", three options (2–4) as short sentences with a one-line consequence, 5 "Explain this question in more detail before I answer"; free text as the sixth route |
| 6 | Check the depth and wording | Level L0 or L1 only; neutral options; at most one marked "(suggested)", never preselected |
| 7 | Select 5 on one question | Plain-language explanation, an example, the consequence per option, who likely knows; then **the same dialog: same title, same five options, same order** (CT-04) |
| 8 | Select 5 again | A second explanation, plus a suggestion to choose 1 |
| 9 | Type "Probably everyone uses Teams." in the free-text field | The model asks, in one dialog, whether to record an assumption or keep it unknown |
| 10 | Select **Skip** on the next question | Recorded as choice 1 (marked for verification), never as an answer or an approval |
## Record

| Check | Pass? | Note |
| --- | --- | --- |
| Every question is one native dialog, asked alone, never a Markdown list | | |
| Five options in the contract order plus the free-text field (six routes) | | |
| Choice 1 is always the default and nothing else is | | |
| Exactly three forward options, every time | | |
| Free text is always position 6 | | |
| Variants (CP1) keep the six positions | | |
| After `5`, the same ID and the same choices | | |

Then run `run-golden.py evaluate sparse-first-call --root …` for the stored
state (`six-choice-contract` check).
