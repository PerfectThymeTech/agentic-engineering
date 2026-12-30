# Data model: Azure baseline

No application data. The model describes what exists in Azure, who creates it and
who may change it.

## Parts of a stage

| Part | How often | Created by | Resource group |
| --- | --- | --- | --- |
| Network, subnets | Once | Platform team or base layer, depending on `network.mode` | Of the network, or base |
| Security groups | One per subnet | Base layer; the platform team with `existing-subnets` | Base |
| Container environment | Once, in `int` a second one for previews | Base layer | Base |
| Registry, log workspace | Once | Base layer | Base |
| Identities and permissions | Per copy | Base layer | Base |
| App, check job, storage, private endpoint | Per copy | App layer | `app` or that of the place |
| Resource groups, storage account for the state, identity of the stage | Once | A person, before the first run | - |

## Copies

`app` exists in every stage. `preview-1`, `preview-2` and so on exist only in `int`,
one for each entry in `resource_groups.previews`. Each copy has its own resource
group, its own Terraform state and its own two identities.

| State of a place (step 2) | Next |
| --- | --- |
| Empty | In use, when the next pull request in the line starts |
| In use | Empty after the round, or fault if something can't be deleted |
| Fault | Empty, after a person has cleaned it |

## Permissions

`app` identity means the one that the running container uses. `deploy` identity
means the one that Terraform uses for a place.

| Who | May | Where |
| --- | --- | --- |
| Identity of a stage | Create everything of this stage; grant only the roles in this table | Its resource groups; the given network for subnets |
| `app` identity of a copy | Read images | Registry of the stage |
| `app` identity of a copy | Read and write blobs | Resource group of the copy |
| `deploy` identity of a place | Manage container apps, jobs, storage accounts and private endpoints; list everything | Resource group of the place |
| `deploy` identity of a place | Start containers in the environment | Container environment for previews |
| `deploy` identity of a place | Join, nothing else | Subnet of the private endpoints, DNS zone |
| `deploy` identity of a place | Give the container its `app` identity | That one identity |
| `deploy` identity of a place | Copy images into it and read them | Registry of the stage |
| `deploy` identity of a place | Read logs | Log workspace of `int` |
| `deploy` identity of a place | Read and write blobs | State container of the place |

No identity of a place may grant a permission, change the network, or read or change
the resources of `app`. A preview can open a connection to the private endpoints of
`int`, but it has no permission there. Reading the logs of `int` is acceptable because `int` holds only
made-up data. An image in the registry can't replace the one in `int`, because each
stage names its image by digest.

## Network rules for previews

Outgoing, checked from top to bottom:

| Rule | Destination | Port |
| --- | --- | --- |
| Allow | Own subnet | All |
| Allow | Subnet of the private endpoints | 443 |
| Allow | `dns_servers`, if set | 53 |
| Deny | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10` | All |
| Allow (default of Azure) | Internet | All |

Incoming from other subnets is denied, except the load balancer of Azure.
