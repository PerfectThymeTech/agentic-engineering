# Severity rubric

Pick the severity by the **consequence** of the finding, not by how sure you
are (design §18.5).

| Severity | Definition | Effect |
| --- | --- | --- |
| **Blocking** | A material decision can't reasonably be made, or the package would mislead the customer | Prevents every "ready" outcome; a person must decide its disposition (CP6) |
| **Major** | The work can proceed, but with substantial risk | Routed back while review iterations remain; must appear in the meeting pack |
| **Minor** | Unlikely to change the architecture | Fixed opportunistically; listed in the cycle summary |
| **Observation** | A suggestion | Informational |

## Calibration

- **Blocking** examples: an accepted ADR nobody accepted; a diagram the
  customer will see shows a decision that was superseded and the meeting is
  a decision review; an agent takes consequential actions with no human
  approval described; a decision depends on product behavior nobody
  verified.
- **Major** examples: a mandatory requirement without a part of the solution; an
  accepted ADR missing from every diagram; an open question with no
  stakeholder; an open conflict missing from the meeting pack.
- **Minor** examples: a component without recorded rationale; a missing
  `delta.md`; a diagram not rendered because no renderer was available.
- **Observation** examples: a clearer name for a component; a quality
  scenario that could be split.

## Rules

- Customer-facing material raises the stakes: the same inconsistency is one
  level more severe in a meeting pack or slide outline than in an internal
  register.
- Don't downgrade a finding because a fix is easy. Don't upgrade it because
  you found many of them; merge them instead.
- A finding the person accepted as a risk stays accepted. Don't raise it
  again unless the evidence changed; then reopen it with the reason.
