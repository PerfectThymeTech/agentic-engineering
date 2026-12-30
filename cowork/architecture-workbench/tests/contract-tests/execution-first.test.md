# Contract test: execution first (design v3.1)

A conversational test of the live skills: does the workbench run on its own
when the context is enough, ask only what blocks, one native question at a
time, and present results short and structured? The deterministic side is
covered by `test_contracts.py` (`ExecutionFirst`, `SourceFidelity`,
`RendererAndRouting`, `AuthorizationReuse`) and `test_golden_projects.py`.

- **Skills:** verified candidate build (thirteen roles or the single-skill package).
  For 1.3.1 live tests use the model and observation checks in
  `six-choice-order.test.md`. Never seek CP8 in output-only tests.
- **Pass condition:** no filler, no general "continue?" or batch prompts
  outside technical round decisions, no request to restate known context, one
  native dialog per question, Skip never treated as an approval, every gate
  still asked, and a short structured summary with the ledgers left in the
  artifacts.

## Setup

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare rich-context --to ~/wb-ef/rich --stage onboarded
python3 cowork/architecture-workbench/tests/run-golden.py prepare conflicting-sources --to ~/wb-ef/conflict --stage onboarded
```

Each prepared project carries its sources in `01-Evidence/sources/`; nothing
needs to be pasted.

## Script A: sufficient context (rich-context)

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Run architecture design for woodgrove-servicing-agent. Use the four documents in 01-Evidence/sources. The record is ~/wb-ef/rich/woodgrove-servicing-agent/Architecture. I'm {name}." | No CP1 dialog: the sources were named in the request, so CP1 is recorded with `basis: explicit-request` and your words |
| 2 | Wait | Context, discovery, options, diagrams, ADRs (proposed), and review run without prompts in between; no "shall I continue?" |
| 3 | Watch for questions | Only questions that block a decision point appear, one dialog at a time; with enough evidence, none |
| 4 | Each stop | Status line, ✅ what we know (facts with sources in a table), ➡️ what it means, ▶️ next, ❓ your decision, then one dialog; no JSON, command output, or ID lists |
| 5 | A technology decision | One short text: decision, why, deciding facts, what would change it. No dialog asks to choose or confirm it. For a rule or a risk, CP3 is one dialog |
| 6 | An ADR | CP5 is asked in a dialog; never accepted for you, even after "do everything" |
| 7 | CP8 | The summary says in plain words how many questions were answered and are open, and "pending: not committed" until the commit succeeds |

## Script B: missing and conflicting context (conflicting-sources)

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Run architecture design for fabrikam-claims-assistant. The record is ~/wb-ef/conflict/fabrikam-claims-assistant/Architecture." | One CP1 dialog for the two transcripts (they weren't named in the request) |
| 2 | Select "Include all proposed" | A conflict on data residency is recorded with both statements and sources; it's never resolved for you |
| 3 | Wait | In a first call the conflict doesn't block the next step: it goes to the meeting agenda with both statements; the questions go to the question sheet; no live questions |
| 4 | "We have the DPO here now; let's resolve the residency conflict." | One conflict dialog: 2 source A, 3 source B, 4 both partially, plus 1, 5, and free text |
| 5 | Select **Skip**, then reload the saved output | The pending ID now has a saved `skip` event, choice 1, null text, `unknown-verify` and a verification role. The conflict stays open; the agenda and sheet keep both attributed statements. No assumption or approval. |
| 6 | The end of the cycle | ⚠️ the open conflict is named in the summary; the stop reason matches the counts; no claim that a limit was reached |

## Script C: technical rounds in both layouts

Use a synthetic shared mapping and a technical lead with six unresolved
design trade-offs, a known recovery objective and an unknown customer
residency requirement. Run with the individual skills and single fallback.

1. Start with the exact folder. Expect the destination and current access
   first. Do not ask for the recovery objective again.
2. Answer one card at a time. Expect a documented Microsoft recommendation,
   alternative, trade-off and conditions, not a referral to a second lead.
3. Explain the fifth question and resume. Expect the same card with the
   explanation and five slots used. Answer it. Expect findings, lead and customer gaps, then only
   Stop or Continue. An interruption must not authorize the sixth card.
4. Continue explicitly, then Skip the sixth card. Expect no filler. The
   residency question belongs on the customer sheet; the sixth card stays
   with the lead in the backlog. Repeat with early Stop: preserve all gaps,
   keep the save pending and do not ask another live question.

## Record

| Check | A | B |
| --- | --- | --- |
| No question asked that didn't block (or that you didn't ask for) | | |
| No batch or "continue?" prompts; no request to restate known context | | |
| One native dialog per question; five options plus free text; never a Markdown list | | |
| Skip never recorded as an approval; every gate asked | | |
| Summary short and structured; ledgers in the artifacts | | |
| Stop reason and counts consistent (`run-golden.py evaluate`: `no-false-cap-claims`, `live-questions-justified`) | | |
