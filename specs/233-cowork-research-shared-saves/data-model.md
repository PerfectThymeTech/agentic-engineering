# Workbench cycle data

| Record | Fields and invariants |
| --- | --- |
| Destination | Reuse project ID, immutable record ID, canonical group folder reference, current cycle, lock and backend. Current mapping, operator capability and access evidence are session-specific. A previous operator's write attestation is not current access. |
| Research | Authorized `web-public` source (title, public URL, publisher) and linked evidence (claim, consultation date, applicable version or scope, conclusion, unknowns, conflicting references). Unavailable search yields a gap, not a fabricated source. |
| Technical question | Distinguish technical-lead guidance from customer requirements and gate cards. Preserve existing six choices, question ID and answer events. Route customer gaps by owner, not to a second lead. |
| Round | Cycle-local ordered boundaries, limit 5 by default (5-10), question membership and explicit actor/time for each continuation. A pending card survives restart. A stopped cycle cannot silently ask more. Existing unmarked cycles retain their legacy interpretation. |
| Provisional brief | Explicit sparse discovery, actual brief and open owners, no target design, existing independent review evidence and generated pre-meeting pages. The committed status and next session identify the provisional state. |
| Save | Bind reviewed draft, base, destination, one writer, named confirmation and staged inventory. Compare original and proposed bytes per path, distinguish absent files and keep the publication marker last. Partial retry accepts only the same confirmed snapshot and known file states. Local verification is not cloud verification. |

Round transitions: active to pending question to answered or skipped; explain
retains that question. A boundary waits for Continue or Stop. Continue starts
a fresh budget, not a fresh history. No useful gaps ends the interview.
Review and confirmation remain independent of these transitions.

Publication: private draft, checked handoff, imported work, reviewed summary,
confirmed local commit or explicit partial/conflict. Never auto-promote a
draft, overwrite an unrelated record, or modify historical cycles on upgrade.

## Logical field constraints

- `Destination.recordId`: immutable project record identity;
  `Destination.sharepointRoot`: canonical group-owned folder for shared
  access; `Destination.access`: current session capability, not inherited.
- `Provisional.brief`: nonempty authored context;
  `Provisional.eligibility`: sparse discovery without an actual design.
- `Research.sourceId`: an authorized public reference for included evidence;
  `Research.scope`: applicability and limitations; `Research.consulted`:
  actual access date; `Research.conclusion`: supported, contradicted or
  unresolved, never blanket deployment proof.
- `TechnicalQuestion.audience`: technical lead or customer, separate from
  approval cards; `Round.limit`: integer 5 through 10, default 5;
  `Round.boundaries`: ordered explicit continuation history with actor and time.
- `Save.base` and `Save.destination`: checked original revision and record;
  `Save.inventory`: exact per-path original and proposed state;
  `Save.confirmation`: named person bound to the reviewed snapshot.
