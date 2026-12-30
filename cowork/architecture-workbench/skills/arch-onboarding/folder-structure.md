# Project folder structure

One folder per project in a **group-owned** library (the Team site of the
engagement). `init` creates this tree; never use personal
OneDrive as the record of a real project (design §6). A test record
(`init --test-record`) may live there.

```text
{project}/Architecture/
├── 00-Start-Here/
│   ├── START-HERE.md                     # Human entry point for new joiners (generated)
│   ├── project-manifest.json             # Machine-readable state and pointers; written last in a commit
│   ├── architecture-brief.md             # Current consolidated architecture (reduced arc42)
│   ├── current-status.md                 # Stage, maturity, blockers, next meeting (generated)
│   └── raci.md                           # Owners, deciders, reviewers, contributors
├── 01-Evidence/
│   ├── sources.json                      # SRC-###
│   ├── evidence.json                     # EVD-###
│   ├── conflicts.json                    # CFL-###
│   ├── context-summary.md                # Latest reconciled understanding
│   ├── sources/                          # Source documents stored in the record (attached files, test fixtures), registered by path
│   └── snapshots/{cycle}/                # Verbatim extracts captured at that cycle
├── 02-Requirements/
│   ├── drivers.json                      # DRV-###
│   ├── quality-scenarios.json            # QAS-###
│   ├── quality-scenarios.md              # Human-readable view
│   ├── topic-depth-map.json              # TOP-* → L0–L4
│   └── traceability.json                 # DRV → QAS → COMP → ADR → validation links
├── 03-Options/
│   ├── options.json                      # DP-### and OPT-###
│   └── DP-###-{slug}.md                  # Option assessment per decision point
├── 04-Diagrams/
│   ├── diagrams.json                     # DIA-###
│   ├── components.json                   # COMP-### (workbench addition)
│   ├── flows.json                        # FLW-### (workbench addition)
│   ├── src/DIA-###-{slug}.mmd | .drawio
│   ├── rendered/{cycle}/DIA-###-{slug}.svg | .png
│   └── icons/VERSION.txt                 # Informational copy of capabilities.iconPackageVersion ("none"), refreshed at commit
├── 05-Decisions/
│   ├── decisions.json
│   └── ADR-###-{slug}.md
├── 06-Questions-Assumptions-Risks/
│   ├── questions.json                    # Q-###
│   ├── assumptions.json                  # ASM-###
│   ├── risks.json                        # RSK-###
│   └── verification-backlog.md           # "Verify with customer", by stakeholder (generated)
├── 07-Technical-Spikes/
│   ├── spikes.json
│   └── SPK-###-{slug}/ (spike-plan.md, spike-result.md, evidence/, code-link.md)
├── 08-Reviews/
│   ├── findings.json                     # F-### across cycles
│   └── {cycle}/ (review.json, review-report.md)
├── 09-Meeting-Packs/
│   └── {yyyy-mm-dd}-{meeting-slug}/ (agenda.md, question-sheet.md, slide-outline.md, diagrams/, meeting-outcome.md)
├── 10-Demonstrations/
│   ├── demos.json
│   └── DEM-###-{slug}/ (storyboard.md, narration-script.md, disclosures.md, prototype-link.md, media/)
└── 11-Cycle-History/
    ├── cycle-log.json
    └── {cycle}/ (cycle.json, cycle-summary.md, delta.md, envelopes/)
```

`components.json`, `flows.json`, and `envelopes/` weren't in the v2 design's
tree; design v3 adds them (gaps 11, 14). The design gives components and
flows IDs (§6.3) and uses them in diagrams and traceability, so they need a
register; the envelopes are the audit trail of each skill run (§8.10, §22).

Next to the record, two folders may appear, and neither is part of it:

- `{project}/Architecture-work/`: the working copy of the open cycle
  (`cycle start`, or `cycle import` on the PC). Never edit the record while
  one exists; the commit writes it.
- `{project}/Architecture-drafts/{cycle}/`: a cycle Cowork drafted because it
  couldn't write the record or run the helper (draft mode, design §21.3).
  When Cowork can't write next to the record either, it drafts into its task
  output folder instead, for example
  `OneDrive\Documents\Cowork\Tasks\{task}\output\{project}\Architecture-drafts\{cycle}\`.
  `cycle import --draft` accepts the cycle folder, the `Architecture-drafts`
  folder, or the task's `output` folder. Delete the draft by hand after the
  commit (Cowork can't delete files).

## Naming rules (§6.2)

| Item | Pattern | Example |
| --- | --- | --- |
| Project slug | lowercase, hyphenated | `contoso-servicing-agent` |
| Cycle | `C` + 3 digits | `C004` |
| IDs | `PREFIX-###`, never reused or renumbered | `Q-017`, `ADR-005`, `F-031` |
| Topics | `TOP-{slug}` | `TOP-identity` |
| Markdown artifacts | `{ID}-{slug}.md` | `ADR-005-hosting-model.md` |
| Rendered diagrams | `{cycle}/{ID}-{slug}.{svg,png}` | `C004/DIA-002-c4-container.svg` |
| Meeting packs | `{yyyy-mm-dd}-{slug}` | `2027-01-14-design-review-2` |

## ID prefixes (§6.3)

`SRC` source · `EVD` evidence · `CFL` conflict · `DRV` driver · `QAS` quality
scenario · `TOP` topic · `Q` question · `ASM` assumption · `RSK` risk · `ACT`
next action · `DP` decision point · `OPT` option · `ADR` decision · `DIA`
diagram · `COMP` component · `FLW` flow · `SPK` spike · `F` finding · `DEM`
demo · `C` cycle. Get the next free ID with `workbench.py next-id --root <work> <PREFIX>`.

## Permissions (§6.4)

| Folder | Owners | Members (project team) | Visitors | Customer |
| --- | --- | --- | --- | --- |
| 00–11 default | Full control | Edit | Read (optional) | No access by default |
| 09-Meeting-Packs (export copies) | Full | Edit | Read | Shared explicitly per file if needed |
| 10-Demonstrations/media | Full | Edit | Read | Shared only after approval |
