# The borders of a preview place. The lists here are complete on purpose: they are
# the ones in specs/476-azure-baseline/data-model.md, and a new entry must fail.
mock_provider "azurerm" {
  source          = "./tests/mocks"
  override_during = plan
}
mock_provider "azapi" {
  source          = "./tests/mocks"
  override_during = plan
}

variables {
  stage          = "int"
  github_subject = "repo:octo/demo"
  registry_tier  = "Basic"
  previews = [
    { resource_group = "rg-place-1", subnet = "10.0.0.64/27" },
    { resource_group = "rg-place-2", subnet = "10.0.0.96/27" },
  ]
  network = {
    vnet_id         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
    subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
    dns_servers     = ["10.1.0.4", "10.1.0.5"]
    preview_role_id = "/subscriptions/s/providers/Microsoft.Authorization/roleDefinitions/role"
  }
}

run "each_place_has_its_own_environment_and_subnet" {
  command = plan

  assert {
    condition = (
      toset(keys(azurerm_container_app_environment.stage)) == toset(["app", "preview-1", "preview-2"]) &&
      toset(keys(azapi_resource.subnet)) == toset(["app", "private-endpoints", "preview-1", "preview-2"])
    )
    error_message = "Two places need two environments and two subnets next to those of int."
  }

  assert {
    condition     = azapi_resource.subnet["preview-2"].body.properties.addressPrefix == "10.0.0.96/27" && length(azapi_resource.subnet["preview-2"].body.properties.delegations) == 1
    error_message = "The subnet of a place has its own range and is delegated to Container Apps."
  }
}

run "a_place_is_never_public" {
  command = plan

  variables {
    public = true
  }

  assert {
    condition     = azurerm_container_app_environment.stage["preview-1"].internal_load_balancer_enabled && azurerm_container_app_environment.stage["preview-1"].public_network_access == "Disabled"
    error_message = "Unread code must not be reachable from the internet, also if int is public."
  }
}

run "outgoing_rules_are_exactly_these" {
  command = plan

  assert {
    condition = [
      for rule in local.preview_rules["preview-1"] : "${rule.priority} ${rule.access} ${join(",", rule.to)} ${rule.port}" if rule.direction == "Outbound"
      ] == [
      "100 Allow 10.0.0.64/27 *",
      "110 Allow 100.100.0.0/16 *",
      "120 Allow 10.0.0.32/28 443",
      "130 Allow 10.1.0.4,10.1.0.5 53",
      "200 Deny 10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,100.64.0.0/10 *",
    ]
    error_message = "A place may reach its own addresses, the private endpoints, the DNS servers and the internet. Everything else in the company network is blocked."
  }

  assert {
    condition = [
      for rule in local.preview_rules["preview-1"] : "${rule.priority} ${rule.access} ${join(",", rule.from)} ${rule.port}" if rule.direction == "Inbound"
      ] == [
      "100 Allow 10.0.0.64/27 *",
      "110 Allow 100.100.0.0/16 *",
      "120 Allow AzureLoadBalancer *",
      "200 Deny * *",
    ]
    error_message = "Nothing outside a place may open a connection to it."
  }

  assert {
    condition = alltrue([
      for copy in ["preview-1", "preview-2"] : length(azurerm_network_security_group.stage[copy].security_rule) == length(local.preview_rules[copy])
    ]) && length(azurerm_network_security_group.stage["app"].security_rule) == 0
    error_message = "The security group of a place must contain these rules."
  }
}

run "without_dns_servers_there_is_no_rule_for_them" {
  command = plan

  variables {
    network = {
      vnet_id         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet"
      subnets         = { containers = "10.0.0.0/27", private_endpoints = "10.0.0.32/28" }
      preview_role_id = "/subscriptions/s/providers/Microsoft.Authorization/roleDefinitions/role"
    }
  }

  assert {
    condition     = [for rule in local.preview_rules["preview-1"] : rule if rule.port == "53"] == []
    error_message = "An empty rule would be refused by Azure."
  }
}

run "given_subnets_get_no_rules_from_here" {
  command = plan

  variables {
    previews = [{
      resource_group = "rg-place-1"
      subnet         = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/preview"
    }]
    network = {
      mode = "existing-subnets"
      subnets = {
        containers        = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/containers"
        private_endpoints = "/subscriptions/s/resourceGroups/rg-network/providers/Microsoft.Network/virtualNetworks/vnet/subnets/endpoints"
      }
      preview_role_id = "/subscriptions/s/providers/Microsoft.Authorization/roleDefinitions/role"
    }
  }

  assert {
    condition     = length(azurerm_network_security_group.stage) == 0 && local.subnet_ids["preview-1"] == var.previews[0].subnet
    error_message = "With given subnets, the platform team sets the rules; the guide lists them."
  }
}

run "a_stage_without_previews_has_none_of_this" {
  command = plan

  variables {
    previews = []
  }

  assert {
    condition     = keys(azurerm_container_app_environment.stage) == ["app"] && length(local.preview_rules) == 0
    error_message = "Without previews, there is only the app."
  }
}
