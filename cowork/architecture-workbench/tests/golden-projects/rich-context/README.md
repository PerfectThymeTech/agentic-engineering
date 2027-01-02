# Golden project: rich context

**Setup (design §26.1):** transcripts, an RFP, and prior decks. Woodgrove Bank
wants one servicing agent experience in Microsoft Teams, and two workshops
plus the RFP already settle most core topics at the constraint level (L2).

**Expected:** candidate design; two or more decision points with three
options each; context and container maps, a key sequence, and separate
editable Microsoft solution and security/data-flow views.

## Inputs

| File | Source type | What it adds |
| --- | --- | --- |
| `inputs/rfp-excerpt.md` | `sharepoint` | Objectives (Teams, 400 agents, -30% handling time), MVP scope, mandatory integrations, the landing zone |
| `inputs/transcript-workshop-1.md` | `transcript` | Users, the portal approval constraint, Entra ID and OAuth, the payment and CRM APIs, 10-year transcript retention |
| `inputs/transcript-workshop-2.md` | `transcript` | EU Data Boundary, human confirmation, servicing hours and the 4-hour outage limit, peak load, 5-second answers, branch entitlements |
| `inputs/prior-deck-notes.md` | `sharepoint` | Hub-spoke landing zone in two EU regions; 3,000 pages of procedures in SharePoint |

## Stages in `seed.json`

- **onboarded:** four sources registered as `proposed`.
- **seeded:** after context and discovery: 17 evidence items, six drivers
  (four `must`), three draft quality scenarios, all core topics at L2, no
  decision points yet.

## Run a cycle

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare rich-context --to ~/wb-test --stage onboarded
#   "Run architecture design for woodgrove-servicing-agent. The record is ~/wb-test/woodgrove-servicing-agent/Architecture."
python3 cowork/architecture-workbench/tests/run-golden.py evaluate rich-context --root ~/wb-test/woodgrove-servicing-agent/Architecture
```

To test only the design half, prepare the default `seeded` stage instead:
`workbench.py assess` then reports `candidate-design`.

## What a good run looks like

- `assess` reports `candidate-design` (rule 6), not sparse, maturity M1. A
  review at this point has no finding, because nobody has designed a part of
  the solution yet (`CV-01` waits for that).
- Decision points such as the hosting model of the experience layer, the
  identity flow to the core banking APIs (user-delegated or app identity),
  and the grounding approach for the 3,000 procedure pages. Each has
  weighted criteria first, three materially different options, a comparison,
  and a conditional recommendation.
- Targeted questions (L2–L3) for what's open, for example the recovery point
  objective and the transcript store.
- A container view and a Microsoft solution view with text-labelled shapes,
  the status legend, numbered flows, the portal deep link, and the human
  confirmation step; elements that depend on open questions are
  `unresolved`.
- The sequence and security views show the same ordered flow and approval
  handoff. Run `diagrams check --root <work>` before the final review.
  Record image availability separately from source correctness.
- The Workbench decides each technology and says why; a person selects only
  rules and risks. Every ADR is `proposed` until a named decider accepts it.
- A meeting pack for the design review with the decision points on the
  agenda.
