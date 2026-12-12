# ADR-001: Host the experience layer on Azure Container Apps

- **Status:** accepted
- **Date:** 2026-12-08 · **Cycle:** C001
- **Deciders:** Raj Patel · **Consulted:** Tomasz Nowak · **Informed:** Lena Hoffmann
- **Accepted by:** Raj Patel, 2026-12-08 (CP5)
- **Decision point:** DP-001 · **Confidence:** medium
- **Origin:** AI-generated draft by arch-adr; content reviewed by Raj Patel

## Context
The experience layer serves 400 agents in Microsoft Teams (DRV-001), must survive a region outage within four hours (QAS-001), and should answer status inquiries within five seconds at peak (QAS-002).

## Considered options
1. OPT-001 – Azure App Service
2. OPT-002 – Azure Container Apps
3. OPT-003 – Azure Functions

## Decision
Azure Container Apps (OPT-002): it scales the API and the orchestration workers independently and supports revision-based rollout, which fits the availability criterion best.

## Consequences
- Positive: independent scaling; safe rollouts.
- Negative: the operations team needs Container Apps skills.
- Risks: none registered yet.

## Conditions and open items
- None.

## Validation
- QAS-001 measured in a failover test before go-live.

## Reconsider if
- The landing zone blocks Container Apps, or the load profile changes fundamentally.

## Links
- Diagrams: none yet
- Evidence: EVD-010, EVD-011, EVD-013
