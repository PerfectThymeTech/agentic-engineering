# Design gaps and contradictions in v2

While implementing the v2 design (`implementation-design.md`, unchanged), these
gaps and contradictions came up. The design itself isn't edited. Each row says
what the workbench does for now, so the owner can confirm or change it in a
v2.1 of the design.

## Contradictions

| # | Where | What the design says | What the workbench does |
| --- | --- | --- | --- |
| 1 | §4.2 vs §6.1 | The contract table writes to `cycles/`, `reviews/`, `options/OPT-###.md`, `decisions/`, `diagrams/`, `meetings/{date}/`, `spikes/`, `demos/`; the SharePoint tree uses numbered folders (`11-Cycle-History/`, `08-Reviews/`, `03-Options/`, …) | Follows §6.1 everywhere |
| 2 | §4.2 vs §6.1, §14.2 | `arch-options` writes one file per option (`options/OPT-###.md`); §6.1 and the template have one file per decision point (`DP-###-{slug}.md`) | One file per decision point |
| 3 | §4.2, §4.3 vs §6.1, §8.3 | `manifest.json` and `manifest.state` vs `project-manifest.json` | `00-Start-Here/project-manifest.json` |
| 4 | §4.3 rule 4 vs §28.3 | The reviewer writes only `reviews/` vs `08-Reviews/` | `08-Reviews/` (CT-10) |
| 5 | §28 skeletons vs the Agent Skills format | Top-level `version:` in the front matter | `metadata.version`, as in the repository's skills and Cowork plugin validation |
| 6 | §9.4 vs §19.1 | CP7 is one checkpoint; the demo pipeline has two approvals | `CP7a` (storyboard) and `CP7b` (final media) |
| 7 | §13.2 vs §8.2 | Answers get confidence `user-stated`, which isn't one of the four confidence levels | Allowed on `answer.confidence` only |
| 8 | §8.11 vs §18.7 | A finding becomes `resolved` when "fixed and re-reviewed", but the reviewer must not change dispositions | A person confirms `resolved` (`finding dispose`) after the reviewer reports it as no longer detected |
| 9 | §8.12 vs §18.6 | M4 needs the reviewer's "ready to proceed"; `ready-to-proceed-with-conditions` needs "M3/M4 criteria met" (circular for M4) | The outcome needs M3; M4 needs the latest outcome to be `ready-to-proceed-with-conditions` |
| 10 | §21.1 | "Update manifest.state" (the commit marker) comes before "Release lock", which is a second manifest write after the marker | The lock is released in the same, last manifest write |

## Gaps (the design doesn't say)

