# Azure: from a pull request to production

This guide is for projects that run in Azure. If yours doesn't, you can ignore it:
nothing starts, and you can [remove it](#remove-azure).

> **What exists today:** the settings of the stages, the Terraform for them, a small
> example app and a check in CI. **Nothing is deployed yet.** The workflows for that
> come with [#483](https://github.com/PerfectThymeTech/agentic-engineering/issues/483).
> Parts that need them are marked with **(later)**.
> Nobody has tried any of this in Azure so far: see [What isn't tested](#what-isnt-tested).

## How a change travels

This is the whole way, as it will be **(later)**. Today, you can prepare the stages for it.

```mermaid
flowchart LR
    PR["Pull request"] --> P["Preview place<br/>tests one pull request"]
    P --> M["main"]
    M --> I["int<br/>newest version"]
    I --> D["dev"]
    D -->|"a person approves"| T["tst"]
    T -->|"a person approves"| R["prd"]
```

| Stage | What it is for |
| --- | --- |
| **`int`** | Your internal test environment. It always runs the newest version, with made-up data |
| **`dev`** | The first target environment, possibly already at the customer |
| **`tst`** | Users test and accept a version here |
| **`prd`** | Production |

A **preview place** is a small separate copy of the app next to `int`. One pull request
at a time is tested there before anybody merges it.

## The words in this guide

| Word | What it means | Name in Azure |
| --- | --- | --- |
| Container environment | The place where your containers run | Container Apps environment |
| Subnet | A range of addresses in a network | Subnet |
| Private endpoint | An address inside your network for a service such as storage. The service is then closed to the internet | Private endpoint |
| Identity | A technical account without a password. An app or a workflow uses it to sign in | Managed identity |
| Resource group | A folder in Azure. Permissions usually apply to a whole folder | Resource group |
| State | A file in which Terraform remembers what it has created | Terraform state |
| Platform team | The people in your company who own networks and subscriptions | - |

## Which network do you have?

Choose one for each stage and enter it as `network.mode`.

| You get | `network.mode` | Terraform creates |
| --- | --- | --- |
| **A network from the platform team.** You may create subnets in it. This is the normal case in large companies | `existing-vnet` (default) | The subnets |
| **Finished subnets from the platform team** | `existing-subnets` | Nothing in the network |
| **Nothing.** You have your own subscription and no platform team | `create` | The network, the subnets and the private DNS zones |

## What to ask the platform team for

**No platform team?** With `create`, you don't need the subnets from the first table, only
free address ranges of these sizes. Somebody who owns the subscription does the rest.

### 1. Subnets

| Stage | Containers | Private endpoints | Preview place | Together |
| --- | --- | --- | --- | --- |
| **`int` with previews** | `/27` | `/28` | `/27` | one `/25` |
| **`int` without previews** | `/27` | `/28` | - | one `/26` |
| **`dev`, `tst`, `prd`**, each | `/27` | `/28` | - | one `/26` |

- A `/27` is a block of 32 addresses, a `/28` has 16. A smaller number means more
  addresses: `/26` has 64 and `/25` has 128.
- The subnets for containers and for previews must be empty and *delegated* to
  `Microsoft.App/environments`. With `existing-vnet`, Terraform does that.
- A `/27` is enough for about 90 running containers, a `/26` for about 250. **You can't
  change the size later.** With a `/26` for the containers, a stage without previews
  needs a `/25`.
- Each further preview place needs one more `/27`.
- With `existing-subnets`, several stages may share one subnet for private endpoints.

### 2. Everything else

| What | Exactly |
| --- | --- |
| **Resource groups** | Per stage: one for shared parts, one for the app. In `int`, one more for each preview place |
| **An identity for each stage** | Managed identity. *Contributor* on these resource groups, and *Storage Blob Data Contributor* on the storage for the state |
| **The right to pass on permissions** | For the same identity: *Role Based Access Control Administrator* with a condition, so that it can only grant the roles of this baseline: [the exact command](#the-right-to-pass-on-permissions) |
| **The right to use the network** | With `existing-vnet`: `Microsoft.Network/virtualNetworks/subnets/*` on the network. With `existing-subnets`: `Microsoft.Network/virtualNetworks/subnets/join/action` on each subnet |
| **Storage for the state** | A storage account in the resource group for shared parts, with sign-in by identity only (*storage account key access* disabled) |
| **Registered services** | `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.ManagedIdentity`, `Microsoft.Network`, `Microsoft.OperationalInsights`, `Microsoft.Storage` in the subscription |
| **Outgoing traffic** | Port 443 to these *service tags* (names for the addresses of Azure's own services): `MicrosoftContainerRegistry`, `AzureFrontDoor.FirstParty`, `AzureActiveDirectory`, `AzureMonitor`, `AzureContainerRegistry`, `Storage` |
| **Names for private endpoints (DNS)** | Either a rule (*Azure Policy*) registers them by itself, or you get the ID of the zone `privatelink.blob.core.windows.net`, and for a closed registry `privatelink.azurecr.io` |
| **Company standards** | If there are any: the ID of the *route table*, the addresses of the DNS servers, required tags |
| **Exceptions** | Azure creates a resource group `ME_...` with a load balancer and a public address for outgoing traffic. A rule against public addresses would refuse it |

If the platform team doesn't allow a registry that is reachable from the internet, set
`registry_tier` to `Premium`. The registry then gets a private endpoint in the subnet
that you already have. It costs [more](#what-it-costs).

### The right to pass on permissions

The identity of a stage gives the app and the previews their permissions. The condition
in this command limits it to the roles of this baseline. It can't grant any other role,
and it can't give a person or a group anything. In the Azure portal, the same condition is
the template *Constrain roles and principal types*.

```bash
set +H # otherwise, an interactive bash misreads the "!" below

# AcrPull and Storage Blob Data Contributor
roles="7f951dda-4ed3-4680-a7ca-43fe172d538d, ba92f5b4-2d11-453d-a403-e96b0029c9fe"

# Only for int with previews: the other roles from "Who may do what", in the same order.
# The last one is the narrow role from "Prepare a stage", step 3.
roles="$roles, acdd72a7-3385-48ef-bd42-f606fba81ae7, 358470bc-b998-42bd-ab17-a7e34c199c0f, \
4e3d2b60-56ae-4dc6-a233-09c8e5a82e68, 17d1049b-9a84-46fb-8f53-869881c3d3ab, \
f1a07417-d97a-45cb-824c-7a7467783830, 577a9874-89fd-4f24-9dbd-b5034d0ad23a, \
73c42c96-874c-492b-b04d-ab87d138a893, <last part of the ID of the narrow role>"

only() {
  echo "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/$1'})) OR" \
    "(@$2[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {$roles}" \
    "AND @$2[Microsoft.Authorization/roleAssignments:PrincipalType] ForAnyOfAnyValues:StringEqualsIgnoreCase {'ServicePrincipal'}))"
}

az role assignment create --role "Role Based Access Control Administrator" \
  --assignee-object-id "<object ID of the identity>" --assignee-principal-type ServicePrincipal \
  --scope "<ID from the list below>" \
  --condition "$(only write Request) AND $(only delete Resource)" --condition-version "2.0"
```

Run the last command once for each of these:

- **Every stage:** the resource groups for shared parts and for the app.
- **`int` with previews:** also the resource group of each preview place, the DNS zone if
  you got one, and the network. With `existing-subnets`, the subnet for private endpoints
  is enough instead of the network. With `create`, both are already in the resource group
  for shared parts.

### If you get fewer subnets

- **No subnet for previews:** leave `previews` empty. Everything else works. Agents then
  test in their own session, and a change reaches Azure for the first time in `int`,
  after the merge.
- **Only the subnet for containers:** this works for `int`, `dev` and `tst`, without
  previews and with a `Basic` registry. The storage of the app is then reachable from
  the internet, but only with a sign-in. Use it only for made-up data. For `prd`, the
  settings refuse it.

### If you get finished subnets and want previews

With `existing-subnets`, the platform team also sets the rules (*network security group*)
of the preview subnet. Code that nobody has read runs there, so ask for exactly these:

| Direction | Allow or deny | Other side | Port |
| --- | --- | --- | --- |
| Outgoing | Allow | The preview subnet itself | All |
| Outgoing | Allow | `100.100.0.0/17`, `100.100.128.0/19`, `100.100.160.0/19`, `100.100.192.0/19` (used inside the container environment) | All |
| Outgoing | Allow | The subnet for private endpoints | 443 |
| Outgoing | Allow | Your company's DNS servers, if you have any | 53 |
| Outgoing | Deny | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` | All |
| Incoming | Allow | The preview subnet itself, the same four ranges, `AzureLoadBalancer` | All |
| Incoming | Deny | Everything else | All |

With the other two kinds of networks, Terraform sets these rules.

## Prepare a stage

**A repository that already exists** gets this guide and the check with an upgrade of the
template, but not the folder `infra/`. After the [upgrade](versioning.md#upgrade-a-repository-created-from-the-template),
bring it in once, for example `git checkout refs/template/tags/v<version> -- infra`. A new
repository has it from the start. If you already have a folder `infra/` with other
content, rename one of the two first.

1. **Fill in the settings** in `infra/stages/<stage>.tfvars.json`. The files contain
   examples for all four stages. They hold no secrets, so they can be public.
2. **Only for previews: the name of your repository.** This command prints the value for
   `github_subject`. Don't guess it: for newer repositories, it also contains two numbers.

   ```bash
   gh api repos/<owner>/<repository>/actions/oidc/customization/sub --jq .sub_claim_prefix
   ```

3. **Only for previews: a narrow role.** Azure has no role that may only create private
   endpoints. Somebody who may define roles creates it once per subscription:

   ```bash
   az role definition create --role-definition '{
     "Name": "Preview place network",
     "Description": "Create private endpoints and join a subnet or DNS zone, nothing else",
     "Actions": [
       "Microsoft.Network/privateEndpoints/*",
       "Microsoft.Network/networkInterfaces/read",
       "Microsoft.Network/virtualNetworks/subnets/read",
       "Microsoft.Network/virtualNetworks/subnets/join/action",
       "Microsoft.Network/privateDnsZones/read",
       "Microsoft.Network/privateDnsZones/join/action"
     ],
     "AssignableScopes": ["/subscriptions/<subscription ID>"]
   }' --query id --output tsv
   ```

   Enter the ID that it prints as `network.preview_role_id`. Terraform reads the role and
   refuses it if it allows anything else. If the network or the DNS
   zone is in another subscription, add that one to `AssignableScopes`.
4. **Open a pull request.** The check *Azure baseline* tells you if settings don't fit
   together. It names the setting and doesn't sign in to Azure. You can also run it on
   your computer: `bash infra/check.sh`.
5. **Deploy (later).** The workflows, and the variable `AZURE` that turns them on, come
   with #483. Until then, there is no supported way to deploy.

### All settings

| Setting | What to enter |
| --- | --- |
| `name` | A short name for the project, 3 to 10 lowercase letters or digits. It becomes part of all names |
| `stage` | `int`, `dev`, `tst` or `prd`, the same as the file name |
| `location` | The Azure region, the same as that of the network |
| `state_account` | The storage account for the state |
| `public` | `true` if the app should be reachable from the internet. Not possible in `int` together with previews, because they could then reach the app over the internet. Decide this early: a later change replaces the container environment |
| `registry_tier` | `Basic`, or `Premium` for a registry that is closed to the internet |
| `resource_groups` | The two resource groups, `base` for shared parts and `app` |
| `previews` | One entry per preview place, with its resource group and its subnet. Only in `int` |
| `github_subject` | Step 2 above |
| `network.mode` | [Which network do you have?](#which-network-do-you-have) |
| `network.vnet_id` | The ID of the given network, only for `existing-vnet` |
| `network.address_space` | The address range of the new network, only for `create`. All subnets must be inside |
| `network.subnets` | `containers` and `private_endpoints`: address ranges that don't overlap, or IDs for `existing-subnets` |
| `network.route_table_id`, `network.dns_servers` | Only if your company requires them |
| `network.blob_dns_zone_id`, `network.registry_dns_zone_id` | The IDs of the DNS zones. Leave them empty if the platform team registers the names by itself |
| `network.preview_role_id` | Step 3 above |
| `tags` | Labels for every resource, if your company requires them |

## How the Terraform is built

- **`infra/base`** is the shared part of a stage: subnets, container environment,
  registry, logs, identities and all permissions. It exists once per stage.
- **`infra/app`** is the app itself: the container, its storage and its check. It can
  exist several times on the same base: once as the app, once per preview place. It
  creates no permissions.
- **`infra/example`** is the example app. It stores one value and returns it. The check
  runs as a job in the same container environment, so it also works if the app isn't
  reachable from outside.

**Put your own app in:** replace `infra/example`, and adjust the port, the addresses of
the health check and the storage in `infra/app/main.tf`. Your check ends with exit code
0 if the app works.

**Use another Azure service in the app:** add it in `infra/app`. If previews should be
able to create it, also add its role to the list in `infra/base/previews.tf`. That is a
decision about security, so a person should read it.

## How agents test

1. **In their session,** without Azure: they build the app, run its tests and check the
   Terraform with mocked services.
2. **In a preview place (later).** The agent pushes its change. A workflow deploys it,
   tests it and writes the result into the pull request. The agent itself never signs in
   to Azure. Before and after each test, the workflow empties the place.

Several sessions can work at the same time: one preview place belongs to one pull
request at a time, and the others wait. `int` and the other stages only change from
`main`.

## Who may do what

| Who | May |
| --- | --- |
| **Identity of a stage** | Create everything of its stage and pass on the roles below |
| **Identity of the running app** | Read images (*AcrPull*) and use its own storage (*Storage Blob Data Contributor*) |
| **Identity of a preview place** | Create apps, jobs, storage and private endpoints in its own resource group. Use the shared parts that it needs, and read the logs of `int` |

The roles of a preview place are *Reader*, *Container Apps Contributor*, *Container Apps
Jobs Contributor*, *Storage Account Contributor*, *Managed Identity Operator*,
*Container Registry Data Importer and Data Reader*, *Log Analytics Reader*, *Storage Blob
Data Contributor* for its own state, and the narrow role from step 3.

A preview place can't change `int`, the network or a permission. It can't open
connections into the company network. It can reach the internet and read the logs of
`int`, so **use only made-up data in `int`.**

Stages in the same network aren't separated from each other by this Terraform. If you
need that, ask the platform team for rules between the subnets.

## What it costs

List prices for West Europe in December 2026, without traffic, logs and storage:

| Part | USD per month |
| --- | --- |
| Container environment (load balancer and address) | 22 |
| Registry `Basic` | 5 |
| Private endpoint for storage | 7 |
| **One stage** | **about 34** |
| Each preview place, also while it's empty | 22 |
| Registry `Premium` with its private endpoint, instead of `Basic` | 57 |
| A public app: one more address | 4 |

The containers themselves only cost something while they run.

## Keep it up to date

The template doesn't update the versions in `infra/`, because every repository would get
those pull requests. If you use Azure, add this to `.github/dependabot.yml`:

```yaml
  - package-ecosystem: terraform
    directories:
      - /infra/base
      - /infra/app
    schedule:
      interval: weekly
  - package-ecosystem: docker
    directory: /infra/example
    schedule:
      interval: weekly
```

The version of Terraform itself is in three places: both `versions.tf` and
`.github/workflows/azure-check.yml`. Change them together.

**Make the check required.** *Azure baseline* runs only when `infra/` changes, and GitHub
can't require such a check. If you use Azure, copy its steps *Set up Terraform* and *Check
the Terraform and the example app* into the job `Project checks` in
`.github/workflows/ci.yml`, before the step *Name the tested code*. That job is required
already.

**Later upgrades of the template** don't change your `infra/`, because it's yours now. To
see what's new there, compare the two versions: `git diff "$from" "$to" -- infra`, with the
names from the upgrade steps.

## What isn't tested

Everything here is checked only on paper and with mocked services. These questions need
a real test in Azure:

1. **Permissions:** are the listed roles enough? Most uncertain is the narrow role:
   Microsoft names a broader one for entries in a private DNS zone. The condition for the
   identity of a stage is untested, too.
2. **Network rules for previews:** do they let everything through that Container Apps
   needs? And are the rules for the four `100.100.…` ranges needed at all? The first test
   starts a preview without them. If that works, they go.
3. **Subnets:** does the platform team's Azure Policy accept them, also with a route to a
   central firewall?
4. **Closed registry:** does Azure copy images into it, and can the containers read them?
5. **Closed storage:** does the app reach it through the private endpoint right after a
   deployment?
6. **State:** can GitHub's machines reach the storage for it in a company network?
7. **Access from the company network:** an app with `public` set to `false` needs an entry
   in your company's DNS before people can open it. This baseline doesn't create one.
8. **Cost:** the numbers above are list prices, not a bill.

## Remove Azure

You don't have to: without changes in `infra/`, nothing runs. If you still want to, delete
`infra/`, `docs/azure.md` and `.github/workflows/azure-check.yml`. Then remove the Azure row
in `README.md`, the Azure pointer in [setup](setup.md#deploy-to-azure), and the Azure
instructions in the [upgrade notes](versioning.md#upgrade-notes). If you keep a copy of
`CHANGELOG.md`, keep the entry but remove its link to this guide. At each later
[upgrade](versioning.md#upgrade-a-repository-created-from-the-template), leave out the
guide and the workflow in step 2, and keep their references out of the files above.
