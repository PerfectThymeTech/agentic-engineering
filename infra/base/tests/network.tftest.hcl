# The three kinds of networks. Runs with each file in infra/stages; every test
# sets the network itself.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}
mock_provider "azapi" {
  source          = "./tests/mocks"
  override_during = plan
}

variables {
  previews      = []
  registry_tier = "Basic"
}

run "existing_vnet_creates_only_the_subnets" {
  command = plan

  variables {
    network = {
      mode           = "existing-vnet"
      vnet_id        = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets        = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      route_table_id = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/routeTables/to-firewall"
    }
  }

  assert {
    condition     = length(azurerm_virtual_network.stage) == 0 && toset(keys(azapi_resource.subnet)) == toset(["app", "private-endpoints"])
    error_message = "A given network gets two subnets and no second network."
  }

  assert {
    condition     = alltrue([for subnet in azapi_resource.subnet : subnet.parent_id == var.network.vnet_id])
    error_message = "The subnets belong into the given network."
  }

  assert {
    condition = alltrue([
      for subnet in azapi_resource.subnet : subnet.body.properties.routeTable.id == var.network.route_table_id
    ])
    error_message = "Each subnet needs the required route table in the same request."
  }

  assert {
    condition     = [for d in azapi_resource.subnet["app"].body.properties.delegations : d.properties.serviceName] == ["Microsoft.App/environments"]
    error_message = "The container subnet must be delegated to Container Apps."
  }

  assert {
    condition     = length(azurerm_private_dns_zone.stage) == 0
    error_message = "The platform team owns the DNS zones of a given network."
  }
}

run "each_new_subnet_has_its_security_group_in_the_same_request" {
  command = plan

  variables {
    network = {
      mode    = "existing-vnet"
      vnet_id = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  assert {
    condition = alltrue([
      for key, subnet in azapi_resource.subnet :
      subnet.body.properties.networkSecurityGroup.id == azurerm_network_security_group.stage[key].id
    ])
    error_message = "A subnet without a security group is refused by many platform teams."
  }

  assert {
    condition     = alltrue([for subnet in azapi_resource.subnet : !can(subnet.body.properties.routeTable)])
    error_message = "Without a route table in the settings, the request must not name one."
  }
}

run "existing_subnets_creates_no_network_part" {
  command = plan

  variables {
    network = {
      mode = "existing-subnets"
      subnets = {
        containers        = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/containers"
        private_endpoints = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/endpoints"
      }
    }
  }

  assert {
    condition = (
      length(azurerm_virtual_network.stage) + length(azapi_resource.subnet) + length(azurerm_network_security_group.stage) + length(azurerm_private_dns_zone.stage) == 0
    )
    error_message = "With given subnets, nothing in the network may be created."
  }

  assert {
    condition     = local.subnet_ids["app"] == var.network.subnets.containers && local.private_endpoints_subnet_id == var.network.subnets.private_endpoints
    error_message = "The given subnets must be used."
  }
}

run "create_builds_the_whole_network" {
  command = plan

  variables {
    registry_tier = "Premium"
    network = {
      mode          = "create"
      address_space = "10.0.0.0/24"
      subnets       = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  assert {
    condition     = length(azurerm_virtual_network.stage) == 1 && length(azapi_resource.subnet) == 2
    error_message = "create needs one network with two subnets."
  }

  assert {
    condition = toset([for zone in azurerm_private_dns_zone.stage : zone.name]) == toset([
      "privatelink.blob.core.windows.net", "privatelink.azurecr.io"
    ]) && length(azurerm_private_dns_zone_virtual_network_link.stage) == 2
    error_message = "create needs the private DNS zones for storage and for a Premium registry, linked to the network."
  }
}

run "one_subnet_is_enough_for_a_stage_with_made_up_data" {
  command = plan

  variables {
    stage = "int"
    network = {
      mode          = "create"
      address_space = "10.0.0.0/24"
      subnets       = { containers = "10.0.0.0/27" }
    }
  }

  assert {
    condition     = keys(azapi_resource.subnet) == ["app"] && local.private_endpoints_subnet_id == null && length(azurerm_private_dns_zone.stage) == 0
    error_message = "Without a subnet for private endpoints, there is nothing for them."
  }
}
