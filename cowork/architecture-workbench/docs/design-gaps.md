# Design gaps and contradictions in v2, and their resolution in v3

These gaps and contradictions came up while implementing the v2 design (kept
as [`implementation-design-v2.md`](implementation-design-v2.md)). Design v3
([`implementation-design.md`](implementation-design.md)) resolves all of
them; its change log maps each gap to the sections that changed.

The owner decided two trade-offs:

- **D1 (gap 8):** the orchestrator resolves non-blocking findings a re-review
  no longer detects; blocking findings still need a person (CP6).
- **D2 (gaps 26, 31):** when Cowork can't write the record, it works with the
  helper on a private copy and stops at CP8; the person's PC imports and commits
  the cycle. Without the helper there is no cycle (#642).

The other 30 gap resolutions and the 3 platform facts are defaults
consistent with the design principles (P1–P12) and the SDD harness, accepted
by the owner.

**Status:** *resolved* means the v3 design, the skills, the schemas,
`workbench.py`, and the tests implement it. Nothing is deferred. The
platform checks A1–A10 still need a tenant (see the last section); each has
a working fallback.

## Contradictions

| # | Where | What v2 says | Resolution in v3 | Status |
| --- | --- | --- | --- | --- |
| 1 | §4.2 vs §6.1 | The contract table writes to `cycles/`, `reviews/`, `options/OPT-###.md`, `decisions/`, `diagrams/`, `meetings/{date}/`, `spikes/`, `demos/`; the SharePoint tree uses numbered folders (`11-Cycle-History/`, `08-Reviews/`, `03-Options/`, …) | §4.2 uses the §6.1 numbered folders everywhere | Resolved |
| 2 | §4.2 vs §6.1, §14.2 | `arch-options` writes one file per option (`options/OPT-###.md`); §6.1 and the template have one file per decision point (`DP-###-{slug}.md`) | One file per decision point: `03-Options/DP-###-{slug}.md` | Resolved |
| 3 | §4.2, §4.3 vs §6.1, §8.3 | `manifest.json` and `manifest.state` vs `project-manifest.json` | `00-Start-Here/project-manifest.json` everywhere | Resolved |
| 4 | §4.3 rule 4 vs §28.3 | The reviewer writes only `reviews/` vs `08-Reviews/` | `08-Reviews/` (CT-10) | Resolved |
| 5 | §28 skeletons vs the Agent Skills format | Top-level `version:` in the front matter | `metadata.version` (1.1.0 in v3), as in the repository's skills and Cowork plugin validation | Resolved |
| 6 | §9.4 vs §19.1 | CP7 is one checkpoint; the demo pipeline has two approvals | §9.4 lists `CP7a` (storyboard) and `CP7b` (final media) | Resolved |
| 7 | §13.2 vs §8.2 | Answers get confidence `user-stated`, which isn't one of the four confidence levels | `user-stated` is allowed on `answer.confidence` only; evidence derived from an answer is `medium` until a source confirms it | Resolved |
| 8 | §8.11 vs §18.7 | A finding becomes `resolved` when "fixed and re-reviewed", but the reviewer must not change dispositions | **D1:** the reviewer reports `noLongerDetected`; the orchestrator (`finding settle`) resolves major, minor, and observation findings as "resolved by re-review"; blocking ones need a person (CP6); CP8 lists every automatic resolution; lint rejects a blocking finding resolved by re-review | Resolved |
| 9 | §8.12 vs §18.6 | M4 needs the reviewer's "ready to proceed"; `ready-to-proceed-with-conditions` needs "M3/M4 criteria met" (circular for M4) | The outcome needs M3 criteria; M4 needs that outcome plus validated assumptions and scenarios | Resolved |
| 10 | §21.1 | "Update manifest.state" (the commit marker) comes before "Release lock", which is a second manifest write after the marker | The lock is released inside the final manifest write | Resolved |

## Gaps (v2 doesn't say)

| # | Where | Gap in v2 | Resolution in v3 | Status |
| --- | --- | --- | --- | --- |
| 11 | §6.1, §5 | Components (`COMP`) and flows (`FLW`) have ID prefixes and feed the diagram pipeline (§15.6), but there's no register file or schema for them | `04-Diagrams/components.json` and `flows.json`, with `$defs` in `diagram.schema.json` | Resolved |
| 12 | §5 | Seven registers have no schema among the fourteen: sources, conflicts, risks, topic depth map, traceability, cycle log, review record (and decision points share `options.json`) | §5 lists the fourteen schemas plus `common.schema.json`; §8 names the `$defs` | Resolved |
| 13 | §8 | No example for `decision.schema.json` (the ADR register entry) | §8 adds the `decisions.json` item (status, deciders, `acceptedBy`, `supersedes`) | Resolved |
| 14 | §8.9, §22 | Approvals CP1–CP8 must be recorded in `cycle.json`, and the loop guard counts review iterations, but `cycle.json` has no field for either | §8.9 adds `approvals`, `reviewIterations`, `lockHolder`, `baseCycle`, and (for draft mode) `drafted` | Resolved |
| 15 | §18.3, §18.4 | No finding type for question-quality checks QQ-01–QQ-03, though §26.1 seeds "question without owner" | §18.4 adds `QUESTION_QUALITY` → `arch-clarify` | Resolved |
| 16 | §18.3, §18.4 | `WEAK_OPTIONS` (variants), `STALE_DECISION`, `UNVERIFIED_FEASIBILITY`, and `MEETING_PACK_GAP` have no check that raises them in the §18.3 excerpt | §18.3 adds DQ-04, DQ-05, DQ-06, EV-05, FE-01, MP-01, PR-02; every §18.4 type is reachable | Resolved |
| 17 | §18.6 | No precedence when several outcomes hold (for example M3 met and majors open) | Ordered: blocked-missing-evidence → discovery-incomplete → offer-spike → return-to-stage → ready-to-proceed-with-conditions → ready-for-decision-review → ready-for-customer-validation | Resolved |
| 18 | §9.3 | Whether "maturity" in the mode rules is the stored (last commit) or the current value | Computed from the registers; the stored value changes at commit | Resolved |
| 19 | §12.3 vs §9.1 | "Sparse" is "< 3 evidence items per core topic" (each topic, or on average?) and is separate from the discovery mode rule | Sparse = maturity M0, or fewer than 3 current items per applicable core topic on average | Resolved |
| 20 | §9.3 | Core topic "non-functional expectations" maps to no single topic ID | `TOP-reliability` and `TOP-performance` | Resolved |
| 21 | §12.2 vs §28.2 | L3 is allowed "when L2 answered and a decision point depends on it", but the procedure says allowed depth = current level + 1 | Both apply: level + 1, an L3 question must block a decision point, and an L4 question needs maturity M3 or above. `question add` warns, `question next` filters with a reason, `question card` refuses, and review check QQ-03 flags one that was asked | Resolved |
| 22 | §13.1, §9.4 | CP2 is "answer/defer", but the six choices have no defer option | Deferral is the §8.11 transition `unknown-verify` → `deferred` once an owner and a date are set (`question defer`), never a seventh choice | Resolved |
| 23 | §8.11 | `explained → asked` is drawn, but no rule says when a question goes back to `asked` | Choice 5 re-presents the same card with the explanation, so the question is `asked` again; `explainCount` and the history count each one | Resolved |
| 24 | §10.2 R5, §6 | No way to test without SharePoint | `project.testRecord` (`init --test-record`; a `local` backend always is one): a local folder or personal OneDrive makes R5 an exception, and START-HERE and current-status show a "Test record" banner. Personal OneDrive still fails R5 for a real project | Resolved |
| 25 | §17.3 vs §8.3 | `capabilities.spike.environment` lists `copilot-code | repo`, but §17.3 also allows a developer executing manually | Adds `manual` | Resolved |
| 26 | §21.2 with A4 | The lock lives in the manifest; when Cowork can't write SharePoint (A4 fallback) it can't hold the lock | **D2:** draft mode (§21.3). Cowork drafts the cycle with its `baseCycle` and stops at CP8; `cycle import` on the PC refuses a moved record or a held lock, then `cycle commit` writes in protocol order, manifest last (optimistic locking) | Resolved |
| 27 | §20.1 vs §11.1 | `meeting-outcome.md` "becomes a source", but there's no source type for it | Type `meeting`, with "meeting outcome" as the extraction focus | Resolved |
| 28 | §5, §6.1, §8.3, §15.7 | The icon package version is recorded in four places | The manifest's `capabilities.iconPackageVersion` is the source of truth; each diagram records the version it used; the two `VERSION.txt` files are informational, and the commit refreshes the project copy | Resolved |
| 29 | §6.2, §6.3 | IDs are "never reused", but nothing says how to allocate them when a file names an ID before the register has it | Registers and file names reserve IDs; text mentions don't | Resolved |
| 30 | §7 with A6 | The Workspace is the "live working surface", but Cowork reading or pinning a Workspace isn't documented, and Cowork Projects are private | The Workspace (or a Cowork Project) is optional; `START-HERE.md` is always sufficient (CT-13) | Resolved |
| 31 | §0.2 A8 | The design assumes the skills can run scripts; Cowork's script runtime isn't documented | **D2, changed by #642:** without the helper in Cowork there is no cycle. With it, Cowork commits directly if it can write the record, otherwise in draft mode through the PC | Resolved |
| 32 | §5 | The design's repository has a `LICENSE`; this folder lives in a repository that already has one | §5 notes that the workbench uses the host repository's license | Resolved |
| 33 | §13.6, §8.5 | Variant questions for process checkpoints (source inclusion at CP1, finding disposition at CP6) must still carry a `topic` and `depthLevel`, and an unknown answer puts them in the customer-facing verification backlog | Reserved topic `TOP-process`: L0, for the project owner, never in the mode, maturity, sparse cap, verification backlog, or question sheet; an unanswered checkpoint stays pending in `current-status.md` | Resolved |

## Found in the first Cowork run (C001), resolved in v3.1

The first live Cowork cycle (the fictional Contoso test, 1.1.0 skills, a
standalone Cowork task in draft mode, verified on isolated copies) and the
owner's direction ("run on its own and solve it on its own if there is
enough context; questions only if context is missing; interactive choices,
one by one; visually appealing") led to design v3.1 and skills 1.2.0.

| # | What the run or the owner showed | Resolution in v3.1 | Status |
| --- | --- | --- | --- |
| R1 | The golden project registered `inputs/…` sources the prepared record didn't contain; the content was pasted inline | `run-golden.py prepare` copies every registered source to `01-Evidence/sources/` (all four golden projects); lint flags a registered project path that doesn't exist | Resolved |
| R2 | Agenda, cycle summary, and an envelope said the 8-question limit was reached; 6 of 8 were asked and the person stopped | `question budget` counts questions asked live, apart from checkpoint prompts, explanation repeats, and answers given in the request; `question stop` records the reason and refuses one the counts contradict; lint flags false "limit reached" sentences; golden checks `live-questions-justified` and `no-false-cap-claims`; `min-questions` removed | Resolved |
| R3 | "What you need from us" became "what Microsoft needs from Contoso" | Evidence `quote`; statements keep the source's terms and attribution; inferences are separate low-confidence items; deterministic check EV-06 and a warning at intake | Resolved |
| R4 | `renderer-unavailable` was an error in an `ok` envelope, and a source-only diagram became a finding | Envelope `warnings`; `ok` with errors is a problem; `diagrams sync`; PR-02 honours `renderStatus: source-only` | Resolved |
| R5 | Two major findings stayed open as "blocked" by the question limit | Routed findings are fixed from the evidence at hand (a tracked question, a corrected statement, an agenda item) and re-reviewed; a judgement finding resolves only with what resolved it (`F-###=Q-###`) | Resolved |
| R6 | Cowork wrote the draft to its task output folder, not next to the record | `cycle import --draft` accepts the cycle folder, `Architecture-drafts`, or the task `output` folder; the guide documents the layout; status says "not saved yet" explicitly | Resolved |
| R7 | Owner: no audit mode; run on its own; ask only when context is missing | Execution first: use known context, ask only what blocks (`question next` `ask` vs `forMeeting`), one at a time, no batch or "continue?" prompts, draft mode completes all safe work | Resolved |
| R8 | Owner: interactive choices, one by one | `interaction-standard.md` in every skill: one native single-select request (`ask_user`), five options plus free text, Skip is no answer, explicit fallback keeps six choices; `question card --format native` | Resolved; observed in a tenant check, not yet with the 1.2.0 skills |
| R9 | Owner: visually appealing, structured messages | Presentation standard: status line, facts with sources, consequence, next, decision; restrained icons, tables, numbered steps, captioned diagrams; ledgers stay in the artifacts | Resolved |
| R10 | Reuse authorization without relaxing human gates | Approval `basis`: CP1 may come from the person's quoted request or an earlier inclusion; CP2–CP8 are always asked | Resolved; widening it is an owner decision (below). Since 2026-12-31, a clear request answers whether there is a spike or a demo; the approvals of plan, storyboard and media stay |

**Owner decisions still open (v3.1 keeps the safe default):**

- Whether attaching a Workspace or a folder counts as CP1 for every file in
  it. Today only sources the person names or attaches in the request, or
  that an earlier cycle included, skip CP1.
- Whether an explicit request ("accept ADR-005", "commit when done") may
  stand in for CP3, CP5, or CP8. Today they're always asked.

## Platform facts

From [`platform-verification.md`](platform-verification.md):

| # | Fact | Resolution in v3 | Status |
| --- | --- | --- | --- |
| P1 | Cowork can't delete files in OneDrive or SharePoint | Discarding a cycle in Cowork leaves its working files; the orchestrator lists them for the person to delete. The commit protocol never needs deletes | Resolved |
| P2 | Plugin skills can't use built-in skill names (`meetings`, `email`, …) | Every skill starts with `arch-`; `package-skills.py` checks it | Resolved |
| P3 | Copilot Code is a separate tab whose conversations don't appear in Cowork | The person copies the spike's evidence and link into the spike folder; `arch-spike` writes the result from those files | Resolved |

## Still open: tenant checks A1–A10

These can only be confirmed in a Microsoft 365 tenant with Cowork. Each one
has a fallback that's built and tested, so testing can start before they're
confirmed. Details and the tenant checklist are in
[`platform-verification.md`](platform-verification.md).

| # | Check | Fallback |
| --- | --- | --- |
| A1 | Custom skills upload and load | Twelve skill zips within Cowork's limits (`package-skills.py`) |
| A2 | Skills invoke each other | The single-skill package: sub-skills as reference files |
| A3 | Cowork reads Microsoft 365 content | Attach or paste sources; the gap is recorded in the context summary |
| A4 | Cowork writes the record | Draft mode: the PC imports and commits (D2) |
| A5 | Structured choices | The numbered text card ("reply 1–6"); no reply is no answer |
| A6 | Workspaces | `START-HERE.md` |
| A7 | MCP servers | MCP is optional |
| A8 | Cowork runs `workbench.py`; Copilot Code | No helper, no cycle (#642); the coding capability interface for spikes |
| A9 | Diagram renderer | Sources are canonical; `diagrams draw` makes the pictures with an installed browser |
| A10 | Microsoft icons | Text-labelled shapes; no icons committed |
