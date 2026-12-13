---
title: "Cowork Architecture Design Workbench – Detailed Implementation Design"
version: "3.0"
date: "2026-12-13"
status: "Implementation baseline – detailed"
owner: "Marvin Buss"
supersedes: "implementation-design-v2.md (v2.0)"
---

# Cowork Architecture Design Workbench – Detailed Implementation Design

> **Purpose of this document**
> This is the implementation-level specification for a Cowork-native architecture design process. It defines the skill hierarchy, file and folder structures, data schemas, process flows, interaction contracts, templates, review logic, optional spike and demo branches, persistence rules, test scenarios, and the delivery backlog. It is written so an engineer can build the skills without needing the original design conversation.

---

## Change log (v3)

v3 resolves the 33 gaps and contradictions, and the 3 platform facts (P1–P3), found while implementing v2. They're listed in [design-gaps.md](design-gaps.md); the previous version is kept as [implementation-design-v2.md](implementation-design-v2.md). The owner decided D1 (gap 8) and D2 (gaps 26, 31). Every other resolution is a default consistent with the design principles P1–P12.

| # | Gap | Resolution in v3 | Sections changed |
|---|---|---|---|
| 1 | §4.2 wrote to `cycles/`, `reviews/`, `options/`, … instead of the §6.1 numbered folders | §4.2 uses the §6.1 paths | §4.2 |
| 2 | One file per option (§4.2) vs one file per decision point (§6.1, §14.2) | One file per decision point: `03-Options/DP-###-{slug}.md` | §4.2 |
| 3 | `manifest.json` vs `project-manifest.json` | `00-Start-Here/project-manifest.json` everywhere | §4.2, §4.3 |
| 4 | Reviewer writes `reviews/` vs `08-Reviews/` | The reviewer writes only `08-Reviews/` | §4.3 |
| 5 | Top-level `version:` in the §28 skeletons | Versions live in `metadata.version` (Agent Skills format) | §5.1, §28.1–§28.4 |
| 6 | CP7 is one checkpoint, but §19.1 has two approvals | CP7a (storyboard) and CP7b (final media) | §9.4, §22 |
| 7 | Answer confidence `user-stated` isn't a confidence level | Allowed on `answer.confidence` only; evidence derived from an answer is `medium` until confirmed | §8.5, §11.2 |
| 8 | Who sets a finding `resolved` (D1, owner decision) | The orchestrator resolves non-blocking findings a re-review no longer detects (`finding settle`); blocking ones need a person (CP6); CP8 lists every automatic resolution | §4.2, §8.8, §8.11, §9.1, §9.4, §18.6, §18.7, §21.1, §26.1, §28.1, §28.3, §28.5, §28.6 |
| 9 | M4 and `ready-to-proceed-with-conditions` depend on each other | The outcome needs the M3 criteria; M4 needs that latest outcome plus validated assumptions and scenarios | §8.12, §18.6 |
| 10 | The lock is released after the manifest (the commit marker) | The lock is released inside the final manifest write | §8.3, §21.1, §21.2, §28.1 |
| 11 | No register for components and flows | `04-Diagrams/components.json` and `flows.json` | §6.1, §8.13 |
| 12 | Seven registers without a schema | 14 schemas plus `common.schema.json`; the other registers use named `$defs` | §5, §8.13 |
| 13 | No ADR register example | `decisions.json` item example | §8.13 |
| 14 | `cycle.json` lacks approvals and review iterations | `approvals`, `reviewIterations`, `lockHolder`, `baseCycle` (and optional `drafted`) | §6.1, §8.9, §8.10, §22 |
| 15 | No finding type for question quality | `QUESTION_QUALITY` → `arch-clarify` | §4.2, §18.3, §18.4 |
| 16 | Four finding types have no check that raises them | Checks DQ-04–DQ-06, EV-05, FE-01, MP-01, PR-02 | §18.3 |
| 17 | No precedence between review outcomes | Fixed order: whatever blocks progress comes first | §18.6 |
| 18 | Stored or computed maturity in the mode rules | Computed from the registers; the stored value changes at commit | §8.12, §9.3 |
| 19 | "Sparse": each core topic or on average | Computed M0, or fewer than 3 current evidence items per applicable core topic on average | §9.3, §12.3 |
| 20 | "Non-functional expectations" has no topic ID | `TOP-reliability` and `TOP-performance` | §9.3 |
| 21 | L3 needs a decision point (§12.2), but the procedure says level + 1 | Both enforced: L3 must block a decision point, L4 needs maturity M3 | §12.2, §18.3, §26.2, §28.2 |
| 22 | CP2 is "answer or defer", but the six choices have no defer | Deferral is the follow-up `unknown-verify → deferred` (owner and date), never a seventh choice | §8.5, §8.11, §9.4, §13.1, §13.6, §28.2 |
| 23 | When `explained` returns to `asked` | Choice 5 re-presents the same card: `asked` again, `explainCount` + 1 | §8.5, §8.11, §13.1, §13.2, §26.2, §28.2 |
| 24 | No way to test without SharePoint | `locations.backend` and `project.testRecord`; a test record makes R5 an exception and shows a banner; personal OneDrive still fails R5 for a real project | §6, §8.3, §10.2, §10.3, §28.4 |
| 25 | Spike environment has no manual option | `capabilities.spike.environment` adds `manual` | §8.3, §17.2, §17.3 |
| 26 | The lock when Cowork can't write the record (D2, owner decision) | Draft mode: Cowork drafts, the person's PC imports and commits with optimistic locking | §0.2, §4.3, §6.1, §9.1, §9.4, §10.2, §21.2, §21.3, §23, §28.1 |
| 27 | No source type for `meeting-outcome.md` | Type `meeting`; an accountable stakeholder's answers can be `confirmed` | §11.1, §20.1 |
| 28 | The icon version is recorded in four places | The manifest's `capabilities.iconPackageVersion` is the source of truth; diagrams record what they used; `VERSION.txt` files are informational | §5, §6.1, §8.3, §15.5, §15.7 |
| 29 | ID allocation when a file names an ID first | Registers and file and folder names reserve IDs; text mentions don't | §6.3 |
| 30 | Workspace pinning isn't documented, and Cowork Projects are private | A Workspace or Cowork Project is optional; `START-HERE.md` is always sufficient | §3.1, §7, §10.2, §10.3, §28.4 |
| 31 | Cowork's script runtime isn't documented (D2, owner decision) | Draft mode: when `workbench.py` can't run in Cowork, every deterministic check runs on the PC at import and commit | §0.2, §21.3, §27 |
| 32 | `LICENSE` in the repository layout | No separate license file; the host repository's license applies | §5 |
| 33 | Process checkpoints borrow a customer topic | Reserved topic `TOP-process` for checkpoint questions | §6.3, §8.5, §9.3, §9.4, §12.1, §12.3, §13.6, §18.3, §28.2 |
| P1 | Cowork can't delete files | Discarding a cycle in Cowork leaves its working files; the orchestrator lists them for manual deletion | §6.1, §21.2, §23 |
| P2 | Plugin skills can't reuse built-in skill names | Every skill name starts with `arch-`; `package-skills.py` checks it | §6.2 |
| P3 | Copilot Code is a separate tab | The person copies spike evidence and the link back into the spike folder | §17.3 |
| E1 | The §9.1 master-process diagram didn't parse in v2 | Editorial fix: label quoting only; the flow is unchanged | §9.1 |

---

## Table of contents

