# Preview places: here, code from pull requests runs before anybody has read it.
# It may change everything in its place and nothing outside it. The borders are
# the network rules and the permissions in this file.

locals {
  # Company networks use these ranges. The tag VirtualNetwork would be shorter, but
  # with a route to a central firewall it could mean the whole internet.
  private_ranges = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10"]

  # Container Apps reserves these addresses for the inside of an environment.
  environment_ranges = ["100.100.0.0/17", "100.100.128.0/19", "100.100.160.0/19", "100.100.192.0/19"]

  # With existing-subnets, the platform team sets these rules (docs/azure.md).
  preview_rules = var.network.mode == "existing-subnets" ? {} : {
    for copy, settings in local.copies : copy => concat(
      [
        { name = "to-own-subnet", direction = "Outbound", priority = 100, access = "Allow", from = ["*"], to = [settings.subnet], port = "*" },
        { name = "to-own-environment", direction = "Outbound", priority = 110, access = "Allow", from = ["*"], to = local.environment_ranges, port = "*" },
        { name = "to-private-endpoints", direction = "Outbound", priority = 120, access = "Allow", from = ["*"], to = [var.network.subnets.private_endpoints], port = "443" },
      ],
      length(var.network.dns_servers) == 0 ? [] : [
        { name = "to-dns-servers", direction = "Outbound", priority = 130, access = "Allow", from = ["*"], to = var.network.dns_servers, port = "53" },
      ],
      [
        { name = "to-company-network", direction = "Outbound", priority = 200, access = "Deny", from = ["*"], to = local.private_ranges, port = "*" },
        { name = "from-own-subnet", direction = "Inbound", priority = 100, access = "Allow", from = [settings.subnet], to = ["*"], port = "*" },
        { name = "from-own-environment", direction = "Inbound", priority = 110, access = "Allow", from = local.environment_ranges, to = ["*"], port = "*" },
        { name = "from-load-balancer", direction = "Inbound", priority = 120, access = "Allow", from = ["AzureLoadBalancer"], to = ["*"], port = "*" },
        { name = "from-anywhere", direction = "Inbound", priority = 200, access = "Deny", from = ["*"], to = ["*"], port = "*" },
      ],
    ) if copy != "app"
  }

  # What the workflow of a preview place may do in Azure. The roles are also the list
  # of services that a pull request can try out: another service needs its role here.
  preview_permissions = merge([for copy in keys(local.copies) : { for key, permission in merge(
    {
      "${copy}: deploy lists its place"                = { role = "Reader", scope = local.resource_group_ids[copy] }
      "${copy}: deploy manages apps"                   = { role = "Container Apps Contributor", scope = local.resource_group_ids[copy] }
      "${copy}: deploy starts apps in its environment" = { role = "Container Apps Contributor", scope = azurerm_container_app_environment.stage[copy].id }
      "${copy}: deploy manages jobs"                   = { role = "Container Apps Jobs Contributor", scope = local.resource_group_ids[copy] }
      "${copy}: deploy starts jobs in its environment" = { role = "Container Apps Jobs Contributor", scope = azurerm_container_app_environment.stage[copy].id }
      "${copy}: deploy manages storage"                = { role = "Storage Account Contributor", scope = local.resource_group_ids[copy] }
      "${copy}: deploy creates private endpoints"      = { role = var.network.preview_role_id, scope = local.resource_group_ids[copy] }
      "${copy}: deploy joins the private endpoints"    = { role = var.network.preview_role_id, scope = local.new_private_endpoints_subnet_id }
      "${copy}: deploy gives the app its identity"     = { role = "Managed Identity Operator", scope = azurerm_user_assigned_identity.app[copy].id }
      "${copy}: deploy copies images"                  = { role = "Container Registry Data Importer and Data Reader", scope = azurerm_container_registry.stage.id }
      "${copy}: deploy reads logs"                     = { role = "Log Analytics Reader", scope = azurerm_log_analytics_workspace.stage.id }
      "${copy}: deploy uses its Terraform state"       = { role = "Storage Blob Data Contributor", scope = azurerm_storage_container.state[copy].id }
    },
    local.blob_dns_zone_id == null ? {} : {
      "${copy}: deploy joins the DNS zone" = {
        role  = var.network.preview_role_id
        scope = var.network.mode == "create" ? azurerm_private_dns_zone.stage["blob"].id : local.blob_dns_zone_id
      }
    },
  ) : key => merge(permission, { identity = azurerm_user_assigned_identity.deploy[copy].principal_id }) } if copy != "app"]...)
}

# The role comes from the settings, so make sure that it isn't a powerful one.
data "azurerm_role_definition" "preview" {
  count = length(var.previews) == 0 ? 0 : 1

  role_definition_id = basename(var.network.preview_role_id)
  scope              = local.resource_group_ids["app"]

  lifecycle {
    postcondition {
      condition = alltrue([
        for permission in self.permissions : length(permission.data_actions) == 0 && length(setsubtract(permission.actions, [
          "Microsoft.Network/privateEndpoints/*",
          "Microsoft.Network/networkInterfaces/read",
          "Microsoft.Network/virtualNetworks/subnets/read",
          "Microsoft.Network/virtualNetworks/subnets/join/action",
          "Microsoft.Network/privateDnsZones/read",
          "Microsoft.Network/privateDnsZones/join/action",
        ])) == 0
      ])
      error_message = "network.preview_role_id: this role has other actions than the one in the guide, so unread code could do more than it should."
    }
  }
}

# Terraform's state of a place, separate from the state of the stage.
resource "azurerm_storage_container" "state" {
  for_each = { for copy, settings in local.copies : copy => settings if copy != "app" }

  name               = each.key
  storage_account_id = "${local.base_group_id}/providers/Microsoft.Storage/storageAccounts/${var.state_account}"
}

# The identity with which the workflow of a place signs in. GitHub proves to Azure
# that a job runs in this repository and in the environment of this place.
resource "azurerm_user_assigned_identity" "deploy" {
  for_each = azurerm_storage_container.state

  name                = "id-${local.prefix}-${each.key}-deploy"
  resource_group_name = var.resource_groups.base
  location            = var.location
  tags                = var.tags
}

resource "azurerm_federated_identity_credential" "deploy" {
  for_each = azurerm_user_assigned_identity.deploy

  name                      = "github"
  user_assigned_identity_id = each.value.id
  issuer                    = "https://token.actions.githubusercontent.com"
  audience                  = ["api://AzureADTokenExchange"]
  subject                   = "${var.github_subject}:environment:${each.key}"
}
