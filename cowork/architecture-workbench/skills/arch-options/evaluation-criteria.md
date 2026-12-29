# Evaluation criteria

## Where criteria come from

State the criteria before you evaluate an option (design §14.1). Each
criterion has a source and a weight.

| Source | Example criterion | Reference in `criteria` |
| --- | --- | --- |
| A `must` or `should` driver | Single experience in Teams | `DRV-###` |
| A quality scenario | Availability: RTO <= 4h | `QAS-###` |
| A constraint | Only approved Azure services | `DRV-###` (type constraint) |
| A team criterion | Operability, time to MVP, skills fit, cost, lock-in | `null`, named in `name` |

Use 3–6 criteria. More dilutes the comparison.

## Weights

| Weight | Meaning |
| --- | --- |
| 3 | A `must` driver or a confirmed quality scenario: failing it rules the option out |
| 2 | A `should` driver, a draft quality scenario, or an important team criterion |
| 1 | Nice to have; breaks ties |

## Scores

| Score | Symbol | Meaning |
| --- | --- | --- |
| 3 | ●●● | Strong: meets the criterion with margin |
| 2 | ●●○ | Adequate: meets it, with effort or conditions |
| 1 | ●○○ | Weak: meets it poorly or not at all |

Record the scores in each option's `scores` (`{"Availability": 3, ...}`) and
in the comparison table. For a technology the weighted sum decides among the
options that no fact rules out (`technology-decisions.md`), and "Simple to run"
is always a criterion with weight 3. For a rule or a risk it only guides the
recommendation. A weight-3 criterion scored 1 needs a sentence on why the
option is still in the set.

## Trade-off analysis (ATAM style)

For each option, note:

- **Sensitivity points:** where a small change in a parameter changes the
  quality a lot (for example, the replication mode decides the RPO).
- **Trade-off points:** where improving one quality worsens another (for
  example, active-active improves availability and raises cost).
- **Risks and non-risks:** what might go wrong, and what was checked and is
  fine.

## Well-Architected lens

Check the criteria against the five pillars, and add a criterion when a
pillar matters for this decision and nothing covers it:

| Pillar | Criterion candidates |
| --- | --- |
| Reliability | Availability target, failure isolation, recovery time |
| Security | Identity model, network exposure, data protection |
| Cost Optimization | Run cost, licensing, cost predictability |
| Operational Excellence | Operability, deployment, observability, team skills |
| Performance Efficiency | Latency, throughput, scale limits |

## Making options materially different

Vary the **dominant trade-off**, not a parameter. Patterns that usually give
three real options:

| Decision type | Option axis |
| --- | --- |
| Capability | Buy (SaaS or a Microsoft 365 capability) · build · extend an existing system |
| Hosting | Fully managed platform · container platform · serverless |
| Integration | Synchronous API · event-driven · batch or file |
| Agent autonomy | Human approves every action · guardrails with approval for high impact · autonomous with after-the-fact review |
| Topology | Single region with backup · active-passive · active-active |
| Identity | User-delegated · application identity · hybrid with on-behalf-of |

## Anti-patterns (the reviewer raises `WEAK_OPTIONS` for these)

- **Variants:** "Container Apps with 2, 4, or 8 replicas".
- **Strawman:** an option nobody would choose, added to make another look
  good.
- **Filler "do nothing":** only include it when doing nothing is a real
  choice with a real cost.
- **Unequal depth:** one option fully worked out, two sketched.
- **Hidden preference:** advantages listed only for the recommended option.
