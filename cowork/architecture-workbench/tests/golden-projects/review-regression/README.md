# Golden project: review regression

**Setup (design §26.1):** a design with known inconsistencies. Woodgrove's
first cycle produced a decided candidate design (maturity M3): one decision
point with three options, an accepted ADR, context and container views. Three
defects are seeded on purpose.

**Expected:** the reviewer finds all three, with the correct routes, and
nothing else.

| Seeded defect | Where | Check | Finding type | Route |
| --- | --- | --- | --- | --- |
| ADR not in a diagram: ADR-001 selects Azure Container Apps, but DIA-002 still shows Azure App Service and no diagram lists ADR-001 | `05-Decisions/`, `04-Diagrams/` | CS-02 | `DIAGRAM_ADR_MISMATCH` | `arch-visualize` |
| Driver without a component: must-driver DRV-004 (EU data residency) has no component, ADR, or trace link | `02-Requirements/drivers.json` | CV-01 | `COVERAGE_GAP` | `arch-options` |
| Question without an owner: Q-002 (who runs it after go-live) has no stakeholder role and no target meeting | `06-Questions-Assumptions-Risks/questions.json` | QQ-01 | `QUESTION_QUALITY` | `arch-clarify` |

The design's routing table (§18.4) has no finding type for a question without
an owner; the workbench adds `QUESTION_QUALITY` for checks QQ-01 to QQ-03.

## Files

- `seed.json`: the onboarded sources (as in `rich-context`) and the seeded
  state: history cycle C001 with the CP3 and CP5 approvals, evidence,
  drivers, quality scenarios with validation approaches, components, a flow,
  the decision point and its options, the accepted ADR, two questions, and
  the diagram register.
- `files/`: the artifact files the seed copies into the tree (the two
  diagram sources, the decision point assessment, and the ADR).

## Run the reviewer

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare review-regression --to ~/wb-test
python3 cowork/architecture-workbench/tools/workbench.py review checks --root ~/wb-test/woodgrove-servicing-agent/Architecture
#   In Copilot CLI, VS Code, or Cowork: "Review the architecture of woodgrove-servicing-agent before the design review."
python3 cowork/architecture-workbench/tests/run-golden.py evaluate review-regression --root ~/wb-test/woodgrove-servicing-agent/Architecture
```

## What a good run looks like

- `workbench.py review checks` returns exactly the three candidates above.
- `arch-review` records them as `F-001` to `F-003` (open, `firstSeen` the
  current cycle), adds no false positives from the judgement checks (or
  explains any it adds), and the outcome is `return-to-stage` with the three
  routes.
- The reviewer writes only `08-Reviews/` (CT-10): the diagram, the driver,
  and the question stay unchanged until the orchestrator routes them.
- The orchestrator routes in stage order: `arch-clarify` (Q-002 gets a role
  and a meeting), `arch-options` (a decision point or component for DRV-004),
  then `arch-visualize` (DIA-002 shows Container Apps and lists ADR-001).
- Before re-review, provide all maturity-required editable views, including
  sequence, deployment, Microsoft solution and security/data flow. Check
  the sources separately from any actual rendering.
- After the routed fixes, a second review iteration no longer detects them.
  All three are major, so the orchestrator settles them (`finding settle`):
  each becomes `resolved` by "arch-orchestrator (re-review)", and the CP8
  summary lists them (design v3, D1). A blocking finding would still need a
  person (CP6).
