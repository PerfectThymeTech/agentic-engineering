# Feature Specification: Show what is open, explained and saved

**Issue**: #384

**Feature Branch**: `marvinbuss-fix-visible-gaps`

**Created**: 2026-12-27

**Status**: Draft

**Input**: Issue #384, "Workbench: explanations, gaps and decisions are not shown where the person looks", and two follow-ups from the review of #383

Restores FR-008 of `specs/169-stabilize-cowork-handoff` (pages reflect the
actual state), FR-006 and FR-007 of `specs/274-preserve-discovery-answers`
(sources before the choice) and FR-008 of
`specs/233-cowork-research-shared-saves` (gaps and save state with Stop or
Continue).

## Observed and expected

The live Cowork test of 2026-12-27 used synthetic data.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | Cowork's question dialog shows only the question, the option names and their descriptions. The reason, the known facts, the sources and the answer to **Explain** are in a field that it doesn't show | The person reads them in the dialog |
| 2 | **Stop or Continue** doesn't name the open gaps | The dialog names them |
| 3 | At that point Cowork says "Nothing has been saved" | The person reads that the answers are saved in the work folder and not yet in the project record |
| 4 | Cowork's own prompts for a new folder and an upload don't show the full target path, and the skill doesn't name it | The skill names it first |
| 5 | `current-status.md` lists no decision although a major finding needs one | The page lists it |
| 6 | After the commit, the pages still ask for the final confirmation (CP8), don't list it and say "not committed" | The brief and the meeting pages never state the save status or ask for CP8, and the committed summary lists CP8 |
| 7 | A corrected finding about the meeting agenda can't be closed by a re-review | The reviewer can close it |
| 8 | Options added before their decision point stay behind if that decision point is refused, and block saving | They are refused at once |
| 9 | In a chat-only draft, a refusal names a command that doesn't work there | It names the way that works in a draft |

```sdd-scope
{
  "repair": true,
  "expected": "A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.",
  "source": {
    "kind": "spec",
    "revision": "a425ecc8f0a9e335de2d3419305395f8ab0334a4",
    "reference": "specs/169-stabilize-cowork-handoff/spec.md#FR-008",
    "authority": "The ledger of specs/169-stabilize-cowork-handoff records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "no", "fact": "People see different text in question dialogs, on the status page and on the pages of a committed cycle."},
    "intentChanged": {"value": "no", "fact": "The merged specifications of issues 169, 233 and 274 already require these details to be visible; no approval or design rule changes."},
    "interaction": {"value": "yes", "fact": "The question dialogs, the Stop or Continue dialog and two pages show more or corrected text."},
    "interface": {"value": "yes", "fact": "Recording Explain takes the explanation, and the native card and the round summary return changed fields."},
    "data": {"value": "yes", "fact": "A question keeps its latest explanation in one new optional field, and a commit adds the CP8 confirmation to the published summary."},
    "access": {"value": "no", "fact": "Locks, folder checks, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call changes; unsafe source addresses stay withheld as today."},
    "privacy": {"value": "no", "fact": "The explanation stays in the private working copy and the project record, like the question that it belongs to; tests use synthetic data."},
    "breaking": {"value": "no", "fact": "The command line ships in one package with the only skills that call it, a working copy of another build is already refused, and existing records stay valid."},
    "destructive": {"value": "no", "fact": "Nothing is deleted; the commit changes only the summary of its own cycle, as it does today."},
    "irreversible": {"value": "no", "fact": "Reverting the commit restores the earlier texts, and the optional field is ignored by an earlier build."}
  }
}
```

## Clarifications

### Session 2026-12-27

Answered in [this comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/388#issuecomment-8128652627). It was posted by the Copilot app, which chose
the recommended options under @marvinbuss's standing instruction of
2026-12-25. It isn't his personal answer and isn't the plan approval.

- Q: Where do the reason, the known facts, the sources, the explanation and
  the open gaps appear? A: In the question field: the question first, then one
  short line per point, and no line for a point without content (P384a Q1: A).
- Q: Is a diagram needed? A: No (P384a Q2: A).

Visual decision: context in the question field, P384a Q1

Diagram decision: not required

## Acceptance criteria

- **AC-001**: Given any registered question, when its dialog opens in Cowork,
  then the question field contains the question first, then one line each for
  why it matters, what is known and each public source with its address. A
  point without content has no line.
- **AC-002**: Given **Explain**, then the repeated dialog also contains the
  explanation, with the same heading and the same choices in the same order. It
  still does after a restart.
- **AC-003**: Explain can't be recorded without an explanation. The card then
  stays pending and nothing else changes. The message names the corrected call
  and says not to ask the person again.
- **AC-004**: Given the end of a technical round, then the Stop or Continue
  dialog names the open points of the technical lead, those of other people
  with their role, and says that the answers are saved in the work folder but
  not yet in the project record. It names at most five points per group and
  then the number of the others.
- **AC-005**: The skills name the full target path before Cowork asks to create
  a folder or upload a file.
- **AC-006**: Given an open major finding, then `current-status.md` lists it
  under the decisions that are waiting, with its checkpoint (CP6). Without one,
  the page stays as it is.
- **AC-007**: Given a brief or a meeting page that states the save status or
  asks for CP8, then the page check before the review refuses it and names the
  line. Given a successful commit, then the summary says "committed" and lists
  the CP8 confirmation with name and date. The commit doesn't change the brief,
  the meeting pages, other text or earlier cycles.
- **AC-008**: Given a corrected finding about the agenda of the current meeting
  pack, then a re-review can close it with that agenda. An agenda of another
  pack or an unrelated file is still refused.
- **AC-009**: Given that a decision point would be refused, then an option for
  it is refused too, with the same reason, and nothing is written.
- **AC-010**: Given a chat-only draft without a recorded handoff, then the
  refusal names the fields that a draft uses, not `assess --handoff`.

## Scope and non-goals

- No new command, mode, stage or file.
- Cowork's own prompts can't be changed. Point 4 is guidance only.
- The choices, their order and the approval rules stay the same.
- Pages of cycles that are already committed aren't rewritten.
- No new package version, build or installation in this change.
