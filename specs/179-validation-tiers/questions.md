---
feature: 179-validation-tiers
gate: clarify
round: 3
status: answered
revision: 09cfa419ce6a5262f3c59e6764237e890bcacda5
presentation_id: P179e
---

# Clarification round 3 · P179e

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `@copilot P179e Q22: A, Q23: A`, or answer any ready item. `yes`
accepts that item's recommendation; omitted items stay open. You can give
a different short answer. These choices do not approve implementation.

## Ready

## Q22: Initial mapping

**Question:** Which paths should the initial advisory mapping cover? (A-FR-001)

Why it matters: The mapping determines which real drafts can receive a
focused suggestion, even though no required check is skipped.

**Recommended:** A — Keep the existing single path and report zero eligible
drafts honestly if none qualify.

| Option | Description |
| --- | --- |
| A | Retain only the existing latency path, reporting zero eligible drafts when applicable. |
| B | Include additional explicitly reviewed paths and report eligibility for each. |
| C | Use no focused mapping initially and classify all changes as full coverage. |
| Short | Provide a different short answer (up to five words). |

Depends on: none. Covers: [A-FR-001](spec.md#functional-requirements).
Premises: only the latency path is mapped today; unknown or mixed changes
remain full coverage; advice changes no executed checks. Consequence: the
choice determines initial scope and eligible population.

## Q23: Measured population

**Question:** Which real drafts should the initial performance evaluation cover? (A-FR-004, A-FR-005)

Why it matters: The sample and collection window determine what can actually
be measured and whether benefit is demonstrated.

**Recommended:** A — Use an identified historical sample without waiting
for future drafts, and disclose zero or unavailable observations.

| Option | Description |
| --- | --- |
| A | A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly. |
| B | A bounded prospective sample of real repository drafts after the advisory is available. |
| C | Both retrospective and prospective bounded samples, reported separately. |
| Short | Provide a different short answer (up to five words). |

Depends on: none. Covers: [A-FR-004/005 and acceptance](spec.md#acceptance-criteria).
Premises: no isolated main modification of the mapped path is known;
hypothetical savings do not establish benefit; missing observations must be
explicit. Consequence: the choice determines the sample, window and evidence.

## Blocked

None.

## Answers recorded

- Q22: A — Retain only the existing latency path, reporting zero eligible drafts when applicable. Answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513).
- Q23: A — Use a bounded retrospective sample of real repository drafts, reporting zero and missing data honestly. Answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513).

## Settled and historical context

- Q3: [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826263944)
  for [P179a](https://github.com/PerfectThymeTech/agentic-engineering/blob/7fb3e32933db2ebfbeff95e7a517c3e30cc0404e/specs/179-validation-tiers/questions.md)
  on `b0da223`: show actual coverage, revision, evidence and remaining work
  first, with expandable details. This layout remains applicable; advice is
  separate from actual evidence.
- [Q21's isolation question](https://github.com/PerfectThymeTech/agentic-engineering/blob/09cfa419ce6a5262f3c59e6764237e890bcacda5/specs/179-validation-tiers/questions.md)
  is superseded for the advisory scope by the
  [revised direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884),
  not answered as an isolation review. Independent execution, installation
  and activation remain on hold. Earlier findings remain in
  [research](research.md) and [gate history](gates.md).

<!-- Frozen presentation. Keep the options, recommendation, ready set and
revision unchanged until this round is answered or superseded.
{
  "presentation": {
    "gate": "clarify",
    "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5",
    "presentation_id": "P179e",
    "ready_ids": ["Q22", "Q23"],
    "prior_ids": ["P179a", "P179b", "P179c", "P179d"]
  },
  "presented": {
    "Q22": {"gate": "clarify", "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "presentation_id": "P179e", "status": "ready"},
    "Q23": {"gate": "clarify", "revision": "09cfa419ce6a5262f3c59e6764237e890bcacda5", "presentation_id": "P179e", "status": "ready"}
  },
  "decisions": {
    "Q22": "advisory-mapping-scope",
    "Q23": "measurement-population"
  }
}
-->
