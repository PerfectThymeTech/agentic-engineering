# Architecture brief – {Project name}

**Status:** {not started | draft | candidate | decided} · **Cycle:** {C###} · **Maturity:** {M#} · **Updated:** {date}

> AI-assisted draft. Every statement cites its evidence (EVD-###), assumption
> (ASM-###), open question (Q-###), or decision (ADR-###). Reduced arc42
> outline (design §12.4).

<!--
Section owners: arch-discovery writes 1, 2, 3, 10, 12, 13; arch-adr writes
4 and 9; arch-visualize writes 5, 6, 7, 8 (with the diagram narratives);
arch-review checks that sections and diagrams agree (CS-01, CS-04).
-->

## 1. Goals and success criteria

- {Goal} ({DRV-###}; {EVD-###})

## 2. Constraints

| Constraint | Type (technical, organizational, regulatory) | Source |
| --- | --- | --- |
| {…} | {regulatory} | {DRV-###, EVD-###} |

## 3. Context and scope

{One paragraph.} See {DIA-001} (context view).

- **In scope:** {…}
- **Out of scope (MVP):** {…}

## 4. Solution strategy

Key decisions: {ADR-### – title (status)}.

## 5. Building blocks

Container view {DIA-002}. One line per component: {COMP-### name – responsibility – status}.

## 6. Runtime views

Key flows {FLW-###}, sequence diagrams {DIA-###}.

## 7. Deployment view

{If known; otherwise "Not yet known (Q-###)."}

## 8. Cross-cutting concepts

Identity, data, observability, AI safety: {…}

## 9. Decisions

| ADR | Title | Status | Decision point |
| --- | --- | --- | --- |
| {ADR-###} | {…} | {proposed} | {DP-###} |

## 10. Quality scenarios

| Scenario | Quality | Measure | Status |
| --- | --- | --- | --- |
| {QAS-###} | {availability} | {RTO <= 4h} | {draft} |

## 11. Risks and technical debt

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| {RSK-###} | {…} | {…} | {…} |

## 12. Open questions and assumptions

- Open questions: see the verification backlog ({n} items).
- Assumptions: {ASM-### – statement (status)}.

## 13. Glossary

| Term | Meaning |
| --- | --- |
| {…} | {…} |
