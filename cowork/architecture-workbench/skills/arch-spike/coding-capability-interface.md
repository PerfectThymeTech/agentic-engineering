# Where an experiment runs

| `environment` | Use it when | How |
| --- | --- | --- |
| `cowork` (default) | A small script with invented data answers the question | Run it in your own sandbox |
| `copilot-code` | It needs more than the sandbox has, and the tenant has the **Code** tab | The person starts a Code conversation with the plan |
| `repo` | The code is larger or several people work on it | Branch `spike/SPK-###-<slug>` in the manifest's `locations.codeRepository`, with GitHub Copilot |
| `manual` | It needs access that only a developer has | The plan is the brief |

- **The sandbox proves logic, not products.** It isn't connected to the
  customer's systems. Say so in the plan and the result, and don't call a
  product or a connection verified because a simulation of it worked.
- **Outside Cowork nothing flows back on its own** (design v3, P3). The person
  brings logs, screenshots and the link; write `spike-result.md` from those
  files only.
- Synthetic data unless the manifest and the person allow customer data.
- Least privilege: a test tenant or a sandbox subscription; no production
  credentials.
- Label code and branch "spike: not production-ready". Delete test resources
  by the cleanup date and confirm it.
