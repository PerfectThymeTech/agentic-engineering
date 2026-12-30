# Contract: settings file of a stage

`infra/stages/<stage>.tfvars.json`, one file per stage. Both layers read the same
file. It holds no secrets: a public repository shows it to everybody.

The example is `int` with a network from the platform team:

```json
{
  "name": "demo",
  "stage": "int",
  "location": "westeurope",
  "github_subject": "repo:your-organization/your-repository",
  "state_account": "stdemointstate",
  "public": false,
  "registry_tier": "Basic",
  "resource_groups": {
    "base": "rg-demo-int-base",
    "app": "rg-demo-int-app"
  },
  "previews": [
    { "resource_group": "rg-demo-int-preview-1", "subnet": "10.10.0.64/27" }
  ],
  "network": {
    "mode": "existing-vnet",
    "vnet_id": "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet-spoke",
    "subnets": {
      "containers": "10.10.0.0/27",
      "private_endpoints": "10.10.0.32/28"
    },
    "route_table_id": null,
    "dns_servers": [],
    "blob_dns_zone_id": null,
    "registry_dns_zone_id": null,
    "preview_role_id": "/subscriptions/00000000-0000-0000-0000-000000000000/providers/Microsoft.Authorization/roleDefinitions/11111111-1111-1111-1111-111111111111"
  },
  "tags": {}
}
```

| Setting | Meaning | Rule |
| --- | --- | --- |
| `name` | Short name of the project, part of all names | 3 to 10 lowercase letters or digits |
| `stage` | `int`, `dev`, `tst` or `prd` | Same as the file name |
| `location` | Azure region of everything in this stage | Same region as the network |
| `github_subject` | How GitHub names this repository when it signs in to Azure | Only needed with previews. The guide shows how to read it |
| `state_account` | Storage account for Terraform's state, in the base resource group | Exists before the first run |
| `public` | Whether the app is reachable from the internet | `false` by default. `true` isn't possible together with `previews`. Changing it later replaces the container environment |
| `registry_tier` | `Basic` or `Premium`. `Premium` has a private endpoint and no public access | `Basic` if it is missing. `Premium` needs `private_endpoints` |
| `resource_groups` | They exist already | All different, also from those of the previews |
| `previews` | One entry per preview place, with its resource group and its subnet | Empty if it is missing. Only in `int`. Each subnet at least `/27` |
| `network.mode` | `existing-vnet`, `existing-subnets` or `create` | `existing-vnet` if it is missing |
| `network.vnet_id` | The given network | Only with `existing-vnet` |
| `network.address_space` | Range of the new network, with all subnets inside | Only with `create` |
| `network.subnets.containers` | Address range, or ID with `existing-subnets` | Always needed. At least `/27`. No subnet is used twice, and no two ranges overlap, also with those of `previews` |
| `network.subnets.private_endpoints` | Same | At least `/28`. Needed for `prd`, for previews and with `Premium`; otherwise optional. With `existing-subnets`, several stages may share one |
| `network.route_table_id` | Route table that the platform team requires | Optional |
| `network.dns_servers` | Own DNS servers of the company | Optional. Previews may reach these on port 53; Azure's own DNS always works |
| `network.blob_dns_zone_id` | Private DNS zone for storage | Empty if the platform team registers addresses by itself. Not with `create` |
| `network.registry_dns_zone_id` | Private DNS zone for the registry | Same, and only with `Premium` |
| `network.preview_role_id` | The narrow network role for preview places: create private endpoints, join a subnet, join a DNS zone | ID of a role definition, only needed with previews. The base layer refuses a role with other actions than in the guide, which has the command that creates it |
| `tags` | Labels that the company requires on every resource | Optional |

With `existing-subnets`, every subnet is an ID instead of an address range. Terraform
can't check its size then.

IDs of the subscription, the directory and the identities are not in this file.
They come from the environment, in step 2 from the GitHub environment of the stage.

## Between the layers

The app layer gets one more value, `copy`: `app` or `preview-1`, `preview-2` and so
on. From the settings and `copy`, both layers calculate the same names:

| Shared part, created by the base layer | Name |
| --- | --- |
| Container environment of a copy | `cae-<name>-<stage>-<copy>` |
| Identity of a copy | `id-<name>-<stage>-<copy>` |
| Identity that deploys a place | `id-<name>-<stage>-<copy>-deploy` |
| Registry | `cr<name><stage>` and six characters from the ID of the resource group |

Compatibility: The contract is new, so nothing depends on it yet. Later versions
may add optional settings. Renaming or removing one needs an upgrade note, because
projects keep these files when they upgrade the template.