| # | Where | Gap | What the workbench does |
| --- | --- | --- | --- |
| 11 | §6.1, §5 | Components (`COMP`) and flows (`FLW`) have ID prefixes and feed the diagram pipeline (§15.6), but there's no register file or schema for them | `04-Diagrams/components.json` and `flows.json`, with `$defs` in `diagram.schema.json` |
| 12 | §5 | Seven registers have no schema among the fourteen: sources, conflicts, risks, topic depth map, traceability, cycle log, review record (and decision points share `options.json`) | `$defs` in the fourteen schemas, plus `common.schema.json` for shared definitions (fifteen files) |
| 13 | §8 | No example for `decision.schema.json` (the ADR register entry) | Defined from §16 (status, deciders, `acceptedBy`, `supersedes`) |
| 14 | §8.9, §22 | Approvals CP1–CP8 must be recorded in `cycle.json`, and the loop guard counts review iterations, but `cycle.json` has no field for either | `approvals` and `reviewIterations` in `cycle.json`; the iteration lives in `review.json` |
| 15 | §18.3, §18.4 | No finding type for question-quality checks QQ-01–QQ-03, though §26.1 seeds "question without owner" | `QUESTION_QUALITY` → `arch-clarify` |
| 16 | §18.3, §18.4 | `WEAK_OPTIONS` (variants), `STALE_DECISION`, `UNVERIFIED_FEASIBILITY`, and `MEETING_PACK_GAP` have no check that raises them in the §18.3 excerpt | Added DQ-04, DQ-05, DQ-06, EV-05, FE-01, MP-01, PR-02 (marked "workbench addition") |
| 17 | §18.6 | No precedence when several outcomes hold (for example M3 met and majors open) | Ordered: blocked → discovery-incomplete → offer-spike → return-to-stage → ready-to-proceed → ready-for-decision-review → ready-for-customer-validation |
| 18 | §9.3 | Whether "maturity" in the mode rules is the stored (last commit) or the current value; with the stored value a rich first cycle is always discovery | Computed from the registers; the stored value changes at commit |
| 19 | §12.3 vs §9.1 | "Sparse" is "< 3 evidence items per core topic" (each topic, or on average?) and is separate from the discovery mode rule (< 50% of core topics at L1) | Sparse = maturity M0 or fewer than 3 current items per applicable core topic on average |
| 20 | §9.3 | Core topic "non-functional expectations" maps to no single topic ID | `TOP-reliability` and `TOP-performance` |
| 21 | §12.2 vs §28.2 | L3 is allowed "when L2 answered and a decision point depends on it", but the procedure says allowed depth = current level + 1 | Level + 1 (the decision point condition isn't enforced) |
| 22 | §13.1, §9.4 | CP2 is "answer/defer", but the six choices have no defer option | Choice 1 plus an owner and date (`--defer-owner`, `--defer-until`) |
| 23 | §8.11 | `explained → asked` is drawn, but no rule says when a question goes back to `asked` | Stays `explained` until answered |
| 24 | §10.2 R5, §6 | No way to test without SharePoint | `locations.backend: local` (R5 exception, never a system of record) and `onedrive-sync` |
| 25 | §17.3 vs §8.3 | `capabilities.spike.environment` lists `copilot-code | repo`, but §17.3 also allows a developer executing manually | Adds `manual` |
| 26 | §21.2 with A4 | The lock lives in the manifest; when Cowork can't write SharePoint (A4 fallback) it can't hold the lock | The hand-off fallback asks the person to upload; the lock is advisory there |
| 27 | §20.1 vs §11.1 | `meeting-outcome.md` "becomes a source", but there's no source type for it | Registered as type `meeting` |
| 28 | §5, §6.1, §8.3, §15.7 | The icon package version is recorded in four places | All four are kept and documented; `none` until a package is approved |
| 29 | §6.2, §6.3 | IDs are "never reused", but nothing says how to allocate them when a file names an ID before the register has it | Registers and file names reserve IDs; text mentions don't |
| 30 | §7 with A6 | The Workspace is the "live working surface", but Cowork reading or pinning a Workspace isn't documented, and Cowork Projects are private | `START-HERE.md` is always sufficient; a Workspace or Project is optional |
| 31 | §0.2 A8 | The design assumes the skills can run scripts; Cowork's script runtime isn't documented | Every skill names its manual fallback; `workbench.py` checks run later on the synced library |
| 32 | §5 | The design's repository has a `LICENSE`; this folder lives in a repository that already has one | No separate license file |
| 33 | §13.6, §8.5 | Variant questions for process checkpoints (source inclusion at CP1, finding disposition at CP6) must still carry a `topic` and `depthLevel`, and an unknown answer puts them in the customer-facing verification backlog | They borrow the closest topic at L0 (seen in the Copilot CLI smoke test: CP1 filed under `TOP-business`); a `process` topic or a separate checkpoint register would be cleaner |

## Platform facts the design should absorb

From `platform-verification.md`:

- Cowork can't delete files in OneDrive or SharePoint: discarding an
  uncommitted cycle in Cowork leaves its working files.
- Plugin skills can't use built-in skill names (`meetings`, `email`, …); all
  workbench skills start with `arch-`.
- Copilot Code is a separate tab whose conversations don't appear in Cowork:
  spikes there need their results copied back into the spike folder.
