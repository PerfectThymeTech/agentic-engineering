# Disclosure rules

Every demo carries six disclosures (design §19.3). They stand complete in
`disclosures.md` next to the media and go along whenever the media is shared.
Prototype and video carry only the short notice and the two sentences of
`SKILL.md`. The publish gate checks that `disclosures.md` has a heading with
each of these exact phrases.

| Disclosure | What it must state |
| --- | --- |
| **Simulated vs implemented** | For each screen or step: simulated (mocked, scripted) or implemented (running code). Default: simulated |
| **Synthetic vs real data** | Which data is synthetic, and whether any real data appears (only if the manifest and the person allowed it) |
| **Verified vs illustrative integrations** | Which integrations a spike verified (SPK-###) and which are illustrative |
| **Known limitations** | What doesn't work, what's out of scope, what's simplified |
| **Not a commitment** | The demo shows a possible design, not a commitment to scope, features, dates, or price |
| **Date, cycle and design version** | The date, the cycle (C###), and the design state it represents (maturity, ADRs) |

## Rules

- Disclosures are written for the audience: plain language, no internal IDs
  without an explanation.
- When in doubt, call it simulated and illustrative.
- A demo with a missing or vague disclosure doesn't pass CP7b.

## `disclosures.md` skeleton

```markdown
# DEM-{###} disclosures – {title}

## Simulated vs implemented
| Step | Screen | Simulated or implemented |
| --- | --- | --- |
| 1 | {…} | simulated |

## Synthetic vs real data
All data in this demo is synthetic{, and so is the voice}. {Or: which real data, approved on {date} ({Q-###}).}

## Verified vs illustrative integrations
| Integration | Status | Basis |
| --- | --- | --- |
| {System} | illustrative | No spike yet |
| {System} | verified | SPK-### ({outcome}) |

## Known limitations
- {…}

## Not a commitment
This demo illustrates a possible design. It isn't a commitment to scope, features, timelines, or cost.

## Date, cycle and design version
{yyyy-mm-dd} · cycle {C###} · maturity {M#} · ADRs {ADR-### (status), …}
```
