---
feature: 450-finish-technology-decisions
gate: clarify
round: 1
status: answered
presentation_id: P450a
---

# Questions: clarify round 1

Answered: P450a Q1: A, Q2: A, Q3: A ([comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/461#issuecomment-8185460828)). The
[ledger](gates.md) records who decided. The answer narrows Q2: a product fact
keeps a decision provisional only if another option would win without it.

## Q1: A decision in a project that is still thin

**Question:** All facts of a technology decision are there, but the project knows little about other topics. Does the decision become final? (FR-003)

Why it matters: this kept two of the four example projects provisional. In `handbook-helper` the project had 2.8 facts per topic instead of 3.

**Recommended:** Option A: it matches the goal of the issue, and the first conversation stays as approved in #425.

| Option | Description |
| --- | --- |
| A | Yes. The decision depends only on its own facts. While one is missing in a thin project, it stays a provisional direction in text, as today |
| B | Yes, and a thin project also records provisional decisions with three compared options from the first conversation on |
| C | No. The project first needs enough facts on all topics |

Depends on: none. Covers: FR-003, FR-004.
Scope, premises and consequences: with B the first conversation gets longer, because each decision needs three options with scores. This changes the answer P425a Q3: B.

## Q2: A product fact that nobody has checked yet

**Question:** The facts from people are there, but the documentation doesn't confirm yet that the product can do it. Is the decision final? (FR-006)

Why it matters: the live test treated this in two ways, once as a condition and once as "recommended before acceptance".

**Recommended:** Option A: a wrong assumption about a product is the most likely reason for a wrong decision, and with one approval per project the Workbench normally checks it in the same run.

| Option | Description |
| --- | --- |
| A | No, if the fact could change the choice. It's named as missing like any other fact |
| B | Yes. It's only shown as something to check before the decision is accepted |

Depends on: none. Covers: FR-005, FR-006.
Scope, premises and consequences: with A a decision stays provisional when Cowork can't read public pages.

## Q3: Sites that one approval covers

**Question:** Which sites count as the maker's official documentation? (FR-010)

Why it matters: the list is fixed, so that an approval for documentation doesn't become one for the whole web.

**Recommended:** Option A: these sites hold product behavior, limits, licence descriptions and prices without marketing pages.

| Option | Description |
| --- | --- |
| A | learn.microsoft.com without its question and answer forum, support.microsoft.com and azure.microsoft.com |
| B | The same and www.microsoft.com, which also has marketing and licensing pages |
| C | Only learn.microsoft.com without its forum |

Depends on: none. Covers: FR-010, FR-012.
Scope, premises and consequences: sites of other makers keep one approval per page in every option.
