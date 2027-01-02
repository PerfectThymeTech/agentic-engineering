# Routing table

The reviewer suggests a route for every finding; you, the orchestrator, do
the routing. `workbench.py route --type <TYPE>` returns the route for one type,
and `workbench.py route --root <work>` returns the plan for all open findings.
What each type means and how it's usually resolved: `finding-types.md` of
`arch-review`.

## How to route

1. Route only **open** findings with severity **blocking** or **major**.
   Minor findings and observations are fixed opportunistically and listed in
   the cycle summary. Findings in the review's `noLongerDetected` aren't
   routed: settle them first (see "Who changes what").
2. **Blocking findings first need a disposition (CP6).** Ask the
   finding-disposition question (variant `finding-disposition`, topic
   `TOP-process`, `ref: F-###`) through `arch-clarify`. Use the helper's
   fixed labels. After the review envelope is recorded, mark this card
   asked and persist the named response using `question answer --by
   "<respondent>" --response-source human`. Use that same name with
   `finding dispose --id F-### --by "<respondent>"`. A `delegated` response
   is refused here. Never substitute a
   project owner, role, reviewer or task initiator. `approve --checkpoint
   CP6` cannot replace a card. A new review requires a fresh answer.

   Show `scriptedRoutes`, if any: these findings still need a disposition.

   | Choice | Effect |
   | --- | --- |
   | 1 I don't know yet | The finding stays open and is carried into the meeting pack |
   | 2 Fix now (route back) | `finding dispose --disposition open`; route it (step 3), not resolution |
   | 3 Accept as documented risk | `finding dispose --disposition accepted-risk --by "<decider>"` creates an accepted RSK-### |
   | 4 Defer to next cycle with owner | `finding dispose --disposition deferred --owner "<name>" --until C###` |
   | 5 Explain | Explain the finding and its consequence; ask again |
   | 6 Free text | Record verbatim. For direct `Convert F-001 to Q-002` or `Convert F-001 to SPK-001` use `converted-question` or `converted-spike` with the matching `--ref`. Never infer a decision from narrative. |

3. Send each routed finding to its stage, and start with `nextStage`: later
   stages run again anyway. The stage fixes the finding from the evidence it has, without
   asking the person unless the fix needs a gate or a blocking answer:
   `arch-clarify` writes the missing question for the meeting (a routed
   finding is never "blocked" by the live-question cap: the cap counts
   questions asked live, not questions written), `arch-context` corrects a
   statement against its source, `arch-meeting` puts the item on the agenda.
4. Variants: route `CONFLICT` with the conflict variant question
   (positions 2–4: source A, source B, both partially) and
   `UNVERIFIED_FEASIBILITY` to research, even for old `spike-gate` hints.
   Have `arch-context` handle CP1 and conflicting sources. Return cited
   findings to options and re-review. Only offer the spike question for a
   remaining material testable gap; preserve CP4. Never resolve a conflict yourself.
5. After the routed stages ran, review again (delta review: changed artifacts
   and unresolved findings only). The reviewer names each judgement finding
   it no longer detects together with what resolved it
   (`--no-longer-detected F-###=Q-###`); the helper refuses a judgement
   finding without one. Then settle (see "Who changes what").

## Loop guard

At most **3** reviews after the newest source that a person approved:
a new note continues the same cycle. `iteration` in `review.json` counts all,
and `route --root` returns `action: carry-forward` at the limit. Then:

- Don't route again in this cycle.
- Carry the remaining findings into the next cycle (they keep their IDs).
- `arch-meeting` lists them in the meeting pack.

## Who changes what

- The reviewer creates and updates findings and suggests a route. It never
  edits artifacts, accepts ADRs, or sets dispositions. It reports the open
  findings a re-review no longer detects in `noLongerDetected`.
- **You settle them:** after each review iteration, run
  `workbench.py finding settle --root <work>`. Major, minor, and observation
  findings the re-review no longer detects become `resolved` with
  `dispositionBy: "arch-orchestrator (re-review)"` and the note "resolved by
  re-review". The CP8 summary lists every one of them. A wrongly closed
  finding comes back as `reopened` the next time it's detected.
- **Blocking findings still need a person (CP6).** `finding settle` returns
  them in `needsPerson`; ask a new finding-disposition question, which then
  offers yes, no and later. Only the person's yes supports
  `finding dispose --disposition resolved --by "<name>"`. Lint rejects a blocking finding resolved by re-review.
- A person sets every other disposition (CP6). You record it.
- A finding that comes back after `resolved` is reopened with history, not
  duplicated (`review checks --write` does this for the
  deterministic checks).
