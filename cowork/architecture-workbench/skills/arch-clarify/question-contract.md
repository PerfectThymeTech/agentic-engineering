# The six-choice question contract

Every clarification question presents exactly six choices, in this order
(design §13.1). This holds for every question and every variant. The
contract tests CT-01 to CT-07 check it.

| Pos | Choice | Default | Behavior |
| --- | --- | --- | --- |
| **1** | **I don't know yet – mark for verification** | Yes | No assumption is created. Status `unknown-verify`. Added to the verification backlog with the suggested stakeholder. Reassuring confirmation. |
| 2 | Option A | | Records the answer and its consequence |
| 3 | Option B | | Records the answer and its consequence |
| 4 | Option C | | Records the answer and its consequence |
| 5 | Explain this question in more detail before I answer | | Plain-language explanation, an example, the consequence of each option, who likely knows, where it might be documented; then the **same question with the explanation in it and the same six choices** |
| **6** | **Other – free-text answer** (always last) | | Captured verbatim, classified, confidence set; follow-up for evidence if it matters |

## Rules

- Exactly **three** forward options (positions 2–4): never two, never four.
- Options are **neutral** and describe needs or facts. Name a product only to
  ask for a fact: existing licences, tools in use or prescribed technologies.
  Never ask anyone to choose, confirm or rank a technology
  (`technology-decisions.md`). The recommended option may be marked
  "(suggested)", but it's never pre-selected.
- A returned Skip or explicitly submitted empty selection applies **choice 1**.
  Check the picker action even if it has no value. An empty result alone
  is not a submission: keep the pending ID and follow the recovery rule
  in `interaction-standard.md`. Never synthesize an event.
- The "I don't know" confirmation is non-judgemental: *"Good call – it's
  better to verify than to assume. I've added this to the verification list
  for the {role}."*
- Explanations (choice 5) can be requested again. After two, suggest
  choice 1. An explanation repeats the same question; it isn't a new one
  (`explainRepeats` in `question budget`).
- **Technical rounds.** `question start` enables one eligible question for the
  technical lead at a time. Five slots by default, ten maximum. After a full round
  with more useful gaps, wait for explicit Stop or Continue. Record the
  named continuation with `question continue`, or a named early or boundary
  stop with `question stop`. This is a process choice, never CP8 or an
  information answer. Skip or silence grants no continuation. No filler.
  Recover the same pending card or boundary when resuming.
- **Legacy interviews without rounds** (design v3.1). `question next`
  puts a question in `ask` only when it blocks the next step: it blocks an
  open or proposed decision point, it was raised by an open blocking finding,
  or it resolves an open conflict that design work relies on (outside
  discovery). Every other question goes to the meeting's question sheet and
  the backlog (`forMeeting`). `ask` contains at most one card. `batch`
  ranks up to three candidates; never present that list.
- **The live limit counts what was asked.** In legacy sparse cycles, at most eight
  questions are asked live per cycle. Questions written for the meeting,
  checkpoint prompts, explanation repeats, and answers the person gave
  unprompted don't count. `question budget` gives the numbers and the one
  sentence every artifact uses; `question stop` records why questions
  stopped, and refuses a reason the numbers contradict.
- **Show choices natively.** Ask with Cowork's native single-select request
  (`question card --format native`, built for `ask_user`: five named
  options in the six-choice order, choice 1 the default, free text as
  choice 6; see `interaction-standard.md`). The short text card
  (`--format text`) is the explicit fallback, only when the dialog can't be
  shown.
- A question is never deeper than its topic allows (level + 1; L1 in sparse
  context). An **L3** question must also block a decision point, and an
  **L4** question needs maturity M3 or above (§12.2, design v3).
- **Deferring isn't a seventh choice.** After choice 1, a person can name an
  owner and a date: `unknown-verify` → `deferred` (§8.11).