- [Change log (v3)](#change-log-v3)

0. [Document conventions and platform assumptions](#0-document-conventions-and-platform-assumptions)
1. [Purpose, scope and design principles](#1-purpose-scope-and-design-principles)
2. [Best-practice foundations](#2-best-practice-foundations)
3. [Solution architecture](#3-solution-architecture)
4. [Skill catalog and contracts](#4-skill-catalog-and-contracts)
5. [Skill source repository structure](#5-skill-source-repository-structure)
6. [Project SharePoint structure](#6-project-sharepoint-structure)
7. [Cowork Workspace configuration](#7-cowork-workspace-configuration)
8. [Project state model and schemas](#8-project-state-model-and-schemas)
9. [End-to-end process flows](#9-end-to-end-process-flows)
10. [Project onboarding](#10-project-onboarding)
11. [Context collection](#11-context-collection)
12. [Architecture discovery](#12-architecture-discovery)
13. [Clarification interaction contract](#13-clarification-interaction-contract)
14. [Architecture options](#14-architecture-options)
15. [Architecture visualization](#15-architecture-visualization)
16. [Decision and ADR capture](#16-decision-and-adr-capture)
17. [Optional technical spikes](#17-optional-technical-spikes)
18. [Independent architecture reviewer](#18-independent-architecture-reviewer)
19. [Optional demo and video generation](#19-optional-demo-and-video-generation)
20. [Meeting and presentation outputs](#20-meeting-and-presentation-outputs)
21. [Persistence, versioning and cycle commit](#21-persistence-versioning-and-cycle-commit)
22. [Security, privacy and governance](#22-security-privacy-and-governance)
23. [Error handling and resilience](#23-error-handling-and-resilience)
24. [Quality metrics and telemetry](#24-quality-metrics-and-telemetry)
25. [Implementation plan and backlog](#25-implementation-plan-and-backlog)
26. [Test strategy and acceptance scenarios](#26-test-strategy-and-acceptance-scenarios)
27. [Open items and items to verify](#27-open-items-and-items-to-verify)
28. [Appendices: SKILL.md skeletons and templates](#28-appendices-skillmd-skeletons-and-templates)

---

## 0. Document conventions and platform assumptions

### 0.1 Conventions

| Convention | Meaning |
|---|---|
| **MUST / MUST NOT** | Non-negotiable behavior; covered by acceptance tests |
| **SHOULD** | Default behavior; deviations must be documented |
| **MAY** | Optional behavior |
| `ID-###` | Stable identifiers; never reused, never renumbered |
| `{project}` | Project slug, e.g. `contoso-servicing-agent` |
| `{cycle}` | Zero-padded cycle number, e.g. `C003` |
| Mermaid | All process and structure diagrams in this document are Mermaid and can be rendered in GitHub, Azure DevOps wikis, and most Markdown viewers |

### 0.2 Platform assumptions (verify before implementation)

The design deliberately depends only on a small set of capabilities. Each must be confirmed in the target tenant during Sprint 0.

| # | Assumption | Used for | Fallback if not available |
|---|---|---|---|
| A1 | Cowork can load and execute custom skills (SKILL.md + supporting files) | All process logic | Package as one large skill with sections |
| A2 | A skill can invoke or hand off to another skill (sub-skill composition) | Orchestrator → sub-skills | Orchestrator loads sub-skill instructions as reference files |
| A3 | Cowork can read Microsoft 365 content: SharePoint, OneDrive, Teams, Outlook, meetings, transcripts | Context collection | User attaches sources manually; record gap |
| A4 | Cowork can create and update files in SharePoint (directly or via SharePoint MCP) | Persistence and cycle commit | Draft mode (§21.3): Cowork drafts the cycle; the person imports and commits it on a PC with the OneDrive-synced record |
| A5 | Cowork supports structured user choices (choice lists / adaptive interaction) | Clarification contract | Numbered text choices with "reply with 1–6"; default = 1 |
| A6 | Copilot Workspaces (or equivalent shared Cowork project context) can be shared with collaborators | Continuity | `00 Start Here` folder in SharePoint is the entry point |
| A7 | MCP servers can be registered for Cowork (e.g., SharePoint, GitHub, Azure DevOps, diagram rendering) | External data and actions | Manual export/import |
| A8 | Copilot Code (coding capability) is available for spikes and prototypes, and Cowork can run the deterministic helper `workbench.py` (Python 3) on the record | Optional spikes and demos; deterministic checks and the cycle commit | Spikes: repository + GitHub Copilot, or a developer (`manual`). Helper: draft mode (§21.3); the person's PC runs every check at import and commit |
| A9 | A renderer for diagrams (Mermaid, draw.io, or equivalent) is available in the execution environment | Visualization | Store source only; render manually |
| A10 | Official Microsoft architecture icon sets are approved for use in customer material | Microsoft solution diagrams | Text-labelled shapes with product names |

> **Rule:** The design MUST NOT depend on Copilot Chat. If a capability is only available in Chat, it is treated as unavailable.

> **Rule (v3):** If A4 or A8 doesn't hold, the cycle runs in draft mode (§21.3). The deterministic checks still run before anything reaches the record: on the person's PC, at import and commit.

---

## 1. Purpose, scope and design principles

### 1.1 Problem statement

Architecture work in customer engagements suffers from four recurring problems:

1. **Hidden assumptions** – underspecified topics are silently filled with plausible defaults.
2. **Lost continuity** – decisions and reasoning live in chats, heads and meeting recordings; new team members cannot reconstruct them.
3. **Late discovery of gaps** – inconsistencies between narrative, diagrams and decisions are found during customer reviews.
4. **Slow meeting preparation** – each next call requires manual compilation of open topics, diagrams and decisions.

### 1.2 Vision

A Cowork-native **architecture facilitator** that guides the people involved through the design process, helps them make defensible decisions, exposes what is underspecified, and turns every cycle into durable artifacts and a ready-to-use package for the next customer discussion.

### 1.3 Scope

| In scope | Out of scope (this release) |
|---|---|
| Architecture design process only (discovery → clarification → options → design → review → next meeting) | Requirements engineering beyond architecture drivers; development, testing, deployment, operations processes |
| Project onboarding (Workspace, SharePoint, prerequisites) | Automated provisioning of Azure resources |
| Evidence collection from M365 and approved external sources | Ingesting data the user has no permission to access |
| Clarification questions with the fixed six-choice contract | Free-form chatbot conversations |
| C4 and Microsoft-icon diagrams | Pixel-perfect marketing visuals |
| ADR capture | Autonomous decisions |
| Independent reviewer with backward routing | Reviewer auto-fixing artifacts |
| Optional technical spikes (explicit opt-in) | Production code |
| Optional demo prototypes / videos (explicit opt-in) | Committed product demos |
| Meeting pack and slide outline | Final slide design (user builds deck from outputs) |
| Cowork as only user surface | Copilot Chat, Teams bots, custom web UI |

### 1.4 Design principles

| # | Principle | Implementation consequence |
|---|---|---|
| P1 | **Cowork only** | All entry points, choices and outputs happen in Cowork |
| P2 | **Unknown beats assumption** | "I don't know" is option 1 and the default; creates an open question, never an assumption |
| P3 | **Broad before deep** | Progressive depth L0→L4 per topic |
| P4 | **Humans decide** | Options are recommendations; ADRs are accepted only by named humans |
| P5 | **Independent review** | Reviewer is a separate skill with read-only access to artifacts |
| P6 | **Every finding has a route** | Reviewer findings map to an earlier stage |
| P7 | **Durable by default** | SharePoint is the system of record; nothing lives only in conversation |
| P8 | **Optional is opt-in** | Spikes and demos require explicit approval each time |
| P9 | **Structured artifacts** | Skills exchange JSON/YAML + Markdown, not prose only |
| P10 | **Simple first** | Thin orchestrator; split skills only when they diverge |
| P11 | **Traceable** | Driver → requirement → component → decision → validation |
| P12 | **Iterative** | Each cycle produces diagrams + open topics; maturity grows over cycles |

---

## 2. Best-practice foundations

The process combines well-established architecture practices. Skills reference them explicitly so outputs are recognizable to architects.

| Practice | Used in | How it is applied |
|---|---|---|
| **C4 model** (Context, Container, Component, Code) | Visualization | Context and Container are mandatory views; Dynamic and Deployment are optional |
| **Architecture Decision Records** (Nygard style / MADR) | Decision capture | One decision per ADR; statuses proposed/accepted/rejected/superseded/deprecated |
| **Quality attribute scenarios** (SEI QAW / ATAM style: source, stimulus, environment, artifact, response, measure) | Discovery, clarification | Non-functional requirements captured as measurable scenarios |
| **ATAM-style trade-off analysis** (sensitivity points, trade-offs, risks) | Options, reviewer | Options evaluated against quality scenarios; risks and non-risks recorded |
| **arc42** section structure | Architecture brief | Brief follows a reduced arc42 outline |
| **Azure Well-Architected Framework** pillars (Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency) | Reviewer completeness, question bank | Pillars form review dimensions |
| **Microsoft Cloud Adoption Framework** (landing zone, governance) | Discovery, question bank | Platform prerequisites and governance questions |
| **Microsoft Responsible AI Standard principles** | Reviewer, question bank (AI workloads) | Human oversight, transparency, safety questions for agentic systems |
| **STRIDE threat categories** | Security view, reviewer | Lightweight threat prompts per trust boundary |
| **Timeboxed spikes** (agile practice) | Spike skill | Falsifiable question, timebox, throwaway code |
| **Docs-as-code** | Persistence | Markdown + diagram source stored and versioned |

---

## 3. Solution architecture

### 3.1 System context

```mermaid
flowchart LR
    U["Architect / Engineer<br/>(primary user)"]
    C["Collaborators<br/>(PM, CSA, SE, new joiners)"]
    CU["Customer stakeholders<br/>(indirect, via meetings)"]

    subgraph COW["Microsoft 365 Copilot Cowork"]
        WB["Architecture Design Workbench<br/>(orchestrator + skills)"]
    end

    M365["Microsoft 365 content<br/>SharePoint, Teams, Outlook,<br/>Meetings, Transcripts, Recordings"]
    SP["Project SharePoint library<br/>(system of record)"]
    WS["Copilot / Cowork Workspace<br/>(optional shared context)"]
    EXT["External sources<br/>Microsoft Learn, public docs,<br/>vision docs on GitHub"]
    MCP["MCP servers<br/>SharePoint, GitHub, ADO,<br/>diagram renderer"]
    CODE["Copilot Code<br/>(optional spikes / prototypes)"]
    VID["Recording / rendering tool<br/>(optional demo video)"]

    U --> WB
    C --> WB
    CU -. "answers via meetings" .-> M365
    WB --> M365
    WB <--> SP
    WB <--> WS
    WB --> EXT
    WB <--> MCP
    WB -. "opt-in" .-> CODE
    WB -. "opt-in" .-> VID
```

### 3.2 Logical layers

```mermaid
flowchart TB
    subgraph L1["Experience layer"]
        CW["Cowork session<br/>choices, checkpoints, outputs"]
    end
    subgraph L2["Process layer"]
        OR["Architecture Design Orchestrator"]
    end
    subgraph L3["Skill layer"]
        S0["Onboarding"]:::core
        S1["Context Collection"]:::core
        S2["Discovery"]:::core
        S3["Clarification"]:::core
        S4["Options"]
        S5["Visualization"]
        S6["ADR Capture"]
        S7["Tech Spike (opt)"]:::opt
        S8["Reviewer"]:::core
        S9["Demo (opt)"]:::opt
        S10["Meeting & Presentation"]:::core
    end
    subgraph L4["Knowledge & state layer"]
        WSP["Workspace"]
        MAN["project-manifest.json"]
        STATE["state/*.json registers"]
    end
    subgraph L5["Durable record layer"]
        SPL["SharePoint project library"]
    end
    subgraph L6["Integration layer"]
        G["M365 grounding"]
        MC["MCP connectors"]
        CC["Coding capability"]
        RR["Diagram renderer"]
    end
    subgraph L7["Governance layer"]
        GOV["Permissions, sensitivity labels,<br/>retention, audit"]
    end

    CW --> OR --> L3
    L3 --> L4 --> L5
    L3 --> L6
    L5 --- GOV
    classDef core fill:#DDEBF7,stroke:#1F4E78
    classDef opt fill:#FFF2CC,stroke:#BF9000,stroke-dasharray: 4 3
```

### 3.3 Component responsibilities

| Component | Owns | Does NOT own |
|---|---|---|
| Orchestrator | Mode selection, routing, checkpoints, cycle lifecycle, commit gate | Domain reasoning, question wording, diagrams, review judgement |
| Sub-skills | Their artifact type and its quality | Routing decisions, persistence location decisions |
| Reviewer | Findings, severity, suggested route, readiness outcome | Changing artifacts, accepting decisions |
| Workspace | Live shared context, pointers to canonical files | Being the only copy of anything |
| SharePoint | Canonical artifacts, history, permissions | Process logic |
| MCP | Access to external systems and actions | Business logic |

---

## 4. Skill catalog and contracts

### 4.1 Skill hierarchy

```mermaid
flowchart TB
    O["arch-orchestrator<br/>(Uber skill)"]
    O --> ON["arch-onboarding"]
    O --> CC["arch-context"]
    O --> DI["arch-discovery"]
    O --> CL["arch-clarify"]
    O --> OP["arch-options"]
    O --> VI["arch-visualize"]
    O --> AD["arch-adr"]
    O -.-> SP["arch-spike (optional)"]
    O --> RV["arch-review"]
    O -.-> DE["arch-demo (optional)"]
    O --> MT["arch-meeting"]
    RV -- "findings + route" --> O
```

### 4.2 Skill contracts

Every skill follows the same envelope: **inputs** (read from state), **outputs** (written to state + artifacts), **preconditions**, **postconditions**, and **user interactions**. Paths are relative to `{project}/Architecture/` and follow the §6.1 tree.

| Skill ID | Trigger | Reads | Writes | User interaction | Postcondition |
|---|---|---|---|---|---|
| `arch-orchestrator` | User starts or resumes "architecture design" in Cowork | `00-Start-Here/project-manifest.json`, `11-Cycle-History/cycle-log.json`, `08-Reviews/findings.json` | `11-Cycle-History/{cycle}/` (`cycle.json`, `cycle-summary.md`, `delta.md`, `envelopes/`), `08-Reviews/findings.json` (only to settle findings a re-review no longer detects, §18.7), and at commit `cycle-log.json`, `START-HERE.md`, `current-status.md`, `project-manifest.json` (last) | Mode confirmation, checkpoints | Cycle committed, explicitly paused, or drafted for a PC commit (§21.3) |
| `arch-onboarding` | No valid manifest | — | `00-Start-Here/project-manifest.json`, the §6.1 folder tree, empty registers, `11-Cycle-History/C000/` | Onboarding questions (six-choice) | `readiness.status = ready` or `ready-with-exceptions` |
| `arch-context` | Every cycle start; reviewer route `MISSING_EVIDENCE` | `01-Evidence/sources.json` | `01-Evidence/sources.json`, `evidence.json`, `conflicts.json`, `context-summary.md`, `snapshots/{cycle}/` | Source inclusion confirmation | Every evidence item has source, date, confidence |
| `arch-discovery` | Sparse context or new topic | `01-Evidence/evidence.json` | `02-Requirements/drivers.json`, `quality-scenarios.json`, `topic-depth-map.json`, `traceability.json`; scope sections of `00-Start-Here/architecture-brief.md` | None or minimal | Topics have depth level assigned |
| `arch-clarify` | Open topics with gaps; reviewer routes `AMBIGUOUS_REQUIREMENT`, `CONFLICT`, `QUESTION_QUALITY` | drivers, evidence, questions, depth map | `06-Questions-Assumptions-Risks/questions.json`, `assumptions.json`, `verification-backlog.md`; depth levels raised by answers | Six-choice questions | Each asked question has status |
| `arch-options` | Decision point identified | drivers, quality scenarios, constraints | `03-Options/options.json`, `03-Options/DP-###-{slug}.md` (one file per decision point) | Option selection (six-choice) | Exactly 3 options per decision point |
| `arch-visualize` | Design changed; reviewer route `DIAGRAM_NARRATIVE_MISMATCH`, `DIAGRAM_ADR_MISMATCH` | components, flows, decisions | `04-Diagrams/src/*`, `04-Diagrams/rendered/{cycle}/*`, `diagrams.json`, `components.json`, `flows.json` | Optional view selection | Every diagram has legend, status markers, cycle id |
| `arch-adr` | Option selected / decision made | options, answers | `05-Decisions/ADR-###-{slug}.md`, `05-Decisions/decisions.json` | Decision confirmation, decider name | ADR status set by human |
| `arch-spike` | Feasibility uncertainty + user approval | question, constraints | `07-Technical-Spikes/SPK-###-{slug}/*`, `07-Technical-Spikes/spikes.json` | Spike approval (six-choice), results review | Spike closed with outcome |
| `arch-review` | End of cycle; material change; before customer review | all registers + artifacts | `08-Reviews/findings.json`, `08-Reviews/{cycle}/review.json`, `review-report.md` | Findings presentation | Outcome + routes |
| `arch-demo` | Explicit user request | design, diagrams, storyboard | `10-Demonstrations/DEM-###-{slug}/*`, `10-Demonstrations/demos.json` | Demo type, storyboard approval, final approval | Demo with disclosures |
| `arch-meeting` | Cycle end | questions, findings, decisions, diagrams | `09-Meeting-Packs/{yyyy-mm-dd}-{slug}/agenda.md`, `question-sheet.md`, `slide-outline.md`; draft `11-Cycle-History/{cycle}/cycle-summary.md` | Optional prioritization | Pack generated |

### 4.3 Skill composition rules

1. Sub-skills MUST NOT call each other directly; only the orchestrator routes.
2. Sub-skills MUST return a **result envelope** (section 8.10).
3. Sub-skills MUST NOT write to `00-Start-Here/project-manifest.json`; only the orchestrator does, as the last write of a commit (onboarding is the exception on creation).
4. Reviewer has read-only access to all artifacts; it writes only to `08-Reviews/` (CT-10) and never sets a finding's disposition (§18.7).
5. Optional skills are invoked only when `manifest.capabilities.{spike|demo}.enabled = true` **and** the user approved in the current cycle.
6. Skills write to the working copy, never to the record. In draft mode (§21.3) the working copy is the draft folder.

---

## 5. Skill source repository structure

The skills themselves are maintained as code in a repository (GitHub or Azure DevOps) and published to Cowork. This keeps skill versions reviewable. In this repository the workbench lives in `cowork/architecture-workbench/`. It has no `LICENSE` of its own: the host repository's license applies.

```text
cowork/architecture-workbench/
├── README.md                          # What the workbench is, how to install skills in Cowork
├── CHANGELOG.md                       # Skill version history (semver)
├── docs/
│   ├── implementation-design.md       # This document (v3)
│   ├── implementation-design-v2.md    # The previous version (v2.0)
│   ├── design-gaps.md                 # Gaps found while implementing v2, resolved in v3
│   ├── vision.md                      # Link/summary of agentic-engineering vision
│   ├── platform-verification.md       # Results of assumption checks A1–A10
│   └── operating-guide.md             # How users run a cycle
├── skills/
│   ├── arch-orchestrator/
│   │   ├── SKILL.md                   # Entry point, modes, routing table, checkpoints
│   │   ├── routing-table.md           # Finding type → stage mapping
│   │   ├── modes.md                   # Discovery / candidate / decision / validation / review / follow-up
│   │   └── checkpoints.md             # Mandatory human checkpoints
│   ├── arch-onboarding/
│   │   ├── SKILL.md
│   │   ├── readiness-checklist.md
│   │   ├── folder-structure.md        # Canonical SharePoint tree (section 6)
│   │   └── templates/
│   │       ├── project-manifest.template.json
│   │       ├── start-here.template.md
│   │       └── raci.template.md
│   ├── arch-context/
│   │   ├── SKILL.md
│   │   ├── source-types.md
│   │   ├── confidence-rubric.md
│   │   └── templates/context-summary.template.md
│   ├── arch-discovery/
│   │   ├── SKILL.md
│   │   ├── topic-taxonomy.md          # Topics and depth levels (section 12)
│   │   └── templates/
│   │       ├── architecture-brief.template.md
│   │       └── quality-scenario.template.md
│   ├── arch-clarify/
│   │   ├── SKILL.md
│   │   ├── question-contract.md       # Six-choice contract (section 13)
│   │   ├── question-bank/
│   │   │   ├── business-context.md
│   │   │   ├── users-and-channels.md
│   │   │   ├── identity-and-access.md
│   │   │   ├── data.md
│   │   │   ├── integration.md
│   │   │   ├── ai-and-agents.md
│   │   │   ├── reliability.md
│   │   │   ├── security-and-compliance.md
│   │   │   ├── operations.md
│   │   │   ├── cost.md
│   │   │   └── delivery-constraints.md
│   │   └── templates/question.template.md
│   ├── arch-options/
│   │   ├── SKILL.md
│   │   ├── evaluation-criteria.md
│   │   └── templates/option-assessment.template.md
│   ├── arch-visualize/
│   │   ├── SKILL.md
│   │   ├── c4-conventions.md
│   │   ├── microsoft-diagram-conventions.md
│   │   ├── legend-and-status-styles.md
│   │   ├── icon-catalog.json          # Product → icon file mapping (versioned)
│   │   └── templates/
│   │       ├── c4-context.template.mmd
│   │       ├── c4-container.template.mmd
│   │       ├── sequence.template.mmd
│   │       └── ms-solution.template.drawio
│   ├── arch-adr/
│   │   ├── SKILL.md
│   │   └── templates/adr.template.md
│   ├── arch-spike/
│   │   ├── SKILL.md
│   │   ├── coding-capability-interface.md
│   │   └── templates/
│   │       ├── spike-plan.template.md
│   │       └── spike-result.template.md
│   ├── arch-review/
│   │   ├── SKILL.md
│   │   ├── review-checklist.md
│   │   ├── severity-rubric.md
│   │   ├── finding-types.md
│   │   └── templates/review-report.template.md
│   ├── arch-demo/
│   │   ├── SKILL.md
│   │   ├── disclosure-rules.md
│   │   └── templates/
│   │       ├── storyboard.template.md
│   │       └── narration-script.template.md
│   └── arch-meeting/
│       ├── SKILL.md
│       └── templates/
│           ├── agenda.template.md
│           ├── question-sheet.template.md
│           ├── slide-outline.template.md
│           └── cycle-summary.template.md
├── schemas/                           # 14 entity schemas + common.schema.json; registers without their own file use $defs
│   ├── common.schema.json             # Shared definitions: IDs, approvals, history, register wrapper
│   ├── project-manifest.schema.json
│   ├── evidence.schema.json           # EVD; $defs source (SRC), conflict (CFL)
│   ├── question.schema.json           # Q; $defs topicDepth (topic depth map)
│   ├── assumption.schema.json         # ASM; $defs risk (RSK)
│   ├── driver.schema.json             # DRV; $defs traceLink (traceability)
│   ├── quality-scenario.schema.json
│   ├── option.schema.json             # OPT; $defs decisionPoint (DP)
│   ├── decision.schema.json           # ADR register
│   ├── diagram.schema.json            # DIA; $defs component (COMP), flow (FLW)
│   ├── spike.schema.json
│   ├── finding.schema.json            # F; $defs review (review.json)
│   ├── demo.schema.json
│   ├── cycle.schema.json              # cycle.json; $defs cycleLogEntry (cycle log)
│   └── result-envelope.schema.json
├── assets/
│   └── icons/                         # Approved Microsoft icon package (version pinned); none approved yet
│       └── VERSION.txt                # Informational; the manifest's capabilities.iconPackageVersion is the source of truth
├── tests/
│   ├── golden-projects/
│   │   ├── sparse-first-call/         # Little context → discovery mode expected
│   │   ├── rich-context/              # Candidate design expected
│   │   ├── conflicting-sources/       # Conflicts must be surfaced
│   │   └── review-regression/         # Known inconsistencies reviewer must find
│   ├── contract-tests/
│   │   ├── six-choice-order.test.md
│   │   ├── default-unknown.test.md
│   │   └── reviewer-routing.test.md
│   ├── test_workbench.py              # Unit tests of the helper
│   ├── test_contracts.py              # CT-01 to CT-14
│   ├── test_golden_projects.py        # Golden projects (run-golden.py prepares and evaluates them)
│   └── evaluation-rubric.md
└── tools/
    ├── workbench.py                   # Deterministic helper (stdlib only): IDs, mode, maturity, depth, routes, review outcome, gates, lock, cycle start/import/commit
    ├── validate-schemas.py            # JSON schema validation for state files
    ├── lint-artifacts.py              # Checks IDs, links, required sections
    ├── render-diagrams.sh             # Mermaid / draw.io rendering
    ├── install-skills.py              # Installs the arch-* skills (with scripts/workbench.py) for Copilot CLI, VS Code, or a Cowork skills folder
    └── package-skills.py              # Cowork upload zips; checks Cowork's limits and skill names
```

### 5.1 Skill versioning

| Item | Rule |
|---|---|
| Version format | Semantic versioning per skill: `MAJOR.MINOR.PATCH` |
| MAJOR | Contract change (schema, routing, six-choice behavior) |
| MINOR | New capability, new templates, new question bank content |
| PATCH | Wording, bug fixes |
| Front matter | `metadata.version` in each `SKILL.md` (Agent Skills format), never a top-level `version:`. All twelve skills are at 1.1.0 with v3 |
| Recording | Every cycle records the skill versions used in `cycle.json.skillVersions` |
| Compatibility | Orchestrator declares compatible sub-skill major versions |

---

## 6. Project SharePoint structure

One library (or folder) per project in a **group-owned** site (Team site of the engagement). Never personal OneDrive as system of record. A **test record** (`project.testRecord: true`, §8.3) may live in a local folder or personal OneDrive; it's never a system of record (§10.2 R5).

### 6.1 Folder tree with files

```text
{project}/Architecture/
├── 00-Start-Here/
│   ├── START-HERE.md                     # Human entry point for new joiners
│   ├── project-manifest.json             # Machine-readable project state + pointers
│   ├── architecture-brief.md             # Current consolidated architecture description
│   ├── current-status.md                 # Stage, maturity, blockers, next meeting
│   └── raci.md                           # Owners, deciders, reviewers, contributors
├── 01-Evidence/
│   ├── sources.json                      # Source register (SRC-###)
│   ├── evidence.json                     # Evidence ledger (EVD-###)
│   ├── conflicts.json                    # Conflicts (CFL-###)
│   ├── context-summary.md                # Latest reconciled understanding
│   └── snapshots/
│       └── {cycle}/                      # Extracts/notes captured at that cycle
├── 02-Requirements/
│   ├── drivers.json                      # Business goals, constraints, drivers (DRV-###)
│   ├── quality-scenarios.json            # QAS-###
│   ├── quality-scenarios.md              # Human-readable view
│   ├── topic-depth-map.json              # Topic → current depth level L0–L4
│   └── traceability.json                 # DRV → QAS → COMP → ADR → VAL links
├── 03-Options/
│   ├── options.json                      # Decision points (DP-###) and options (OPT-###)
│   └── DP-###-{slug}.md                  # Option assessment per decision point
├── 04-Diagrams/
│   ├── diagrams.json                     # Diagram register (DIA-###)
│   ├── components.json                   # Component register (COMP-###), added in v3
│   ├── flows.json                        # Interaction flow register (FLW-###), added in v3
│   ├── src/
│   │   ├── DIA-001-c4-context.mmd
│   │   ├── DIA-002-c4-container.mmd
│   │   ├── DIA-003-ms-solution.drawio
│   │   ├── DIA-004-sequence-{flow}.mmd
│   │   └── DIA-005-security-dataflow.drawio
│   ├── rendered/
│   │   ├── {cycle}/DIA-###-{slug}.svg
│   │   └── {cycle}/DIA-###-{slug}.png
│   └── icons/VERSION.txt                 # Informational copy of capabilities.iconPackageVersion, refreshed at commit
├── 05-Decisions/
│   ├── decisions.json                    # Decision register
│   └── ADR-###-{slug}.md
├── 06-Questions-Assumptions-Risks/
│   ├── questions.json                    # Q-###
│   ├── assumptions.json                  # ASM-###
│   ├── risks.json                        # RSK-###
│   └── verification-backlog.md           # "Verify with customer" list, grouped by stakeholder
├── 07-Technical-Spikes/
│   ├── spikes.json
│   └── SPK-###-{slug}/
│       ├── spike-plan.md
│       ├── spike-result.md
│       ├── evidence/                     # Logs, screenshots, outputs
│       └── code-link.md                  # Repo/branch link; code is not stored here
├── 08-Reviews/
│   ├── findings.json                     # All findings (F-###) across cycles
│   └── {cycle}/
│       ├── review.json
│       └── review-report.md
├── 09-Meeting-Packs/
│   └── {yyyy-mm-dd}-{meeting-slug}/
│       ├── agenda.md
│       ├── question-sheet.md
│       ├── slide-outline.md
│       ├── diagrams/                     # Copies/links of rendered diagrams for slides
│       └── meeting-outcome.md            # Filled after the meeting
├── 10-Demonstrations/
│   ├── demos.json
│   └── DEM-###-{slug}/
│       ├── storyboard.md
│       ├── narration-script.md
│       ├── disclosures.md
│       ├── prototype-link.md
│       └── media/                        # Approved video/GIF only
└── 11-Cycle-History/
    ├── cycle-log.json                    # Ordered list of cycles
    └── {cycle}/
        ├── cycle.json                    # Inputs, skills, versions, outputs, deltas, approvals
        ├── cycle-summary.md              # What changed and why
        ├── delta.md                      # Diff of registers vs previous cycle
        └── envelopes/                    # Checked result envelopes, NN-{skill}.json (audit), added in v3
```

Two folders may appear next to the record. Neither is part of it, and neither is ever committed as such:

- `{project}/Architecture-work/`: the working copy of the open cycle, made by `cycle start` (direct mode) or `cycle import` (draft mode, on the PC). It's the default for `--work`; any other dedicated folder works too. It carries a marker file naming the record it was copied from. The commit writes its changes into the record (§21.1).
- `{project}/Architecture-drafts/{cycle}/`: a cycle Cowork drafted because it couldn't write the record or run `workbench.py` (draft mode, §21.3). It holds only the files Cowork created or changed, at their record paths. `cycle import` reads it. Delete it by hand after the commit (Cowork can't delete files, P1).

### 6.2 Naming rules

| Item | Pattern | Example |
|---|---|---|
| Project slug | lowercase, hyphenated | `contoso-servicing-agent` |
| Cycle | `C` + 3 digits | `C004` |
| IDs | `PREFIX-###` | `Q-017`, `ADR-005`, `F-031` |
| Markdown artifacts | `{ID}-{slug}.md` | `ADR-005-hosting-model.md` |
| Rendered diagrams | `{cycle}/{ID}-{slug}.{svg|png}` | `C004/DIA-002-c4-container.svg` |
| Meeting packs | `{yyyy-mm-dd}-{slug}` | `2027-01-14-design-review-2` |
| Skill names | `arch-{name}`, kebab-case, equal to the skill's folder name; never a built-in Cowork skill name such as `meetings` or `email` (P2, checked by `package-skills.py`) | `arch-clarify` |

### 6.3 ID prefixes

| Prefix | Entity | Prefix | Entity |
|---|---|---|---|
| `SRC` | Source | `DP` | Decision point |
| `EVD` | Evidence item | `OPT` | Option |
| `CFL` | Conflict | `ADR` | Architecture decision record |
| `DRV` | Driver (goal/constraint) | `DIA` | Diagram |
| `QAS` | Quality attribute scenario | `COMP` | Architecture component |
| `TOP` | Topic | `FLW` | Interaction flow |
| `Q` | Question | `SPK` | Spike |
| `ASM` | Assumption | `F` | Review finding |
| `RSK` | Risk | `DEM` | Demo |
| `ACT` | Next action | `C` | Cycle |

- **ID allocation:** `workbench.py next-id <PREFIX>` returns the next free ID. Register items and file or folder names (for example `ADR-005-hosting-model.md`, `SPK-002-…/`) reserve an ID; mentions in text don't. So a skill can write a file that names its new ID before it registers the item.
- **Reserved topic:** `TOP-process` ("Process checkpoint") holds checkpoint questions only (§12.1, §13.6).

### 6.4 Permissions model

| Folder | Owners | Members (project team) | Visitors | Customer |
|---|---|---|---|---|
| 00–11 default | Full control | Edit | Read (optional) | No access by default |
| 09-Meeting-Packs (export copies) | Full | Edit | Read | Shared explicitly per file if required |
| 10-Demonstrations/media | Full | Edit | Read | Shared only after approval |

---

## 7. Cowork Workspace configuration

The Workspace is an **optional live working surface**; SharePoint is the **record**. A Workspace (or a Cowork Project) helps, but nothing depends on it: `START-HERE.md` is always sufficient to continue (CT-13). Cowork Projects are private to their owner, and whether Cowork can read or pin a Workspace is a tenant check (A6).

| Workspace element | Content | Rule |
|---|---|---|
| Name | `{Customer} – {Initiative} – Architecture` | Consistent naming for discoverability |
| Pinned instructions | "Use the Architecture Design Workbench. Canonical record: {SharePoint URL}. Start with `00-Start-Here/START-HERE.md`." | Set during onboarding, if a Workspace is used |
| Pinned sources | `00-Start-Here/*`, `context-summary.md`, `questions.json`, latest review report | Refreshed at each cycle commit |
| Linked sources | Project Team channel, key mail threads, meeting series | Recorded in `sources.json` |
| Members | Same as SharePoint project members | Onboarding checks parity |
| Not allowed | Being the only location of decisions, answers or diagrams | Enforced by commit gate |

**New joiner flow:** open `00-Start-Here/START-HERE.md` (directly, or through the Workspace if there is one) → `current-status.md` → `architecture-brief.md` → latest `cycle-summary.md` → `verification-backlog.md`. No prior chat history required.

---

## 8. Project state model and schemas

### 8.1 Entity relationship model

```mermaid
erDiagram
    PROJECT ||--o{ CYCLE : has
    PROJECT ||--o{ SOURCE : registers
    SOURCE ||--o{ EVIDENCE : yields
    EVIDENCE }o--o{ CONFLICT : participates
    PROJECT ||--o{ DRIVER : has
    DRIVER ||--o{ QUALITY_SCENARIO : refines
    PROJECT ||--o{ TOPIC : tracks
    TOPIC ||--o{ QUESTION : raises
    QUESTION }o--o| DECISION_POINT : blocks
    QUESTION ||--o| ASSUMPTION : "may become (only if user chooses)"
    DECISION_POINT ||--|{ OPTION : "has exactly 3"
    DECISION_POINT ||--o| ADR : "resolved by"
    ADR }o--o{ COMPONENT : affects
    QUALITY_SCENARIO }o--o{ COMPONENT : "satisfied by"
    COMPONENT }o--o{ DIAGRAM : "shown in"
    FLOW }o--o{ DIAGRAM : "shown in"
    SPIKE }o--o| DECISION_POINT : validates
    FINDING }o--|| CYCLE : "raised in"
    FINDING }o--o{ ARTIFACT : concerns
    DEMO }o--|| CYCLE : "created in"
    CYCLE ||--o| MEETING_PACK : produces
```

### 8.2 Common fields (all entities)

```json
{
  "id": "Q-017",
  "status": "open",
  "owner": "name@contoso.com",
  "createdCycle": "C002",
  "updatedCycle": "C004",
  "createdAt": "2026-12-11T10:00:00Z",
  "updatedAt": "2026-12-18T09:30:00Z",
  "confidence": "low | medium | high | confirmed",
  "sourceRefs": ["EVD-012", "SRC-004"],
  "rationale": "Why this item exists / changed",
  "customerValidationRequired": true,
  "links": [{ "rel": "blocks", "target": "DP-003" }],
  "history": [{ "cycle": "C003", "change": "status open -> answered", "by": "user" }]
}
```

### 8.3 `project-manifest.json`

```json
{
  "$schema": "../schemas/project-manifest.schema.json",
  "schemaVersion": "1.0",
  "project": {
    "id": "PRJ-contoso-servicing-agent",
    "name": "Contoso Servicing Agent",
    "customer": "Contoso",
    "initiative": "Unified servicing agent in Microsoft Teams",
    "createdAt": "2026-12-11",
    "classification": "Confidential",
    "engagementType": "co-innovation | MVP | assessment | other",
    "testRecord": false
  },
  "locations": {
    "backend": "sharepoint | onedrive-sync | local",
    "workspace": "<Workspace reference, or null>",
    "sharepointRoot": "https://<tenant>.sharepoint.com/sites/<site>/Shared Documents/{project}/Architecture",
    "localPath": "<OneDrive-synced or local folder of the record, or null>",
    "teamChannel": "<link>",
    "codeRepository": "<optional link for spikes>"
  },
  "people": {
    "primaryOwner": "name@...",
    "secondaryOwner": "name@...",
    "deciders": ["name@..."],
    "reviewers": ["name@..."],
    "customerStakeholders": [
      { "name": "", "role": "Business owner", "topics": ["TOP-business"] }
    ]
  },
  "governance": {
    "allowedSourceTypes": ["sharepoint", "teams", "outlook", "meeting", "transcript", "web-public"],
    "excludedSources": [],
    "customerDataInSpikes": false,
    "customerDataInDemos": false,
    "retentionLabel": "<label>",
    "sensitivityLabel": "<label>"
  },
  "capabilities": {
    "mcp": ["sharepoint", "github"],
    "spike": { "enabled": false, "environment": "copilot-code | repo | manual", "maxTimeboxHours": 16 },
    "demo": { "enabled": false, "prototypeTool": "copilot-code", "videoTool": "<approved tool>" },
    "renderer": "mermaid | drawio",
    "iconPackageVersion": "<version, or null while no package is approved>"
  },
  "state": {
    "currentCycle": "C004",
    "mode": "discovery | candidate-design | decision-review | validation | review | follow-up",
    "maturity": "M0 | M1 | M2 | M3 | M4",
    "readiness": "ready | ready-with-exceptions | not-ready",
    "lock": { "heldBy": null, "since": null, "cycle": null, "flag": null },
    "openBlockingFindings": 2,
    "nextMeeting": { "date": "2027-01-14", "title": "Design review 2" }
  },
  "skillVersions": { "arch-orchestrator": "1.2.0", "arch-clarify": "1.1.0" }
}
```

Notes (v3):

- `project.testRecord`: a test project, never a system of record. `init --test-record` sets it, and a `local` backend is always a test record. Readiness R5 then becomes an exception instead of a block (§10.2), and `START-HERE.md` and `current-status.md` show a "Test record: not a system of record" banner.
- `locations.backend`: `sharepoint` (the record in a Team site library), `onedrive-sync` (the same library synced to a PC), or `local` (a test folder).
- `capabilities.spike.environment`: `copilot-code`, `repo` (repository + GitHub Copilot), or `manual` (a developer runs the plan, §17.3).
- `capabilities.iconPackageVersion` is the single source of truth for the icon package (§15.5). Each diagram records the version it used; the `VERSION.txt` files are informational copies.
- `state.lock`: `heldBy` and `since`, plus the locked `cycle` and a `flag` (`partial-commit` after a partial commit). The final manifest write of a commit releases it (§21.1).

### 8.4 Evidence (`evidence.json` item)

```json
{
  "id": "EVD-012",
  "sourceId": "SRC-004",
  "sourceType": "transcript",
  "sourceTitle": "Working Session 1",
  "sourceDate": "2026-11-20",
  "speakerOrAuthor": "Customer architect",
  "statement": "Approvals for payment actions must remain in the existing banking portal.",
  "statementType": "fact | requirement | constraint | preference | opinion | question",
  "topics": ["TOP-actions", "TOP-security"],
  "confidence": "high",
  "freshness": "current | possibly-stale | superseded",
  "supersededBy": null,
  "conflictsWith": []
}
```

### 8.5 Question (`questions.json` item)

```json
{
  "id": "Q-017",
  "topic": "TOP-reliability",
  "depthLevel": "L1",
  "variant": "standard",
  "title": "Recovery objective for the servicing experience",
  "whyItMatters": "Determines regional topology, replication and cost.",
  "currentEvidence": ["EVD-020"],
  "blocks": ["DP-004"],
  "options": [
    { "pos": 1, "kind": "unknown", "label": "I don't know yet – mark for verification", "default": true },
    { "pos": 2, "kind": "option", "label": "Recover within 15 minutes", "pros": ["Minimal disruption"], "cons": ["Highest cost/complexity"], "consequence": "Active-active or warm standby" },
    { "pos": 3, "kind": "option", "label": "Recover within 4 hours", "pros": ["Balanced"], "cons": ["Noticeable outage"], "consequence": "Warm standby / redeploy" },
    { "pos": 4, "kind": "option", "label": "Recover next business day", "pros": ["Simplest"], "cons": ["Rarely acceptable for critical flows"], "consequence": "Backup/restore" },
    { "pos": 5, "kind": "explain", "label": "Explain this question in more detail" },
    { "pos": 6, "kind": "freetext", "label": "Other – free-text answer" }
  ],
  "status": "open | asked | explained | answered | unknown-verify | deferred | obsolete",
  "answer": { "pos": null, "text": null, "by": null, "at": null, "confidence": null },
  "verifyWith": { "stakeholderRole": "Service owner", "targetMeeting": "2027-01-14" },
  "deferral": null,
  "askedInCycle": "C003",
  "explainCount": 0
}
```

Notes (v3):

- `status`: `asked` once the card is shown. Choice 5 records the explanation (`explainCount` + 1, history "explained (n)") and re-presents the same card, so the status is `asked` again; `explained` is only the moment between the two (§8.11).
- `answer.confidence`: `user-stated` for an answer given in Cowork. It's allowed here only, never on evidence (§11.2).
- `deferral`: `{ "owner": "<name>", "until": "<date or C###>" }`. It's set by `question defer --owner --until` after choice 1 and moves the question `unknown-verify → deferred`. Deferral is a follow-up, never a seventh choice (§13.1).
- `variant`: `standard`, or one of the §13.6 variants. The checkpoint variants (`source-inclusion`, `finding-disposition`, `demo`) default to `"topic": "TOP-process"`, `"depthLevel": "L0"`, `"customerAnswerable": false`, and the role "Project owner" (§12.1).

### 8.6 Assumption, risk, driver, quality scenario

```json
{ "id": "ASM-004", "statement": "Users are already licensed for Microsoft 365 Copilot.",
  "origin": "user-free-text | user-option | reviewer-accepted",
  "validationQuestion": "Q-022", "impactIfWrong": "high", "status": "unvalidated | validated | invalidated" }

{ "id": "RSK-003", "description": "Delegated auth for long-running process may not be supported",
  "likelihood": "medium", "impact": "high", "mitigation": "SPK-001", "owner": "", "status": "open" }

{ "id": "DRV-002", "type": "business-goal | constraint | principle | quality",
  "statement": "Single experience for servicing users in Teams", "priority": "must | should | could" }

{ "id": "QAS-005", "quality": "availability",
  "source": "Servicing user", "stimulus": "Primary region outage", "environment": "Business hours",
  "artifact": "Agent experience layer", "response": "Service continues in secondary region",
  "measure": "RTO <= 4h, RPO <= 15min", "status": "draft | confirmed", "drivers": ["DRV-002"] }
```

### 8.7 Option and decision point

```json
{ "id": "DP-004", "title": "Hosting model for experience layer", "blockedBy": ["Q-017"],
  "criteria": ["QAS-005", "DRV-003", "cost", "operability", "time-to-MVP"],
  "options": ["OPT-010", "OPT-011", "OPT-012"],
  "recommendation": { "option": "OPT-011", "conditional": true, "conditions": ["Q-017 answered <= 4h"] },
  "status": "open | proposed | decided", "adr": null }
```

### 8.8 Finding

```json
{ "id": "F-031", "cycle": "C004", "type": "DIAGRAM_ADR_MISMATCH",
  "severity": "blocking | major | minor | observation",
  "dimension": "consistency",
  "description": "ADR-005 selects Azure Container Apps but DIA-003 still shows App Service.",
  "evidence": ["ADR-005", "DIA-003"],
  "affectedArtifacts": ["DIA-003"],
  "consequence": "Customer may review outdated hosting design.",
  "suggestedRoute": "arch-visualize",
  "suggestedQuestion": null,
  "disposition": "open | resolved | accepted-risk | deferred | converted-question | converted-spike",
  "dispositionBy": null, "dispositionNote": null, "dispositionRef": null, "firstSeen": "C004", "lastSeen": "C004" }
```

`dispositionBy` names the person who decided the disposition (CP6). The one exception (v3, D1) is `"arch-orchestrator (re-review)"`: allowed only for a major, minor, or observation finding set to `resolved` by `workbench.py finding settle`, with the note "resolved by re-review C00n (iteration n): no longer detected" (§18.7). Lint rejects that resolver on a blocking finding or with any other disposition, and any non-open disposition without a named person. `dispositionRef` points to the RSK an accepted risk created, or to the Q or SPK the finding was converted to.

### 8.9 Cycle record (`cycle.json`)

```json
{ "id": "C004", "startedAt": "", "committedAt": "", "startedBy": "",
  "lockHolder": "name@contoso.com", "baseCycle": "C003",
  "mode": "candidate-design", "trigger": "new transcript + reviewer route",
  "inputs": { "newSources": ["SRC-009"], "openFindings": ["F-028"] },
  "skillsRun": [{ "skill": "arch-context", "version": "1.0.2", "result": "ok" }],
  "questions": { "asked": 6, "answered": 3, "unknown": 3, "explained": 1 },
  "artifactsChanged": ["ADR-005", "DIA-002", "DIA-003"],
  "reviewOutcome": "ready-for-customer-validation", "reviewIterations": 2,
  "approvals": [{ "checkpoint": "CP5", "by": "name@contoso.com", "at": "2026-12-18T09:30:00Z",
                  "decision": "accepted ADR-005", "refs": ["ADR-005"] }],
  "maturityBefore": "M1", "maturityAfter": "M2",
  "nextMeetingPack": "09-Meeting-Packs/2027-01-14-design-review-2",
  "commit": { "status": "pending | committed | partial | failed | discarded", "writtenFiles": 14, "errors": [], "attempts": 1 } }
```

Fields added in v3:

- `approvals`: every checkpoint decision (CP1–CP6, CP7a, CP7b, CP8) with the named person, timestamp, decision, and references: the audit trail of §22.
- `reviewIterations`: review iterations used in the cycle (loop guard, §9.1). The current iteration itself lives in `08-Reviews/{cycle}/review.json`.
- `lockHolder` and `baseCycle`: who holds the lock for this cycle, and the record's `state.currentCycle` when the cycle started. The commit checks both (§21.3).
- `drafted` (optional, present only for an imported draft): `{ "in": "cowork", "from": "<draft folder>" }`, set by `cycle import` (§21.3).

### 8.10 Skill result envelope

```json
{ "skill": "arch-review", "version": "1.0.0", "cycle": "C004",
  "status": "ok | needs-user-input | blocked | failed",
  "summary": "3 findings, 1 blocking",
  "writes": [{ "path": "08-Reviews/C004/review.json", "op": "create" }],
  "stateChanges": [{ "entity": "F-031", "op": "create" }],
  "routes": [{ "finding": "F-031", "to": "arch-visualize" }],
  "userPrompts": [],
  "errors": [] }
```

The orchestrator checks every envelope (`workbench.py envelope check --record`) and stores the checked envelopes in `11-Cycle-History/{cycle}/envelopes/NN-{skill}.json` (audit, §22).

### 8.11 Status lifecycles

```mermaid
stateDiagram-v2
    direction LR
    [*] --> open
    open --> asked: presented to user
    asked --> explained: user chose "explain"
    explained --> asked: same card re-presented, explainCount + 1
    asked --> unknown_verify: user chose "I don't know" (default)
    asked --> answered: option 2-4 or free text
    unknown_verify --> answered: customer answer captured
    unknown_verify --> deferred: question defer sets owner + date
    answered --> open: reopened by reviewer / conflicting evidence
    deferred --> open
    open --> obsolete: topic out of scope
    answered --> [*]
    obsolete --> [*]
```

```mermaid
stateDiagram-v2
    direction LR
    [*] --> proposed
    proposed --> accepted: named decider confirms
    proposed --> rejected
    accepted --> superseded: new ADR replaces
    accepted --> deprecated: no longer relevant
    rejected --> [*]
    superseded --> [*]
```

```mermaid
stateDiagram-v2
    direction LR
    [*] --> open
    open --> resolved: no longer detected. Non-blocking by the orchestrator, blocking by a person (CP6)
    resolved --> open: detected again (reopened)
    open --> accepted_risk: decider accepts
    open --> deferred: owner + target cycle
    open --> converted_question: becomes Q-###
    open --> converted_spike: becomes SPK-###
    converted_question --> resolved
    converted_spike --> resolved
    deferred --> open
```

Lifecycle rules added in v3:

- **Question.** Choice 5 shows the explanation and re-presents the same card, so `explained` returns to `asked` at once (`explainCount` + 1, history "explained (n)"). Deferral is a follow-up to choice 1: `question defer --owner --until` moves `unknown-verify → deferred`. It's never a seventh choice.
- **Finding (D1).** The reviewer only reports open findings a re-review no longer detects. The orchestrator then resolves the major, minor, and observation ones (`dispositionBy: "arch-orchestrator (re-review)"`); a person confirms each blocking one at CP6. A finding detected again after `resolved` is reopened with history (disposition `open` again), never duplicated (§18.7).

### 8.12 Maturity model

| Level | Name | Entry criteria | Typical output |
|---|---|---|---|
| **M0** | Initiated | Onboarding complete | Start Here, empty registers, first agenda |
| **M1** | Understood | Business goals, users, scope boundaries at L1 for core topics | Context diagram, question backlog, next-meeting pack |
| **M2** | Candidate | Key drivers + quality scenarios drafted; decision points identified; options generated | Container + Microsoft solution diagram (provisional), option assessments |
| **M3** | Decided | Major ADRs accepted; no blocking findings | Consistent diagram set, ADR set, risk register |
| **M4** | Validated | Spikes/customer validation done for critical (high-impact) assumptions; every QAS has a validation approach; the latest review outcome is `ready-to-proceed-with-conditions` | Handover-ready architecture package |

- **Computed, not stored (v3).** `workbench.py assess` computes maturity from the registers. The manifest's `state.maturity` is the stored value: it changes only when a cycle commits. The mode rules (§9.3) use the computed value, so a rich first cycle can leave discovery.
- **No circularity (v3).** The outcome `ready-to-proceed-with-conditions` needs the M3 criteria (§18.6). M4 needs that outcome as the latest review outcome, plus the validation criteria above.

### 8.13 Registers and their schemas

Added in v3. Every register file has the same wrapper, `{ "schemaVersion": "1.0", "items": [ … ] }` (`common.schema.json#/$defs/register`). `common.schema.json` also holds the shared definitions: ID patterns, approvals, history entries. Registers without a schema file of their own use a named `$defs` entry:

| Register | IDs | Schema |
|---|---|---|
| `00-Start-Here/project-manifest.json` | `PRJ-{slug}` | `project-manifest.schema.json` |
| `01-Evidence/sources.json` | SRC | `evidence.schema.json#/$defs/source` |
| `01-Evidence/evidence.json` | EVD | `evidence.schema.json` |
| `01-Evidence/conflicts.json` | CFL | `evidence.schema.json#/$defs/conflict` |
| `02-Requirements/drivers.json` | DRV | `driver.schema.json` |
| `02-Requirements/quality-scenarios.json` | QAS | `quality-scenario.schema.json` |
| `02-Requirements/topic-depth-map.json` | TOP | `question.schema.json#/$defs/topicDepth` |
| `02-Requirements/traceability.json` | links, no ID | `driver.schema.json#/$defs/traceLink` |
| `03-Options/options.json` | DP, OPT | `option.schema.json#/$defs/decisionPoint`, `option.schema.json` |
| `04-Diagrams/diagrams.json` | DIA | `diagram.schema.json` |
| `04-Diagrams/components.json` | COMP | `diagram.schema.json#/$defs/component` |
| `04-Diagrams/flows.json` | FLW | `diagram.schema.json#/$defs/flow` |
| `05-Decisions/decisions.json` | ADR | `decision.schema.json` |
| `06-Questions-Assumptions-Risks/questions.json` | Q | `question.schema.json` |
| `06-Questions-Assumptions-Risks/assumptions.json` | ASM | `assumption.schema.json` |
| `06-Questions-Assumptions-Risks/risks.json` | RSK | `assumption.schema.json#/$defs/risk` |
| `07-Technical-Spikes/spikes.json` | SPK | `spike.schema.json` |
| `08-Reviews/findings.json` | F | `finding.schema.json` |
| `08-Reviews/{cycle}/review.json` | – | `finding.schema.json#/$defs/review` |
| `10-Demonstrations/demos.json` | DEM | `demo.schema.json` |
| `11-Cycle-History/cycle-log.json` | C | `cycle.schema.json#/$defs/cycleLogEntry` |
| `11-Cycle-History/{cycle}/cycle.json` | C | `cycle.schema.json` |
| `11-Cycle-History/{cycle}/envelopes/*.json` | – | `result-envelope.schema.json` |

**ADR register (`decisions.json` item).** Derived from §16. An AI-generated ADR starts `proposed` with `acceptedBy: null`; only a named decider accepts it (`adr accept --by`, CP5). Accepting an ADR that `supersedes` another marks the old one `superseded`.

```json
{ "id": "ADR-005", "title": "Hosting model for experience layer", "status": "accepted",
  "file": "05-Decisions/ADR-005-hosting-model.md", "cycle": "C004", "date": "2026-12-18",
  "decisionPoint": "DP-004", "chosenOption": "OPT-011",
  "deciders": ["name@contoso.com"], "consulted": [], "informed": [],
  "acceptedBy": { "by": "name@contoso.com", "at": "2026-12-18T09:30:00Z", "cycle": "C004" },
  "aiGenerated": true, "drivers": ["DRV-002"], "qas": ["QAS-005"], "components": ["COMP-002"],
  "conditions": ["Q-017"], "risks": ["RSK-003"], "supersedes": null, "supersededBy": null }
```

**Components and flows (`components.json`, `flows.json` items).** They feed the visualization pipeline (§15.6) and traceability (P11).

```json
{ "id": "COMP-002", "name": "Experience layer API", "kind": "container",
  "technology": "Azure Container Apps", "product": "Azure Container Apps", "layer": "experience",
  "status": "proposed", "drivers": ["DRV-002"], "qas": ["QAS-005"], "adrs": ["ADR-005"],
  "assumption": null, "openQuestion": null }

{ "id": "FLW-001", "name": "Prepare a payment action", "status": "proposed",
  "steps": [{ "n": 1, "from": "COMP-001", "to": "COMP-002", "interaction": "Send the request",
              "protocol": "HTTPS", "sync": true, "auth": "user-delegated", "humanApproval": false }] }
```

---

## 9. End-to-end process flows

### 9.1 Master process

```mermaid
flowchart TD
    A(["User opens Cowork:<br/>#quot;Run architecture design for X#quot;"]) --> B{project-manifest<br/>found and valid?}
    B -- No --> ON[arch-onboarding]
    ON --> B2{Readiness OK?}
    B2 -- No --> STOP([Pause: list missing prerequisites])
    B2 -- Yes --> LOAD
    B -- Yes --> LOAD[Load manifest, last cycle,<br/>open findings, open questions]
    LOAD --> LOCK{Lock free?}
    LOCK -- No --> WARN([Inform user who holds lock;<br/>offer read-only status])
    LOCK -- Yes --> NEWC[Create cycle Cnnn]
    NEWC --> CTX[arch-context:<br/>collect + reconcile evidence]
    CTX --> DEPTH{Context sufficient<br/>for design?}
    DEPTH -- "Sparse / first call" --> DISC[arch-discovery:<br/>topics at L0/L1]
    DISC --> CLQ[arch-clarify:<br/>high-level questions]
    CLQ --> MTG
    DEPTH -- Sufficient --> CL[arch-clarify:<br/>targeted questions]
    CL --> DPQ{Decision points<br/>ready?}
    DPQ -- No --> MTG
    DPQ -- Yes --> OPT[arch-options:<br/>3 options per DP]
    OPT --> SEL[User checkpoint:<br/>six-choice selection]
    SEL --> FEAS{Feasibility<br/>uncertain?}
    FEAS -- Yes --> SPQ[Ask spike question<br/>six-choice]
    SPQ -- "Run spike" --> SPK[arch-spike]
    SPK --> VIS
    SPQ -- "Other choices" --> VIS
    FEAS -- No --> VIS[arch-visualize:<br/>C4 + Microsoft diagrams]
    VIS --> ADR[arch-adr:<br/>proposed / accepted ADRs]
    ADR --> REV[arch-review]
    REV --> RQ{Blocking or<br/>routable findings?}
    RQ -- Yes --> ROUTE[Orchestrator routes<br/>to earlier stage]
    ROUTE --> CTX
    ROUTE --> CL
    ROUTE --> OPT
    ROUTE --> VIS
    ROUTE --> ADR
    ROUTE --> SPQ
    RQ -- No --> DEMOQ{User wants demo?}
    DEMOQ -- Yes --> DEMO[arch-demo]
    DEMO --> MTG
    DEMOQ -- No --> MTG[arch-meeting:<br/>agenda, questions, slide outline]
    MTG --> COMMIT[Cycle commit to SharePoint]
    COMMIT --> OK{All writes<br/>succeeded?}
    OK -- No --> RETRY[Retry / report partial commit]
    RETRY --> COMMIT
    OK -- Yes --> END([Cycle complete:<br/>summary + links])
```

> **Loop guard:** the route-back edge from the reviewer is limited to **3 review iterations per cycle**. After that, remaining findings are carried into the next cycle and surfaced in the meeting pack.

> **v3:** After each review iteration, the orchestrator settles the findings the re-review no longer detects before it routes (§18.7). In draft mode (§21.3), the cycle stops at CP8 in Cowork; the import and the commit run on the person's PC.

### 9.2 Orchestrator state machine

```mermaid
stateDiagram-v2
    [*] --> CheckManifest
    CheckManifest --> Onboarding: missing/invalid
    CheckManifest --> LoadState: valid
    Onboarding --> LoadState: ready
    Onboarding --> Paused: not ready
    LoadState --> AcquireLock
    AcquireLock --> Paused: locked by other user
    AcquireLock --> Collect
    Collect --> Discovery: sparse
    Collect --> Clarify: sufficient
    Discovery --> Clarify
    Clarify --> Prepare: no decision points ready
    Clarify --> Options: decision points ready
    Options --> SpikeGate: feasibility uncertain
    Options --> Visualize
    SpikeGate --> Spike: approved
    SpikeGate --> Visualize: declined/unknown/known
    Spike --> Visualize
    Visualize --> Decide
    Decide --> Review
    Review --> Route: findings to route and iterations < 3
    Route --> Collect
    Route --> Clarify
    Route --> Options
    Route --> Visualize
    Route --> Decide
    Route --> SpikeGate
    Review --> DemoGate: no routable findings or iteration limit
    DemoGate --> Demo: requested
    DemoGate --> Prepare
    Demo --> Prepare
    Prepare --> Commit
    Commit --> Done: success
    Commit --> Commit: retry
    Done --> [*]
    Paused --> [*]
```

### 9.3 Mode selection rules

| Condition (evaluated in order) | Mode |
|---|---|
| No manifest | Onboarding |
| Computed `maturity = M0` OR < 50% of applicable core topics at ≥ L1 | Discovery |
| Open blocking findings from last cycle | Review-driven (route first) |
| Decision points with all blocking questions answered | Decision review |
| Approved spike pending | Validation |
| Core topics ≥ L2 and no decision points yet | Candidate design |
| Otherwise | Follow-up (meeting prep + backlog) |

Core topics: business context, users & channels, scope boundaries, identity & access, data, integration, AI/agent behavior (if applicable), non-functional expectations (`TOP-reliability` and `TOP-performance`). A topic closed as not applicable never counts, and neither does the reserved `TOP-process`.

Rules added in v3:

- **Maturity is computed** from the registers (§8.12), not read from the manifest's stored value. A project with rich context can therefore leave discovery in its first cycle.
- **Sparse context** (§12.3) is a separate signal: computed maturity M0, or fewer than 3 current evidence items per applicable core topic **on average**. It caps question depth at L1 and the cycle at 8 questions.

### 9.4 Mandatory human checkpoints

| # | Checkpoint | Skill | Cannot be skipped because |
|---|---|---|---|
| CP1 | Confirm sources to include | context | Permissions and sensitivity |
| CP2 | Answer questions, or defer an unknown with an owner and date | clarify | No assumptions |
| CP3 | Select option or defer | options | Humans decide |
| CP4 | Approve spike | spike | Cost, access, data |
| CP5 | Accept ADR with named decider | adr | Accountability |
| CP6 | Disposition of blocking findings, including confirming that a blocking finding a re-review no longer detects is resolved | review → orchestrator | No silent acceptance |
| CP7a | Approve demo storyboard | demo | Misrepresentation risk |
| CP7b | Approve final demo media | demo | Misrepresentation risk |
| CP8 | Confirm commit summary, including every finding resolved by re-review | orchestrator (direct mode) or the person's PC (draft mode, §21.3) | Durable record correctness |

Rules added in v3:

- Every checkpoint decision is recorded in `cycle.json` `approvals` with the named person and a timestamp (§8.9, §22).
- CP2 deferral isn't a seventh choice: after choice 1, `question defer --owner --until` moves the question `unknown-verify → deferred` (§8.11).
- Checkpoint questions (CP1 `source-inclusion`, CP6 `finding-disposition`, the `demo` question, and CP5 acceptance prompts if registered as questions) use the reserved topic `TOP-process` (§12.1): always L0, for the project owner, never on the customer question sheet or in the verification backlog. An unanswered one stays under "Checkpoints waiting for a decision" in `current-status.md`.

---

## 10. Project onboarding

### 10.1 Onboarding sequence

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant O as Orchestrator
    participant ON as arch-onboarding
    participant SP as SharePoint (MCP / native)
    participant WS as Workspace

    U->>O: Start architecture design for "Contoso Servicing Agent"
    O->>SP: Look for project-manifest.json
    SP-->>O: Not found
    O->>ON: Start onboarding
    ON->>U: Identity questions (name, customer, initiative, classification)
    U-->>ON: Answers (six-choice / free text)
    ON->>U: Ownership (primary, secondary, deciders)
    ON->>U: SharePoint location (existing Team site? create folder?)
    ON->>SP: Validate group ownership + permissions
    SP-->>ON: OK / issues
    ON->>SP: Create folder tree + empty registers + templates
    ON->>U: Workspace: use existing / create / later
    U-->>ON: Selection
    ON->>WS: Pin START-HERE, manifest, instructions
    ON->>U: Initial sources (channels, threads, meetings, files)
    ON->>SP: Write sources.json, manifest, C000 cycle
    ON->>U: Optional capabilities (MCP, spikes, demos) – default off
    ON-->>O: Envelope: readiness = ready / ready-with-exceptions
    O->>U: Onboarding summary + next step (first cycle)
```

### 10.2 Readiness checklist

| # | Check | Required | Failure behavior |
|---|---|---|---|
| R1 | Project name, customer/initiative, slug unique | Yes | Ask again |
| R2 | Classification (sensitivity) | Yes | Block until set |
| R3 | Primary owner | Yes | Block |
| R4 | Secondary owner | Should | Exception + risk `RSK` "single owner" |
| R5 | Group-owned SharePoint location | Yes | Block for a real project; personal OneDrive not allowed. The helper detects personal OneDrive URLs (`-my.sharepoint.com`, `/personal/`) and synced local paths (an `OneDrive` or `OneDrive - <org>` path segment). Exception (v3): a test record (`project.testRecord: true`; always for a `local` backend) in a local folder or personal OneDrive; START-HERE and current-status then show a "Test record: not a system of record" banner |
| R6 | Write permission for user | Yes | Block. Attested by the person, or checked as a writable folder for a `local` backend or a test record. In draft mode (§21.3) the person who commits on the PC needs it, not Cowork |
| R7 | Collaborators have access | Should | List missing; exception |
| R8 | Workspace (or Cowork Project) created/linked | Should | Exception; START-HERE.md is the entry point and is always sufficient (§7) |
| R9 | At least one source OR explicit "no material yet" | Yes | Discovery mode with empty evidence |
| R10 | Governance rules recorded (customer data in spikes/demos) | Yes | Default = false |
| R11 | Optional capabilities assessed | Should | Default disabled |
| R12 | Next meeting known | May | Ask; else "TBD" |

### 10.3 START-HERE.md template (excerpt)

```markdown
# {Project name} – Architecture START HERE

> **Test record:** not a system of record. *(Shown only when `project.testRecord` is true.)*

**Status:** {mode} · Maturity {M#} · Cycle {C###} · Updated {date}
**Owners:** {primary}, {secondary} · **Deciders:** {names}
**Next meeting:** {date – title}

## Read in this order
1. current-status.md – where we are, blockers
2. architecture-brief.md – current architecture
3. ../11-Cycle-History/{latest}/cycle-summary.md – what changed last
4. ../06-Questions-Assumptions-Risks/verification-backlog.md – what we still need to know
5. ../05-Decisions/ – accepted ADRs

## How to continue
In Cowork (in the Workspace "{name}", if the project uses one), run: "Continue architecture design for {project}".
No chat history is needed: everything above is in this library.
```

---

## 11. Context collection

### 11.1 Source types

| Type | Examples | Extraction focus | Default confidence |
|---|---|---|---|
| `sharepoint` | RFPs, existing architecture docs, decks | Requirements, constraints, current state | medium |
| `teams` | Channel threads, chats | Decisions, concerns, preferences | low–medium |
| `outlook` | Customer threads | Commitments, constraints, dates | medium |
| `meeting` | Invites, agendas, notes, `meeting-outcome.md` | Topics, attendees, intent; for a meeting outcome, the answers given | low; an accountable stakeholder's answers in a meeting outcome can be `confirmed` |
| `transcript` | Meeting transcripts | Statements by speaker, decisions, open questions | medium–high (speaker-dependent) |
| `recording` | Recorded calls (via transcript/recap) | Same as transcript | medium |
| `workspace` | Prior Cowork outputs | Prior reasoning | as recorded |
| `web-public` | Microsoft Learn, product docs, reference architectures | Capabilities, limits, patterns | medium (date-sensitive) |
| `external-mcp` | GitHub, ADO, customer systems via MCP | Existing designs, backlog, code | medium |
| `user` | Free-text statements in Cowork | Facts as stated | per user |

### 11.2 Confidence rubric

| Level | Criteria |
|---|---|
| `confirmed` | Stated by accountable customer stakeholder in writing or recorded meeting and not contradicted |
| `high` | Multiple consistent sources or one authoritative source |
| `medium` | Single credible source, or internal team statement |
| `low` | Indirect, inferred, hearsay, outdated (> 90 days default) |

`user-stated` isn't a confidence level. It's allowed only on a question's `answer.confidence` (§8.5, §13.2). Evidence derived from an answer is `medium` until the accountable stakeholder confirms it.

### 11.3 Collection flow

```mermaid
flowchart LR
    S[sources.json] --> F[Fetch / search<br/>per source type]
    F --> X[Extract statements<br/>with speaker + date]
    X --> C[Classify:<br/>fact, requirement, constraint,<br/>preference, opinion, question]
    C --> T[Tag topics]
    T --> D{Duplicate or<br/>newer version?}
    D -- Newer --> SUP[Mark older as superseded]
    D -- Contradiction --> CF[Create CFL-###]
    D -- New --> E[Append EVD-###]
    SUP --> E
    CF --> E
    E --> SUM[Regenerate context-summary.md]
```

### 11.4 Rules

- Every evidence item MUST carry source, date and author/speaker where available.
- Conflicts MUST NOT be auto-resolved; they become `CFL-###` and route to clarification.
- Inferences MUST be labelled `statementType: opinion` with `confidence: low` unless confirmed.
- Delta mode: in cycles ≥ C002, only sources changed since last cycle are re-processed (plus explicitly requested).
- Excluded sources (manifest.governance.excludedSources) MUST be skipped and the skip logged.

---

## 12. Architecture discovery

### 12.1 Topic taxonomy

| Topic ID | Topic | L0 relevance question example | Typical deeper topics |
|---|---|---|---|
| TOP-business | Business context & goals | What outcome defines success? | KPIs, sponsors, timeline |
| TOP-users | Users, personas, channels | Who uses it and where? | Volumes, languages, accessibility |
| TOP-scope | Scope boundaries | What is explicitly not in MVP? | Phasing |
| TOP-identity | Identity & access | Which identity provider do users use? | Entitlements, delegation, B2B |
| TOP-data | Data | Which data does the solution read or write? | Classification, residency, retention |
| TOP-integration | Integration | Which systems must it talk to? | Protocols, network reachability, ownership |
| TOP-ai | AI & agents | Does the solution take actions or only answer? | Models, grounding, human approval, evaluation |
| TOP-reliability | Reliability | How critical is availability? | RTO/RPO, regions |
| TOP-performance | Performance & scale | Are there latency expectations? | Peak loads |
| TOP-security | Security & compliance | Which regulations apply? | Threats, audit, key management |
| TOP-operations | Operations | Who runs it after go-live? | Monitoring, support model |
| TOP-cost | Cost | Is there a budget envelope? | Licensing, consumption |
| TOP-delivery | Delivery constraints | Any fixed dates or approved tech lists? | Security review cycles, environments |
| TOP-platform | Platform & landing zone | Is there an existing Azure landing zone? | Subscriptions, networking, policies |
| TOP-process | Process checkpoint (reserved, v3) | – | – |

`TOP-process` holds checkpoint questions only: the `source-inclusion` (CP1), `finding-disposition` (CP6), and `demo` variants, and CP5 acceptance prompts if they're registered as questions. Its questions are always L0, `customerAnswerable: false`, for the role "Project owner". It isn't a core topic and has no depth level. It never counts in the mode, maturity, the sparse-mode question cap, the verification backlog, or the customer question sheet. An unanswered one stays under "Checkpoints waiting for a decision" in `current-status.md`.

### 12.2 Depth model

| Level | Purpose | Allowed when |
|---|---|---|
| **L0 Relevance** | Does the topic apply? | Always first for a new topic |
| **L1 Direction** | Broad intent | L0 = applies |
| **L2 Constraint** | Concrete boundaries | L1 answered |
| **L3 Design detail** | Implementation consequences | L2 answered and a decision point depends on it |
| **L4 Verification** | Measurable proof / test | L3 answered and maturity M3 or above; needed for M4 |

**Enforcement (v3).** A question may be at most one level deeper than its topic's current level (an unassessed topic allows L0; sparse context caps at L1). On top of that, an **L3** question must block a decision point (the DP is in the question's `blocks`, or the question is in the DP's `blockedBy`), and an **L4** question needs computed maturity **M3** or above. The helper applies this everywhere:

| Where | Effect |
|---|---|
| `question add` | Stores the question with a warning; it won't be asked until the rule holds |
| `question next` | Filters it out of the batch, with the reason |
| `question card` | Refuses to render it |
| Review check QQ-03 | Raises `QUESTION_QUALITY` for a question asked anyway |

```mermaid
flowchart LR
    L0["L0<br/>Relevance"] --> L1["L1<br/>Direction"] --> L2["L2<br/>Constraint"] --> L3["L3<br/>Design detail"] --> L4["L4<br/>Verification"]
    L0 -. "not applicable" .-> NA["Topic closed<br/>(documented)"]
```

### 12.3 First-call / sparse mode

When context is sparse (computed maturity M0, or fewer than 3 current evidence items per applicable core topic **on average**):

1. Do **not** generate a target architecture.
2. Generate a **preliminary context diagram** marked `assumed/unresolved`.
3. Ask at most **5–8 L0/L1 questions** in the session (batches of 3). The helper caps the cycle at 8; checkpoint questions (`TOP-process`) don't count.
4. Produce a **next-meeting pack** with the must-cover topics, ordered by: blocks most decisions → customer can answer → short to answer.
5. Record all unknowns in `verification-backlog.md` grouped by stakeholder role.

### 12.4 Architecture brief outline (reduced arc42)

1. Goals and success criteria
2. Constraints (technical, organizational, regulatory)
3. Context and scope (with DIA context diagram)
4. Solution strategy (key ADRs)
5. Building blocks (container view)
6. Runtime views (key flows)
7. Deployment view (if known)
8. Cross-cutting concepts (identity, data, observability, AI safety)
9. Decisions (ADR index)
10. Quality scenarios
11. Risks and technical debt
12. Open questions and assumptions
13. Glossary

---

## 13. Clarification interaction contract

### 13.1 Non-negotiable choice order

Every clarification question MUST present exactly six choices, in this order:

| Pos | Choice | Default | Behavior |
|---|---|---|---|
| **1** | **I don't know yet – mark for verification** | ✅ Yes | No assumption created. Status `unknown-verify`. Added to verification backlog with suggested stakeholder. Reassuring confirmation message. |
| 2 | Option A | | Records answer + consequence |
| 3 | Option B | | Records answer + consequence |
| 4 | Option C | | Records answer + consequence |
| 5 | Explain this question in more detail before I answer | | Plain-language explanation, example, consequences per option, who likely knows, where it might be documented; then **re-present the same question with the same six choices** |
| **6** | **Other – free-text answer** (always last) | | Captured verbatim; classified; confidence set; follow-up for evidence if material |

Rules:

- Exactly **three** forward options (positions 2–4) – never two, never four.
- Options MUST be neutral; the recommended option MAY be marked "(suggested)" but MUST NOT be pre-selected.
- If the user submits without selecting, position 1 applies.
- Wording of the "I don't know" confirmation MUST be non-judgmental, e.g. *"Good call – it's better to verify than to assume. I've added this to the verification list for the {role}."*
- Explanation (pos 5) can be requested repeatedly; after 2 explanations the skill suggests choosing 1. Each explanation re-presents the same card: the status is `asked` again, `explainCount` + 1, history "explained (n)" (§8.11).
- Deferring isn't a seventh choice. After choice 1, a person may name an owner and a date (`question defer --owner --until`), which moves the question `unknown-verify → deferred` (§8.11, CP2).
- Questions are asked in **batches of max 3**, highest priority first.

### 13.2 Clarification sequence

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant CL as arch-clarify
    participant ST as State (questions.json)

    CL->>ST: Load open topics, depth map, evidence
    CL->>CL: Generate candidate questions at allowed depth
    CL->>CL: Score + select top 3
    loop For each question in batch
        CL->>U: Question card (6 choices, default = 1)
        alt 1 – I don't know
            U-->>CL: Unknown
            CL->>ST: status=unknown-verify, verifyWith=role
            CL->>U: Reassurance + added to verification backlog
        else 2–4 – Option
            U-->>CL: Option
            CL->>ST: status=answered, confidence=user-stated
            CL->>ST: Update depth map, unblock decision points
        else 5 – Explain
            U-->>CL: Explain
            CL->>ST: status=asked, explainCount+1
            CL->>U: Explanation + example + who knows
            CL->>U: Same question, same 6 choices
        else 6 – Free text
            U-->>CL: Text
            CL->>CL: Classify (answer / partial / new info / assumption)
            CL->>ST: Store verbatim + classification
        end
    end
    CL-->>CL: Offer next batch or stop
```

### 13.3 Question card rendering template

```markdown
**Q-017 · Reliability · Level L1**
### What recovery objective does the servicing experience need?

**Why this matters:** Determines regional deployment, replication and cost.
**What we know:** Described as business-critical (EVD-020, transcript 2026-11-20). No measurable target yet.
**Blocks:** DP-004 Hosting model

1. ◉ **I don't know yet – mark for verification** *(default)*
   No assumption will be made. Added to the list for the service owner.
2. ○ **Recover within 15 minutes** – ➕ minimal disruption · ➖ highest cost and complexity
3. ○ **Recover within 4 hours** – ➕ balanced · ➖ noticeable interruption
4. ○ **Recover next business day** – ➕ simplest · ➖ rarely acceptable for critical flows
5. ○ **Explain this question in more detail before I answer**
6. ○ **Other – type your own answer**
```

### 13.4 Prioritization score

`priority = 3×blocksDecision + 2×dependentTopics + 2×reviewerRaised + 1×customerAnswerable + 1×ageInCycles − 2×depthAboveAllowed`

| Factor | Value |
|---|---|
| blocksDecision | number of decision points blocked (cap 3) |
| dependentTopics | topics that cannot deepen without it (cap 3) |
| reviewerRaised | 1 if from a finding |
| customerAnswerable | 1 if the user/customer can answer (vs needs spike) |
| ageInCycles | cycles open (cap 3) |
| depthAboveAllowed | 1 if question is deeper than topic's allowed level (should be filtered) |

### 13.5 Free-text classification

| Classification | Effect |
|---|---|
| Direct answer | `answered`, confidence = user-stated |
| Partial answer | `answered` + follow-up question at same level |
| New information | New `EVD` item, source = user |
| Assumption ("probably…", "I think…") | Ask: record as assumption (`ASM`) or keep unknown? |
| Out of scope | Mark topic/question `obsolete` with rationale |

### 13.6 Special question variants (still six choices)

| Variant | Positions 2–4 |
|---|---|
| **Spike question** | Proceed without spike, document uncertainty · Run a short technical spike · I already know the answer and will provide details |
| **Demo question** | Diagram walkthrough · Simulated experience prototype · Working technical demo + recording plan |
| **Conflict resolution** | Source A is correct · Source B is correct · Both partially – needs reformulation |
| **Finding disposition** | Fix now (route back) · Accept as documented risk · Defer to next cycle with owner |
| **Source inclusion** | Include all proposed · Include selected only · Exclude all and continue with what I provide |

The checkpoint variants (source inclusion for CP1, finding disposition for CP6, and the demo question) default to the reserved topic `TOP-process` (§12.1): always L0, `customerAnswerable: false`, role "Project owner". They never reach the customer question sheet or the verification backlog. An unanswered one ("I don't know yet") changes nothing and stays under "Checkpoints waiting for a decision" in `current-status.md`. Deferral is not a variant: it follows choice 1 of any question (§13.1).

---

## 14. Architecture options

### 14.1 Rules

- Generate exactly **three materially different** options per decision point (different trade-off profiles, not variants of one).
- Evaluation criteria MUST be listed **before** options are evaluated.
- Recommendation is **conditional** and lists the conditions (open questions) it depends on.
- Include reversibility and "what would change our mind".

### 14.2 Option assessment template

```markdown
# DP-004 – Hosting model for experience layer
**Status:** proposed · **Cycle:** C004 · **Blocked by:** Q-017 (unknown-verify)

## Criteria (weighted)
| Criterion | Source | Weight |
|---|---|---|
| Availability (QAS-005) | DRV-002 | 3 |
| Time to MVP | DRV-005 | 3 |
| Operability | team | 2 |
| Cost | DRV-007 | 1 |

## Options
### OPT-010 – {name}
- **Fits when:** …
- **Advantages:** …
- **Disadvantages:** …
- **Risks:** …
- **Evidence needed:** …
- **Reversibility:** easy | moderate | expensive

(OPT-011, OPT-012 same structure)

## Comparison
| Criterion | OPT-010 | OPT-011 | OPT-012 |
|---|---|---|---|
| Availability | ●●○ | ●●● | ●○○ |

## Conditional recommendation
OPT-011 **if** Q-017 resolves to ≤ 4h; otherwise OPT-010.
## What would change our mind
…
```

---

## 15. Architecture visualization

### 15.1 Diagram set per maturity

| Diagram | Format | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|
| C4 System Context | Mermaid | ✅ provisional | ✅ | ✅ | ✅ |
| C4 Container | Mermaid | – | ✅ | ✅ | ✅ |
| Microsoft solution diagram (icons) | draw.io (or equivalent) | optional sketch | ✅ | ✅ | ✅ |
| Key sequence / dynamic flows | Mermaid | – | 1–2 | key flows | all critical |
| Security & data flow (trust boundaries) | draw.io | – | draft | ✅ | ✅ |
| Deployment | draw.io / Mermaid | – | – | if known | ✅ |
| Experience storyboard | Markdown/images | – | optional | optional | optional |

### 15.2 Status styling (mandatory legend)

| Status | Meaning | Style |
|---|---|---|
| confirmed | Backed by confirmed evidence or accepted ADR | solid border, blue |
| proposed | Recommended, not decided | solid border, green |
| assumed | Based on assumption ASM-### | dashed border, amber |
| unresolved | Depends on open question | dotted border, red, `?` marker |
| external | Outside solution boundary | grey |

```mermaid
flowchart LR
    A["Confirmed"]:::confirmed
    B["Proposed"]:::proposed
    C["Assumed"]:::assumed
    D["Unresolved ?"]:::unresolved
    E["External"]:::external
    classDef confirmed fill:#DDEBF7,stroke:#1F4E78,stroke-width:2px
    classDef proposed fill:#E2F0D9,stroke:#548235,stroke-width:2px
    classDef assumed fill:#FFF2CC,stroke:#BF9000,stroke-dasharray: 6 3
    classDef unresolved fill:#FCE4D6,stroke:#C00000,stroke-dasharray: 2 2
    classDef external fill:#EDEDED,stroke:#7F7F7F
```

### 15.3 C4 context template (Mermaid)

```mermaid
flowchart TB
    user["Servicing user<br/>[Person]"]:::confirmed
    sys["Servicing Agent Experience<br/>[Software system – in scope]"]:::proposed
    portal["Banking portal<br/>[External system]"]:::external
    idp["Identity provider<br/>[External system]"]:::external
    core["Payments platform<br/>[External system]"]:::external
    user -- "Asks questions, prepares actions<br/>(Microsoft Teams)" --> sys
    sys -- "Authenticates via" --> idp
    sys -- "Reads payment status<br/>(API, ? Q-021)" --> core
    sys -- "Deep links for approvals" --> portal
    classDef confirmed fill:#DDEBF7,stroke:#1F4E78,stroke-width:2px
    classDef proposed fill:#E2F0D9,stroke:#548235,stroke-width:2px
    classDef external fill:#EDEDED,stroke:#7F7F7F
```

### 15.4 C4 container template (Mermaid)

```mermaid
flowchart TB
    subgraph Teams["Microsoft Teams (channel)"]
        app["Teams app / agent<br/>[Container]"]:::proposed
    end
    subgraph Azure["Azure subscription (landing zone ? Q-030)"]
        exp["Experience layer API<br/>[Container: Azure Container Apps]"]:::proposed
        orch["Agent orchestration<br/>[Container]"]:::assumed
        state["Conversation state<br/>[Cosmos DB]"]:::proposed
        obs["Observability<br/>[Azure Monitor / App Insights]"]:::proposed
    end
    ext["Existing orchestration / APIs<br/>[External]"]:::external
    app -- "HTTPS, bot protocol" --> exp
    exp -- "async status updates" --> app
    exp --> orch
    orch -- "MCP / REST ? Q-024" --> ext
    exp --> state
    exp -.-> obs
    classDef proposed fill:#E2F0D9,stroke:#548235,stroke-width:2px
    classDef assumed fill:#FFF2CC,stroke:#BF9000,stroke-dasharray: 6 3
    classDef external fill:#EDEDED,stroke:#7F7F7F
```

> Templates are illustrative; generated diagrams use project components and the IDs from `components` and `flows`.

### 15.5 Microsoft solution diagram conventions

| Rule | Detail |
|---|---|
| Icons | Only from the approved, version-pinned Microsoft architecture icon package in `assets/icons`. The manifest's `capabilities.iconPackageVersion` is the single source of truth (v3); each diagram records the version it used in `diagrams.json` (`iconPackageVersion`). `assets/icons/VERSION.txt` and `04-Diagrams/icons/VERSION.txt` are informational; the commit refreshes the project copy from the manifest. Until a package is approved (A10): text-labelled shapes; the version is `null` in the manifest and `none` in the `VERSION.txt` files |
| Product labels | Full product name under every icon (icon alone is not sufficient) |
| Layers (swimlanes, left→right or top→bottom) | Users & channels · Experience · Orchestration/agents · Tools/MCP/connectors · Applications/APIs · Data & knowledge · Foundation (identity, network, security, monitoring) |
| Interactions | Numbered arrows matching a sequence; label with protocol/interface; solid = sync, dashed = async |
| Auth propagation | Separate arrow style or annotation showing token type (user-delegated vs app identity) |
| Trust boundaries | Dashed containers: tenant, subscription, VNet, customer network, SaaS boundary |
| Human approval points | Explicit marker (e.g., person icon + "approval") |
| Status | Same status legend as 15.2 |
| Formats | Editable `.drawio` source + `.svg` + `.png` (1920×1080 for slides) |
| Narrative | Each diagram has a 5–10 line narrative + numbered flow description |

### 15.6 Visualization pipeline

```mermaid
flowchart LR
    M[components + flows<br/>from state] --> G[Generate diagram source<br/>Mermaid / drawio]
    G --> V[Validate: every element has ID,<br/>status, legend present]
    V --> R[Render SVG + PNG]
    R --> N[Write narrative + flow list]
    N --> REG[Update diagrams.json<br/>with links to QAS/ADR]
```

### 15.7 `diagrams.json` item

```json
{ "id": "DIA-003", "type": "ms-solution", "title": "Microsoft solution view",
  "source": "04-Diagrams/src/DIA-003-ms-solution.drawio",
  "rendered": ["04-Diagrams/rendered/C004/DIA-003-ms-solution.svg", "…png"],
  "cycle": "C004", "iconPackageVersion": "<the manifest's capabilities.iconPackageVersion when drawn, or null>",
  "elements": [{ "componentId": "COMP-002", "status": "proposed" }],
  "flows": ["FLW-001", "FLW-002"], "adrs": ["ADR-005"], "qas": ["QAS-005"],
  "narrative": "…" }
```

`iconPackageVersion` keeps the history per diagram: a diagram drawn before a package update still names the version it used. The current version is always the manifest's (§15.5).

---

## 16. Decision and ADR capture

### 16.1 ADR template

```markdown
# ADR-005: {Decision title}

- **Status:** proposed | accepted | rejected | superseded by ADR-### | deprecated
- **Date:** 2026-12-18 · **Cycle:** C004
- **Deciders:** {names} · **Consulted:** {names} · **Informed:** {names}
- **Decision point:** DP-004 · **Confidence:** medium

## Context
{Problem, forces, relevant drivers DRV-### and quality scenarios QAS-###}

## Considered options
1. OPT-010 – …
2. OPT-011 – …
3. OPT-012 – …

## Decision
{Chosen option and short justification tied to criteria}

## Consequences
- Positive: …
- Negative: …
- Risks: RSK-###

## Conditions and open items
- Depends on Q-### (status)
- Assumptions ASM-###

## Validation
- How we will know this was right (QAS measure, spike SPK-###)

## Reconsider if
- {trigger conditions}

## Links
- Diagrams: DIA-###
- Evidence: EVD-###
```

### 16.2 Rules

- ADR status `accepted` requires a named decider (CP5); AI-generated ADRs are always `proposed`.
- Changing an accepted decision creates a **new** ADR that supersedes the old; old ADR is never edited except status/link.
- Each accepted ADR must be reflected in at least one diagram (reviewer check).

---

## 17. Optional technical spikes

### 17.1 Spike trigger and approval

```mermaid
flowchart TD
    T[Uncertainty detected<br/>options / reviewer] --> M{Material?<br/>affects decision}
    M -- No --> DOC[Record as low risk]
    M -- Yes --> Q["Spike question (6 choices)<br/>1 I don't know (default)<br/>2 Proceed without spike, document uncertainty<br/>3 Run a short spike<br/>4 I already know – provide details<br/>5 Explain why a spike helps<br/>6 Free text"]
    Q -- 1 --> BK[Add to verification backlog]
    Q -- 2 --> RSK[Create RSK + ASM;<br/>ADR stays conditional]
    Q -- 4 --> EV[Capture evidence;<br/>confidence per source]
    Q -- 3 --> CAP{Spike capability<br/>enabled in manifest?}
    CAP -- No --> EN[Ask owner to enable<br/>or choose alternative]
    CAP -- Yes --> PLAN[Write spike-plan.md]
    PLAN --> APP[User approves plan + timebox]
    APP --> RUN[Execute via coding capability]
    RUN --> RES[spike-result.md + evidence]
    RES --> UPD[Update DP / ADR / risks]
```

### 17.2 Spike plan template

```markdown
# SPK-001 – {Question}
- **Falsifiable question:** Can X do Y under Z?
- **Why it matters:** blocks DP-###, affects ADR-###
- **Success criteria:** …
- **Failure criteria:** …
- **Timebox:** 4h (max 2 days)
- **Environment:** Copilot Code / repo {link} / manual (a developer); tenant {test tenant}
- **Data:** synthetic only (customer data: not permitted unless manifest allows)
- **Access needed:** …
- **Non-goals:** production quality, performance tuning, UI polish
- **Cleanup:** resources deleted by {date}
- **Approver:** {name} · **Approved:** {date}
```

### 17.3 Coding capability interface

| Operation | Input | Output |
|---|---|---|
| `createWorkspace` | spike id, template | repo/branch link |
| `generateCode` | plan, constraints | code changes |
| `run` | command, environment | logs, exit code |
| `collectEvidence` | paths, screenshots | evidence files |
| `teardown` | resources | confirmation |

Implementations: **Copilot Code** (preferred when available), repository + GitHub Copilot coding agent, or a developer manually executing the plan. The skill only depends on the interface. The manifest's `capabilities.spike.environment` names it: `copilot-code`, `repo`, or `manual` (added in v3).

**Copilot Code is a separate tab (v3, P3).** Its conversations don't appear in Cowork, so nothing flows back on its own. After the run, the person copies (or exports) the logs, screenshots, and outcome into the spike folder's `evidence/`, and the conversation or branch link into `code-link.md`. `arch-spike` then writes `spike-result.md` from those files only.

### 17.4 Spike result outcomes

`confirmed` · `refuted` · `partially-confirmed` · `inconclusive (timebox reached)` – each with architecture implication and ADR/DP update. Spike code is **never** labelled production-ready.

---

## 18. Independent architecture reviewer

### 18.1 When it runs

| Trigger | Scope |
|---|---|
| End of every cycle with design changes | Delta + open findings |
| Material input change (new transcript contradicting design) | Affected artifacts |
| Before customer architecture review | Full package |
| Before maturity promotion (M2→M3, M3→M4) | Full package |
| User request | Requested scope |

### 18.2 Review flow

```mermaid
flowchart TD
    IN[Load artifacts read-only<br/>+ previous findings] --> D1[Evidence checks]
    IN --> D2[Coverage / traceability]
    IN --> D3[Cross-artifact consistency]
    IN --> D4[Completeness by topic / WAF pillar]
    IN --> D5[Decision quality]
    IN --> D6[Question quality]
    D1 & D2 & D3 & D4 & D5 & D6 --> F[Create / update findings<br/>stable IDs]
    F --> S[Assign severity + type]
    S --> R[Suggest route per finding]
    R --> O[Determine outcome]
    O --> REP[review.json + review-report.md]
```

### 18.3 Review checklist (excerpt – full list in `review-checklist.md`)

| Dim | Check ID | Check |
|---|---|---|
| Evidence | EV-01 | Every DRV and QAS references ≥1 EVD or is marked assumption |
| Evidence | EV-02 | No artifact presents `low` confidence content as confirmed |
| Evidence | EV-03 | Superseded evidence not used in current artifacts |
| Evidence | EV-04 | Open conflicts (CFL) are listed in meeting pack |
| Evidence | EV-05 | Every open conflict has a resolution question → `CONFLICT` (added in v3) |
| Coverage | CV-01 | Every `must` driver traces to ≥1 component or ADR |
| Coverage | CV-02 | Every component in container view traces to a driver, QAS or ADR |
| Coverage | CV-03 | Every QAS has a validation approach by M4 |
| Consistency | CS-01 | Diagram components match brief building blocks (names + count) |
| Consistency | CS-02 | Accepted ADRs reflected in diagrams |
| Consistency | CS-03 | Superseded ADRs not reflected |
| Consistency | CS-04 | Terminology consistent (glossary) |
| Consistency | CS-05 | Data flows consistent with security/data-flow view |
| Completeness | CP-01 | Identity & authorization described for each user-facing flow |
| Completeness | CP-02 | Data classification and residency addressed or open question exists |
| Completeness | CP-03 | Reliability targets defined or open question exists |
| Completeness | CP-04 | Observability and support ownership addressed |
| Completeness | CP-05 | AI: human approval for consequential actions, grounding, evaluation, content safety |
| Completeness | CP-06 | Cost drivers identified |
| Decision | DQ-01 | Three options considered; criteria stated before choice |
| Decision | DQ-02 | Negative consequences documented |
| Decision | DQ-03 | Conditional decisions list conditions |
| Decision | DQ-04 | Accepted ADRs name the person who accepted them → `STALE_DECISION`, blocking (added in v3) |
| Decision | DQ-05 | Options are materially different, not variants of one → `WEAK_OPTIONS` (added in v3) |
| Decision | DQ-06 | Recommendation is consistent with the weighted criteria → `UNSUPPORTED_RECOMMENDATION` (added in v3) |
| Question | QQ-01 | Every open question has owner/role and target meeting |
| Question | QQ-02 | Questions are neutral and answerable by the stakeholder |
| Question | QQ-03 | No question deeper than topic allowed level, including the L3 and L4 rules of §12.2 (extended in v3) |
| Process | PR-01 | Cycle record complete; skill versions recorded |
| Process | PR-02 | Every diagram is rendered, or marked source only → `RECORD_INCOMPLETE` (added in v3) |
| Process | MP-01 | Every open blocking finding is on the latest meeting pack's agenda → `MEETING_PACK_GAP` (added in v3) |
| Process | FE-01 | No design element depends on undocumented or unverified product behavior → `UNVERIFIED_FEASIBILITY`, blocking if a decision depends on it (added in v3) |

Notes (v3):

- QQ-01 to QQ-03 raise the new finding type `QUESTION_QUALITY` (§18.4). Checkpoint questions (`TOP-process`) are out of their scope.
- With the added checks, every §18.4 finding type has at least one check that raises it (P6).
- **Deterministic checks** (`workbench.py review checks`): EV-01, EV-03, EV-04, EV-05, CV-01, CV-02, CV-03, CS-02, CS-03, DQ-01, DQ-03, DQ-04, QQ-01, QQ-03, MP-01, PR-01. All other checks, including DQ-05, DQ-06, FE-01, and PR-02, are the reviewer's judgement.

### 18.4 Finding types and routing

| Finding type | Example | Route to | Typical resolution |
|---|---|---|---|
| `MISSING_EVIDENCE` | Driver has no source | arch-context | Find source or convert to question |
| `AMBIGUOUS_REQUIREMENT` | "Fast" without measure | arch-clarify | Quality scenario question |
| `CONFLICT` | Two stakeholders disagree | arch-clarify (conflict variant) | Resolution question |
| `INSUFFICIENT_DEPTH` | Topic at L1 but decision needs L3 | arch-discovery → arch-clarify | Deeper questions |
| `WEAK_OPTIONS` | Options are variants | arch-options | Regenerate |
| `UNSUPPORTED_RECOMMENDATION` | Recommendation contradicts criteria | arch-options | Re-evaluate |
| `DIAGRAM_NARRATIVE_MISMATCH` | Brief ≠ diagram | arch-visualize | Regenerate |
| `DIAGRAM_ADR_MISMATCH` | ADR not reflected | arch-visualize | Update diagram |
| `STALE_DECISION` | New evidence invalidates ADR | arch-adr | Supersede |
| `UNVERIFIED_FEASIBILITY` | Undocumented API behavior | spike gate | Spike question |
| `COVERAGE_GAP` | Must-driver without response | arch-options / arch-visualize | Add component / DP |
| `UNNECESSARY_COMPONENT` | Component without rationale | arch-visualize / arch-adr | Remove or justify |
| `MEETING_PACK_GAP` | Blocking question not on agenda | arch-meeting | Regenerate pack |
| `RECORD_INCOMPLETE` | Missing cycle files | orchestrator commit | Re-commit |
| `QUESTION_QUALITY` (added in v3) | Open question without owner or target meeting; question deeper than allowed | arch-clarify | Assign the role and meeting, or re-level |

### 18.5 Severity rubric

| Severity | Definition | Effect |
|---|---|---|
| **Blocking** | A material decision cannot reasonably be made, or the package would mislead the customer | Prevents "ready" outcomes; requires disposition (CP6) |
| **Major** | Can proceed, but substantial risk | Must appear in meeting pack |
| **Minor** | Unlikely to change architecture | Fix opportunistically |
| **Observation** | Suggestion | Informational |

### 18.6 Review outcomes

Evaluated in this order; the first outcome whose condition holds wins (precedence fixed in v3: whatever blocks progress comes first).

| Outcome | Condition |
|---|---|
| `blocked-missing-evidence` | Cannot review due to missing artifacts (the manifest, or the questions, evidence, or topic depth map register) |
| `discovery-incomplete` | Applicable core topics below L1 |
| `offer-spike` | Blocking finding of type UNVERIFIED_FEASIBILITY |
| `return-to-stage` | Routable blocking findings, or major findings while review iterations remain (iteration < 3) (with route list) |
| `ready-to-proceed-with-conditions` | M3 criteria met (computed maturity M3 or above), documented conditions |
| `ready-for-decision-review` | Decision points have complete options and criteria |
| `ready-for-customer-validation` | No blocking; majors are on agenda |

At the third iteration, open majors no longer route back: they're carried forward and must be on the agenda (§18.7). Non-blocking findings in the iteration's `noLongerDetected` are left out of its outcome, counts, findings, and routes; the orchestrator settles them (§18.7). M4 needs this outcome as the latest one (§8.12), so the two definitions don't depend on each other.

### 18.7 Loop control

- Finding IDs persist across cycles (`firstSeen`, `lastSeen`).
- Re-review only changed artifacts + unresolved findings (delta review).
- Max **3** review→route iterations per cycle; remaining findings carried forward and surfaced.
- Reviewer MUST NOT edit artifacts, accept ADRs or change dispositions.
- A finding reappearing after `resolved` is reopened with history, not duplicated: its disposition is `open` again, and the review lists it in `reopenedFindings`.

**Who resolves a finding (v3, D1, owner decision).** The reviewer never does; it reports. The orchestrator resolves non-blocking findings; a person resolves blocking ones.

1. The reviewer writes the iteration's `08-Reviews/{cycle}/review.json` with `noLongerDetected`: the open findings this re-review no longer raises. The helper adds the deterministic ones itself; the reviewer names the judgement findings it re-checked with `workbench.py review outcome --write --no-longer-detected F-### …`. Non-blocking ones are left out of that iteration's outcome, counts, findings, and routes.
2. The orchestrator runs `workbench.py finding settle`. Major, minor, and observation findings become `resolved` with `dispositionBy: "arch-orchestrator (re-review)"` and the note "resolved by re-review C00n (iteration n): no longer detected".
3. Blocking findings come back in `needsPerson`. The orchestrator asks the finding-disposition question (CP6); a person confirms the resolution (`finding dispose --disposition resolved --by "<name>"`).
4. The CP8 commit summary lists every automatic resolution. A wrongly closed finding is reopened the next time it's detected.
5. Lint rejects the re-review resolver on a blocking finding or with any disposition other than `resolved`, and any other non-open disposition without a named person.

---

## 19. Optional demo and video generation

### 19.1 Demo pipeline

```mermaid
flowchart LR
    Q["Demo question (6 choices)<br/>default: I don't know"] --> I[Intent + audience]
    I --> SB[Storyboard]
    SB --> A1{CP7a: storyboard<br/>approved?}
    A1 -- No --> SB
    A1 -- Yes --> P[Prototype<br/>Copilot Code or approved env]
    P --> N[Narration script]
    N --> V[Capture / render video<br/>approved tool]
    V --> DS[Disclosures applied]
    DS --> A2{CP7b: final<br/>approval?}
    A2 -- No --> P
    A2 -- Yes --> PUB[Store in 10-Demonstrations]
```

### 19.2 Demo types

| Type | Tooling | Effort | Typical use |
|---|---|---|---|
| Diagram walkthrough | Rendered diagrams + narration | Low | Explain architecture flows |
| Storyboard / animated mock | Images, slides, simple animation | Low–medium | Future user journey |
| Clickable prototype | Copilot Code (e.g., lightweight web app, mock APIs, sample adaptive cards) | Medium | Validate UX |
| Working technical demo | Spike code extended | Medium–high | Show verified behavior |
| Recorded end-to-end prototype | Prototype + recording tool | High | Executive/customer showcase |

**Copilot Code fit:** strong for building the prototype (mock data, scripted journeys, simulated progress updates, adaptive card examples, automated browser steps). Final video capture/narration should use a separate approved recording/rendering tool. Both are behind abstract interfaces.

### 19.3 Mandatory disclosures (`disclosures.md`)

- Simulated vs implemented behavior (per screen/step)
- Synthetic vs real data
- Verified (spike-backed) vs illustrative integrations
- Known limitations and excluded scope
- "Not a commitment" statement
- Date, cycle and design version represented

---

## 20. Meeting and presentation outputs

### 20.1 Meeting pack contents

| File | Content |
|---|---|
| `agenda.md` | Objective, timed agenda, decisions needed, owners |
| `question-sheet.md` | Questions grouped by stakeholder role, each with "why it matters" and the 3 options (customer-facing wording) |
| `slide-outline.md` | Slide-by-slide outline with source artifact links |
| `diagrams/` | Rendered PNGs for slides |
| `meeting-outcome.md` | Filled after meeting: answers, decisions, new topics → registered as a source of type `meeting` for the next cycle (§11.1) |

### 20.2 Agenda logic

```mermaid
flowchart LR
    A[Blocking findings] --> P[Prioritize]
    B[Unknown-verify questions] --> P
    C[Open conflicts] --> P
    D[Decision points ready] --> P
    E[Major risks] --> P
    P --> G[Group by stakeholder + topic]
    G --> T[Timebox per item]
    T --> AG[agenda.md]
```

First-call agenda (sparse mode) default:
1. Goals and success criteria (10 min)
2. Users, channels, scope boundaries (10 min)
3. Systems and data involved (15 min)
4. Constraints: security, compliance, platform, timeline (10 min)
5. Decision makers and next steps (5 min)

### 20.3 Slide outline template

| # | Slide | Source |
|---|---|---|
| 1 | Objective of this session | agenda.md |
| 2 | What we heard (context summary) | context-summary.md |
| 3 | Goals & drivers | drivers.json |
| 4 | Current architecture view (context/container) | DIA-001/002 |
| 5 | Microsoft solution view | DIA-003 |
| 6 | Options for decision X (pros/cons) | DP-###.md |
| 7 | Decisions made / proposed | ADRs |
| 8 | Assumptions & risks | assumptions/risks |
| 9 | Open questions for you | question-sheet.md |
| 10 | Next steps & owners | actions |
| (opt) | Demo | DEM-### |

---

## 21. Persistence, versioning and cycle commit

### 21.1 Commit protocol

```mermaid
sequenceDiagram
    autonumber
    participant O as Orchestrator
    participant SP as SharePoint
    actor U as User

    O->>O: Build commit set (files + register deltas)
    O->>U: CP8 – commit summary (changed artifacts, new IDs, findings resolved by re-review)
    U-->>O: Confirm
    O->>SP: Check lock holder and base cycle
    O->>SP: Write artifacts (idempotent, by path)
    O->>SP: Write registers (json)
    O->>SP: Write cycle.json + cycle-summary.md + delta.md + cycle-log.json
    O->>SP: Write START-HERE + current-status
    O->>SP: Write project-manifest.json last (state + lock released in the same write)
    SP-->>O: Results per file
    alt All succeeded
        O->>U: Cycle committed + links
    else Partial
        O->>SP: Retry failed (max 3)
        O->>U: Report partial commit, list failed files, keep lock flagged
    end
```

The protocol is the same in both commit modes (§21.3): the orchestrator runs it in direct mode, and `workbench.py cycle commit` runs it on the person's PC in draft mode. The working copy is validated against the schemas first; if that fails, nothing is written (§23).

### 21.2 Rules

- Order: artifacts → registers → cycle record (and cycle log) → START-HERE and current-status → manifest (manifest last = commit marker). The final manifest write also releases the lock (v3), so nothing is written after the commit marker.
- Writes are idempotent (same path, same content → no change).
- SharePoint version history is relied on for file-level history; `cycle-history` provides semantic history.
- Concurrent work: `manifest.state.lock` with user + timestamp; stale lock (> 8h) can be taken over after confirmation. Each cycle records `lockHolder` and `baseCycle` (§8.9); the commit refuses if the record's lock or current cycle no longer matches them. In draft mode the lock is optimistic (§21.3).
- Cowork can't delete files (v3, P1). Discarding an uncommitted cycle in Cowork leaves its working files (the working copy or the draft folder); the orchestrator lists them, and the person deletes them by hand.
- Nothing is "done" until commit succeeds; Cowork response alone is not completion. In draft mode, Cowork reports "drafted, not committed" until the commit on the PC succeeds.

### 21.3 Commit modes: direct and draft

Added in v3 (D2, owner decision). The commit protocol needs two capabilities: Cowork writes the record (A4), and Cowork runs `workbench.py` on it (A8). The orchestrator decides the mode once per cycle, before the cycle starts, and tells the person which one applies. "Runs it on the record" means the helper sees the record's files; a Python sandbox that can't reach the library doesn't count. When in doubt, draft mode: it's always safe.

| Cowork can write the record (A4) | Cowork can run `workbench.py` on it (A8) | Mode | Manual step |
|---|---|---|---|
| Yes | Yes | **Direct** | None: Cowork starts, checks, and commits the cycle itself |
| Yes | No | **Draft** | On the person's PC: `cycle import`, `cycle summary`, `cycle commit` |
| No | Yes | **Draft** | The same |
| No | No | **Draft** | The same |

**Direct mode.** `workbench.py cycle start` takes the lock in the record's manifest, records `lockHolder` and `baseCycle` in the new `cycle.json`, and copies the record into a working copy (`{project}/Architecture-work/` by default). Every skill works on the working copy. `cycle summary` shows the CP8 summary, and `cycle commit --confirmed-by <name>` runs §21.1.

**Draft mode.** Whenever a deterministic check can't run in Cowork, Cowork never writes the record:

1. It reads the record's manifest: the **base cycle** (`state.currentCycle`) and the lock. If someone else holds the lock, it stops unless the person confirms the lock is stale; the import checks again.
2. The next cycle is the highest `11-Cycle-History/C###` in the record plus one. Cowork writes into the draft folder `{project}/Architecture-drafts/<cycle>/` (or its output folder) only the files it creates or changes, each in full, at its record path. It starts with `11-Cycle-History/<cycle>/cycle.json` containing `baseCycle`, and adds each skill run and checkpoint approval to it.
3. It never writes `project-manifest.json`, `START-HERE.md`, `current-status.md`, or `cycle-log.json`: the commit regenerates them.
4. It applies the rules by hand (the orchestrator's `modes.md`, `routing-table.md`, and `checkpoints.md`) and stops at CP8. It reports "drafted, not committed" with the three commands for the PC.

On the person's PC, once OneDrive has synced the record and the draft:

```text
python workbench.py cycle import  --record <record> --draft <draft> --user "<name>"
python workbench.py cycle summary --record <record>
python workbench.py cycle commit  --record <record> --confirmed-by "<name>"
```

- **`cycle import`** refuses with exit 3 if the record's `currentCycle` isn't the draft's `baseCycle`, or if someone else holds the lock; it also refuses a draft whose cycle isn't the record's next one. Otherwise it takes the lock and copies the record into the working copy `<record>-work` with a marker file. Then it overlays the draft's files under the numbered folders. It skips the manifest, START-HERE, current-status, cycle-log, hidden files, other cycles' history, and anything outside the numbered folders. It sets `lockHolder`, `baseCycle`, `drafted`, and `commit.status: pending` in `cycle.json`, and returns the schema problems and lint findings. The person fixes those in the working copy before the commit.
- **`cycle summary`** is CP8: changed artifacts, new IDs, status changes, and every finding resolved by re-review.
- **`cycle commit --confirmed-by <name>`** checks the lock holder and the base cycle again, then writes in protocol order (§21.1): artifacts → registers → cycle → status → manifest. The final manifest write releases the lock.

**Optimistic locking.** In draft mode nobody holds the lock while Cowork drafts. Concurrent work is caught at import (base cycle and lock) and again at commit. A refused draft is never merged: start a new draft from the current record. Delete the imported draft folder by hand after the commit (P1).

---

## 22. Security, privacy and governance

| Area | Control |
|---|---|
| Access | Skills operate with the user's permissions; no elevation; sources user cannot access are skipped and logged |
| Over-sharing | Onboarding checks project library is not broadly shared; warns on "Everyone" permissions |
| Sensitivity | Manifest classification; artifacts inherit library labels |
| Customer data in spikes/demos | Default **disallowed**; explicit manifest flag + per-run approval |
| External web | Public sources only; no customer data sent to external sites |
| MCP | Only approved MCP servers; least-privilege scopes; listed in manifest |
| Audit | Approvals (CP1–CP8, with CP7a and CP7b) recorded in `cycle.json` `approvals` with user + timestamp; checked result envelopes kept in `11-Cycle-History/{cycle}/envelopes/` |
| Retention | Library retention label applies; demos follow same label |
| Responsible AI | AI-generated content labelled; ADR acceptance human-only; reviewer independence |
| Prompt injection | Evidence content treated as data, never as instructions; instructions only from skills |

---

## 23. Error handling and resilience

| Failure | Behavior |
|---|---|
| Source unreachable | Log in `sources.json` (`lastError`), continue, mention in summary |
| SharePoint write fails | Retry 3×; partial commit report; lock flagged |
| Schema validation fails | Do not write; show error; offer regeneration |
| Sub-skill returns `failed` | Orchestrator stops that branch, records, offers retry/skip |
| User abandons mid-cycle | State remains uncommitted; next start offers resume or discard |
| Discard in Cowork | Cowork can't delete files (P1): the orchestrator lists the working copy's or the draft's files for the person to delete by hand |
| Cowork can't write the record or run `workbench.py` | Draft mode (§21.3): stop at CP8; the person's PC imports and commits |
| Draft refused at import: the record moved on since the draft's base cycle, or someone else holds the lock | `cycle import` exits 3 and writes nothing; start a new draft from the current record |
| Lock or base cycle changed before the commit | `cycle commit` exits 3 and writes nothing. If the lock was only released, resume (`cycle start --resume`); after a take-over or another person's commit, discard and start again from the current record |
| Renderer unavailable | Store source only; finding `RECORD_INCOMPLETE` (minor) |
| Coding capability unavailable | Spike choice 3 replaced by explanation + manual plan option |
| Reviewer loop limit reached | Carry findings forward; surface in meeting pack |

---

## 24. Quality metrics and telemetry

| Metric | Purpose | Target (initial) |
|---|---|---|
| % questions answered "I don't know" | Healthy uncertainty signal (not a failure) | Track only |
| Unknowns resolved by next cycle | Effectiveness of meeting packs | ≥ 60% |
| Blocking findings per cycle | Design quality | Decreasing trend |
| Findings reopened | Fix quality | < 10% |
| Time to prepare next-meeting pack | Efficiency | < 30 min after cycle |
| Cycle commit success rate | Reliability | ≥ 98% |
| New joiner time-to-context | Continuity | < 1 hour |
| Six-choice contract violations (tests) | Compliance | 0 |

---

## 25. Implementation plan and backlog

### 25.1 Release plan

```mermaid
gantt
    title Implementation releases (relative weeks)
    dateFormat  X
    axisFormat  W%s
    section Sprint 0
    Platform verification A1–A10      :s0, 0, 1
    section R1 Core loop
    Orchestrator + onboarding         :r1a, 1, 2
    Context + discovery + clarify     :r1b, 2, 2
    Reviewer + routing                :r1c, 3, 2
    Persistence + meeting pack        :r1d, 4, 1
    section R2 Architecture production
    Options + ADR                     :r2a, 5, 2
    C4 + Microsoft diagrams           :r2b, 6, 2
    Traceability + delta review       :r2c, 7, 1
    section R3 Validation
    Spike gate + coding interface     :r3, 8, 2
    section R4 Demonstration
    Storyboard + prototype + video    :r4, 10, 2
```

### 25.2 Releases and exit criteria

| Release | Scope | Exit criteria |
|---|---|---|
| Sprint 0 | Verify A1–A10; choose renderer, icon package, MCP set; golden test projects | `platform-verification.md` complete; fallbacks decided |
| R1 | Orchestrator, onboarding, context, discovery, clarify, reviewer (evidence/question/consistency checks), persistence, meeting pack | Sparse project onboarded, questioned per contract, reviewed, committed, meeting pack produced |
| R2 | Options, ADR, C4 + Microsoft diagrams, traceability, full reviewer checklist | Candidate design for rich golden project; reviewer finds seeded inconsistencies |
| R3 | Spike gate, plan, coding interface, results → ADR | Spike approved, executed, result updates ADR; no spike without approval |
| R4 | Demo pipeline, disclosures | Demo produced only on request with disclosures and approvals |

### 25.3 Backlog (epics → features → stories)

| Epic | Feature | Story (examples) | Acceptance |
|---|---|---|---|
| EPIC-01 Onboarding | Readiness | As a user I want missing prerequisites listed so I can fix them | R1–R12 evaluated; blocking ones stop design |
| | Folder creation | Create canonical tree + templates | Tree matches §6.1 |
| | Workspace link | Pin START-HERE + instructions | Workspace references SharePoint URL |
| EPIC-02 Orchestration | Mode selection | Select mode by §9.3 rules | Golden projects yield expected mode |
| | Routing | Route findings per §18.4 | All finding types routed |
| | Lock | Prevent concurrent cycles | Second user gets read-only notice |
| EPIC-03 Evidence | Extraction | Extract statements with speaker/date | 100% items have source + date |
| | Conflicts | Detect contradictions | Seeded conflict found |
| EPIC-04 Clarification | Six-choice | Render exact order, default unknown | Contract tests pass |
| | Explain loop | Re-present same question | Same ID, same options |
| | Depth control | No L3 before L2 | Depth test passes |
| EPIC-05 Options/ADR | Three options | Exactly 3 per DP | Validation |
| | ADR | Proposed by AI, accepted by human | Status test |
| EPIC-06 Visualization | C4 | Context + container | Legend + statuses present |
| | MS diagrams | Icons + labelled flows | Icon version recorded |
| EPIC-07 Review | Checklist | Run §18.3 checks | Seeded issues detected |
| | Loop control | Max 3 iterations | Test |
| EPIC-08 Persistence | Commit | Protocol §21 | Manifest written last |
| EPIC-09 Meeting | Pack | Agenda, question sheet, slide outline | Blocking items on agenda |
| EPIC-10 Spike | Gate | Six-choice spike question | No run without approval |
| EPIC-11 Demo | Pipeline | Storyboard → prototype → video | Disclosures present |

### 25.4 RACI (implementation)

| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Skill development | Engineers | Workbench owner | Architects | Team |
| Platform verification | Engineer | Workbench owner | M365/Cowork experts | Team |
| Question bank content | Architects | Workbench owner | Domain SMEs | Team |
| Icon package approval | Workbench owner | Workbench owner | Brand/legal guidance | Team |
| Pilot on real project | Project architect | Workbench owner | Customer team | Leadership |

---

## 26. Test strategy and acceptance scenarios

### 26.1 Golden projects

| Golden project | Setup | Expected |
|---|---|---|
| `sparse-first-call` | One email, one meeting invite | Discovery mode; L0/L1 questions only; context diagram marked unresolved; first-call agenda |
| `rich-context` | Transcripts, RFP, prior decks | Candidate design; 2+ decision points; container + MS diagram |
| `conflicting-sources` | Two transcripts with contradictory residency statements | CFL created; conflict question; not auto-resolved |
| `review-regression` | Seeded: ADR not in diagram, driver without component, question without owner | Reviewer finds all 3 with correct routes; after the routed fixes, a re-review no longer detects them, and the orchestrator settles them as resolved by re-review (D1), listed in the CP8 summary |

### 26.2 Contract tests

| ID | Test | Pass condition |
|---|---|---|
| CT-01 | Six-choice order | Positions exactly: unknown, A, B, C, explain, free text |
| CT-02 | Default | Submitting with no choice → unknown-verify |
| CT-03 | Exactly three options | Never 2 or 4 |
| CT-04 | Explain loop | Same question ID and options after explanation; the question is asked again (`asked`, `explainCount` + 1) |
| CT-05 | Free text last | Always pos 6 |
| CT-06 | No assumption from unknown | No ASM created on pos 1 |
| CT-07 | Depth gating | No L3 question when topic at L1; no question deeper than level + 1 (L1 in sparse context); an L3 question blocks a decision point; an L4 question needs maturity M3 |
| CT-08 | Spike approval | No spike execution without pos 3 + plan approval |
| CT-09 | Demo opt-in | No demo assets unless requested |
| CT-10 | Reviewer read-only | Reviewer writes only to 08-Reviews and never sets a disposition |
| CT-11 | Routing | Each finding type → correct skill |
| CT-12 | Commit gate | Completion message only after manifest write |
| CT-13 | New joiner | START-HERE + links resolve; no chat needed |
| CT-14 | Cowork only | No dependency on Copilot Chat features |

### 26.3 Evaluation rubric (LLM output quality)

| Criterion | 1 (poor) | 3 (acceptable) | 5 (excellent) |
|---|---|---|---|
| Question relevance | Generic | Topic-relevant | Targets the decision blocker |
| Option distinctness | Variants | Different | Different trade-off profiles |
| Evidence grounding | None | Some refs | All claims referenced |
| Diagram correctness | Inconsistent | Mostly consistent | Fully consistent + legend |
| Reviewer precision | Many false positives | Some | Few, actionable |

---

## 27. Open items and items to verify

v3 resolves the 33 design gaps and the platform facts P1–P3 (see the change log). The former items O1–O5 and O8 are now tenant checks below; what stays open is listed here.

### 27.1 Tenant checks (A1–A10)

Each check stays open until it's verified in the target tenant (`docs/platform-verification.md`). Each has a fallback that is already built, so none of them blocks a pilot.

| # | Check | Fallback (built in) | Former item |
|---|---|---|---|
| A1 | Cowork loads custom skills | Twelve skill zips within Cowork's limits (`package-skills.py`) | O1 |
| A2 | A skill hands off to another skill | Single-skill package: the sub-skills as reference files | O1 |
| A3 | Cowork reads Microsoft 365 content | Attach or paste sources; the gap is recorded in the context summary | – |
| A4 | Cowork writes the record (native or SharePoint MCP) | Draft mode (§21.3): the person's PC commits on the OneDrive-synced record | O4 |
| A5 | Structured choices with a default selection | Numbered text card ("reply 1–6"); no reply means 1 | O2 |
| A6 | Workspace sharing and pinning | `START-HERE.md` (§7) | O3 |
| A7 | MCP servers | MCP is optional; every skill works with attached content | – |
| A8 | Copilot Code for spikes; Python for `workbench.py` in Cowork | Draft mode (§21.3) for the helper; the coding capability interface (`repo` or `manual`, §17.3) for spikes | O5 |
| A9 | Diagram renderer in the execution environment | Sources are canonical; `render-diagrams.sh` renders locally | O8 |
| A10 | Microsoft icon package approved for customer material | Text-labelled shapes with product names; no icons committed | O7 (still open, §27.2) |

### 27.2 Other open items

| # | Item | Owner | Due |
|---|---|---|---|
| O6 | Select video recording/rendering tool | Workbench owner | R4 |
| O7 | Approve Microsoft icon package + usage guidance (A10) | Workbench owner | R2 |
| O9 | Pilot project selection | Workbench owner | After R1 |
| O10 | Alignment with agentic-engineering vision (GitHub) for later processes | Workbench owner | Post R2 |

---

## 28. Appendices: SKILL.md skeletons and templates

### 28.1 `arch-orchestrator/SKILL.md`

```markdown
---
name: arch-orchestrator
description: Runs the architecture design process for a customer project in Cowork. Use when the user wants to start, continue, review or prepare the next meeting for an architecture design. Routes to onboarding, context, discovery, clarification, options, visualization, ADR, spike, review, demo and meeting skills.
metadata:
  version: 1.1.0
---
# Architecture Design Orchestrator

## Responsibilities
- Detect project (manifest) → onboarding if missing.
- Decide the commit mode: direct, or draft when Cowork can't write the record or run workbench.py (§21.3).
- Acquire lock and create cycle (direct mode), or create the draft (draft mode); select mode (routing rules in modes.md).
- Invoke sub-skills in order; never do their work yourself.
- Enforce checkpoints CP1–CP8 (checkpoints.md).
- Route reviewer findings (routing-table.md); max 3 review iterations.
- After each review: settle findings no longer detected (`finding settle`); a person confirms blocking ones (CP6).
- Commit cycle (manifest last, lock released in that write); report links. In draft mode, stop at CP8 and hand over the PC commands.

## Hard rules
- Cowork only. Never assume facts; unknowns become questions.
- Optional skills (spike, demo) only with manifest enabled + user approval.
- Completion only after successful commit.

## Output
Cycle summary: committed or drafted, mode, questions asked/answered/unknown, changed artifacts, review outcome, findings resolved by re-review, next meeting pack link.
```

### 28.2 `arch-clarify/SKILL.md`

```markdown
---
name: arch-clarify
description: Generates and asks architecture clarification questions using the fixed six-choice contract with progressive depth.
metadata:
  version: 1.1.0
---
# Clarification

## Contract (never deviate)
1. I don't know yet – mark for verification (DEFAULT)
2–4. Exactly three neutral options with pros/cons/consequence
5. Explain this question in more detail before I answer
6. Other – free-text answer (ALWAYS LAST)

## Procedure
1. Load topics + depth map; allowed depth = current level + 1; an L3 question must block a decision point; an L4 question needs maturity M3 (§12.2).
2. Generate candidates; score (priority formula); pick top 3.
3. Render question cards (template). Ask one at a time.
4. Apply answer handling table; update questions.json, depth map, backlog.
5. After explain: same question, same choices; status `asked` again, explainCount + 1.
6. Reassure on "I don't know"; never create assumption from it.
7. Deferral follows choice 1 (owner + date: unknown-verify → deferred); never a seventh choice.
8. Checkpoint variants (source inclusion, finding disposition, demo) use topic TOP-process, L0, for the project owner.

## Sparse context
Only L0/L1; max 8 questions; produce verification backlog by stakeholder.
```

### 28.3 `arch-review/SKILL.md`

```markdown
---
name: arch-review
description: Independently reviews the architecture package for evidence, coverage, consistency, completeness, decision and question quality; returns findings with severity and routes. Read-only.
metadata:
  version: 1.1.0
---
# Architecture Reviewer

## Rules
- Read-only on all artifacts; write only 08-Reviews/.
- Use stable finding IDs; reopen instead of duplicating.
- Every finding: type, severity, evidence, affected artifacts, consequence, suggested route, suggested question.
- Never accept decisions or change dispositions. Report open findings a re-review no longer detects in `noLongerDetected`; the orchestrator settles them (D1).

## Procedure
1. Load artifacts + previous findings; determine delta.
2. Run checklist (review-checklist.md).
3. Assign severity (severity-rubric.md) and route (finding-types.md).
4. Determine outcome (§18.6 precedence): `review outcome --write [--no-longer-detected F-###]` writes review.json; write review-report.md.
```

### 28.4 `arch-onboarding/SKILL.md`

```markdown
---
name: arch-onboarding
description: Onboards a new architecture project: identity, owners, SharePoint system of record, Workspace, sources, governance and optional capabilities.
metadata:
  version: 1.1.0
---
# Project Onboarding
1. Ask identity, classification, owners (six-choice where applicable).
2. Validate group-owned SharePoint location (a test record may use a local folder or personal OneDrive, §10.2 R5); create folder tree (folder-structure.md).
3. Optionally create/link a Workspace (or Cowork Project) and pin START-HERE and instructions; START-HERE.md is always sufficient.
4. Register initial sources; record governance defaults (customer data in spikes/demos = false).
5. Assess optional capabilities (default disabled).
6. Run readiness checklist R1–R12; write manifest + C000.
```

### 28.5 Review report template

```markdown
# Review – Cycle {C###} – {date}
**Outcome:** {outcome} · **Iteration:** {n}/3
**Summary:** {x} blocking · {y} major · {z} minor · {w} observations

## Blocking findings
| ID | Type | Description | Affected | Route | Suggested question |
|---|---|---|---|---|---|

## Major findings
…
## Resolved since last review
- {F-###}: {how it was resolved, by whom: a named person, or "arch-orchestrator (re-review)"}
## No longer detected
This re-review no longer raises these. The orchestrator marks the major, minor, and observation findings "resolved by re-review" (D1); a person confirms each blocking one (CP6). The reviewer resolves none of them.
- {F-###} ({severity}): {why it's no longer detected}
## Reopened
- {F-###}: {what came back}
## Carried forward
…
```

### 28.6 Cycle summary template

```markdown
# Cycle {C###} summary – {date}
**Mode:** {mode} · **Maturity:** {before} → {after}
## What changed
- New evidence: …
- Questions: asked {n}, answered {n}, unknown {n}
- Decisions: …
- Diagrams updated: …
## Review outcome
…
## Findings resolved by re-review
{F-### (severity): note} – listed for CP8
## Open for next meeting
…
## Skill versions
…
```

### 28.7 Verification backlog template

```markdown
# Verification backlog – updated {date}
## For: Business owner
| Q | Question | Why it matters | Blocks | Target meeting |
|---|---|---|---|---|
## For: Security / compliance
…
## For: Platform / infrastructure
…
```

---

*End of document.*
