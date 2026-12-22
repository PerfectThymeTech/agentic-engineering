# Routing table

The reviewer suggests a route for every finding; you, the orchestrator, do
the routing. `workbench.py route --type <TYPE>` returns the route for one type,
and `workbench.py route --root <work>` returns the plan for all open findings
(design §18.4, §18.7).

## Finding type → stage

| Finding type | Example | Route to | Typical resolution |
| --- | --- | --- | --- |
| `MISSING_EVIDENCE` | Driver has no source | `arch-context` | Find a source or convert to a question |
| `AMBIGUOUS_REQUIREMENT` | "Fast" without a measure | `arch-clarify` | Quality-scenario question |
| `CONFLICT` | Two stakeholders disagree | `arch-clarify` (conflict variant) | Resolution question |
| `INSUFFICIENT_DEPTH` | Topic at L1 but a decision needs L3 | `arch-discovery`, then `arch-clarify` | Deeper questions |
| `WEAK_OPTIONS` | Options are variants of one | `arch-options` | Regenerate |
| `UNSUPPORTED_RECOMMENDATION` | Recommendation contradicts the criteria | `arch-options` | Re-evaluate |
| `DIAGRAM_NARRATIVE_MISMATCH` | Brief ≠ diagram | `arch-visualize` | Regenerate |
| `DIAGRAM_ADR_MISMATCH` | ADR not reflected | `arch-visualize` | Update the diagram |
| `STALE_DECISION` | New evidence invalidates an ADR | `arch-adr` | Supersede |
| `UNVERIFIED_FEASIBILITY` | Uncertain product behavior | `arch-research` | Check scoped public documentation before considering a spike |
| `COVERAGE_GAP` | Must-driver without a response | `arch-options` or `arch-visualize` | Add a component or a decision point |
| `UNNECESSARY_COMPONENT` | Component without rationale | `arch-visualize` or `arch-adr` | Remove or justify |
| `MEETING_PACK_GAP` | Blocking question not on the agenda | `arch-meeting` | Regenerate the pack |
| `RECORD_INCOMPLETE` | Missing cycle files | orchestrator commit | Re-commit |
| `QUESTION_QUALITY` | Open question without owner or target meeting; question deeper than allowed | `arch-clarify` | Assign the role and meeting, or re-level |

`QUESTION_QUALITY` isn't in the v2 design's §18.4 table. The checks QQ-01 to
QQ-03 need a route, and none of the 14 types fits, so design v3 adds this
one (gap 15).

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

   **Scripted tests only:** use `--response-source scripted` on a test
   record. It is a proposal on the same card: the card stays pending and
   the finding open. A scripted choice 2 can route a correction with
   `--disposition open`. No scripted response records an approval, accepts
   risk, defers or resolves the blocker. Show `scriptedRoutes` separately;
   it lists the route until a person answers the card. For that answer, run
   `question ask` on the same card (no `question reopen`), then `question
   answer --response-source human`. Only that answer records a disposition.
   A second scripted response is refused. No verifiable card and receipt:
   keep the decision pending.

   | Choice | Effect |
   | --- | --- |
   | 1 I don't know yet (default) | The finding stays open and is carried into the meeting pack |
   | 2 Fix now (route back) | `finding dispose --disposition open`; route it (step 3), not resolution |
   | 3 Accept as documented risk | `workbench.py finding dispose --disposition accepted-risk --by "<decider>"` creates an accepted RSK-### |
   | 4 Defer to next cycle with owner | `finding dispose --disposition deferred --owner "<name>" --until C###` |
   | 5 Explain | Explain the finding and its consequence; ask again |
   | 6 Free text | Record verbatim. For direct `Convert F-001 to Q-002` or `Convert F-001 to SPK-001` use `converted-question` or `converted-spike` with the matching `--ref`. Never infer a decision from narrative. |

3. Send each routed finding to its stage. When several findings route to
   different stages, start with the **earliest** stage in this order (later
   stages run again anyway): `arch-context` → `arch-discovery` →
   `arch-research` → `arch-clarify` → `arch-options` → spike gate → `arch-visualize` →
   `arch-adr` → `arch-meeting` → commit. `route --root` returns that stage as
   `nextStage`. The stage fixes the finding from the evidence it has, without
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

At most **3** review → route iterations per cycle (§9.1, §18.7). The
review's `iteration` in `08-Reviews/<cycle>/review.json` counts them, and
`route --root` returns `action: carry-forward` at the limit. Then:

- Don't route again in this cycle.
- Carry the remaining findings into the next cycle (they keep their IDs).
- `arch-meeting` lists them in the meeting pack.

## Who changes what

- The reviewer creates and updates findings and suggests a route. It never
  edits artifacts, accepts ADRs, or sets dispositions. It reports the open
  findings a re-review no longer detects in `noLongerDetected`.
- **You settle them (D1, design v3):** after each review iteration, run
  `workbench.py finding settle --root <work>`. Major, minor, and observation
  findings the re-review no longer detects become `resolved` with
  `dispositionBy: "arch-orchestrator (re-review)"` and the note "resolved by
  re-review". The CP8 summary lists every one of them. A wrongly closed
  finding comes back as `reopened` the next time it's detected.
- **Blocking findings still need a person (CP6).** `finding settle` returns
  them in `needsPerson`; ask a new finding-disposition question. Only the
  person's direct free-text answer `Confirm resolved F-001` (substitute
  the actual finding ID) after a review no longer detects it supports
  `finding dispose --disposition resolved --by
  "<name>"`. Lint rejects a blocking finding resolved by re-review.
- A person sets every other disposition (CP6). You record it.
- A finding that comes back after `resolved` is reopened with history, not
  duplicated (`workbench.py review checks --write` does this for the
  deterministic checks).
