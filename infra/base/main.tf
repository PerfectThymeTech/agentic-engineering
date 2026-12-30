# The shared services of a stage. The app layer uses them but can't change them.

locals {
  # One container environment per copy. Preview places are never public.
  environments = { for copy in keys(local.copies) : copy => { public = copy == "app" && var.public } }

  resource_group_ids = {
    for copy, settings in local.copies : copy =>
    "/subscriptions/${data.azurerm_client_config.current.subscription_id}/resourceGroups/${settings.resource_group}"
  }

  # Every permission of the stage: these for the running app, and those of the
  # preview places (previews.tf). The app layer grants none.
  permissions = merge(local.preview_permissions, [for copy in keys(local.copies) : {
    "${copy}: app reads images" = {
      identity = azurerm_user_assigned_identity.app[copy].principal_id
      role     = "AcrPull"
      scope    = azurerm_container_registry.stage.id
    }
    "${copy}: app uses its data" = {
      identity = azurerm_user_assigned_identity.app[copy].principal_id
      role     = "Storage Blob Data Contributor"
      scope    = local.resource_group_ids[copy]
    }
  }]...)
}

resource "azurerm_log_analytics_workspace" "stage" {
  name                = "log-${local.prefix}"
  resource_group_name = var.resource_groups.base
  location            = var.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = var.tags
}

# Where the containers run. It costs a load balancer and an address; the
# containers themselves only cost something while they run.
resource "azurerm_container_app_environment" "stage" {
  for_each = local.environments

  name                       = "cae-${local.prefix}-${each.key}"
  resource_group_name        = var.resource_groups.base
  location                   = var.location
  infrastructure_subnet_id   = local.subnet_ids[each.key]
  logs_destination           = "log-analytics"
  log_analytics_workspace_id = azurerm_log_analytics_workspace.stage.id
  tags                       = var.tags

  # Changing this later replaces the environment.
  internal_load_balancer_enabled = !each.value.public
  public_network_access          = each.value.public ? "Enabled" : "Disabled"

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}

# The images of this stage. Azure copies them into it, so nothing needs a password.
resource "azurerm_container_registry" "stage" {
  name                = local.registry_name
  resource_group_name = var.resource_groups.base
  location            = var.location
  sku                 = var.registry_tier
  tags                = var.tags

  admin_enabled                 = false
  anonymous_pull_enabled        = false
  public_network_access_enabled = var.registry_tier != "Premium"
  network_rule_bypass_option    = "AzureServices" # lets Azure copy images into a closed registry
}

resource "azurerm_private_endpoint" "registry" {
  count = var.registry_tier == "Premium" ? 1 : 0

  name                = "pep-${local.registry_name}"
  resource_group_name = var.resource_groups.base
  location            = var.location
  subnet_id           = local.new_private_endpoints_subnet_id
  tags                = var.tags

  private_service_connection {
    name                           = "registry"
    private_connection_resource_id = azurerm_container_registry.stage.id
    subresource_names              = ["registry"]
    is_manual_connection           = false
  }

  # Without a zone in the settings, the platform team registers the address.
  dynamic "private_dns_zone_group" {
    for_each = var.network.mode == "create" || var.network.registry_dns_zone_id != null ? [1] : []

    content {
      name                 = "registry"
      private_dns_zone_ids = [var.network.mode == "create" ? azurerm_private_dns_zone.stage["registry"].id : var.network.registry_dns_zone_id]
    }
  }
}

# The identity that the running app uses instead of a password.
resource "azurerm_user_assigned_identity" "app" {
  for_each = local.environments

  name                = "id-${local.prefix}-${each.key}"
  resource_group_name = var.resource_groups.base
  location            = var.location
  tags                = var.tags
}

resource "azurerm_role_assignment" "stage" {
  for_each = local.permissions

  principal_id   = each.value.identity
  principal_type = "ServicePrincipal"
  scope          = each.value.scope

  # Azure's own roles have a name here, the role for preview places has an ID.
  role_definition_name = startswith(each.value.role, "/") ? null : each.value.role
  role_definition_id   = startswith(each.value.role, "/") ? each.value.role : null
}
