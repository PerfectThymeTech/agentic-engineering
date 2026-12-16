# Microsoft solution diagram conventions

The Microsoft solution view shows which products implement the design and how
they interact (design §15.5). It's a draw.io diagram, because it needs
swimlanes, containers, and (once approved) product icons.

## Rules

| Rule | Detail |
| --- | --- |
| Icons | Only from the approved, version-pinned Microsoft architecture icon package in `assets/icons`; record the version in `diagrams.json` (`iconPackageVersion`). **No package is approved in this workbench yet: use text-labelled shapes.** |
| Product labels | The full product name under every icon or in every shape. An icon alone is never enough. |
| Layers | Seven swimlanes, in this order (left to right or top to bottom): Users & channels · Experience · Orchestration / agents · Tools / MCP / connectors · Applications / APIs · Data & knowledge · Foundation (identity, network, security, monitoring) |
| Interactions | Numbered arrows matching a flow (FLW-###) and its sequence diagram; each labelled with the protocol or interface |
| Sync and async | Solid arrow = synchronous; dashed arrow = asynchronous |
| Auth propagation | Annotate each arrow that carries identity with the token type: user-delegated (on behalf of the user) or application identity |
| Trust boundaries | Dashed containers: tenant, subscription, virtual network, customer network, SaaS boundary |
| Human approval | An explicit marker (a person shape labelled "approval") on every step where a person must approve |
| Status | The status legend of `legend-and-status-styles.md`; every shape has one status style |
| Formats | Editable `.drawio` source, plus `.svg` and `.png` (1920 × 1080 for slides) |
| Narrative | 5–10 lines of narrative plus the numbered flow description, in `diagrams.json` and the brief |

## Shapes without icons (current default)

- Save a single **uncompressed** `mxGraphModel` per `.drawio` file.
  Give each cell a unique ID. Set each component vertex's `parent` to
  its registered lane and label it with the full product or component
  name, `COMP-###`, status word and any `openQuestion` ID. Keep the seven
  named `swimlane` cells in reading order; the legend is not a product lane.
- Use separate security/data-flow XML. Name each dashed container
  `Trust boundary: <scope>` with `dashed=1`. Make the component vertices
  children of their actual boundaries; show at least two distinct scopes.
  Do not put a disputed relay inside a confirmed customer boundary.
- Give each edge the correct `source` and `target` cell IDs. Label it
  `FLW-001:2 Confirm request | HTTPS | user-delegated | Human approval`
  with the registered interaction, protocol and auth code. Omit the
  approval suffix for non-approval messages. Set `dashed=1` for async.
- Reserve a separate horizontal routing corridor for each long edge label.
  Stagger nodes vertically, use orthogonal waypoints, and offset labels
  into clear space with `mxPoint as="offset"` on the relative edge geometry.
  Set a bounded `labelWidth` and `whiteSpace=wrap` with an opaque label
  background. Do not stack forward and return labels on the same line
  between adjacent boxes. Widen the gap or move the boxes, not the text
  onto the boxes. Give the approval actor a separate full-width label.
  Check the export at slide size: no text across a node or boundary title.
- Rounded rectangle per product or component, label
  `{Product name}<br>[COMP-###] {status}`, filled with the status style.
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
