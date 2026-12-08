# Vision: agent-driven engineering projects

This guide describes the way of working that this repository supports: a
technical user talks to customers or partners, and agents turn what was
agreed into tracked, reviewed, working systems. It sets the vision and the
lifecycle; the [development cycle](process.md) describes the technical
process in detail.

## The vision

- **A technical user owns the conversation.** They discuss requirements,
  constraints, and feedback with the customer or partner (internal or
  external), so the project fits the customer's needs and its technical
  constraints are stated clearly.
- **Meetings become records.** Each meeting is transcribed and documented, so
  requirements, constraints, and decisions can be referenced throughout the
  project.
- **Records become tasks.** Microsoft Copilot or Cowork turns the meeting
  outcomes into actionable tasks, a project plan, and documentation. Each
  actionable task becomes a GitHub issue, which gives tracking and
  accountability.
- **Agents execute.** Tasks are triaged, structured, and put in order. Agents
  are assigned, do the work using spec-driven development, monitor progress,
  and report back.
- **Everyone stays in the loop.** Agents keep interacting with the technical
  user and the customer to collect feedback and adjust. The engineering cycle
  also reports gaps and unclear requirements to the technical user and to the
  Microsoft Copilot or Cowork workstream. They are raised in the next
  customer conversation and flow into the next iteration.

## Lifecycle at a glance

```mermaid
flowchart LR
    CU["Customer or partner"] <--> TU["Technical user<br/>requirements and feedback"]
    TU --> TR["Transcribe and document<br/>requirements, constraints, decisions"]
    TR --> MC["Microsoft Copilot or Cowork<br/>tasks, plans, documentation"]
    MC --> IS["GitHub issues<br/>one per actionable task"]
    IS --> TG["Triage, structure, order<br/>assign agents"]
    TG --> SDD["Spec-driven development<br/>GitHub Copilot agents in this repository"]
    SDD --> DL["Delivery<br/>architecture, MVP, production"]
    SDD <-->|"questions and answers"| TU
    SDD -.->|"gaps and unclear requirements"| TU
    SDD -.->|"gaps and unclear requirements"| MC
    DL -.->|"next customer iteration"| CU
```

## Detailed view

![Detailed lifecycle diagram with product icons: the customer, technical user, Microsoft Teams, Microsoft Copilot or Cowork, GitHub Issues, GitHub Copilot agents, this repository, GitHub Actions, GitHub Mobile, VS Code or Copilot CLI, and delivery, connected by ten numbered flows](diagrams/assets/lifecycle-detailed.svg)

The numbers in the diagram match the steps below. Solid arrows are the
forward flow, and dashed arrows are feedback.

| # | Step | Who | Tool |
| --- | --- | --- | --- |
| 1 | Discuss and gather requirements, constraints, and feedback | Technical user, customer or partner | Meetings |
| 2 | Transcribe and document the discussion | Technical user | Microsoft Teams transcript |
| 3 | Create tasks, a project plan, and documentation from the outcome | Microsoft Copilot or Cowork | Microsoft Copilot or Cowork |
| 4 | Create one GitHub issue per actionable task | Microsoft Copilot or Cowork, technical user | GitHub Issues |
| 5 | Triage, structure, order, and assign tasks to agents | Technical user, agents | GitHub Issues |
| 6 | Specify, clarify, plan, implement, and converge with the human gates | GitHub Copilot agents | This repository (Spec Kit) |
| 7 | Check every change before merge | Automation, reviewers | GitHub Actions |
| 8 | Follow and steer the work from anywhere | Technical user | GitHub web, GitHub Mobile, VS Code, Copilot CLI |
| 9 | Deliver, from architecture design and technical MVP to production-grade systems | Agents, maintainers | This repository |
| 10 | Report gaps and unclear requirements for the next customer iteration | Agents | Pull requests, issues, and Microsoft Copilot or Cowork |

## The technical process

The lifecycle from step 5 onward is the one this repository defines in
[the development cycle](process.md): each issue gets one feature directory,
one branch, and one pull request. Agents specify, clarify, plan, implement,
and converge, and people answer questions, approve, and merge. Because the
work runs in GitHub Copilot's cloud environments, it keeps going around the
clock, and you can follow and steer it from any device
([devices](devices.md), [any-device diagram](diagrams/any-device.md)).
Meeting outcomes enter this process as issues, and clarify questions are the
channel through which agents ask the technical user about unclear
requirements.

## What this repository provides

- **Structure for the cycle.** Issue forms, the specification-first pipeline,
  the gate ledger, and the constitution turn each task into a reviewable
  specification, plan, and implementation.
- **Automation.** GitHub Actions and agentic workflows run the checks, gates,
  reviews, and review triage, so progress doesn't depend on someone being
  online.
- **Collaboration and tracking.** Issues, pull requests, and the status block
  on each pull request show who is doing what, what is waiting for a human,
  and how to continue.
- **Integration points.** Microsoft Copilot or Cowork feeds issues in, and
  GitHub Copilot, the web, GitHub Mobile, VS Code, and the Copilot CLI work
  on them.
- **A path to production.** The same cycle carries a project from architecture
  design to a technical MVP and on to production-grade systems.

See [the overview diagram](diagrams/overview.md) for the issue-to-merge flow
and [setup](setup.md) for what is configured.

## Icon credits

Icons live in [`diagrams/assets/icons/`](diagrams/assets/icons/).

| Icon | Source | License |
| --- | --- | --- |
| GitHub, GitHub Copilot, GitHub Actions | [Simple Icons](https://simpleicons.org) 13.21.0 (unofficial third-party copies of the brand marks) | CC0 for the files; the marks remain trademarks of GitHub, Inc. |
| Person, meeting (for Microsoft Teams), Copilot or Cowork spark, editor (for VS Code or Copilot CLI), phone (for GitHub Mobile) | Drawn for this repository as generic stand-ins, because no suitable official or Simple Icons file was available | Same license as this repository |

The diagram labels each product in text, so its meaning doesn't depend on the
icons. Swap in official icons by replacing the files and regenerating the
SVG, if a product's brand guidelines allow it.
