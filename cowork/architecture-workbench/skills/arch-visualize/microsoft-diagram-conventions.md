# Microsoft solution diagram conventions

The Microsoft solution view shows which products implement the design and how
they interact. It's a draw.io diagram, because it needs
swimlanes, containers, and (once approved) product icons.

## Rules

| Rule | Detail |
| --- | --- |
| Icons | Only from the approved, version-pinned Microsoft architecture icon package in `assets/icons`; record the version in `diagrams.json` (`iconPackageVersion`). **No package is approved in this workbench yet: use text-labelled shapes.** |
| Product labels | The full product name under every icon or in every shape. |
| Layers | Seven swimlanes, in this order (left to right or top to bottom): Users & channels · Experience · Orchestration / agents · Tools / MCP / connectors · Applications / APIs · Data & knowledge · Foundation (identity, network, security, monitoring) |
| Interactions | Arrows carry only step numbers: `1.3` is step 3 of FLW-001. The texts are in the sequences, sign-ins and protocols in section 6 of the brief |
| Trust boundaries | Dashed containers: tenant, subscription, virtual network, customer network, SaaS boundary |
| Human approval | The word `approval` right after the number of every step where a person must approve |
| Formats | Editable `.drawio` source, plus a `.png` picture (1920 × 1080) |

## Shapes without icons (current default)

- Save a single **uncompressed** `mxGraphModel` per `.drawio` file.
  Give each cell a unique ID. Set each component vertex's `parent` to
  its registered lane and label it with the full product or component
  name, `COMP-###`, status word and any `openQuestion` ID. Keep the seven
  named `swimlane` cells in reading order; the legend is not a product lane.
- Use separate security/data-flow XML. Name each dashed container
  `Trust boundary: <scope>` with `dashed=1`. Make the component vertices
  children of their actual boundaries. At least one security view shows
  two distinct scopes.
  Do not put a disputed relay inside a confirmed customer boundary.
- Draw **one arrow** between two boxes for all their steps, with the correct
  `source` and `target` cell IDs: `2.1 · 2.2 approval · 4.3`. If steps go
  both ways, add `startArrow=block`. Set `dashed=1` only if all its steps
  are asynchronous. Name the flows in the title: `1 Book a repair · 2 …`.
- **At most two flows share a view.** With more, every flow gets its own
  view of this kind with only its boxes, and its name in the title.
- Arrows are straight lines from box to box, without an `edgeStyle` or exit
  and entry points. Put the box with the most arrows in the middle and give
  the others their own rows, so that no line runs through a third box.
- Rounded rectangle per product or component, label
  `{Product name}<br>[COMP-###] {status}`, filled with its style from `legend-and-status-styles.md`.
- People: a rectangle labelled `{Role}<br>[Person]` in the Users & channels
  lane.
- `icon-catalog.json` lists the product names and their lane, so labels stay
  consistent across diagrams.
