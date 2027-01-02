# DP-001 – Hosting model for the experience layer
**Status:** decided · **Cycle:** C001 · **Blocked by:** none

> AI-generated option assessment. Raj Patel selected OPT-002 (CP3); ADR-001 records the decision.

## Criteria
| Criterion | Source | Weight |
|---|---|---|
| Availability (QAS-001) | DRV-006 | 3 |
| Time to MVP | DRV-002 | 3 |
| Operability | team | 2 |

## Options
### OPT-001 – Azure App Service
- **Fits when:** the API is a single web app with steady load.
- **Advantages:** familiar to the team; simple deployment slots.
- **Disadvantages:** less suited to the agent's background workers.
- **Risks:** scaling the orchestration separately is harder.
- **Evidence needed:** none.
- **Reversibility:** moderate

### OPT-002 – Azure Container Apps
- **Fits when:** several small services scale independently, including background workers.
- **Advantages:** scale to zero; per-service scaling; revisions for safe rollout.
- **Disadvantages:** newer to the operations team.
- **Risks:** operations skills need building.
- **Evidence needed:** landing zone permission for Container Apps is unverified; the deck identifies regions only.
- **Reversibility:** moderate

### OPT-003 – Azure Functions
- **Fits when:** the workload is event-driven and short-lived.
- **Advantages:** lowest idle cost.
- **Disadvantages:** long-running conversations and streaming are awkward.
- **Risks:** cold starts against the 5-second target (QAS-002).
- **Evidence needed:** cold-start measurements.
- **Reversibility:** expensive

## Comparison
| Criterion (weight) | OPT-001 | OPT-002 | OPT-003 |
|---|---|---|---|
| Availability (3) | ●●○ | ●●● | ●●○ |
| Time to MVP (3) | ●●● | ●●○ | ●●○ |
| Operability (2) | ●●● | ●●○ | ●○○ |
| **Weighted total** | 21 | 19 | 14 |

OPT-001 leads on weighted score. The earlier named selection of OPT-002 favored availability and independent scaling. That decision does not establish platform permission.

## Conditional recommendation
Recommended: OPT-002.

## What would change our mind
- A landing zone policy that blocks Container Apps.

## Decision
OPT-002 selected by Raj Patel on 2026-12-08 (CP3). ADR-001 records it.

## Links
- Drivers: DRV-001, DRV-002, DRV-006 · Quality scenarios: QAS-001, QAS-002 · ADR: ADR-001
