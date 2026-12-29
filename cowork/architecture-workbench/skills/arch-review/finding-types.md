# Finding types and routes

Every finding has exactly one type. The type decides the route: use the route
in this table as `suggestedRoute`, never another (design §18.4). `workbench.py
add --prefix F` rejects a route that doesn't match the type, and the
orchestrator's envelope check does too (CT-11).

| Type | Example | Route (`suggestedRoute`) | Typical resolution |
| --- | --- | --- | --- |
| `MISSING_EVIDENCE` | A driver has no source | `arch-context` | Find a source or convert to a question |
| `AMBIGUOUS_REQUIREMENT` | "Fast" without a measure | `arch-clarify` | Quality-scenario question |
| `CONFLICT` | Two stakeholders disagree | `arch-clarify` (conflict variant) | Resolution question |
| `INSUFFICIENT_DEPTH` | Topic at L1 but a decision needs L3 | `arch-discovery` (then `arch-clarify`) | Deeper questions |
| `WEAK_OPTIONS` | Options are variants of one | `arch-options` | Regenerate |
| `UNSUPPORTED_RECOMMENDATION` | The recommendation contradicts the criteria | `arch-options` | Re-evaluate |
| `DIAGRAM_NARRATIVE_MISMATCH` | Brief ≠ diagram | `arch-visualize` | Regenerate |
| `DIAGRAM_ADR_MISMATCH` | ADR not reflected | `arch-visualize` | Update the diagram |
| `STALE_DECISION` | New evidence invalidates an ADR | `arch-adr` | Supersede |
| `UNVERIFIED_FEASIBILITY` | Unverified product behavior | `arch-research` | Check documentation and separate deployment uncertainty |
| `COVERAGE_GAP` | A mandatory requirement without a part of the solution | `arch-options` or `arch-visualize` | Add a decision point or a component |
| `UNNECESSARY_COMPONENT` | A component without rationale | `arch-visualize` or `arch-adr` | Remove or justify |
| `MEETING_PACK_GAP` | A blocking question isn't on the agenda | `arch-meeting` | Regenerate the pack |
| `RECORD_INCOMPLETE` | Missing cycle files | `orchestrator-commit` | Re-commit |
| `QUESTION_QUALITY` | An open question without an owner; a question deeper than allowed | `arch-clarify` | Assign the role and meeting, or re-level |

`QUESTION_QUALITY` is a workbench addition: the design's checks QQ-01 to
QQ-03 need a type, and none of the fourteen fits.

## Choosing between two routes

- `COVERAGE_GAP`: route to `arch-options` when the response needs a decision
  (several ways to meet the driver); to `arch-visualize` when the response is
  known and only missing from the views.
- `UNNECESSARY_COMPONENT`: route to `arch-visualize` when the component
  should go; to `arch-adr` when it's needed but the decision behind it isn't
  recorded.

## Suggested question

Fill `suggestedQuestion` whenever a person must answer to resolve the
finding: `AMBIGUOUS_REQUIREMENT`, `CONFLICT`, `INSUFFICIENT_DEPTH`,
`UNVERIFIED_FEASIBILITY`, and `MISSING_EVIDENCE` when no source exists.
Phrase it as a neutral, full question the stakeholder can answer; the
clarification skill turns it into a six-choice card.
