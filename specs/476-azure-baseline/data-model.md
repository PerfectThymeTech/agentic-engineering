# Data model: Azure baseline

No application data. The model describes what exists in Azure, who creates it and
who may change it.

## Subnets per stage

This table starts the request to the platform team. The guide takes it over.

| Stage | Containers | Private endpoints | Preview place | Together |
| --- | --- | --- | --- | --- |
| **`int` with previews** | `/27` | `/28` | `/27` | one `/25` |
| **`int` without previews** | `/27` | `/28` | - | one `/26` |
| **`dev`, `tst`, `prd`**, each | `/27` | `/28` | - | one `/26` |

- **Containers:** delegated to `Microsoft.App/environments`, otherwise empty. `/27` is
  enough for about 90 running containers, `/26` for about 250. The size can't be
  changed later. With `/26`, a stage without previews needs a `/25`.
- **Private endpoints:** no delegation. `/28` has 11 usable addresses. The storage of
  the app needs one, a `Premium` registry two and each preview place one.
- **Preview place:** delegated like the first one. One subnet per place, one place by
  default. A second place still fits into the `/25`.
- **Only two subnets for `int`:** no preview places, everything else works.
- **Only one subnet:** see FR-013. Not for `prd`.

## Parts of a stage

| Part | How often | Created by | Resource group |
| --- | --- | --- | --- |
| Network, subnets | Once | Platform team or base layer, depending on `network.mode` | Of the network, or base |
| Security groups | One per subnet | Base layer; the platform team with `existing-subnets` | Base |
| Container environment | One for `app` and one per place | Base layer | Base |
| Registry, log workspace | Once | Base layer | Base |
| Private endpoint of the registry | Once, only with `Premium` | Base layer | Base |
| Private DNS zones | Once, only with `create` | Base layer | Base |
| Terraform state of a place | One storage container per place | Base layer | Base |
| Identities and permissions | Per copy | Base layer | Base |
| App, check job, storage, private endpoint | Per copy | App layer | `app` or that of the place |
| Resource groups, storage account for the state, identity of the stage | Once | A person, before the first run | - |

## Copies

`app` exists in every stage. `preview-1`, `preview-2` and so on exist only in `int`,
one for each entry in `previews`. Each copy has its own container environment, resource
group, Terraform state and `app` identity. A place also has its own `deploy` identity.

| State of a place (step 2) | Next |
| --- | --- |
| Empty | In use, when the next pull request in the line starts |
| In use | Empty after the round, or fault if something can't be deleted |
| Fault | Empty, after a person has cleaned it |

## Permissions

`app` identity means the one that the running container uses. `deploy` identity
means the one that Terraform uses for a place. The identity of a stage is created by
a person: it may create everything of its stage, and it may grant only the roles in
this table, and only to service principals (technical accounts). A condition on its
role ensures that; the guide has the command.

| Who | May | Role in Azure | Where |
| --- | --- | --- | --- |
| `app` identity of a copy | Read images | AcrPull | Registry of the stage |
| `app` identity of a copy | Read and write blobs | Storage Blob Data Contributor | Resource group of the copy |
| `deploy` identity of a place | List everything | Reader | Resource group of the place |
| Same | Manage container apps | Container Apps Contributor | Resource group of the place, its environment |
| Same | Manage and start jobs | Container Apps Jobs Contributor | Same two |
| Same | Manage storage accounts | Storage Account Contributor | Resource group of the place |
| Same | Create private endpoints and join, nothing else | Own role, `preview_role_id` | Resource group of the place, subnet of the private endpoints, DNS zone |
| Same | Give the container its `app` identity | Managed Identity Operator | That one identity |
| Same | Copy images into the registry and read them | Container Registry Data Importer and Data Reader | Registry of the stage |
| Same | Read logs | Log Analytics Reader | Log workspace of `int` |
| Same | Read and write its Terraform state | Storage Blob Data Contributor | State container of the place |

The own role allows exactly the actions in the guide. The base layer reads it and stops
if it allows anything else.

At the environment, the first two roles only allow to read it and to start something
in it. Changing the environment itself needs another role.

No identity of a place may grant a permission, change the network, or read or change
the resources of `app` or of another place. A preview can open a connection to the
private endpoints of `int`, but it has no permission there. Reading the logs of `int`
is acceptable because `int` holds only made-up data. An image in the registry can't
replace the one in `int`, because each stage names its image by digest.

## Network rules for a preview place

Outgoing, checked from top to bottom:

| Rule | Destination | Port |
| --- | --- | --- |
| Allow | Own subnet | All |
| Allow | `100.100.0.0/17`, `100.100.128.0/19`, `100.100.160.0/19`, `100.100.192.0/19`: reserved by Container Apps for the inside of an environment | All |
| Allow | Subnet of the private endpoints | 443 |
| Allow | `dns_servers`, if set | 53 |
| Deny | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` | All |
| Allow (default of Azure) | Internet | All |

Subnets of other places are private addresses, too, so they are blocked. Incoming from
other subnets is denied, except the four reserved ranges and the load balancer of Azure.

The rule for the reserved ranges was added during the implementation. Without it, the
last rule could block traffic inside the own environment. It has only the four ranges
that Microsoft [reserves](https://learn.microsoft.com/azure/container-apps/custom-virtual-networks),
because the rest of `100.100.0.0/16` can belong to a company network. The first test in
Azure starts a preview without this rule; if that works, it goes.
