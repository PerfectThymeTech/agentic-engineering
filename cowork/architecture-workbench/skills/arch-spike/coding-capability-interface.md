# Coding capability interface

`arch-spike` (and the prototype stage of `arch-demo`) depends only on this
interface, never on one tool (design §17.3). Whoever executes the spike
implements the five operations.

| Operation | Input | Output |
| --- | --- | --- |
| `createWorkspace` | Spike ID, template | Repository and branch link (or workspace link) |
| `generateCode` | Plan, constraints (data policy, non-goals) | Code changes |
| `run` | Command, environment | Logs, exit code |
| `collectEvidence` | Paths, screenshots | Evidence files (copied to `evidence/`) |
| `teardown` | Resources | Confirmation |

## Implementations

| Operation | Copilot Code (preferred when available) | Repository with GitHub Copilot | A developer, manually |
| --- | --- | --- | --- |
| `createWorkspace` | Start a Code conversation for the spike; connect it to GitHub to create a branch `spike/SPK-###-<slug>` | Create a branch `spike/SPK-###-<slug>` in the engagement's spike repository (manifest `locations.codeRepository`) | The developer creates the branch |
| `generateCode` | Give Code the plan; it writes the code in its local or cloud sandbox | Copilot CLI or VS Code agent mode with the plan as the prompt, or an issue assigned to the Copilot cloud agent | The developer follows the plan |
| `run` | Run in the Code sandbox | Run locally or in GitHub Actions | The developer runs it |
| `collectEvidence` | Export logs and screenshots to the spike folder | Commit logs to the branch and copy them to `evidence/` | The developer uploads them |
| `teardown` | Delete the sandbox resources and any test resources | Delete test resources; archive the branch | The developer confirms deletion |

## Notes from platform verification

- **Copilot Code** runs in a separate **Code** tab, in a local (device) or
  cloud sandbox, can connect to GitHub, and is rolling out as a Frontier
  preview that needs a Copilot Credits spending policy. Conversations there
  don't appear in Cowork, so nothing flows back on its own: after the run,
  the person copies (or exports) the logs, screenshots, and the outcome into
  the spike folder's `evidence/` and pastes the conversation or branch link
  into `code-link.md`. `arch-spike` then writes `spike-result.md` from those
  files only (design v3, P3). Treat Copilot Code as available only after the
  tenant check (A8 in `docs/platform-verification.md`).
- **Cowork's own script runtime** isn't documented: don't assume a spike can
  run inside Cowork.
- **A developer, manually** (`environment: manual`) is always available: the
  plan is the brief, and the developer uploads the evidence.
- **Repository + GitHub Copilot** is always a valid implementation. In this
  repository's process, a spike can be its own issue that runs through the
  SDD harness, which keeps the code reviewed and tracked.

## Rules for every implementation

- Synthetic data unless the manifest and the person allow customer data.
- Least privilege: a test tenant or a sandbox subscription; no production
  credentials.
- The branch and code are labelled "spike: not production-ready".
- Record the link in `code-link.md`; never copy the code into SharePoint.
