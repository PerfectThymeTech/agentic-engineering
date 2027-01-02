# Legend and status styles

Every diagram shows this legend, and every element has exactly one status.

| Status | Meaning | Style |
| --- | --- | --- |
| `confirmed` | Backed by confirmed evidence or an accepted ADR | Solid border, blue |
| `proposed` | Recommended, not decided | Solid border, green |
| `assumed` | Based on an assumption (ASM-###) | Dashed border, amber |
| `unresolved` | Depends on an open question; `?` marker and the Q-### | Dotted border, red |
| `external` | Outside the solution boundary | Grey |

## Mermaid class definitions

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

Copy the five `classDef` lines into every Mermaid flowchart.

## Mermaid legend snippet

Add this subgraph to every Mermaid flowchart (the templates include it):

```text
    subgraph Legend
        direction LR
        lg1["Confirmed"]:::confirmed
        lg2["Proposed"]:::proposed
        lg3["Assumed"]:::assumed
        lg4["Unresolved ?"]:::unresolved
        lg5["External"]:::external
    end
```

In a top-down chart, add `lg1 ~~~ lg2 ~~~ lg3 ~~~ lg4 ~~~ lg5` to keep it flat.

Sequence diagrams can't use classes: add a `Note` with the legend for arrows
(solid = synchronous, dashed = response or asynchronous) and put `?` and the
Q-### in the label of any unresolved step.

## draw.io styles

| Status | Style string |
| --- | --- |
| `confirmed` | `rounded=1;whiteSpace=wrap;html=1;fontSize=16;fillColor=#DDEBF7;strokeColor=#1F4E78;strokeWidth=2;` |
| `proposed` | `rounded=1;whiteSpace=wrap;html=1;fontSize=16;fillColor=#E2F0D9;strokeColor=#548235;strokeWidth=2;` |
| `assumed` | `rounded=1;whiteSpace=wrap;html=1;fontSize=16;fillColor=#FFF2CC;strokeColor=#BF9000;dashed=1;dashPattern=6 3;` |
| `unresolved` | `rounded=1;whiteSpace=wrap;html=1;fontSize=16;fillColor=#FCE4D6;strokeColor=#C00000;dashed=1;dashPattern=2 2;` |
| `external` | `rounded=1;whiteSpace=wrap;html=1;fontSize=16;fillColor=#EDEDED;strokeColor=#7F7F7F;` |
| Trust boundary | `rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#595959;dashed=1;dashPattern=8 4;verticalAlign=top;align=left;fontSize=16;` |
| Edge | `endArrow=block;html=1;strokeColor=#404040;fontSize=18;fontStyle=1;labelBackgroundColor=#FFFFFF;`, asynchronous with `dashed=1;` |

## Rules

- The legend is mandatory, also when a diagram uses only two statuses.
- One status per element. If an element is both assumed and unresolved, use
  `unresolved` and name both the question and the assumption.
- `unresolved` elements carry ` ?` and the question ID in the label; edges only
  in Mermaid views, because draw.io arrows carry just step numbers.
- `assumed` elements name the assumption ID in the label or the component map.
- The diagram's status for an element equals the component's `status` in
  `components.json` and the `elements` entry in `diagrams.json`.