- **Checkpoint questions** (variants `source-inclusion`,
  `finding-disposition`, and `demo`) default to the reserved topic
  `TOP-process`: L0, for the project owner (`customerAnswerable: false`),
  never on the customer question sheet or in the verification backlog.

## Answer handling

| Choice | Status | What happens | Helper |
| --- | --- | --- | --- |
| Skip, empty submission, or 1 | `unknown-verify` | `verifyWith` role and target meeting kept or set; backlog regenerated; **no ASM**. A checkpoint stays pending | `question answer --id Q --skip` for Skip; `--choice 1` for an explicit unknown |
| 1, but somebody else can know it | unchanged | The question for that person replaces it. The old one leaves the backlog and the blockers; its history stays | `question follow-up --id Q --follow-up Q-new` |
| 1, then an owner and date | `deferred` | Same as above, plus `deferral` (owner, until) | `question defer --id Q --owner "<name>" --until <date or C###> --by "<name>"` (or `question answer --id Q --defer-owner … --defer-until …` in one step) |
| 2–4 | `answered` | `answer` = the option, confidence `user-stated`; the topic's level rises to the question's level; unblocked decision points are listed | `question answer --id Q --choice N --response-source <human|delegated|scripted>` |
| 5 | `asked` again | `explainCount` + 1, history "explained (n)"; the same card again, now with the explanation (§8.11: asked → explained → asked). Refused without the explanation, and nothing is recorded | `question answer --id Q --choice 5 --text "<explanation>"` |
| 6 | depends on the class | See the table below | `question answer --id Q --choice 6 --text "<verbatim>" --classification <class> --response-source <human|delegated|scripted>` |
| Given unprompted in the request | as above | Recorded as the person's answer, not counted as asked live | `question answer --id Q --choice N --by "<name>" --from-request --response-source <human|delegated|scripted>` |

`user-stated` is allowed on `answer.confidence` only. Evidence derived from an
answer starts at `medium` until a source confirms it (§11.2).

## Response type

Choices 2, 3, 4 and 6 always say who gave the answer. Skip and Explain don't
need it.

- `human`: the named person gave this answer. Only this answers a question.
- `delegated`: a named person asked you to choose for them. `--by` is that
  person.
- `scripted`: a rehearsal reply, on a test record only.

Delegated and scripted responses are **proposals**. The question stays
`unknown-verify`; nothing is created, closed or unblocked, whatever the
free-text class. Show a proposal under its own label, never as an answer.
When a person confirms it, record their answer with `--from-request
--response-source human`; the proposal stays in the history. Approvals and
decisions accept only `human`; CP6 below is the one scripted exception.

## Free-text classification (§13.5)

| Class | Effect |
| --- | --- |
| `direct` (a direct answer) | `answered`, confidence `user-stated`, depth rises |
| `partial` | Add one same-topic, same-level question for the missing part. `question follow-up --id Q-### --follow-up Q-###` makes that child the remaining dependency. Don't re-ask the parent |
| `new-information` | A `user` evidence item cites the immutable answer event. The question stays `open`; a later correction does not replace the earlier attribution. On a lead card in an active technical round, the same card stays pending (`asked`) and now shows the new fact, so the lead can answer, Skip or Explain without using another slot |
| `assumption` ("probably…", "I think…") | Keep unknown unless the person explicitly chooses to record an assumption. Only then `--record-assumption --impact <low|medium|high>` creates `ASM-###` (`origin: user-free-text`) linked to the question. Either way the question stays `unknown-verify` |
| `out-of-scope` | `obsolete`, with the person's words as the rationale |

Use `question reopen --id Q-###` for a skipped gate that the person wants
to revisit. Keep its earlier answer; show only the replacement. A queued
live blocker, a pending checkpoint and a meeting item are different:
report `openInformation`, `liveBlockers`, `pendingGates` and `meetingItems`
from `question budget`. A pending null answer isn't consent or an error.
`unresolvedBlockers` still prevent the decision after the cap or a request
to stop; only `liveBlockers` can still be asked now. Put every other open
item, including those over the cap, on the meeting sheet.

