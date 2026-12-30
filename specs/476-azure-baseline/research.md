# Research: Azure baseline

Checked on 30 December 2026. **Tested** means tried out on a PC, without Azure.
**Documented** means read in the documentation of GitHub, Microsoft or HashiCorp.
Nothing here was tested in Azure.

## Where the plan in the issue doesn't hold

| Plan | What is wrong | Better | Evidence |
| --- | --- | --- | --- |
| Afterwards, the place goes back to `main` | A pull request can take a resource out of Terraform's state without deleting it. Going back to `main` then doesn't see it, and it stays | Delete everything in the resource group of the place directly in Azure, and its state too | Tested: `removed { lifecycle { destroy = false } }` plans `forget`, and the state is empty afterwards |
| Places share the container environment of `int`; a click per preview if `int` is connected to a company network | With a network from a platform team, that connection is the normal case. The click would be the rule, and agents would wait for people | Own container environment and subnet for each place, with rules that block private addresses | Documented: apps in one environment can call each other; security groups work per subnet |
| The identity of a place has rights in its resource group | A general `Contributor` could also create a virtual machine in the subnet of the private endpoints, which the preview rules don't cover | Only the roles for the service types of the baseline. The list of roles is the list of allowed services | Documented role definitions |
| The app layer has its own permissions | Then the identity of a place must be able to grant permissions | The base layer creates all identities and permissions, also those for the places | Follows from the row above |
| A check from `main` reads the Terraform and allows only listed providers and modules | Reading Terraform with an own program is easy to trick | Terraform does it itself: it may install providers only from a folder that `main` filled. Programs in the code (`provisioner`) are visible in the plan before they run | Tested: a foreign provider fails at `init`; a `local-exec` hidden in a module is in the JSON of the plan |
| Others wait in line (`concurrency`) | By default, GitHub keeps one waiting run and cancels the others | `queue: max` keeps up to 100 | Documented; already used in `sdd-conflicts.yml` |
| One entry with commit and image in GitHub's deployment list | A job with an `environment` writes its own entry. After `workflow_run`, it names the newest commit of `main`, not the deployed one | `deployment: false` in the job, and one own entry with the right commit after the check | Documented |
| Public images need no password; for private ones, a registry per stage | Two ways to build and test, although private repositories are normal in large companies | Always one registry per stage. Azure copies the image into it by its digest | Documented: `az acr import`, also from private registries |
| The project creates subnets in the given network | The usual Terraform resource creates a subnet first and adds the security group in a second step. A common rule in large companies refuses the first step | Create subnet, security group and route table in one request with the `azapi` provider | Reported by users of Azure landing zones |

## Choices for step 1

- **Decision: rules against private addresses name the ranges, not the tag
  `VirtualNetwork`.** Azure adds the ranges of the route table to this tag. With
  the usual route of all traffic to a central firewall, it could cover the whole
  internet and block everything. The ranges are `10.0.0.0/8`, `172.16.0.0/12`,
  `192.168.0.0/16` and `100.64.0.0/10`.
- **Decision: names instead of a lookup.** The app layer calculates the IDs of the
  shared parts from the settings file. The alternative, reading the state of the
  base layer, would show a pull request what is in that state.
- **Decision: one file with the settings, identical in both layers.** CI compares
  the two copies. A shared module would be one more thing to understand.
- **Decision: the example stores one value in blob storage** and not in a database.
  It costs almost nothing, and it shows identity, private endpoint and DNS in the
  same way.
- **Decision: `Premium` is part of the baseline.** It adds one setting for the tier, one
  for its DNS zone and one private endpoint. The import works without public access,
  because Azure copies the image itself (documented, needs *trusted services*, which
  is on by default).
- **Decision: one narrow network role for previews.** Azure has no ready-made role that
  may only create private endpoints and join. *Network Contributor* could also create
  public addresses, gateways or networks in the place.
- **Decision: a separate workflow for the check.** GitHub can start it only for
  changes in `infra/`. A job in `ci.yml` would show up in every pull request.
- **Taken over from allegro:** pinned versions, tests with mocked services, no
  shared keys for storage, internal by default, a job summary without values.
- **Not taken over:** a list of allowed deletions, a signed description of the
  plan, a delivery script, the fixed repository ID and thirteen modules.

## Cost

Public list prices for West Europe, 730 hours a month, without traffic, logs and
storage:

| Part | USD per month |
| --- | --- |
| Container environment in an own network (load balancer 18, address 4) | 22 |
| Registry, `Basic` | 5 |
| One private endpoint | 7 |
| **Per stage** | **about 34** |
| Each preview place, for its own container environment, only in `int` | 22 |
| Registry, `Premium` with its private endpoint, instead of `Basic` | 57 |

A public app needs one more address (4 USD).

## Step 2: the workflows

