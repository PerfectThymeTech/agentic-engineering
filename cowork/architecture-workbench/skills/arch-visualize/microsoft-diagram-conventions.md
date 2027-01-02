# Microsoft solution diagram conventions

The Microsoft solution view shows which products implement the design and how
they interact (design §15.5). It's a draw.io diagram, because it needs
swimlanes, containers, and (once approved) product icons.

## Rules

| Rule | Detail |
| --- | --- |
| Icons | Only from the approved, version-pinned Microsoft architecture icon package in `assets/icons`; record the version in `diagrams.json` (`iconPackageVersion`). **No package is approved in this workbench yet: use text-labelled shapes.** |
| Product labels | The full product name under every icon or in every shape. |
| Layers | Seven swimlanes, in this order (left to right or top to bottom): Users & channels · Experience · Orchestration / agents · Tools / MCP / connectors · Applications / APIs · Data & knowledge · Foundation (identity, network, security, monitoring) |
| Interactions | Arrows carry only step numbers: `1.3` is step 3 of FLW-001. The texts are in the sequences, protocols and sign-ins in the brief's table of flows |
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
  children of their actual boundaries. Show at least two distinct scopes;
  only one of several security views may stay inside one.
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

## Using official icons later (assumption A10)

Microsoft publishes architecture icon sets with these terms (quoted from the
download pages): "Microsoft permits the use of these icons in architectural
diagrams, training materials, or documentation. You can copy, distribute,
and display the icons only for the permitted use unless granted explicit
permission by Microsoft. Microsoft reserves all other rights."

The pages also list do's and don'ts: include the product name near the icon;
use the icons as they appear in the product; don't crop, flip, rotate,
distort, or recolor them; don't use Microsoft product icons to represent your
own product or service.

| Set | Download page |
| --- | --- |
| Azure | <https://learn.microsoft.com/en-us/azure/architecture/icons/> |
| Microsoft 365 | <https://learn.microsoft.com/en-us/microsoft-365/solutions/architecture-icons-templates> |
| Power Platform (includes Copilot Studio and Dataverse) | <https://learn.microsoft.com/en-us/power-platform/guidance/icons> |

To adopt a package: the workbench owner downloads it after accepting the
terms, gets brand and legal guidance on storing it (committing the files to
a repository or a skill package is redistribution), stores it in the
engagement's library (not in this repository), sets the manifest's
`capabilities.iconPackageVersion` (the single source of truth, design v3
gap 28), and fills the `icon` paths in `icon-catalog.json`. Each diagram
records the version it used (`diagrams.json` `iconPackageVersion`), so
history stays per diagram. `assets/icons/VERSION.txt` and
`04-Diagrams/icons/VERSION.txt` are informational copies; the commit
refreshes the project's copy from the manifest. Until then, `icon` is `null`
for every product.
