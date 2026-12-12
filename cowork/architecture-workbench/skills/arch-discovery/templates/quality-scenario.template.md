# {QAS-###} – {Quality}: {short name}

A quality attribute scenario in the SEI form (design §2, §8.6). Write one only
when every part is known; a missing part is a question, not a guess.

| Part | Value |
| --- | --- |
| **Source** | {Who or what triggers it, e.g. "Servicing user"} |
| **Stimulus** | {What happens, e.g. "Primary region outage"} |
| **Environment** | {Under which conditions, e.g. "Business hours"} |
| **Artifact** | {Which part of the system, e.g. "Agent experience layer"} |
| **Response** | {What the system does, e.g. "Service continues in the secondary region"} |
| **Measure** | {How we know, e.g. "RTO <= 4h, RPO <= 15 min"} |

- **Quality:** {availability | reliability | performance | scalability | security | privacy | compliance | operability | observability | cost | usability | accessibility | maintainability | interoperability | safety | other}
- **Status:** {draft | confirmed}
- **Drivers:** {DRV-###}
- **Evidence:** {EVD-###}
- **Validation (by M4):** {test, spike SPK-###, measurement, or customer sign-off}

## Register entry (`02-Requirements/quality-scenarios.json`)

```json
{
  "id": "QAS-005",
  "quality": "availability",
  "source": "Servicing user",
  "stimulus": "Primary region outage",
  "environment": "Business hours",
  "artifact": "Agent experience layer",
  "response": "Service continues in secondary region",
  "measure": "RTO <= 4h, RPO <= 15min",
  "status": "draft",
  "drivers": ["DRV-002"],
  "sourceRefs": ["EVD-020"],
  "validation": null
}
```

## Readable view (`02-Requirements/quality-scenarios.md`)

| Scenario | Quality | Stimulus → response | Measure | Status | Drivers |
| --- | --- | --- | --- | --- | --- |
| {QAS-005} | {availability} | {Primary region outage → continues in secondary region} | {RTO <= 4h, RPO <= 15 min} | {draft} | {DRV-002} |