### The assumption follow-up

Only when the person wants to consider an assumption, ask with the shared
presenter. Do not spend another information slot or infer consent.

1. I don't know yet – keep it unknown and verify (default)
2. Record it as an assumption, high impact if wrong
3. Record it as an assumption, low or medium impact if wrong
4. It's confirmed – record it as the answer
5. Explain the difference between an assumption and an answer
6. Built-in free-text field, never a named option

Choice 4 re-classifies the answer as `direct`.

## Special variants (§13.6)

Still six choices. Positions 2–4 have fixed codes; the helper fills the
labels.

| Variant | Code (pos 2 · 3 · 4) | What happens |
| --- | --- | --- |
| `spike` | `proceed-without-spike` · `run-spike` · `already-known` | 2: create a risk and an assumption (`origin: user-option`); the ADR stays conditional. 3: `arch-spike` writes a plan; it runs only after CP4 and `gate spike`. 4: capture the person's evidence, confidence per source. 1: verification backlog |
| `demo` | `diagram-walkthrough` · `simulated-prototype` · `working-demo` | 2–4: the person asked for a demo of that type; `arch-demo` may start if demos are enabled. 1: no demo |
| `conflict` | `source-a` · `source-b` · `both-partially` | 2–3: the conflict is resolved by the person; record their answer as evidence. 4: write reformulated questions. 1: the conflict stays open and goes on the agenda |
| `finding-disposition` | `fix-now` · `accept-risk` · `defer` | 2: route back. 3: accepted risk with the decider's name. 4: deferred with an owner and a target cycle. 1: stays open, carried into the meeting pack |
| `source-inclusion` | `include-all` · `include-selected` · `exclude-all` | 2: all proposed sources included. 3: ask which; include those. 4: continue only with what the person provides. 1: nothing new included |

For a finding disposition, give the card its actual `ref: F-###`. Record
the response with explicit `--response-source human` and the respondent's
name, never the default owner or `delegated`. Use `--response-source
scripted` only for fictional tests; it grants no approval. It is a proposal on
the same card: the card stays `unknown-verify` with no answer. `question ask`
shows that card again, without a reopen, and the person answers it with
`--response-source human`. Follow the orchestrator's routing
table for confirmation of a correction after re-review.

## Priority (§13.4)

`priority = 3×blocksDecision + 2×dependentTopics + 2×reviewerRaised + 1×customerAnswerable + 1×ageInCycles − 2×depthAboveAllowed`

| Factor | Value | Field |
| --- | --- | --- |
| blocksDecision | Decision points blocked (cap 3) | `blocks` |
| dependentTopics | Topics that can't deepen without it (cap 3) | `dependentTopics` |
| reviewerRaised | 1 if a finding raised it | `raisedBy` |
| customerAnswerable | 1 if the customer can answer it (not only a spike) | `customerAnswerable` |
| ageInCycles | Cycles open (cap 3) | `createdCycle` |
| depthAboveAllowed | 1 if deeper than allowed (such questions are filtered anyway) | `depthLevel` |

`workbench.py question next` computes it; ties go to the lower ID.

## Contract tests

| Test | Rule | Enforced by |
| --- | --- | --- |
| CT-01 | Positions: unknown, A, B, C, explain, free text | schema `prefixItems`; `question add` |
| CT-02 | Returned Skip → `unknown-verify` | `question answer --skip` on the pending ID, then read back `answerEvents` |
| CT-03 | Exactly three options | schema; `question add` |
| CT-04 | Same ID and options after an explanation; the question is `asked` again | `question answer --choice 5 --text "<explanation>"` returns the same card with the explanation |
| CT-05 | Free text is always position 6 | schema |
| CT-06 | No assumption from choice 1 | `question answer`; `add --prefix ASM` refuses; `lint` |
| CT-07 | No question deeper than allowed: level + 1, L3 blocks a DP, L4 from M3 | `question next` filter; `question card` refuses; review QQ-03 |
