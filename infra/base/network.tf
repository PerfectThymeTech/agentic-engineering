# The network of a stage in three variants (network.mode):
# - existing-vnet: the network is given, the subnets are created here.
# - existing-subnets: everything is given, nothing is created here.
# - create: the network, its subnets and its private DNS zones are created here.

locals {
  new_subnets = var.network.mode == "existing-subnets" ? {} : merge(
    { for copy, settings in local.copies : copy => { address_range = settings.subnet, containers = true } },
    var.network.subnets.private_endpoints == null ? {} : {
      private-endpoints = { address_range = var.network.subnets.private_endpoints, containers = false }
    },
  )

  # The subnets for containers, one per copy.
  subnet_ids = {
    for copy, settings in local.copies : copy =>
    var.network.mode == "existing-subnets" ? settings.subnet : azapi_resource.subnet[copy].id
  }

  new_private_endpoints_subnet_id = (
    contains(keys(local.new_subnets), "private-endpoints") ? azapi_resource.subnet["private-endpoints"].id : var.network.subnets.private_endpoints
  )

  # Private endpoints get their addresses from these zones. In a given network,
  # they belong to the platform team.
  new_dns_zones = var.network.mode != "create" || var.network.subnets.private_endpoints == null ? {} : merge(
    { blob = "privatelink.blob.core.windows.net" },
    var.registry_tier == "Premium" ? { registry = "privatelink.azurecr.io" } : {},
  )
}

resource "azurerm_virtual_network" "stage" {
  count = var.network.mode == "create" ? 1 : 0

  name                = "vnet-${local.prefix}"
  resource_group_name = var.resource_groups.base
  location            = var.location
  address_space       = [var.network.address_space]
  tags                = var.tags
}

# Only preview places have own rules (previews.tf). Otherwise, Azure's default rules
# apply: traffic inside the network and to the internet is allowed, traffic from the
# internet isn't.
resource "azurerm_network_security_group" "stage" {
  for_each = local.new_subnets

  name                = "nsg-${local.prefix}-${each.key}"
  resource_group_name = var.resource_groups.base
  location            = var.location
  tags                = var.tags

  dynamic "security_rule" {
    for_each = try(local.preview_rules[each.key], [])

    content {
      name                         = security_rule.value.name
      direction                    = security_rule.value.direction
      priority                     = security_rule.value.priority
      access                       = security_rule.value.access
      protocol                     = "*"
      source_port_range            = "*"
      destination_port_range       = security_rule.value.port
      source_address_prefix        = length(security_rule.value.from) == 1 ? security_rule.value.from[0] : null
      source_address_prefixes      = length(security_rule.value.from) == 1 ? null : security_rule.value.from
      destination_address_prefix   = length(security_rule.value.to) == 1 ? security_rule.value.to[0] : null
      destination_address_prefixes = length(security_rule.value.to) == 1 ? null : security_rule.value.to
    }
  }
}

# azurerm_subnet would create the subnet first and add the security group in a
# second request. Many platform teams refuse a subnet without one.
resource "azapi_resource" "subnet" {
  for_each = local.new_subnets

  type      = "Microsoft.Network/virtualNetworks/subnets@2025-05-01"
  name      = "snet-${local.prefix}-${each.key}"
  parent_id = var.network.mode == "create" ? azurerm_virtual_network.stage[0].id : var.network.vnet_id
  locks     = [local.vnet_id] # Azure changes one subnet of a network at a time

  body = {
    properties = merge(
      {
        addressPrefix        = each.value.address_range
        networkSecurityGroup = { id = azurerm_network_security_group.stage[each.key].id }
        delegations = each.value.containers ? [{
          name       = "container-apps"
          properties = { serviceName = "Microsoft.App/environments" }
        }] : []
      },
      var.network.route_table_id == null ? {} : { routeTable = { id = var.network.route_table_id } },
    )
  }
}

resource "azurerm_private_dns_zone" "stage" {
  for_each = local.new_dns_zones

  name                = each.value
  resource_group_name = var.resource_groups.base
  tags                = var.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "stage" {
  for_each = local.new_dns_zones

  name                = "link-${local.prefix}"
  private_dns_zone_id = azurerm_private_dns_zone.stage[each.key].id
  virtual_network_id  = azurerm_virtual_network.stage[0].id
  tags                = var.tags
}
