# C4 conventions

The workbench uses the [C4 model](https://c4model.com) views (design §2,
§15.1): **System context** and **Container** are mandatory from M2 (context
from the first call, provisional). **Component** is optional. A numbered
**sequence** per key flow is required from M2. Show **deployment** at M3
when known, and always at M4. C4 views are Mermaid flowcharts or sequence
diagrams, so they render on GitHub and in most Markdown viewers.

## Every C4 diagram

- First line: `%% DIA-### · cycle C### · <title>`.
- A `%% component map` comment block maps every node id to its `COMP-###`
  (node ids stay short; the map keeps the link to the registers).
- Every node ends with a status class (`:::proposed`, …) from
  `legend-and-status-styles.md`, and the diagram includes the `Legend`
  subgraph.
- One view per diagram. Don't mix the context and container levels.

## Node labels

| Element | Label |
| --- | --- |
| Person | `Name<br/>[Person]` |
| The system in scope (context view) | `Name<br/>[Software system – in scope]` |
| Container | `Name<br/>[Container: technology]` |
| Component (component view) | `Name<br/>[Component: technology]` |
| External system | `Name<br/>[External system]` |
| Data store | `Name<br/>[Container: database technology]` |
| Unresolved element | Append ` ?` and the question: `Payments API ?<br/>[External system] Q-021` |

## Relationships

- Label every arrow with two or three words and, in the container view, the
  protocol: `"Reads status (REST)"`. Use the template
  syntax `a -- "Reads status (REST)" --> b` or `a -->|Reads status| b`
  on one line. Each referenced flow step needs that directed connection.
- Solid arrow `-->`: synchronous. Dotted arrow `-.->`: asynchronous or
  optional.
- An unresolved interaction names its question in the label:
  `"MCP / REST ? Q-024"`.

## Boundaries

- Use `subgraph` for boundaries: the channel (for example Microsoft Teams),
  the Azure subscription or landing zone, the customer network, a SaaS
  boundary. Name the open question when the boundary itself is unresolved
  (`"Azure subscription (landing zone ? Q-030)"`).
- External systems stay outside the in-scope boundary.

## Context view (DIA context)

People, the in-scope system as one box, external systems, and the main
interactions. In sparse context (first call), this is the only diagram, and
it's `provisional`: the in-scope system is `assumed`, and every external
system nobody confirmed is `unresolved`.

## Container view (DIA container)

The in-scope system opened up: deployable or runnable units (apps, APIs,
agents, functions, data stores) with their technology. Every container traces
to a driver, quality scenario, or ADR (review check CV-02), and the set
matches the brief's building blocks (CS-01). Draw it top-down
(`flowchart TD`), so that it fits a slide.

## Dynamic view (sequence)

A Mermaid `sequenceDiagram` per key flow (FLW-###), with `autonumber`, the
participants named as in the container view, notes for the identity used
(user-delegated or application identity) and for human approval points.
Solid arrows (`->>`) are synchronous calls, dashed arrows (`-->>`) are
responses or asynchronous messages.

## Numbering flows

A flow's step numbers in `flows.json` match the numbers on the
draw.io arrows and the sequence diagram's `autonumber`, so a reader
can follow one flow across views.

Keep message labels in register order: `FLW-001:2 Confirm request |
HTTPS | user-delegated | Human approval`. Include the last marker only
for a step marked `humanApproval`. The draw.io arrows carry only `1.2`.