This is the plan for [#483](https://github.com/PerfectThymeTech/agentic-engineering/issues/483).
It is here so that both can be judged together.

### Files

| File | Task |
| --- | --- |
| `.github/workflows/azure.yml` | The only one that starts by itself. Decides: preview, release or nothing |
| `.github/workflows/azure-preview.yml` | One round in a preview place |
| `.github/workflows/azure-stage.yml` | One deployment to one stage |
| `tooling/azure/plan.py` | Reads a plan: summary without values, refuses programs, names deletions |
| `tooling/azure/check_stage.py` | Compares the settings of a stage with Azure and says what is missing. Reads only |

### Start

- `azure.yml` starts with `workflow_run` after CI. GitHub takes the file from
  `main`, and the environments accept only `main`. `pull_request_target` is blocked
  by default in public repositories since 2 December 2026. The announcement doesn't
  name `workflow_run`.
- It goes on only if the variable `AZURE` is `on`, the run came from
  `.github/workflows/ci.yml`, and the branch is in this repository.
- **A green CI proves no safety.** A pull request can change `ci.yml` itself. Safety
  comes only from the borders of the place.
- With `AZURE` off, GitHub still lists one grey, skipped run for each CI run. It
  uses no machine and shows no check in the pull request (accepted, Q5).

### One round in a preview place

| Job | Runs code of the pull request | Rights |
| --- | --- | --- |
| 1. Check: still the newest commit? Which place? | No | Read |
| 2. Build the image | Yes | Read |
| 3. Publish the image | No | Write packages |
| 4. Place: empty, plan, check the plan, apply, test, collect logs, empty | Terraform yes, in the borders of the place | Azure, read GitHub |
| 5. Report in the pull request | No | Write comments |

- **Only job 4 holds the place,** with `queue: max` and at most one hour. Its first
  step looks again whether the commit is still the newest. So outdated requests in
  the line end quickly.
- **Empty** means: list everything in the resource group, delete it, repeat until
  the list is empty, then delete the state. This happens before and after each
  round, because a cancelled run may not reach its end. If something is left, the
  place reports a fault and accepts no further round. `az resource delete` already
  handles dependencies between resources.
- **Consequences:** between rounds, only the container environment of a place costs
  something. Each round tests a new
  installation, not an update of an existing one; updates are tested in `int`.
  Nobody can open the app after the round (accepted, Q2).
- **Several places:** the number of the pull request decides which one it gets. That
  is simple, but two pull requests can wait for the same place while another is free.
- **Remaining risk:** the sign-in of a place can stay valid for a while after the
  round. Bad code could use it to disturb the next round in the same place. It still
  can't leave the place.

### Stages

- **`int`** uses the default of `concurrency`: one deployment runs, one waits, and a
  newer one replaces the waiting one. The deployment also stops if `int` already
  runs a newer commit, because GitHub doesn't guarantee the order.
- **`dev`** follows in the same run when `int` is healthy.
- **`tst` and `prd`** start by hand with a commit. The workflow accepts it only if
  the deployment list shows a healthy entry for the stage before. Going back is the
  same button with an older commit that was healthy in this stage.
- **Plan and approval are two jobs.** The plan uses the environment `tst-plan` with
  an identity that can only read; the approval belongs to `tst`. The plan is stored
  in the storage account of the stage, never as a GitHub artifact, because in public
  repositories others can download those. The second job applies exactly this file:
  its checksum comes from the first job, and Terraform itself refuses a plan that is
  out of date (tested).
- **Deletions** in `int` stop the run. A person starts it again with "allow
  deletions".
- **Images** are built once from `main` and signed by GitHub. Each stage checks the
  signature, copies the image into its registry and uses it by digest.

### Open until the test in Azure

1. Does CI, and so the preview, start after a push by Copilot without a click?
2. Do GitHub's machines reach the storage for the state in a company network?
3. Do the network rules let everything through that Container Apps needs? Start a preview
   without the rules for the environment range (`100.100.…`) first; if it works, they go.
4. Does `az acr import` accept GitHub's own short-lived password for `ghcr.io`?
5. How long do emptying, applying and testing take?
6. Does a job that waits for approval block others in the same line?
7. Are the listed roles enough for a complete round? Microsoft names a broader role for
   entries in the private DNS zone; the narrow one may not be enough there. Does the
   condition for the identity of a stage accept every permission of the base layer?
8. Can Container Apps read images from a `Premium` registry without public access, and
   does the import into it work?

## Sources

- GitHub: [concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency),
  [environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments),
  [environments without a deployment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/control-deployments#using-environments-without-deployments),
  [OpenID Connect](https://docs.github.com/en/actions/reference/security/oidc),
  [`pull_request_target`](https://blog.github.com/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/)
- Microsoft: [network of Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/custom-virtual-networks),
  [its security rules](https://learn.microsoft.com/en-us/azure/container-apps/firewall-integration),
  [roles for containers](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/containers),
  [service tags](https://learn.microsoft.com/en-us/azure/virtual-network/service-tags-overview),
  [import of images](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-import-images),
  [private registry](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-private-endpoints),
  [permissions for private endpoints](https://learn.microsoft.com/en-us/troubleshoot/azure/private-link/troubleshoot-private-endpoint-permission-denied),
  [prices](https://prices.azure.com/api/retail/prices)
- HashiCorp: [JSON of a plan](https://developer.hashicorp.com/terraform/internals/json-format)
- Subnets and security groups: [report](https://jonathan-aerts.dev/blog/subnet-nsg-azapi/)
- allegro: [environments](https://github.com/PerfectThymeTech/allegro/blob/main/docs/environments.md),
  [Terraform delivery](https://github.com/PerfectThymeTech/allegro/blob/main/docs/runbooks/terraform-delivery.md)
