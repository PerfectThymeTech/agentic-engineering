# The shared services of a stage. Runs with each file in infra/stages.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}
mock_provider "azapi" {
  source          = "./tests/mocks"
  override_during = plan
}

variables {
  previews = []
}

run "internal_and_basic_by_default" {
  command = plan

  assert {
    condition = (
      azurerm_container_app_environment.stage["app"].internal_load_balancer_enabled &&
      azurerm_container_app_environment.stage["app"].public_network_access == "Disabled"
    )
    error_message = "Without public = true, the app must not be reachable from the internet."
  }

  assert {
    condition     = [for profile in azurerm_container_app_environment.stage["app"].workload_profile : profile.workload_profile_type] == ["Consumption"]
    error_message = "Only containers that run may cost something, so no reserved machines."
  }

  assert {
    condition     = azurerm_container_registry.stage.sku == "Basic" && !azurerm_container_registry.stage.admin_enabled && !azurerm_container_registry.stage.anonymous_pull_enabled
    error_message = "The registry is Basic, without a password and without anonymous access."
  }

  assert {
    condition     = length(azurerm_private_endpoint.registry) == 0
    error_message = "A Basic registry can't have a private endpoint."
  }
}

run "names_match_what_the_app_layer_calculates" {
  command = plan

  assert {
    condition = (
      endswith(local.environment_ids["app"], "/managedEnvironments/${azurerm_container_app_environment.stage["app"].name}") &&
      endswith(local.identity_ids["app"], "/userAssignedIdentities/${azurerm_user_assigned_identity.app["app"].name}") &&
      azurerm_container_registry.stage.name == local.registry_name
    )
    error_message = "The app layer finds the shared parts by their names."
  }
}

run "the_app_has_exactly_two_permissions" {
  command = plan

  assert {
    condition = toset([for key, permission in azurerm_role_assignment.stage : "${key}: ${permission.role_definition_name}"]) == toset([
      "app: app reads images: AcrPull",
      "app: app uses its data: Storage Blob Data Contributor",
    ])
    error_message = "The app may only read images and use its own data."
  }

  assert {
    condition     = endswith(azurerm_role_assignment.stage["app: app uses its data"].scope, "/resourceGroups/${var.resource_groups.app}")
    error_message = "The app may only use the data in its own resource group."
  }
}

run "public_opens_the_environment" {
  command = plan

  variables {
    public = true
  }

  assert {
    condition = (
      !azurerm_container_app_environment.stage["app"].internal_load_balancer_enabled &&
      azurerm_container_app_environment.stage["app"].public_network_access == "Enabled"
    )
    error_message = "public = true must make the app reachable."
  }
}

run "premium_closes_the_registry" {
  command = plan

  variables {
    registry_tier = "Premium"
    network = {
      vnet_id              = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets              = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      registry_dns_zone_id = "/subscriptions/s/resourceGroups/rg-dns/providers/Microsoft.Network/privateDnsZones/privatelink.azurecr.io"
    }
  }

  assert {
    condition     = azurerm_container_registry.stage.sku == "Premium" && !azurerm_container_registry.stage.public_network_access_enabled
    error_message = "A Premium registry has no public access."
  }

  assert {
    condition     = azurerm_container_registry.stage.network_rule_bypass_option == "AzureServices"
    error_message = "Azure must still be able to copy images into the closed registry."
  }

  assert {
    condition = (
      azurerm_private_endpoint.registry[0].private_service_connection[0].subresource_names == tolist(["registry"]) &&
      azurerm_private_endpoint.registry[0].private_dns_zone_group[0].private_dns_zone_ids == tolist([var.network.registry_dns_zone_id])
    )
    error_message = "The containers reach the closed registry through a private endpoint with its DNS entry."
  }
}

run "the_platform_team_can_register_the_dns_entry" {
  command = plan

  variables {
    registry_tier = "Premium"
    network = {
      vnet_id = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    }
  }

  assert {
    condition     = length(azurerm_private_endpoint.registry[0].private_dns_zone_group) == 0
    error_message = "Without a zone in the settings, the platform team registers the address by itself."
  }
}
