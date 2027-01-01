# Review checklist

The full checklist behind design §18.3. **Helper** means `review checks` raises a candidate finding; **you** means the reviewer judges it. The
type column is the finding type to use (see `finding-types.md`).

## Evidence

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| EV-01 | Every driver and quality scenario references at least one evidence item or is marked as an assumption | Helper | `MISSING_EVIDENCE` | major |
| EV-02 | No artifact presents `low` confidence content as confirmed (brief, diagrams with `confirmed` status, meeting pack) | You | `MISSING_EVIDENCE` | major; blocking in customer-facing material |
| EV-03 | Superseded evidence isn't used in current artifacts (drivers, scenarios, accepted ADRs) | Helper | `MISSING_EVIDENCE` or `STALE_DECISION` | major |
| EV-04 | Open conflicts are listed in the meeting pack | Helper | `MEETING_PACK_GAP` | major |
| EV-05 | Every open conflict has a resolution question | Helper | `CONFLICT` | major |
| EV-06 | An evidence statement names no party or term its source doesn't (quote, snapshot, or stored document) (v3.1). A sentence in the brief, an option or the reason of a decision that cites evidence names no product that this evidence doesn't mention | Helper | `MISSING_EVIDENCE` | minor; major for a product |
| EV-07 | Each cited statement about the solution strategy, the decisions and the options says what the words of its evidence say. Otherwise it becomes an assumption or something to check. A number that a decision rests on stands on its page with calculation and source | You | `MISSING_EVIDENCE` | major |

## Coverage and traceability

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| CV-01 | As soon as a part of the solution is designed: every `must` driver traces to at least one component or ADR | Helper | `COVERAGE_GAP` | major |
| CV-02 | Every component in the container view traces to a driver, quality scenario, or ADR | Helper | `UNNECESSARY_COMPONENT` | minor |
| CV-03 | Every quality scenario has a validation approach by M4 (checked from M3) | Helper | `COVERAGE_GAP` | minor |

## Consistency

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| CS-01 | Diagram components match the brief's building blocks (names and count) | You | `DIAGRAM_NARRATIVE_MISMATCH` | major |
| CS-02 | Accepted ADRs are reflected in diagrams | Helper | `DIAGRAM_ADR_MISMATCH` | major |
| CS-03 | Superseded ADRs aren't reflected | Helper | `DIAGRAM_ADR_MISMATCH` | major |
| CS-04 | Terminology is consistent (glossary) | You | `DIAGRAM_NARRATIVE_MISMATCH` | minor |
| CS-05 | Data flows match the security and data-flow view | You | `DIAGRAM_NARRATIVE_MISMATCH` | major |
| CS-06 | No sentence contradicts or only repeats the generated parts. Check every line in `compare` of `review checks`, also in diagram sources and open findings: does it still fit the answer? | You | `DIAGRAM_NARRATIVE_MISMATCH` | major; minor for a repetition |

## Completeness (by topic and Well-Architected pillar)

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| CP-01 | Identity and authorization described for each user-facing flow | You | `AMBIGUOUS_REQUIREMENT` or `INSUFFICIENT_DEPTH` | major |
| CP-02 | Data classification and residency addressed, or an open question exists | You | `AMBIGUOUS_REQUIREMENT` | major |
| CP-03 | Reliability targets defined, or an open question exists | You | `AMBIGUOUS_REQUIREMENT` | major |
| CP-04 | Observability and support ownership addressed | You | `INSUFFICIENT_DEPTH` | minor |
| CP-05 | AI: human approval for consequential actions, grounding, evaluation, content safety | You | `AMBIGUOUS_REQUIREMENT` or `UNVERIFIED_FEASIBILITY` | blocking when an agent takes consequential actions without approval; otherwise major |
| CP-06 | Cost drivers identified | You | `INSUFFICIENT_DEPTH` | minor |

Use the Azure Well-Architected pillars (Reliability, Security, Cost
Optimization, Operational Excellence, Performance Efficiency) as the lens for
CP-01 to CP-06, and STRIDE per trust boundary for the security view. A gap
is a finding only when nothing records it: an open question for it already
satisfies the check.

## Decision quality

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| DQ-01 | Three options considered; criteria stated before the choice | Helper | `WEAK_OPTIONS` | major |
| DQ-02 | Negative consequences documented | You | `UNSUPPORTED_RECOMMENDATION` | minor |
| DQ-03 | Conditional decisions list their conditions | Helper | `UNSUPPORTED_RECOMMENDATION` | minor |
| DQ-04 | Accepted ADRs name a person who accepted them (workbench addition) | Helper | `STALE_DECISION` | blocking |
| DQ-05 | Options are materially different (not variants of one) (workbench addition) | You | `WEAK_OPTIONS` | major |
| DQ-06 | The recommendation is consistent with the musts, the weighted criteria and an earlier condition that came true (workbench addition) | You | `UNSUPPORTED_RECOMMENDATION` | major |
| DQ-07 | Every technology decision fits its facts and `technology-decisions.md` and isn't shown as a person's choice. Only technologies are decided this way, never a rule or a risk (workbench addition) | You | `UNSUPPORTED_RECOMMENDATION` | major |
| DQ-08 | No technology decision is provisional although none of its facts is missing (workbench addition) | Helper | `UNSUPPORTED_RECOMMENDATION` | major |
| DQ-09 | After a new or changed must, the agenda says of every accepted decision that it still holds and why, or that it's decided again (workbench addition) | You | `STALE_DECISION` | major |

## Question quality

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| QQ-01 | Every open question has an owner role and a target meeting | Helper | `QUESTION_QUALITY` | major |
| QQ-02 | Questions are neutral and answerable by the stakeholder | You | `QUESTION_QUALITY` | minor |
| QQ-03 | No question deeper than the topic's allowed level | Helper | `QUESTION_QUALITY` | minor |
| QQ-04 | No question, card or meeting page asks to choose, confirm or rank a technology or whether to use AI; a product name only asks for a fact (workbench addition) | You | `QUESTION_QUALITY` | major |

## Process and record

| Check | Check | Decided by | Type | Default severity |
| --- | --- | --- | --- | --- |
| PR-01 | Cycle record complete; skill versions recorded | Helper | `RECORD_INCOMPLETE` | minor |
| PR-02 | Every diagram is rendered, or marked `renderStatus: source-only` (a warning, not a finding, when no renderer exists) | Helper | `RECORD_INCOMPLETE` | minor |
| MP-01 | Every open blocking finding is on the latest meeting pack's agenda (workbench addition, from §18.4 `MEETING_PACK_GAP`) | Helper | `MEETING_PACK_GAP` | major |
| MP-02 | No action or open item of the last agenda is missing without a reason, and no page that the person asked for (`arch-meeting`) (workbench addition) | You | `MEETING_PACK_GAP` | major |
| FE-01 | A design element depends on undocumented or unverified product behavior (workbench addition, from §18.4 `UNVERIFIED_FEASIBILITY`) | You | `UNVERIFIED_FEASIBILITY` | blocking if a decision depends on it; otherwise major |

Checks marked *workbench addition* aren't in the design's excerpt of §18.3.
They make the finding types of §18.4 reachable (`WEAK_OPTIONS`, `STALE_DECISION`,
`UNVERIFIED_FEASIBILITY`, and `MEETING_PACK_GAP` otherwise have no check that
raises them).
