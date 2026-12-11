# Data Model: Point to the agents' rules in the devices guide

This feature introduces no runtime or persisted data. Its only modeled item is a static documentation link:

| Item | Representation | Constraint |
| --- | --- | --- |
| Rules pointer | Markdown link sentence in `docs/devices.md` | Appears once at the end of the introduction and uses a relative URL to the SDD agents' rules heading in `.github/copilot-instructions.md`. |

The link relates the guide to the existing rules section; it does not duplicate or modify that section.
